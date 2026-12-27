#include "sequence.h"

static bool near(int16_t x, int16_t expected, int16_t tolerance)
{
    return x >= expected - tolerance && x <= expected + tolerance;
}

static void enter(guard *g, mode m)
{
    g->state = m;
    g->age = g->stable = g->absent = 0;
    g->sum_a = g->sum_c = 0;
}

/* A valid baseline is followed by a real test current and then by recovery.
 * Opening a Kelvin pair must not manufacture a valid test pulse. */
void step(guard *g, sample s)
{
    bool home = s.hp && s.hn;
    bool powered = s.live || s.zero;
    bool head = g->key == H_HEAD;
    g->arm_edge = g->fire_edge = false;
    if (g->state == LOCK) goto fail;
    if (g->age != UINT16_MAX) ++g->age;
    if (s.live && s.zero) goto fail;
    if (g->state == INIT) {
        if (s.arm || s.press || !home || s.post || powered) goto fail;
        if (g->age < 500) return;
        if (s.key == NO_KEY || !s.post_dead) goto fail;
        g->key = s.key;
        enter(g, REST);
        return;
    }
    if (s.key == NO_KEY || s.key != g->key) goto fail;
    if (g->state <= ISSUE && (!s.post_dead || s.post || !home || s.press || powered)) goto fail;
    if (g->state >= ISSUE && s.arm) goto fail;
    if (g->state >= WAIT && (!s.post || !s.post_live)) goto fail;
    g->post_ma = s.total_ma;
    g->branch_ma = s.cold_ma - g->c0;
    if (g->state >= WAIT && (s.total_ma < -300 ||
        s.total_ma > (s.key == L_REMOTE ? 10000 : 15000))) goto fail;
    if (g->state >= VERIFY && g->state <= STROKE && ++g->expires >= 60000) goto fail;
    switch (g->state) {
    case REST:
        if (s.arm) goto fail;
        if (!near(s.total_ma, 35, 180) || !near(s.cold_ma, 0, 80)) goto fail;
        g->sum_a += s.total_ma;
        g->sum_c += s.cold_ma;
        if (g->age == 64) {
            g->a0 = g->sum_a / 64;
            g->c0 = g->sum_c / 64;
            enter(g, TEST);
        }
        break;
    case TEST:
        if (g->age >= 60000) goto fail;
        if (!s.arm) {
            if (g->stable) goto fail;
            break;
        }
        if (++g->stable > 10) {
            g->sum_a += s.total_ma - g->a0;
            g->sum_c += s.cold_ma - g->c0;
        }
        if (g->stable == 138) {
            int16_t expected = (s.cell_mv + 330) / 660;
            if (!near(g->sum_a / 128, expected, expected / 5 + 1) ||
                !near(g->sum_c / 128, expected, expected / 5 + 1)) goto fail;
            enter(g, RETURN);
        }
        break;
    case RETURN:
        if (g->age >= 1800) goto fail;
        if (s.arm) {
            if (g->stable) goto fail;
            break;
        }
        if (++g->stable <= 10) break;
        if (!near(s.total_ma, g->a0, 8) || !near(s.cold_ma, g->c0, 4)) goto fail;
        if (g->stable == 74) enter(g, ISSUE);
        break;
    case ISSUE:
        if (g->age == 8) {
            g->arm_edge = true;
            enter(g, VERIFY);
        }
        break;
    case VERIFY:
        if (powered || !home || s.press || !s.post) goto fail;
        if (g->age >= 25) goto fail;
        if (g->age >= 12 && s.post_live) enter(g, WAIT);
        break;
    case WAIT:
        if (!head) {
            if (!home || s.press || s.live) goto fail;
            if (s.zero) enter(g, RUN);
        } else {
            if (powered || s.press) goto fail;
            if (!home) enter(g, STROKE);
        }
        break;
    case STROKE:
        if (g->age >= 2000 || home || powered) goto fail;
        if (s.press) {
            if (s.hp || s.hn) goto fail;
            if (++g->stable == 20) {
                g->fire_edge = true;
                enter(g, COLD);
            }
        } else if (g->stable) goto fail;
        break;
    case COLD:
        if (s.cold_ma < -100 || s.cold_ma > 11500 || s.cold_ma > s.total_ma + 800) goto fail;
        if (g->age >= 22000 || s.zero) goto fail;
        if (!s.press) {
            if (!g->seen_live || !s.live) goto fail;
            enter(g, RELEASE);
            break;
        }
        if (s.hp || s.hn || (g->seen_live && !s.live)) goto fail;
        if (s.live && s.cold_ma - g->c0 >= 100) {
            if (++g->stable >= 32) g->seen_live = true;
        } else if (!g->seen_live) g->stable = 0;
        if (g->age >= 2000 && !g->seen_live) goto fail;
        break;
    case RELEASE:
        if (s.press || g->age >= 1000) goto fail;
        if (!powered && ++g->absent >= 95) goto fail;
        if (home && s.zero && near(s.cold_ma, g->c0, 4)) {
            if (++g->stable == 250) enter(g, RUN);
        } else if (g->stable) goto fail;
        break;
    case RUN:
        if (!home || s.press || !s.zero || !near(s.cold_ma, g->c0, 4)) goto fail;
        break;
    default:
        goto fail;
    }
    g->pilot = g->state >= ISSUE && !g->pilot;
    return;
fail:
    g->arm_edge = g->fire_edge = g->pilot = false;
    g->state = LOCK;
}

/* A transport check, never an identity or authentication claim. */
static uint8_t check(const uint8_t *p)
{
    uint8_t c = 0;
    for (uint8_t i = 0; i < 6; ++i) {
        c ^= p[i];
        for (uint8_t bit = 0; bit < 8; ++bit)
            c = (c & 128) ? (uint8_t)((c << 1) ^ 7) : (uint8_t)(c << 1);
    }
    return c;
}

static uint8_t encode(int16_t value)
{
    if (value > 127) value = 127;
    if (value < -128) value = -128;
    return (uint8_t)value;
}

void frame(uint8_t p[7], const guard *g, uint8_t index)
{
    p[0] = 0xa6;
    p[1] = index;
    p[2] = g->key;
    p[3] = (uint8_t)g->state | (g->seen_live ? 128 : 0);
    p[4] = encode(g->post_ma / 125);
    p[5] = encode(g->state == COLD ? g->branch_ma / 125 : g->branch_ma);
    p[6] = check(p);
}

/* Host also checks inter-frame age, POST_OK, held COLD_OPEN, LOCK_COLD,
 * ordered COLD -> RELEASE -> RUN transitions and both system stop channels. */
bool receive(const uint8_t p[7], uint8_t expected, profile key, mode state)
{
    return p[0] == 0xa6 && p[1] == expected && p[2] == key &&
           p[3] == ((uint8_t)state | (key == H_HEAD ? 128 : 0)) &&
           p[6] == check(p) && key != NO_KEY && state >= COLD && state <= RUN;
}
