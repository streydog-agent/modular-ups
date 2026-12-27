/* Test-only generator. Local C evaluator and independently synthesized
 * first-order terminal waveforms. No inputs, no IO other than stdout. */
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include "guard.h"
enum {
    GOOD_H, GOOD_L, GOOD_P, GOOD_R, TRANSFER, UNVERIFIED, STALE_SEAL,
    STALE_PACK, STUCK_LOW, STUCK_HIGH, FROZEN_MEAN, HALTED_CPU, HALTED_GUARD,
    WRONG_SET, REF5025, REF35300, LOST_SAMPLE, EXPIRED, LOST_EDGE, EXTRA_EDGE,
    STRETCH, SHORT, BIASED_READBACK, OPEN_R541, MISSED_STEP, HIGH_PROFILE,
    FAILED_U531, FAILED_U98208, SHORTED_INJECT, ADC_HOLD, REPLAY,
    EARLY_SEAL, EARLY_ARM, LOST_VALID, CROSSED_TAP, REVERSAL,
    PRIMARY_OVER, SECONDARY_OVER, SELECTOR_BOUNCE, HALF_STARTER, LOAD_RISE,
    LOW_BIAS, LOST_ID, BAD_ZERO, WRONG_REQUEST, NO_WATCH, POST_STUCK,
    DISAGREE, UNQUALIFIED_LOW, OLD_FRAME, MISSING_SET, LYING_TRIP, LOST_KEY,
    HOT_REF, CLOCK_CORRUPT, BAD_SETTLE, CHALLENGE_SHORT, PROFILE_GONE, COUNT
};
#define GOOD_FIRST 5
static const char *const names[]={
   "H","L","pilot","custom","pilot_to_H","missing_data","expired_seal",
   "unplugged","pwm_low","pwm_high","frozen_mean","cpu_halted","guard_halted",
   "wrong_duty","reference_main","reference_guard","sample_gap","old_sample","missing_pwm","extra_cycle",
   "long_period","fast_period","biased_set","filter_open","failed_preload","wrong_ladder",
   "U531_stuck_low","U98208_stuck_low","injection_shorted","frozen_readback","stale_sequence",
   "false_reset","arm_short","broken_latch","crossed_Kelvin","reverse",
   "average_trip","fast_trip","isolation_bounce","single_pole","early_dispatch",
   "supply_dip","identity_lost","no_zero","above_cap","hardware_timeout","open_R8404",
   "shunts_disagree","lower_with_fixed_key","duplicate_frame","stuck_ADC","trip_stuck_high","key_open",
   "shared_drift","timer_error","transfer_held","PF1_grounded","characterization_revoked"
};

static void run(unsigned id)
{
    Profile p={790,2779,2781,11585,15000,0,1,0x6d};
    if (id==GOOD_L) p=(Profile){536,2350,2355,7633,10000,0,1,0x45};
    if (id==GOOD_R) p=(Profile){432,2205,2211,5983,8250,0,1,0x6e};
    if (id==GOOD_P || id==TRANSFER || id==HALF_STARTER || id==LOAD_RISE || id==BAD_SETTLE)
        p=(Profile){170,1789,2781,2057,15000,1,1,0x59};
    if (id==UNVERIFIED) p.qualified=0;
    if (id==WRONG_REQUEST) p.mean=13000;
    if (id==UNQUALIFIED_LOW) p.cap=8100;
    Guard g;
    begin(&g,p);
    double set=p.ctr*25./16.;
    double avg=10;
    int frozen=-1;
    unsigned k=0;
    bool observed=false;
    unsigned count_edges=0,pass=0;
    for (;k<680 && g.stage!=LOCKED;k++) {
        bool stop=k>=401;
        bool change=stop&&(id==TRANSFER || id==LOAD_RISE || id==BAD_SETTLE);
        unsigned word=(change?790:p.ctr)+(g.challenge?21:-21);
        if (stop && (id==HALTED_CPU || id==MISSED_STEP)) {
            if (frozen<0) frozen=(int)word;
            word=(unsigned)frozen;
        }
        if (stop && id==FROZEN_MEAN) word=p.ctr;
        if (stop && id==WRONG_SET) word+=25;
        if (stop && id==CHALLENGE_SHORT) word=p.ctr-21;
        unsigned i=0;
        if (g.stage==RUN) {
            i=(change&&k<488) ? 190 : (change?1120:(p.mean-100)/10);
            observed=true;
        }
        if (change && id==LOAD_RISE && k>425) i=455;
        set+=(word*25./16.-set)*(1.-exp(-.45));
        double target=g.inject?2000.:(i==0?10.:i);
        avg+=(target-avg)*(1.-exp(g.inject?-1.35:-.45));
        Frame f={
            .seq=k,.age=450,.lo=99,.hi=101,.ticks=4500,.high=(word*4500u+800)/1600,
            .supply=3345,.ref=3000,.br=2500,.set=(uint16_t)lround(set),.avg=(uint16_t)lround(avg),
            .post=i?i:10,.current=1500+i,.limit=g.inject?1070:(change?2779:p.limit),.key=p.key,
            .edges=45,.fresh=255,.power=1,.identity=1,.seal=g.stage!=INJECT&&g.stage!=DRAIN,
            .opened=p.starter&&!change?0:3,.oc=avg>=set,.trip=g.inject,.valid=g.stage==RUN
        };
        if (g.stage==INJECT && id==FAILED_U531) f.oc=0;
        if (g.stage==INJECT && id==FAILED_U98208) f.trip=0;
        if (g.stage==DRAIN && id==SHORTED_INJECT) f.limit=1070;
        if (g.stage==INJECT && id==EARLY_SEAL) f.seal=1;
        if (g.stage==PROVE && id==EARLY_ARM) f.valid=1;
        if (g.stage==DARK && id==BAD_ZERO) f.current=1540;
        if (stop) switch (id) {
        case STALE_SEAL: case PROFILE_GONE: f.seal=0; break;
        case STALE_PACK: case LOST_ID: f.identity=0; break;
        case STUCK_LOW: case STUCK_HIGH: f.edges=0; f.high=(id==STUCK_LOW?0:4500); break;
        case REF5025: f.br=2620; break;
        case REF35300: f.ref=2950; break;
        case LOST_SAMPLE: f.fresh=0x7f; break;
        case EXPIRED: f.age=491; break;
        case LOST_EDGE: f.edges=44; break;
        case EXTRA_EDGE: f.edges=46; break;
        case STRETCH: f.hi=108; break;
        case SHORT: f.lo=92; break;
        case BIASED_READBACK: f.set+=50; break;
        case OPEN_R541: f.set=0; break;
        case HIGH_PROFILE: f.limit+=100; break;
        case ADC_HOLD: f.set=1220; break;
        case REPLAY: f.seq=0; break;
        case LOST_VALID: case NO_WATCH: case HALTED_GUARD: f.valid=0; break;
        case CROSSED_TAP: f.post=20; break;
        case REVERSAL: f.current=1450; break;
        case PRIMARY_OVER: f.oc=1; break;
        case SECONDARY_OVER: f.trip=1; break;
        case SELECTOR_BOUNCE: case HALF_STARTER: f.opened=1; break;
        case LOW_BIAS: f.power=0; break;
        case POST_STUCK: f.avg=100; break;
        case DISAGREE: f.current+=50; break;
        case OLD_FRAME: f.seq--; break;
        case MISSING_SET: f.set=4095; break;
        case LYING_TRIP: f.trip=1; break;
        case LOST_KEY: f.key=0; break;
        case HOT_REF: f.ref=3030; f.br=2525; break;
        case CLOCK_CORRUPT: f.ticks=5000; break;
        case BAD_SETTLE: f.set=280; break;
        default:break;
        }
        pass+=review(&g,&f);
        count_edges+=g.arm;
        if (g.stage==LOCKED) {
            assert(!review(&g,&f) && !g.inject && !g.watch && !g.enable && !g.arm);
        }
    }
    bool good=g.stage==RUN && observed && count_edges==1 && !g.settling;
    if (good!=(id<GOOD_FIRST)) {
        fprintf(stderr,"case %s, frame %u, fault %u\n",names[id],k,g.why);
        exit(1);
    }
    printf("%s,%u,%u,%u,%u,%u,%s,0,HOLD\n",names[id],p.ctr,pass,k,count_edges,
           g.why,good?"model_only":"latched");
}

int main(void)
{
    _Static_assert(COUNT==sizeof names/sizeof names[0],"case labels");
    puts("case,word,clean_frames,frames,rising_edges,fault,result,authorized_J,status");
    for (unsigned j=0;j<COUNT;j++) run(j);
    return 0;
}
