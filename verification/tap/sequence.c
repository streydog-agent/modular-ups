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
    /* During a qualified held challenge PX4 multiplexes a lock train
     * on the quiet conductor. The live line must fall before real zero. */
    if (s.live && s.zero && g->state != COLD && g->state != RELEASE) goto fail;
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
            g->a0 = (g->sum_a + (g->sum_a < 0 ? -32 : 32)) / 64;
            g->c0 = (g->sum_c + (g->sum_c < 0 ? -32 : 32)) / 64;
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
            /* An open or reversed pulse cannot hide behind a later mean. */
            int16_t pulse = (s.cell_mv + 330) / 660;
            if (!near(s.total_ma, g->a0+pulse, pulse/4+10) ||
                !near(s.cold_ma, g->c0+pulse, pulse/4+6)) goto fail;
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
            if (!home || s.press || s.zero) goto fail;
            if (s.live) enter(g, RUN);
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
        if (g->age >= 23000) goto fail;
        /* The contacts cannot already be home at the last-make pilot.
         * PRESS opens the gate in hardware. LIVE may decay within this
         * poll. The falling sample cannot complete any lock interval. */
        if (s.hp || s.hn) goto fail;
        if (!s.press) {
            if (!g->seen_live || !g->locked || g->lock_age < 18 ||
                !near(g->branch_ma,0,120)) goto fail;
            enter(g, RELEASE);
            g->lost_live = !s.live;
            g->absent = powered ? 0 : 1;
            break;
        }
        /* Require a witnessed load first. After transfer, each high and
         * each intervening low must last 8..12 samples. A static level,
         * pulse under load or pre-existing "lock" is not evidence. */
        if (s.zero || g->phase) {
            if (!g->seen_live || !s.live || !near(g->branch_ma,0,250)) goto fail;
            if (s.zero != (bool)(g->phase & 1u)) {
                if (g->phase && g->phase_ticks < 8) goto fail;
                if (g->phase == 5) g->locked = true;
                g->phase = g->phase >= 5 ? 2 : g->phase + 1;
                g->phase_ticks = 0;
            }
            if (++g->phase_ticks > 12) goto fail;
        }
        if (g->locked && g->lock_age < 18) ++g->lock_age;
        if (g->seen_live && !s.live) goto fail;
        if (s.live && s.cold_ma - g->c0 >= 100) {
            if (++g->stable >= 32) g->seen_live = true;
        } else if (!g->seen_live) g->stable = 0;
        if (g->age >= 2000 && !g->seen_live) goto fail;
        break;
    case RELEASE:
        if (s.press || g->age >= 620 || !near(g->branch_ma,0,120)) goto fail;
        if (s.live && g->lost_live) goto fail;
        if (!s.live) g->lost_live = true;
        if (!powered && ++g->absent >= 95) goto fail;
        if (home && !s.live && s.zero && near(s.cold_ma, g->c0, 4)) {
            if (++g->stable == 320) enter(g, RUN);
        } else if (g->stable) goto fail;
        break;
    case RUN:
        if (!home || s.press || !near(s.cold_ma, g->c0, 4)) goto fail;
        if (head ? (!s.zero || s.live) : (s.zero || !s.live)) goto fail;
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
    p[3] = (uint8_t)g->state | (g->seen_live ? 128 : 0) | (g->locked ? 64 : 0);
    p[4] = encode(g->post_ma / 125);
    p[5] = encode(g->state == COLD ? g->branch_ma / 125 : g->branch_ma);
    p[6] = check(p);
}

/* Host also checks inter-frame age, POST_OK, held COLD_OPEN, LOCK_COLD,
 * ordered COLD -> RELEASE -> RUN transitions and both system stop channels. */
bool receive(const uint8_t p[7], uint8_t expected, profile key, mode state)
{
    int16_t total = (int8_t)p[4], branch = (int8_t)p[5];
    bool head = key == H_HEAD, locked = (p[3] & 64u) != 0;
    if (key < H_HEAD || key > L_REMOTE || state < COLD || state > RUN ||
        p[0] != 0xa6 || p[1] != expected || p[2] != key || p[6] != check(p) ||
        (p[3] & ~64u) != ((uint8_t)state | (head ? 128 : 0))) return false;
    if (total < -2 || total > (key == L_REMOTE ? 80 : 120)) return false;
    if (!head) return state == RUN && !locked && near(branch,0,4);
    if (state == COLD)
        return branch >= -1 && branch <= 92 && branch <= total + 7 &&
               (!locked || near(branch,0,2));
    return locked && near(branch,0,state == RELEASE ? 120 : 4);
}

/* Desk implementation of U93002's independent receiving contract.
 * First sequence number is registered on fresh adoption of this physical
 * session. No host reboot or implicit resync is allowed in the session. */
/* held_proved is the T4 head latch after both live cold-open proofs.
 * After physical release it remains set while the independent lock remains
 * valid. The disappearing raw cold voltage is never the release evidence. */
static bool healthy(const monitor *m, evidence e)
{
    return !m->failed && e.stop_a_ok && e.stop_b_ok && e.post_ok &&
        (!m->lock_seen || (e.held_proved && e.lock_cold && e.run_valid));
}

bool observe(monitor *m, const uint8_t p[7], evidence e)
{
    mode incoming = (mode)(p[3] & 63u);
    bool locked = p[3] & 64u;
    if (!healthy(m,e) || !receive(p,m->next,m->key,incoming)) goto deny;
    if (m->key == H_HEAD) {
        if (m->lock_seen && !locked) goto deny;
        if (locked && !(e.held_proved && e.lock_cold && e.run_valid)) goto deny;
        if (incoming != m->state) {
            if (incoming != m->state + 1 || m->count < 2 || !m->lock_seen) goto deny;
            m->state = incoming;
            m->count = 0;
        }
        if (locked && !m->lock_seen) {
            if (incoming != COLD || m->count < 2) goto deny;
            m->lock_seen = true;
            m->count = 0;
        }
    } else if (m->state != RUN) goto deny;
    ++m->next;
    if (m->count < 2) ++m->count;
    m->age_ms = 0;
    return true;
deny:
    m->failed = true;
    return false;
}

bool power_allowed(monitor *m, evidence e, uint8_t elapsed_ms)
{
    if (!healthy(m,e) || (uint16_t)m->age_ms + elapsed_ms > 18)
        m->failed = true;
    else m->age_ms += elapsed_ms;
    return !m->failed && m->key == H_HEAD && m->state == RUN &&
           m->lock_seen && m->count >= 2;
}
