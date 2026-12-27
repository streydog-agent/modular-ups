/* Host bench for sequence.c. Exercises samples, never a hardware peripheral. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "sequence.h"

static cold_sample cold_input(void)
{
    return (cold_sample){
        .por = true, .hot = true, .pg = true, .low = true, .pilot = true,
        .gate_low = true, .poff = true, .noff = true, .probes = true, .input = 180
    };
}

static void cold_fault(cold_guard q, cold_sample s)
{
    cold_step(&q,s);
    assert(q.phase == C_TRIP);
    cold_step(&q,cold_input());
    assert(q.phase == C_TRIP && !q.keep && !q.fire && !q.request && !q.boost);
}

static void cold(void)
{
    cold_guard q = {0};
    cold_sample s = cold_input(), fail;
    for (int i = 0; i < 30; ++i)
        cold_step(&q,s);
    assert(q.phase == C_TEST);
    fail = s; fail.probes = false; cold_fault(q,fail);
    fail = s; fail.pilot = false; cold_fault(q,fail);
    fail = s; fail.input = 80; cold_fault(q,fail);
    fail = s; fail.lock = true; cold_fault(q,fail);
    cold_step(&q,s);
    assert(q.keep && !q.fire);
    cold_step(&q,s);
    assert(q.fire && !q.boost);
    s.on = s.q = true;
    s.poff = s.noff = s.low = false;
    fail = s; fail.drop_low = true; cold_fault(q,fail);
    fail = s; fail.low = true; cold_fault(q,fail);
    fail = s; fail.gate_low = false; cold_fault(q,fail);
    fail = s; fail.noff = true; cold_fault(q,fail);
    for (int i = 1; i <= 109; ++i) {
        if (i >= 54) s.low = true;
        if (i >= 93) s.drop_low = true;
        fail = s; fail.pg = false; cold_fault(q,fail);
        if (i == 109) {
            fail = s; fail.drop_low = false; cold_fault(q,fail);
        }
        cold_step(&q,s);
        assert(q.boost == (i == 109) && !q.request);
    }
    cold_fault(q,s);
    s.gate_low = false;
    cold_step(&q,s);
    assert(q.request && q.phase == C_ACTIVE);
    cold_fault(q,s);
    s.live = true;
    s.low = false;
    s.pilot = false;  /* Relay made. */
    for (int i = 0; i < 18000; ++i)
        cold_step(&q,s);
    assert(q.request);
    s.lock = true;
    cold_step(&q,s);  /* Can land in the opening transition. */
    assert(q.phase == C_LOCKED && !q.fire && !q.request && q.keep);
    cold_fault(q,s);
    s = cold_input(); s.lock = true;
    cold_step(&q,s);
    assert(q.phase == C_LOCKED && q.keep);
    s.lock = false;
    cold_fault(q,s);
    /* A new press with a live SYS5 must not restart the cold input. */
    q = (cold_guard){0};
    s.lock = true;
    cold_fault(q,s);
    s.lock = false; s.pilot = false;
    for (int i = 0; i < 600; ++i)
        cold_step(&q,s);
    assert(q.phase == C_TRIP && !q.fire);
}

static void run_fault(run_guard q, run_sample s)
{
    run_step(&q,s);
    assert(q.phase == R_TRIP);
    run_step(&q,(run_sample){.ready = true});
    assert(q.phase == R_TRIP && !q.keep && !q.arm && !q.cut &&
           !q.relay && !q.train && !q.confirm && !q.bypass);
}

static void run(void)
{
    run_guard q = {0};
    const uint8_t id[10] = { 1, 7 };
    trim_record record = {0};
    assert(!qualify(&record,id,1200,500).loaded);
    record.recorded = (receipt){.serial = {1,7}, .revision = 0x0401};
    for (unsigned i = 0; i < KNOTS; ++i)
        record.recorded.points[i] = (knot){1000+50*i,(int)i-4,2627};
    for (unsigned i = 0; i < sizeof(receipt); ++i)
        record.inverse[i] = ~((uint8_t *)&record.recorded)[i];
    assert(verify_receipt(&record,id));
    assert(!qualify(&record,id,999,500).loaded);
    assert(!qualify(&record,id,1301,500).loaded);
    assert(!qualify(&record,id,1100,460).loaded);
    assert(!qualify(&record,(const uint8_t[10]){0},1100,500).loaded);
    for (unsigned i = 0; i < sizeof(record); ++i) {
        trim_record bad = record;
        ((uint8_t *)&bad)[i] ^= 1;
        assert(!qualify(&bad,id,1100,500).loaded);
    }
    thresholds cut = qualify(&record,id,1200,500);
    assert(cut.loaded == 551 && cut.order == 3150);
    run_sample s = {.ready = true, .clock = true, .bus = 1922,
                    .current = 2500, .delta = 4095, .low = true, .cut = cut}, f;
    f = s; f.cut.loaded = 0; run_fault(q,f);
    f = s; f.request = true; run_fault(q,f);
    for (int t = 0; t < 850; ++t)
        run_step(&q,s);
    assert(q.phase == R_WAIT);
    s.request = true;
    f = s; f.open = true; run_fault(q,f);
    f = s; f.delta = 1500; run_fault(q,f);
    run_step(&q,s);
    assert(q.keep && q.relay && !q.arm);
    run_fault(q,s);
    s.health = true;
    for (int i = 0; i < 390; ++i)
        run_step(&q,s);
    assert(q.arm && !q.cut);
    run_fault(q,s);
    s.window = true;
    run_step(&q,s);
    run_step(&q,s);
    assert(q.cut && !q.bypass);
    s.ready = false; s.lock = s.open = true;
    s.both = true; s.low = false; s.current = 3070;
    for (int i = 0; i < 60; ++i) {
        f = s; f.open = false; run_fault(q,f);
        f = s; f.window = false; run_fault(q,f);
        f = s; f.health = false; run_fault(q,f);
        f = s; f.clear = true; run_fault(q,f);
        run_step(&q,s);
    }
    assert(q.phase == R_MAKE && !q.bypass);
    f = s; f.low = true; run_fault(q,f);
    f = s; f.delta = cut.early-1; run_fault(q,f);
    f = s; f.delta = 3075; run_fault(q,f);
    s.delta = 3140; s.current = 2820;
    run_step(&q,s);
    assert(q.phase == R_BYPASS && q.bypass && !q.confirm);
    s.delta = 1100; s.current = 3500;
    for (int t = 0; t < 60; ++t) {
        f = s; f.open = false; run_fault(q,f);
        run_step(&q,s);
    }
    assert(!q.confirm);
    run_guard stall = q;
    for (int t = 0; t < 120; ++t)
        run_step(&stall,s);
    assert(stall.phase == R_TRIP);
    s.delta = 535; s.low = true; s.current = 2660;
    for (int i = 0; i < 4; ++i)
        run_step(&q,s);
    f = s; f.delta = cut.loaded+1; run_step(&q,f);
    assert(!q.settled && !q.confirm);
    for (int i = 0; i < 5; ++i)
        run_step(&q,s);
    assert(q.phase == R_CONFIRM && q.confirm && !q.train);
    run_fault(q,s);
    s.valid = true;
    run_step(&q,s);
    assert(q.phase == R_PROMPT && q.train);
    s.window = false;
    f = s; f.open = false; run_fault(q,f);
    for (int t = 1; t <= 250; ++t) {
        run_step(&q,s);
        assert(q.train == (t % 20 < 10));
    }
    f = s; f.clear = true; run_fault(q,f);
    s.open = false;
    run_step(&q,s);
    assert(q.phase == R_RELEASE);
    stall = q;
    for (int i = 0; i < 800; ++i)
        run_step(&stall,s);
    assert(stall.phase == R_TRIP);
    for (int i = 1; i <= 350; ++i) {
        f = s; f.open = true; run_fault(q,f);
        if (i < 265) {
            f = s; f.clear = true; run_fault(q,f);
        }
        run_step(&q,s);
    }
    s.clear = true;
    run_step(&q,s);
    assert(q.phase == R_RUN && q.keep && q.relay && q.cut && q.bypass);
    for (int i = 0; i < 100000; ++i)
        run_step(&q,s);
    assert(q.phase == R_RUN);
    f = s; f.open = true; run_fault(q,f);
    f = s; f.ready = true; run_fault(q,f);
    f = s; f.cut.loaded = 0; run_fault(q,f);
    f = s; f.delta = cut.loaded+1; run_fault(q,f);
    f = s; f.delta = cut.floor-1; run_fault(q,f);
    f = s; f.valid = false; run_fault(q,f);
    f = s; f.clock = false; run_fault(q,f);
    f = s; f.request = false; run_fault(q,f);
    f = s; f.clear = false; run_fault(q,f);
    f = s; f.both = false; run_fault(q,f);
}

int main(void)
{
    cold();
    run();
    puts("Both selector programs reject stale, stalled, unpowered and repeated attempts.");
    return 0;
}
