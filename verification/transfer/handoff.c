/* Service once each ms AFTER fresh roster adoption, two challenged stop
 * returns and first live COLD report availability. The host still owns
 * serial timing, 48.2…48.4 V dwell, load and post-transfer gates. */
#include "handoff.h"

void observe_head(host_guard *q, readback s, bool request, const uint8_t *p)
{
    bool stops = s.cut_a_ok && s.arm_a && s.edm_a;
    bool stopb = s.cut_b_ok && s.arm_b && s.edm_b;
    if (q->frames.key != H_HEAD || q->frames.failed ||
        !stops || !stopb || !s.post || !s.clk || !s.dc)
        goto fail;
    if (q->requested && !request)
        goto fail;
    if (!q->requested) {
        if (!s.cold_ready || s.cold_open || s.n_proof || s.valid || s.lock || s.train)
            goto fail;
        if (request && (!q->cold_was_live || q->frames.count < 2))
            goto fail;
        q->cold_was_live = true;
        q->requested = request;
    }
    if (q->requested && !q->proven && ++q->pending > 500)
        goto fail;
    if (q->lock_seen && (!s.lock || s.cold_ready))
        goto fail;
    if (!s.lock) {
        if (s.cold_open || s.n_proof || s.valid || !s.cold_ready || s.train)
            goto fail;
    } else {
        q->lock_seen = true;
        if (!q->proven) {
            if (s.cold_open && s.n_proof && !s.cold_ready) {
                if (s.valid && !q->held)
                    goto fail; /* Previous live challenge required. */
                q->held = true;
            } else if (q->held || ++q->before_open > 1 || s.valid) {
                goto fail;
            }
            if (s.train && !s.valid)
                goto fail;
            if (s.valid)
                q->proven = true;
        }
    }
    if (q->proven) {
        if (!s.valid || (q->p_lost && s.cold_open) || (q->n_lost && s.n_proof))
            goto fail;
        if (!s.cold_open || !s.n_proof) {
            if (!q->invite)
                goto fail;
            q->p_lost |= !s.cold_open;
            q->n_lost |= !s.n_proof;
            if (!q->clear && ++q->since_loss > 750)
                goto fail;
        }
        if (s.train != q->pulse) {
            if (q->ticks && q->ticks < 8)
                goto fail;
            q->started = true;
            q->pulse = s.train;
            q->ticks = 0;
        }
        if (q->started) {
            if (++q->ticks > 12)
                goto fail;
        } else if (q->prompt >= 2) {
            goto fail;
        }
        if (!q->invite && ++q->prompt > 1500)
            goto fail;
        if (q->first_locked && q->since_locked < 1000)
            ++q->since_locked;
    }
    evidence e = {stops,stopb,s.post,q->held,s.lock,s.valid};
    bool prior = power_allowed(&q->frames,e,1);
    if (q->frames.failed || (q->clear && !prior))
        goto fail;
    if (p && !observe(&q->frames,p,e))
        goto fail;
    if (q->frames.lock_seen) {
        q->first_locked = true;
        if (q->frames.state == COLD && q->frames.count >= 2 &&
            q->since_locked >= 64 && q->prompt >= 108)
            q->invite = true;
        if (q->frames.state != COLD && !q->invite)
            goto fail;
        if (q->frames.state == RELEASE)
            q->released = true;
    }
    if (power_allowed(&q->frames,e,0)) {
        if (!q->released || !q->p_lost || !q->n_lost || q->since_loss < 265)
            goto fail;
        q->clear = true;
    }
    return;
fail:
    q->frames.failed = true;
    q->clear = q->invite = false;
}
