/* Host adversary for B5 round.c and the B6 test-only live grant.
 * The PWM boundary is a second event. A compare result never drives a pin.
 * All times in the sweep are in 160 MHz ticks. No product configuration. */
#include "round.h"
#include "fixtures.h"
#include "appointment.h"
#include <assert.h>
#include <stdio.h>

enum { CHECK=1360*160, VOTE=1233*160, LOST=1280*160, LAUNCH=1400*160 };

static Round voted(const Fixture *f) {
    Round station[3];
    Round *leader=station+2, *pilot=station+1;
    for(unsigned i=0;i<3;i++) {
        station[i]=f->cold;
        station[i].self=i+1;
        assert(observe(station+i,f->sample,24,91));
        assert(offer(station+i,f->offer,32,327));
    }
    for(unsigned i=0;i<2;i++)
        assert(echo(leader,READY,i+1,f->ready[i],24,466+100*i));
    for(unsigned i=0;i<3;i++) assert(commit(station+i,f->commit,20,688));
    for(unsigned i=0;i<2;i++)
        assert(echo(leader,STORED,i+1,f->stored[i],20,813+100*i));
    for(unsigned i=0;i<3;i++) assert(pulse(station+i,10,12,1015,true));
    assert(pilot->actor==2 && echo(pilot,SEEN,1,f->seen[0],20,1133));
    Round missing=*pilot;
    assert(!compare(&missing,1360) && missing.phase==STOPPED);
    assert(echo(pilot,SEEN,3,f->seen[2],20,1233));
    assert(!stop(leader));  /* S03 can now disappear without another message. */
    assert(LOST>VOTE && LAUNCH-LOST==120*160);
    return *pilot;
}

#ifdef LIVE_STRESS
/* State for the proposed final veto. 'health' means all independent local
 * proofs at the gate, including a separate live load permit. Low wins ties.
 * A physical setup/hold aperture and propagation must be measured separately. */
typedef struct { Round actor; bool waiting, denied; unsigned output; } Gate;

static void deny(Gate *g) {
    g->denied=true;
    g->waiting=false;
    g->output=0;
    stop(&g->actor);
}
static bool issue(Gate *g, bool health, unsigned arrival, unsigned boundary) {
    Round *r=&g->actor;
    if(!health || arrival<=boundary || g->denied || !g->waiting || r->phase!=ACTED ||
       r->pending[1]>540 || r->pending[1]>r->prior[1]+300u) {
        deny(g);
        return false;
    }
    g->waiting=false;
    g->output=r->pending[1];
    return true;
}

#endif
int main(void) {
    /* A legal B5 +16 still leaves one unsignalled change after the last vote. */
    Round original=voted(fixtures+2);
    assert(compare(&original,1360) && original.pending[1]==original.prior[1]+16);
    Round r=pickup.cold;
    r.self=2;
    assert(observe(&r,pickup.sample,24,91));
#ifdef LIVE_STRESS
    Round truthful=voted(&pickup);
    assert(truthful.prior[1]==72 && truthful.pending[1]==372);
    assert(compare(&truthful,1360));
    unsigned leaks=0, cancelled=0, launched=0;
    for(unsigned t=VOTE+1;t<=LAUNCH+1;t++) {
        Gate g={.actor=truthful,.waiting=true,.output=72};
        if(t<=CHECK) deny(&g);
        if(!g.denied && t<=LAUNCH) leaks++; /* compare-only preload */
        bool started=issue(&g,true,t,LAUNCH);
        assert(started==(t>LAUNCH));
        if(started) { launched++; assert(g.output==372); }
        else { cancelled++; assert(g.output==0); }
        /* Late trip truncates the already launched pulse. No renewed stroke. */
        deny(&g);
        assert(!issue(&g,true,LAUNCH+1,LAUNCH) && !g.output && g.denied && g.actor.phase==STOPPED);
        assert(!rollover(&g.actor,128,0,false));
    }
    assert(leaks==6400 && cancelled==LAUNCH-VOTE && launched==1);
    for(unsigned wait=0;wait<=8000;wait++) {
        unsigned boundary=CHECK+wait;
        for(int delta=-1;delta<=1;delta++) {
            Gate g={.actor=truthful,.waiting=true};
            assert(issue(&g,true,boundary+delta,boundary)==(delta>0));
            assert(g.output==(delta>0 ? 372 : 0));
            assert(!issue(&g,true,boundary+1,boundary) && g.denied); /* no replay */
        }
        Gate blind={.actor=truthful,.waiting=true};
        assert(!issue(&blind,false,boundary+1,boundary) && blind.denied);
    }
    printf("B6 +300 72->372. Compare-only late leaks %u. Final deny cancels %u, already launched %u.\n",
           leaks,cancelled,launched);
#else
    assert(!offer(&r,pickup.offer,32,327) && r.phase==STOPPED);
    puts("B5 +16 follows S03 disappearance. Original step gate denies +300.");
#endif
}
