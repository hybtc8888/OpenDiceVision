"""Fresh training or cumulative fine tuning with the original detector objectives."""

import argparse
import hashlib
import json
import math
from pathlib import Path

import cv2
import numpy as np
import torch

from .dataset import MixedSampler, read_records
from .inference import DEFAULT
from .model import net
from .objective import TopFaceTargets, augment, loss_terms


def run(args):
    if min(args.steps, args.batch) <= 0 or not (0 < args.lr < 1):
        raise ValueError("Invalid steps, batch or learning rate")
    rng = np.random.default_rng(args.seed)
    torch.manual_seed(args.seed)
    cv2.setNumThreads(1)
    device = torch.device(args.device)
    if device.type == "cpu":
        torch.set_num_threads(min(4, torch.get_num_threads()))
    rows = read_records(args.data)
    sampler = MixedSampler(rows)
    if not any(
        r["split"] == "train" and any(a[-1] == "visible" for a in r["labels"])
        for r in rows
    ):
        raise ValueError("Include at least one visible training example")
    model = net()
    if not args.scratch:
        model.load_state_dict(
            torch.load(args.init, map_location="cpu", weights_only=True), strict=True
        )
    model.train().to(device, memory_format=torch.channels_last)
    use_bf16 = (
        device.type == "cuda" and torch.cuda.is_bf16_supported() and not args.fp32
    )
    objective = TopFaceTargets(device)
    opt = torch.optim.AdamW(
        model.parameters(), lr=args.lr, weight_decay=0.01, fused=device.type == "cuda"
    )
    warm = round(0.05 * args.steps)

    def lr(k):
        if k < warm:
            return (k + 1) / warm
        return 0.01 + 0.495 * (
            1 + math.cos(math.pi * (k - warm) / max(1, args.steps - 1 - warm))
        )

    sched = torch.optim.lr_scheduler.LambdaLR(opt, lr)
    args.out.mkdir(parents=True, exist_ok=False)
    cfg = {
        "steps": args.steps,
        "seed": args.seed,
        "batch": args.batch,
        "lr": args.lr,
        "bf16": use_bf16,
        "parent": None
        if args.scratch
        else hashlib.sha256(args.init.read_bytes()).hexdigest(),
        "groups": {s: len(k) for s, k in sampler.keys.items()},
        "manifests": [hashlib.sha256(p.read_bytes()).hexdigest() for p in args.data],
    }
    (args.out / "training.json").write_text(json.dumps(cfg, indent=2), encoding="utf8")
    print(json.dumps(cfg))
    for i in range(1, args.steps + 1):
        image, labels = sampler.batch(rng, args.batch)
        x, m, size = augment(
            torch.from_numpy(image[:, None]).to(device),
            torch.from_numpy(labels).to(device),
            rng,
            mixed=not args.scratch,
        )
        truth = objective(m, size)
        opt.zero_grad(set_to_none=True)
        with torch.autocast(device.type, dtype=torch.bfloat16, enabled=use_bf16):
            y = model(x)
        losses = loss_terms(y, truth)
        losses.sum().backward()
        torch.nn.utils.clip_grad_norm_(
            model.parameters(), float("inf"), error_if_nonfinite=True
        )
        opt.step()
        sched.step()
        if i == 1 or i % 50 == 0 or i == args.steps:
            print(
                f"step {i}/{args.steps}  centre/class/box",
                [round(v, 5) for v in losses.detach().tolist()],
                flush=True,
            )
        if i % 300 == 0 or i == args.steps:
            path = args.out / ("model.pt" if i == args.steps else f"step-{i}.pt")
            tmp = path.with_suffix(".tmp")
            torch.save(
                {k: v.detach().cpu() for k, v in model.state_dict().items()}, tmp
            )
            net().load_state_dict(
                torch.load(tmp, map_location="cpu", weights_only=True), strict=True
            )
            tmp.replace(path)
            print(path, hashlib.sha256(path.read_bytes()).hexdigest())


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", nargs="+", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True, help="New directory for this run")
    start = p.add_mutually_exclusive_group()
    start.add_argument("--init", type=Path, default=DEFAULT)
    start.add_argument("--scratch", action="store_true")
    p.add_argument("--steps", type=int, default=1200)
    p.add_argument("--batch", type=int, default=64)
    p.add_argument("--seed", type=int, default=98201)
    p.add_argument("--lr", type=float, default=8.1e-5)
    p.add_argument(
        "--device",
        choices=["cuda", "cpu"],
        default="cuda" if torch.cuda.is_available() else "cpu",
    )
    p.add_argument("--fp32", action="store_true")
    run(p.parse_args())
