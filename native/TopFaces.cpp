#include "TopFaces.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <vector>

namespace {
constexpr int side = 320;
float cx(const DiceBox &b) { return b.x + b.w * .5f; }
float cy(const DiceBox &b) { return b.y + b.h * .5f; }
float dist(const DiceBox &a, const DiceBox &b) {
  return std::hypot(cx(a) - cx(b), cy(a) - cy(b));
}
// Preserve horizontal separation. At low elevation vertical separation
// follows projected top height. Keep the original radius for tall boxes.
bool samePeak(const DiceBox &a, const DiceBox &b) {
  const float width = std::max(a.w, b.w);
  const float height = std::min(width, std::max(a.h, b.h));
  return std::hypot((cx(a) - cx(b)) / width, (cy(a) - cy(b)) / height) < .52f;
}
// Quantiles ignore a few hot specular highlights. Limit amplification when
// one of the color channels gets almost no light from the venue's LEDs.
int quantile(const int *counts, int rank) {
  for (int i = 0; i < 256; i++)
    if ((rank -= counts[i]) <= 0)
      return i;
  return 255;
}
float edgeStrength(const float *plane, const DiceBox &b) {
  int x0 = int(cx(b) * side), y0 = int(cy(b) * side);
  int rx = int(b.w * side * .41f), ry = int(b.h * side * .41f);
  float low = 1, high = -1;
  std::vector<float> grad;
  for (int j = std::max(2, y0 - ry); j <= std::min(side - 3, y0 + ry); ++j) {
    for (int i = std::max(2, x0 - rx); i <= std::min(side - 3, x0 + rx); ++i) {
      auto p = plane + j * side + i;
      low = std::min(low, *p);
      high = std::max(high, *p);
      float dx = p[1] - p[-1], dy = p[side] - p[-side];
      grad.push_back(dx * dx + dy * dy);
    }
  }
  if (grad.empty() || high - low < .24f)
    return 0;
  auto rank = grad.begin() + grad.size() * 97 / 100;
  std::nth_element(grad.begin(), rank, grad.end());
  return std::sqrt(*rank) / (high - low);
}
} // namespace

DiceLight dice_luma(const uint8_t *src, float *plane) {
  if (!src || !plane)
    return {1, 1, 0};
  int hist[3][256] = {}, brightness[256] = {};
  std::vector<std::array<uint8_t, 3>> rgb(side * side);
  for (int i = 0; i < side * side; i++) {
    auto p = src + 8 * ((i / side) * 640 + i % side);
    for (int c = 0; c < 3; c++) {
      int v = (p[c] + p[c + 4] + p[c + 2560] + p[c + 2564] + 2) / 4;
      rgb[i][c] = v;
      hist[c][v]++;
    }
    brightness[(rgb[i][0] + 2 * rgb[i][1] + rgb[i][2]) / 4]++;
  }
  const int high = quantile(brightness, side * side * 99 / 100);
  const int med = quantile(brightness, side * side / 2);
  float lut[3][256], total = 0;
  int best = 0;
  for (int c = 0; c < 3; c++) {
    int lo = quantile(hist[c], side * side / 125);
    int hi = quantile(hist[c], side * side * 124 / 125);
    best = std::max(best, hi - lo);
    float weight =
        (c == 1 ? .54f : .23f) * std::clamp((hi - lo) / 65.f, .12f, 1.f);
    total += weight;
    for (int j = 0; j < 256; j++) {
      float v = (j - lo) / float(std::max(32, hi - lo));
      lut[c][j] = weight * std::clamp(v, 0.f, 1.f);
    }
  }
  for (int i = 0; i < side * side; i++)
    plane[i] = (lut[0][rgb[i][0]] + lut[1][rgb[i][1]] + lut[2][rgb[i][2]]) * 2 /
                   total -
               1;
  return {high < 98 || (med < 37 && high < 155), best < 24 || high < 14,
          float(high)};
}

void dice_scale(const float *plane, float *dst, int size) {
  if (!plane || !dst || size <= 0 || size > side)
    return;
  if (size == side) {
    std::copy_n(plane, side * side, dst);
    return;
  }
  std::fill_n(dst, side * side, 0.f);
  int inset = (side - size) / 2;
  for (int y = 0; y < size; ++y) {
    float sy = (y + .5f) * side / size - .5f;
    int j = int(sy);
    float dy = sy - j;
    for (int x = 0; x < size; ++x) {
      float sx = (x + .5f) * side / size - .5f;
      int i = int(sx);
      float dx = sx - i;
      auto p = plane + side * j + i;
      dst[(y + inset) * side + x + inset] =
          (1 - dy) * ((1 - dx) * p[0] + dx * p[1]) +
          dy * ((1 - dx) * p[side] + dx * p[side + 1]);
    }
  }
}

int dice_centers(const float *field, int channels, int rows, int cols, int size,
                 DiceBox *boxes) {
  if (!field || !boxes || size <= 0 || size > side)
    return 0;
  std::vector<DiceBox> candidates;
  const int inset = (side - size) / 2;
  for (int j = 1; j < 79; j++)
    for (int i = 1; i < 79; i++) {
      auto p = field + j * rows + i * cols;
      if (*p < -.85f)
        continue;
      bool peak = true;
      for (int y = -1; y <= 1; y++)
        for (int x = -1; x <= 1; x++)
          if (p[y * rows + x * cols] > *p)
            peak = false;
      if (!peak)
        continue;
      auto v = [&](int c) { return p[c * channels]; };
      int face = 1;
      for (int k = 2; k <= 6; k++)
        if (v(k) > v(face))
          face = k;
      float sum = 0;
      for (int k = 1; k <= 6; k++)
        sum += std::exp(v(k) - v(face));
      float prob = 1.f / sum;
      float center = 1.f / (1 + std::exp(-*p));
      float score = std::min(center, prob);
      float w = v(9) * 40 / size, h = v(10) * 40 / size;
      float x = ((i + v(7) + .5f) * 4 - inset) / size,
            y = ((j + v(8) + .5f) * 4 - inset) / size;
      if (!(prob > .49f && w > .045f && w < .44f && h > 0.f &&
            h < 1.28f * w && x > w * .28f && y > h * .28f && x < 1 - w * .28f &&
            y < 1 - h * .28f))
        continue;
      candidates.push_back({face, x - w * .5f, y - h * .5f, w, h, score});
    }
  std::sort(candidates.begin(), candidates.end(),
            [](auto a, auto b) { return a.score > b.score; });
  int n = 0;
  for (auto a : candidates) {
    bool duplicate = false;
    for (int k = 0; k < n; k++)
      if (samePeak(a, boxes[k]))
        duplicate = true;
    if (!duplicate)
      boxes[n++] = a;
    if (n == 12)
      break;
  }
  return n;
}

// A plausible sixth die must prevent automatic freeze. Never pad or take
// a top-five subset. An unpaired detection is not trusted for entry.
int dice_agree(const DiceBox *a, int n, const DiceBox *b, int m,
               const float *plane, DiceBox *out) {
  if (!a || !b || !plane || !out || n < 0 || m < 0 || n > 12 || m > 12)
    return 0;
  bool paired[12] = {}, ambiguous = false;
  int count = 0;
  for (int i = 0; i < n; i++) {
    int pick = -1;
    float best = .3f * a[i].w;
    for (int j = 0; j < m; ++j) {
      float d = dist(a[i], b[j]);
      if (!paired[j] && d < best) {
        best = d;
        pick = j;
      }
    }
    if (pick < 0) {
      ambiguous |= a[i].score > .58f;
      continue;
    }
    auto u = a[i], v = b[pick];
    paired[pick] = true;
    if (u.face != v.face || std::min(u.w, v.w) < .68f * std::max(u.w, v.w)) {
      ambiguous = true;
      continue;
    }
    float score = (u.score + v.score) * .5f;
    if (score < .43f)
      continue;
    DiceBox box = {u.face,
                   (u.x + v.x) * .5f,
                   (u.y + v.y) * .5f,
                   (u.w + v.w) * .5f,
                   (u.h + v.h) * .5f,
                   score};
    if (edgeStrength(plane, box) < .29f || std::min(u.score, v.score) < .43f)
      box.score = std::min(score, .49f);
    out[count++] = box;
  }
  for (int j = 0; j < m; ++j)
    if (!paired[j] && b[j].score > .58f)
      ambiguous = true;
  if (ambiguous)
    for (int i = 0; i < count; i++)
      out[i].score = std::min(out[i].score, .49f);
  std::sort(out, out + count, [](auto a, auto b) { return cx(a) < cx(b); });
  return count;
}
