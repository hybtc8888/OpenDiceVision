"""Training targets, side-face penalty and multi-scale augmentation used by T8V."""

import torch
import torch.nn.functional as F


class Labels:
    def __init__(self, device):
        j, i = torch.meshgrid(
            torch.arange(-1, 2, device=device),
            torch.arange(-1, 2, device=device),
            indexing="ij",
        )
        self.i = i.reshape(1, 1, 9)
        self.j = j.reshape(1, 1, 9)
        self.col = torch.arange(80, device=device).reshape(1, 1, 80)

    def __call__(self, m, S):
        B = m.shape[0]
        s = S / 640
        x, y, w, h = (m[:, :, k : k + 1] * s for k in range(1, 5))
        x = (x + (320 - S) * 0.5) / 4
        y = (y + (320 - S) * 0.5) / 4
        i = x.floor().long() + self.i
        j = y.floor().long() + self.j
        dx = x - i - 0.5
        dy = y - j - 0.5
        valid = (i >= 0) & (j >= 0) & (i < 80) & (j < 80) & (m[:, :, 5:6] > 0)
        wt = ((1 - 0.63 * (dx.square() + dy.square())).clamp_min(0) * valid).reshape(
            B, -1
        )
        indices = (j * 80 + i).reshape(B, -1).clamp_(0, 6399)
        flat = wt.new_zeros((B, 6400))
        # Single winning instance per cell. Tie break on instance order.
        rank = torch.arange(63, device=m.device).expand(B, 63)
        flat.scatter_reduce_(1, indices, wt, "amax")
        keep = (flat.gather(1, indices) == wt) & (wt > 0)
        win = indices.new_full((B, 6400), 63)
        win.scatter_reduce_(1, indices, torch.where(keep, rank, 63), "amin")
        wt = wt * (win.gather(1, indices) == rank)
        mask = (m[:, :, 5:6] == 0) & (m[:, :, 0:1] > 0)
        hor = ((self.col + 0.5 - x).abs() <= w * 0.165 + 1) & mask
        ver = (self.col + 0.5 - y).abs() <= h * 0.165 + 1
        ignore = (hor.unsqueeze(2) & ver.unsqueeze(3)).any(1).view(B, -1)
        face = (m[:, :, 0:1].long() - 1).clamp_min(0).expand(B, 7, 9).reshape(B, -1)
        target = torch.stack(
            [dx, dy, (w / 40).expand_as(dx), (h / 40).expand_as(dx)], -1
        ).view(B, 63, 4)
        neg = (~ignore) * torch.where((m[:, :, 0].sum(1) == 0)[:, None], 0.5, 1.0)
        return flat, indices, wt, face, target, neg


def loss_terms(out, L):
    truth, idx, wt, face, target, neg = L
    fields = out.permute(0, 2, 3, 1).reshape(len(out), 6400, 11).float()
    obj = fields[:, :, 0].contiguous()
    sel = fields.gather(1, idx.unsqueeze(-1).expand(-1, -1, 11))
    div = wt.sum().clamp_min(1)
    p = obj.sigmoid()
    obj = (
        F.softplus(-obj) * truth * (1 - p).square()
        + F.softplus(obj) * (1 - truth).pow(4) * p.square() * neg
    ).sum() / div
    cls = (
        -(sel[:, :, 1:7].log_softmax(-1).gather(2, face.unsqueeze(-1)).squeeze(2)) * wt
    ).sum() / div
    reg = ((sel[:, :, 7:] - target).abs().sum(2) * wt).sum() / div
    return torch.stack((3 * obj, cls, 1.35 * reg))


class TopFaceTargets(Labels):
    def __call__(self, m, S):
        obj, ind, wt, face, target, neg = super().__call__(m, S)
        x, y, w, h = [m[:, :, k : k + 1] / 8 for k in range(1, 5)]
        hor = ((self.col + 0.5 - x).abs() <= 0.57 * w) & (m[:, :, 5:6] > 0)
        ver = (self.col + 0.5 - y > 0.35 * h) & (self.col + 0.5 - y < 1.58 * h)
        side = (hor.unsqueeze(2) & ver.unsqueeze(3)).any(1).view(-1, 6400)
        neg *= 1 + 1.9 * (side & (obj == 0))
        obj.add_(0.112 * obj.square()).clamp_max_(1)
        return obj, ind, wt, face, target, neg


def augment(x, m, g, mixed=True):
    B = len(x)
    if g.random() < 0.5:
        x = x.flip(-1)
        m[:, :, 1] = 640 - m[:, :, 1]

    # Keep the physically meaningful downward direction of side faces.
    def noise():
        return 2 * torch.rand(B, 1, device=x.device) - 1

    angle = noise() * (0.18 if mixed else 0.31)
    zoom = 0.99 + 0.174 * noise()
    ox = noise() * 33
    oy = noise() * 35
    widths = torch.tensor(
        g.choice([200, 200, 256, 256, 256, 256, 288, 320, 320, 320, 320], B),
        device=x.device,
        dtype=torch.float32,
    )[:, None]
    sc = widths / 320
    c = angle.cos()
    s = angle.sin()
    mat = (
        torch.stack(
            [c, s, -(c * ox + s * oy) * sc / 320, -s, c, (s * ox - c * oy) * sc / 320],
            1,
        ).reshape(B, 2, 3)
        / (zoom * sc)[:, :, None]
    )
    grid = F.affine_grid(mat, x.shape, align_corners=False)
    x = F.grid_sample(x, grid, padding_mode="border", align_corners=False)
    a = m[:, :, 1] - 320
    b = m[:, :, 2] - 320
    u = (a * c - b * s) * zoom + ox
    v = (a * s + b * c) * zoom + oy
    m[:, :, 1] = u * sc + 320
    m[:, :, 2] = v * sc + 320
    m[:, :, 3:5] *= zoom[:, :, None]
    m[:, :, 5] *= (
        torch.stack([u.abs(), v.abs()], -1) + 0.49 * m[:, :, 3:5] <= 320
    ).all(-1)
    m[:, :, 3:5] *= sc[:, :, None]

    def amp(k):
        return noise()[:, :, None, None] * k

    x = x + amp(0.57) * (x - F.avg_pool2d(x, 3, 1, 1, count_include_pad=False))
    if g.random() < 0.55:
        x = 2 * ((x + 1) * 0.5).clamp_(0.001, 1).pow_(1 + amp(0.32)) - 1
    x = x * (1 + amp(0.19)) + amp(0.133) + torch.randn_like(x) * amp(0.039)
    edge = (torch.arange(320, device=x.device) - 159.5).abs()
    inside = edge[None, :] < widths * 0.5
    x = x.clamp_(-1, 1).masked_fill_(
        ~(inside[:, :, None] & inside[:, None, :])[:, None], -1
    )
    return x.contiguous(memory_format=torch.channels_last), m, 320
