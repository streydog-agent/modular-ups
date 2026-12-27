/* U93002 handover contract only. No scheduler, I/O or start authority. */
#ifndef TRANSFER_HANDOFF_H
#define TRANSFER_HANDOFF_H
#include "../tap/sequence.h"
typedef struct {
    bool post, clk, dc, cold_ready;
    bool cut_a_ok, cut_b_ok, arm_a, arm_b;
    bool edm_a, edm_b;  /* normalized successful external device monitoring */
    bool cold_open, n_proof, lock, valid, train;
} readback;
typedef struct {
    monitor frames;
    bool requested, cold_was_live, lock_seen, held, proven, pulse, started;
    bool first_locked, invite, released, p_lost, n_lost, clear;
    uint16_t prompt, since_locked, pending, since_loss;
    uint8_t ticks, before_open;
} host_guard;
void observe_head(host_guard *, readback, bool, const uint8_t *);
#endif
