#ifndef STATION_RIPPLE_H
#define STATION_RIPPLE_H

#include <stdint.h>

/* Packed dual ADC samples. ADC1 PC2 (battery) in bits 0..15,
 * ADC2 PC4 (export) in bits 16..31. Each result is 12-bit right-aligned.
 * No ISR or hardware access. Caller owns snapshot lifetime and DMA integrity. */
enum { BATTERY, EXPORT, SHUNTS };
struct calibration {
    uint16_t zero;
    uint16_t span_ma; /* mA for 4096 counts, nominal 33000 */
};
struct measurement {
    int32_t mean_ma;
    uint32_t total_rms_ma, ripple_rms_ma;
};
struct current_window {
    uint64_t squares[SHUNTS];
    int32_t sum[SHUNTS];
    uint32_t count, next_seq;
    struct calibration cal[SHUNTS];
    uint8_t valid;
};
int current_begin(struct current_window *w, const struct calibration cal[SHUNTS], uint32_t first_seq);
int current_push(struct current_window *w, const uint32_t *samples, uint32_t n, uint32_t seq);
int current_finish(struct current_window *w, uint32_t expected, struct measurement out[SHUNTS]);
#endif
