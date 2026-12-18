#ifndef DICE_TOP_FACES_H
#define DICE_TOP_FACES_H
#include "Coach.h"
#ifdef __cplusplus
extern "C" {
#endif
// The camera square is always 640 BGRA. Core ML receives 320x320 luminance.
typedef struct {
  int dim, insufficient;
  float high;
} DiceLight;
DiceLight dice_luma(const uint8_t *bgra, float *plane);
void dice_scale(const float *plane, float *dst, int size);
int dice_centers(const float *field, int channels, int rows, int cols, int size,
                 DiceBox *boxes);
int dice_agree(const DiceBox *a, int n, const DiceBox *b, int m,
               const float *luma, DiceBox *out);
#ifdef __cplusplus
}
#endif
#endif
