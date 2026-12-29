#include "ripple.h"

/* Floor square root. Called four times per window, never per sample. */
static uint32_t root64(uint64_t x)
{
    uint64_t r = 0;
    for (uint64_t b = UINT64_C(1) << 62; b; b >>= 2) {
        if (x >= r + b) {
            x -= r + b;
            r = (r >> 1) + b;
        } else {
            r >>= 1;
        }
    }
    return (uint32_t)r;
}

int current_begin(struct current_window *w, const struct calibration cal[SHUNTS], uint32_t first_seq)
{
    if (!w) return 0;
    w->valid = 0;
    if (!cal) return 0;
    for (unsigned ch = 0; ch < SHUNTS; ++ch) {
        if (!cal[ch].span_ma || !cal[ch].zero || cal[ch].zero >= 4095) return 0;
        w->cal[ch] = cal[ch];
        w->sum[ch] = 0;
        w->squares[ch] = 0;
    }
    w->next_seq = first_seq;
    w->count = 0;
    return w->valid = 1;
}

int current_push(struct current_window *w, const uint32_t *samples, uint32_t n, uint32_t seq)
{
    if (!w || !w->valid) return 0;
    w->valid = 0; /* A missing or repeated block poisons the whole window. */
    if (!samples || !n || seq != w->next_seq || n > 60000u - w->count) return 0;
    for (uint32_t i = 0; i < n; ++i) {
        uint32_t pair = samples[i];
        for (unsigned ch = 0; ch < SHUNTS; ++ch, pair >>= 16) {
            int32_t raw = pair & 0xffffu;
            if (raw <= 0 || raw >= 4095) return 0;
            int32_t d = raw - w->cal[ch].zero;
            w->sum[ch] += d;
            w->squares[ch] += (uint32_t)(d * d);
        }
    }
    w->count += n;
    ++w->next_seq;
    return w->valid = 1;
}

static uint32_t scaled(uint64_t q4, uint32_t span, uint32_t n)
{
    uint32_t denominator = n * 4096u * 16u;
    return (uint32_t)((q4 * span + denominator / 2u) / denominator);
}

int current_finish(struct current_window *w, uint32_t expected, struct measurement out[SHUNTS])
{
    if (!out) return 0;
    for (unsigned ch = 0; ch < SHUNTS; ++ch) {
        out[ch].mean_ma = 0;
        out[ch].total_rms_ma = out[ch].ripple_rms_ma = 0;
    }
    if (!w || !w->valid) return 0;
    w->valid = 0;
    if (expected < 2 || w->count != expected) return 0;
    /* 60000 * 4095 * 16 fits uint32_t. Its square fits uint64_t.
     * Subtract integer moments before rounding to preserve small ripple. */
    for (unsigned ch = 0; ch < SHUNTS; ++ch) {
        int64_t s = w->sum[ch];
        uint64_t t = w->squares[ch] * expected;
        uint64_t ac = t - (uint64_t)(s * s);
        uint32_t span = w->cal[ch].span_ma;
        int32_t mean = (int32_t)scaled((uint64_t)(s < 0 ? -s : s) << 4, span, expected);
        out[ch].mean_ma = s < 0 ? -mean : mean;
        out[ch].total_rms_ma = scaled(root64(t << 8), span, expected);
        out[ch].ripple_rms_ma = scaled(root64(ac << 8), span, expected);
    }
    return 1;
}
