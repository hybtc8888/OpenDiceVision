#include "DiceHistory.h"
#include <algorithm>
#include <cmath>
namespace {
float mx8(const DiceBox &b) { return b.x + .5f * b.w; }
float my8(const DiceBox &b) { return b.y + .5f * b.h; }
bool valid8(const DiceBox &a) {
  return a.face >= 1 && a.face <= 6 && a.w > 0 && a.h > 0 &&
         a.score > 0 && a.score <= 1 && std::isfinite(a.x) && std::isfinite(a.y) &&
         std::isfinite(a.w) && std::isfinite(a.h);
}
bool align8(const DiceBox *prev, const DiceBox *now, DiceBox *next) {
  float dx = 0, dy = 0, sw = 0, sh = 0;
  for (int k = 0; k < 5; ++k) {
    dx += mx8(now[k]) - mx8(prev[k]); dy += my8(now[k]) - my8(prev[k]);
    sw += now[k].w; sh += now[k].h;
  }
  if (std::abs(dx) >= .19f * sw || std::abs(dy) >= .19f * sh) return false;
  dx /= 5; dy /= 5;
  bool used[5] = {};
  for (int i = 0; i < 5; ++i) {
    const auto &a = now[i];
    int pick = -1;
    for (int j = 0; j < 5; ++j) {
      const auto &b = prev[j];
      if (used[j] || a.face != b.face || std::abs(a.w - b.w) >= .22f * a.w ||
          std::abs(mx8(a) - mx8(b) - dx) >= .19f * a.w ||
          std::abs(my8(a) - my8(b) - dy) >= .19f * a.h) continue;
      if (pick != -1) return false;
      pick = j;
    }
    if (pick < 0) return false;
    used[pick] = true;
    const auto &b = prev[pick];
    const float mass = a.score + b.score;
    auto mean = [&](float v, float u) { return (a.score * v + b.score * u) / mass; };
    next[i] = {a.face, mean(a.x,b.x+dx), mean(a.y,b.y+dy),
               mean(a.w,b.w), mean(a.h,b.h), mass};
  }
  return true;
}
}
int dice_history_push(DiceHistory *history, const DiceBox *observed, int n,
                      int dim, int clear, int normalFrames) {
  if (!history) return 0;
  auto &h = *history;
  if (!observed || n != 5 || !clear ||
      !std::all_of(observed, observed + 5, valid8)) {
    h = DiceHistory{}; return 0;
  }
  const int need = dim ? 5 : std::clamp(normalFrames,3,5);
  DiceBox merged[5] = {};
  if (h.count > 0 && dim == h.dim && align8(h.tracks,observed,merged)) {
    std::copy_n(merged,5,h.tracks);
    h.count = std::min(h.count + 1,need);
  } else {
    std::copy_n(observed,5,h.tracks);
    h.count = 1;
  }
  h.dim = dim;
  return h.count >= need;
}
