#ifndef K1_GUARD_H
#define K1_GUARD_H

#include <stdbool.h>
#include <stdint.h>

/* The station is inhibited. These are test vectors, no programming ABI.
 * Values are calibrated terminal mV, microseconds and 10 MHz timer ticks.
 * Profile is sealed off line. The guard has no live profile download port. */
typedef struct {
    uint16_t ctr, limit, key, mean, cap;
    uint8_t starter, qualified, session;
} Profile;

typedef struct {
    uint32_t seq;
    uint16_t age, lo, hi, ticks, high;
    uint16_t supply, ref, br, set, avg, post, current, limit, key;
    uint8_t edges, fresh, power, identity, seal, opened, oc, trip, valid;
} Frame;

typedef enum { DARK, INJECT, DRAIN, PROVE, RUN, LOCKED } Stage;
typedef enum {
    NONE, UNQUALIFIED, TOKEN, SEQUENCE, CAPTURE, BIAS, SELECTOR, WRONG_PWM,
    ANALOG, CURRENT, PRIMARY, BACKUP, FAILED_TEST, MIRROR, SESSION, STALE
} Reason;

typedef struct {
    Profile p;
    Stage stage;
    Reason why;
    uint32_t seq;
    uint16_t age, prior, max_age, step;
    uint8_t phase, width, have, challenge, heard, pairs, settling;
    bool enable, watch, arm, inject;
} Guard;

void begin(Guard *, Profile);
bool review(Guard *, const Frame *);
#endif
