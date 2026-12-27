/* AC1 isolated field observer review. No control of either power path. */
#include "witness.h"

/* ADS131M02 section 8.3.12. CCITT, most significant bit first, 3 x 24 bits. */
uint16_t checkword(const uint8_t data[9])
{
    uint16_t c = 0xffffu;
    for (uint8_t i = 0; i < 9; ++i) {
        uint8_t x = data[i] ^ (uint8_t)(c >> 8);
        x ^= x >> 4;
        c = (uint16_t)(c << 8) ^ ((uint16_t)x << 12) ^ ((uint16_t)x << 5) ^ x;
    }
    return c;
}

/* Keep the signed high 12 bits for a bounded 50–82 sample integral.
 * Weighted codes are internal observations. Unknown field coupling and phase
 * exclude any watts, VA or instantaneous current guarantee. */
static int16_t signed12(const uint8_t *p)
{
    int16_t x = (int16_t)((uint16_t)p[0] << 4) + (p[1] >> 4);
    return x >= 2048 ? x - 4096 : x;
}

static bool invalid(witness *w)
{
    w->invalid = true;
    w->echo = false;
    w->live = false;
    return false;
}

bool receive(witness *w, const uint8_t sample[12], bool cmd_n)
{
    if (w->invalid || sample[0] != 1 || sample[1] != 3 || sample[2] || sample[11]
        || checkword(sample) != (((uint16_t)sample[9] << 8) | sample[10]))
        return invalid(w);

    /* A 2.048 ms square wave means challenge ONLY. Unknown modes are
     * intentionally unimplemented. A latched defect cannot self-clear. */
    if (cmd_n != w->level) {
        if (w->edges && (w->width < 3 || w->width > 5)) return invalid(w);
        w->level = cmd_n;
        if (w->edges < 4) ++w->edges;
        w->width = 0;
    }
    if (++w->width > 5 && w->edges) return invalid(w);
    if (!w->edges) w->width = 0;
    w->echo = w->edges >= 4 && !cmd_n;

    int16_t v = signed12(sample + 3), i = signed12(sample + 6);
    if (v >= 2000 || v <= -2000 || i >= 2000 || i <= -2000) return invalid(w);
    if (v <= -256) w->phase = 0;
    if (v >= 256 && !w->phase) {
        if (w->seen) {
            if (w->current.n < 50 || w->current.n > 82) return invalid(w);
            w->previous = w->current;
        }
        w->current = (sums){0};
        w->seen = true;
        w->phase = 1;
    }
    w->live = w->phase != 0;
    if (w->seen) {
        if (w->current.n >= 82) return invalid(w);
        ++w->current.n;
        w->current.v2 += (int32_t)v * v;
        w->current.i2 += (int32_t)i * i;
        w->current.vi += (int32_t)v * i;
    }
    return true;
}
