/* Pure transition functions, no I/O. U91370 and U91480 supervise hardware
 * vetoes. No polling loop, flag or saved latch closes a pole without them. */
#include "sequence.h"

static bool between(uint16_t value, uint16_t low, uint16_t high)
{
    return value >= low && value <= high;
}

static void cold_next(cold_guard *q, cold_mode phase)
{
    q->phase = phase;
    q->age = 0;
}

void cold_step(cold_guard *q, cold_sample s)
{
    if (q->phase == C_TRIP)
        return;
    /* One sample per nominal ms. The station separately times the press
     * from before this supply exists. Input ADC is only a coarse veto. */
    ++q->age;
    if (++q->elapsed > 23000)
        goto fault;
    if (q->phase == C_POWER) {
        if (q->age > 550 || s.lock)
            goto fault;
        if (q->age >= 30 && s.por && s.hot && s.pg && s.pilot && s.poff && s.noff &&
            s.low && s.gate_low && between(s.input, 151, 243))
            cold_next(q, C_TEST);
        return;
    }
    if (!s.por || !s.hot || !s.pg || !between(s.input, 143, 246))
        goto fault;
    if (s.lock) {
        if (q->phase != C_ACTIVE && q->phase != C_LOCKED)
            goto fault;
        /* LOCK clears drive asynchronously. Keep the isolated evidence
         * powered until release. Neither a reset nor lock loss is a retry. */
        q->request = q->fire = q->boost = false;
        /* The first observation can land inside the physical break. The run
         * hardware still requires both new live proofs before making. */
        if (q->phase != C_LOCKED)
            cold_next(q, C_LOCKED);
        else if (s.live || s.q || !s.poff || !s.noff || !s.low || !s.gate_low)
            goto fault;
        return;
    }
    switch (q->phase) {
    case C_TEST:
        if (!s.pilot || !s.probes || !s.poff || !s.noff || !s.low || !s.gate_low)
            goto fault;
        q->keep = true;            /* Start independent 65.536 ms guard. */
        cold_next(q, C_EDGE);
        break;
    case C_EDGE:
        if (!s.pilot || !s.poff || !s.noff || !s.low || !s.gate_low || s.q)
            goto fault;
        q->fire = true;
        cold_next(q, C_CHARGE);
        break;
    case C_CHARGE:
        if (!s.q || !s.on || s.poff || s.noff || !s.gate_low || s.live || !s.pilot)
            goto fault;
        /* First observe a current and a resistor drop. A residual bank,
         * welded shunt, open feed or static comparator cannot skip this. */
        if (q->age <= 2 && (s.drop_low || s.low))
            goto fault;
        if (q->age >= 61 && !s.low)
            goto fault;
        /* 108 ticks after the first ON return leaves >=100 ms at +5%. */
        if (q->age == 109) {
            if (!s.drop_low || !s.low)
                goto fault;
            q->boost = true;
            cold_next(q, C_BYPASS);
        }
        break;
    case C_BYPASS:
        if (!s.q || !s.on || s.gate_low || !s.drop_low || s.live || !s.pilot)
            goto fault;
        q->request = true;
        cold_next(q, C_ACTIVE);
        break;
    case C_ACTIVE:
        if (!s.live || !s.on || !s.q || s.gate_low || !s.drop_low || s.poff || s.noff)
            goto fault;
        break;
    default:
        goto fault;
    }
    return;
fault:
    *q = (cold_guard){.phase = C_TRIP};
}

static void run_next(run_guard *q, run_mode phase)
{
    q->phase = phase;
    q->age = 0;
}

void run_step(run_guard *q, run_sample s)
{
    if (q->phase == R_TRIP)
        return;
    if (!s.cut.loaded)
        goto fault;
    bool qualified = between(s.delta,s.cut.floor,s.cut.loaded);
    if (q->phase >= R_CONFIRM && !qualified)
        goto fault;
    /* Normal timebase 1 ms. Transfer uses 50 us samples only for diagnosis
     * and bypass. Hardware admits current without waiting for the next tick. */
    if (q->age < 65535)
        ++q->age;
    if (q->phase <= R_OVERLAP && ++q->elapsed > 21800)
        goto fault;
    if (q->phase < R_RUN && s.clear && q->phase != R_RELEASE)
        goto fault;
    if (q->phase < R_MAKE && (s.lock || s.open || s.valid || s.both))
        goto fault;
    if (q->phase >= R_PREP && (!s.health || !s.clock || !s.request))
        goto fault;
    if (fast_period(q->phase)) {
        if (!s.lock || !s.window || !s.open || s.ready)
            goto fault;
        if (q->phase != R_CONFIRM && s.valid)
            goto fault;
    }
    if (q->phase >= R_PROMPT) {
        if (!s.lock || !s.valid || !s.both || !s.low || s.ready)
            goto fault;
        if (++q->pulse == 10) {
            q->train = !q->train;
            q->pulse = 0;
        }
    }
    switch (q->phase) {
    case R_POWER:
        if (s.request || s.window || q->age > 700)
            goto fault;
        if (s.ready && q->age >= 260)
            run_next(q, R_WAIT);
        break;
    case R_WAIT:
        if (!s.ready || s.window)
            goto fault;
        if (s.request) {
            /* U93002 must already have held the calibrated 48.2..48.4 V
             * window continuously for 100 ms. Recheck gross bus and delta. */
            if (!s.clock || q->age < 100 || !between(s.bus, 1850, 2000) || s.delta < 3890)
                goto fault;
            q->keep = q->relay = true;
            run_next(q, R_PREP);
        }
        break;
    case R_PREP:
        if (!s.ready || s.window || !between(s.bus,1850,2000) || s.delta < 3890 || !s.low)
            goto fault;
        if (q->age == 390) {
            if (!between(s.current, 2350, 2650))
                goto fault;
            q->offset = s.current;
            q->arm = true;          /* D = actual pilot and both run poles off. */
            run_next(q, R_ARM);
        }
        break;
    case R_ARM:
        if (!s.ready || !s.window)
            goto fault;
        run_next(q,R_OVERLAP);
        break;
    case R_OVERLAP:
        if (!s.ready || !s.window || !s.low || s.delta < 3890)
            goto fault;
        q->cut = true;              /* Independent set latch remains until POR. */
        run_next(q,R_MAKE);
        break;
    case R_MAKE:
        /* Allow the isolated return to settle. The 50 us break limit is a
         * separate analog measurement, never inferred from software polls. */
        if (q->age > 145 || (q->age >= 3 && (!s.both || s.low)))
            goto fault;
        if (q->age >= 3 && s.delta <= s.cut.order) {
            if (s.delta < s.cut.early || s.current < q->offset + 255 ||
                s.current > q->offset + 400)
                goto fault;
            q->bypass = true;
            run_next(q, R_BYPASS);
        }
        break;
    case R_BYPASS:
        if (!s.both || q->age > 114)
            goto fault;
        if (q->age >= 60 && s.low && qualified &&
            between(s.current,q->offset+45,q->offset+231))
            ++q->settled;
        else
            q->settled = 0;
        if (q->settled >= 5) {
            q->confirm = true;
            run_next(q,R_CONFIRM);
        }
        break;
    case R_CONFIRM:
        if (!s.both || !s.low || !s.valid)
            goto fault;
        q->train = true;
        run_next(q,R_PROMPT);
        break;
    case R_PROMPT:
        /* Wait for at least two fresh locked COLD reports at U93002.
         * The UI must not invite release sooner. */
        if (q->age > 1500)
            goto fault;
        if (!s.open) {
            if (q->age < 85)
                goto fault;
            run_next(q,R_RELEASE);
        }
        break;
    case R_RELEASE:
        /* Start on live-proof loss, never at the first command to break.
         * The independent host owns the station frame and pilot check. */
        if (s.open || q->age > 750)
            goto fault;
        if (s.clear) {
            if (q->age < 265)
                goto fault;
            run_next(q,R_RUN);
        }
        break;
    case R_RUN:
        if (!s.clear || s.open)
            goto fault;
        break;
    default:
        goto fault;
    }
    return;
fault:
    *q = (run_guard){.phase = R_TRIP};
}
