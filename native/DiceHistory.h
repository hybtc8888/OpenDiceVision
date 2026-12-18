#ifndef DICE_T8_HISTORY_H
#define DICE_T8_HISTORY_H
#include "Coach.h"
#ifdef __cplusplus
extern "C" {
#endif
// Zero-initialize for each capture session. The latest frame owns all reported faces.
typedef struct {
  DiceBox tracks[5];
  int count;
  int dim;
} DiceHistory;
int dice_history_push(DiceHistory *history, const DiceBox *observed, int n,
                      int dim, int clear, int normalFrames);
#ifdef __cplusplus
}
#endif
#endif
