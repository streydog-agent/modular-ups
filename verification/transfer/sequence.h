/* #79 logical samples at the actual T4 pin levels. Offline review only. */
#ifndef TRANSFER_SEQUENCE_H
#define TRANSFER_SEQUENCE_H

#include <stdbool.h>
#include <stdint.h>
#include "calibration.h"

typedef enum {
    C_POWER, C_TEST, C_EDGE, C_CHARGE, C_BYPASS, C_ACTIVE, C_LOCKED, C_TRIP
} cold_mode;

typedef struct {
    bool por, hot, pg, low, pilot, on, drop_low, gate_low, live, lock, q, poff, noff;
    bool probes;
    uint16_t input;
} cold_sample;

typedef struct {
    cold_mode phase;
    uint16_t elapsed, age;
    bool keep, fire, boost, request;
} cold_guard;

typedef enum {
    R_POWER, R_WAIT, R_PREP, R_ARM, R_OVERLAP, R_MAKE, R_BYPASS, R_CONFIRM,
    R_PROMPT, R_RELEASE, R_RUN, R_TRIP
} run_mode;

typedef struct {
    bool ready, clock, request, clear, lock, window, open, health, both, low, valid;
    uint16_t bus, delta, current;
    thresholds cut;
} run_sample;

typedef struct {
    run_mode phase;
    uint16_t elapsed, age, offset;
    uint8_t pulse, settled;
    bool keep, relay, arm, cut, bypass, confirm, train;
} run_guard;

void cold_step(cold_guard *, cold_sample);
void run_step(run_guard *, run_sample);
static inline bool fast_period(run_mode m)
{
    return m == R_MAKE || m == R_BYPASS || m == R_CONFIRM;
}
#endif
