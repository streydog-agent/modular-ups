#ifndef AC1_WITNESS_H
#define AC1_WITNESS_H
#include <stdbool.h>
#include <stdint.h>

/* Simultaneous V and I codes are raw, unscaled and phase uncorrected.
 * No result in this interface is a run permit, limit setting or dead proof. */
typedef struct {
    int32_t v2, i2, vi;
    uint8_t n;
} sums;

typedef struct {
    sums current, previous;
    uint8_t phase, level, width, edges;
    bool echo, seen, live, invalid;
} witness;

uint16_t checkword(const uint8_t data[9]);
bool receive(witness *w, const uint8_t sample[12], bool cmd_n);
#endif
