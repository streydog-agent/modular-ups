#include "round.h"
#include "fixtures.h"

#ifndef HOST
#include <stddef.h>
void *memcpy(void *dst, const void *src, size_t n) {
    uint8_t *out=dst; const uint8_t *in=src;
    while (n--) *out++=*in++;
    return dst;
}
#endif

/* Fixture frames are signed off by no real authority. They come from the
 * separate byte encoder. All times are externally injected observations. */
static bool advance(Round *r, unsigned stage, const Fixture *f) {
    unsigned extra=r->n==4?100:0;
    switch(stage) {
    case 0: return observe(r,f->sample,24,91);
    case 1: return offer(r,f->offer,32,327);
    case 2: return commit(r,f->commit,20,688+extra);
    case 3: return pulse(r,10,12,1015+2*extra,true);
    case 4: return compare(r,1360+3*extra);
    default: return stop(r);
    }
}

static bool receive(Round *leader, unsigned stage, unsigned peer, const Fixture *f) {
    unsigned extra=leader->n==4?100:0;
    unsigned receiver=stage==3 ? leader->actor : leader->leader;
    unsigned offset=(peer-1-(peer>receiver))*100;
    switch(stage) {
    case 1: return echo(leader,READY,peer,f->ready[peer-1],24,466+offset);
    case 2: return echo(leader,STORED,peer,f->stored[peer-1],20,813+extra+offset);
    case 3: return echo(leader,SEEN,peer,f->seen[peer-1],20,1133+2*extra+offset);
    default: return stop(leader);
    }
}

/* Cortex-M4 host places the fixture on the stack, then emulates a single
 * role through a selected stage. This is comparison code only. */
unsigned profile(unsigned arg) {
    unsigned n=arg&15u, role=(arg>>4)&15u, end=arg>>8;
    const Fixture *f=&fixtures[n-3];
    Round r=f->cold;
    r.self=role;
    for (unsigned i=0;i<=end;i++) {
        if (!advance(&r,i,f)) return 0;
        if (i>=1 && i<=3 && role==(i==3 ? r.actor : n))
            for (unsigned p=1;p<=n;p++)
                if (p!=role && !receive(&r,i,p,f)) return 0;
    }
    if (end>=1) {
        if (r.actor!=1) return 0;
        for (unsigned k=0;k<CHANNELS;k++)
            if (r.pending[k]!=r.ceiling[k]) return 0;
    }
    return 1;
}

#ifdef HOST
#include <assert.h>
#include <stdio.h>
#include <string.h>

enum Fault { CLEAN, DEAD, STALE, DROP_OFFER, DROP_READY, DROP_COMMIT,
             DROP_STORED, DROP_SEEN, CLOCK_ONLY, OPEN_A, OPEN_B, BLIND_A,
             BLIND_B, RESET_MID_PULSE, DUP_RUN, RESET_AFTER_VOTE, WRONG_WIDTH };

static unsigned network(const Fixture *f, unsigned fault, unsigned member) {
    Round local[4];
    unsigned n=f->cold.n;
    Round *leader=local+n-1;
    for (unsigned i=0;i<n;i++) {
        local[i]=f->cold;
        local[i].self=i+1;
    }
    unsigned updates=0;
    for (unsigned s=0;s<5;s++) {
        /* The leader must collect every receipt BEFORE the next signal.
         * No automatic CAN retry, held heartbeat or timetable rollover. */
        unsigned mask=(1u<<(n-1))-1;
        if ((s==2 && leader->ready!=mask) ||
            (s==3 && (leader->stored!=mask || fault==CLOCK_ONLY)) ||
            (s<4 && leader->phase==STOPPED)) {
            for (unsigned i=0;i<n;i++) stop(local+i);
            break;
        }
        for (unsigned i=0;i<n;i++) {
            Round *r=local+i;
            bool here=member==i+1;
            /* Each series wire open removes that current at ALL LEDs. In
             * contrast, detector loss can be invisible at every other node. */
            if ((s==3 && (fault==OPEN_A || fault==OPEN_B)) ||
                (here && (fault==DEAD || (s==1 && fault==DROP_OFFER) ||
                 (s==2 && fault==DROP_COMMIT) ||
                 (s==3 && (fault==BLIND_A || fault==BLIND_B || fault==RESET_MID_PULSE)) ||
                 (s==4 && fault==RESET_AFTER_VOTE)))) {
                stop(r);
                continue;
            }
            if (here && fault==STALE && s==1) r->epoch++;
            if (here && fault==WRONG_WIDTH && s==3) pulse(r,20,12,1015,true);
            bool accepted=advance(r,s,f);
            if (here && s==3 && fault==DUP_RUN) accepted=advance(r,s,f);
            if (!accepted) { assert(r->phase==STOPPED); continue; }
            if (s==4 && r->pending[i]>r->prior[i]) updates|=1u<<i;
        }
        if (s>=1 && s<=3) {
            unsigned observer=s==3 ? leader->actor : n;
            if (!observer) continue;
            Round *receiver=local+observer-1;
            for (unsigned p=1;p<=n;p++) {
                if (p==observer || local[p-1].phase==STOPPED || (p==member &&
                    ((s==1 && fault==DROP_READY) || (s==2 && fault==DROP_STORED) ||
                     (s==3 && fault==DROP_SEEN)))) continue;
                if (!receive(receiver,s,p,f)) assert(receiver->phase==STOPPED);
            }
        }
    }
    for (unsigned i=0;i<n;i++) {
        if (fault==CLEAN) assert(local[i].phase==ACTED);
        if (local[i].phase==STOPPED) {
            /* Returning levels cannot recover an invalidated appointment. */
            assert(!advance(local+i,0,f) && !advance(local+i,4,f));
        }
    }
    return updates;
}

int main(void) {
    for (unsigned n=3;n<=4;n++) {
        const Fixture *f=&fixtures[n-3];
        assert(network(f,CLEAN,0)==1);
        /* Same wire bytes with a compatible immutable prior at a different
         * member. Exercise each actor, including the upstream source itself. */
        Fixture alternate=*f;
        alternate.cold.prior[0]=f->cold.ceiling[0];
        assert(network(&alternate,CLEAN,0)==0);
        for (unsigned actor=1;actor<=n;actor++) {
            alternate.cold.prior[actor-1]-=STEP;
            assert(network(&alternate,CLEAN,0)==(1u<<(actor-1)));
            for (unsigned p=1;p<=n;p++) {
                if (p!=actor) assert(!network(&alternate,DROP_SEEN,p));
                assert(!network(&alternate,BLIND_B,p));
                assert(!network(&alternate,DROP_COMMIT,p));
            }
            alternate.cold.prior[actor-1]+=STEP;
        }
        unsigned blocked=0,blind=0;
        for (unsigned slot=1;slot<=n;slot++) {
            assert(profile(n+(slot<<4)+(4u<<8)));
            for (unsigned fault=DEAD;fault<=WRONG_WIDTH;fault++) {
                if (((fault==DROP_READY || fault==DROP_STORED) && slot==n) ||
                    (fault==DROP_SEEN && slot==1)) continue;
                unsigned applied=network(f,fault,slot);
                if (fault==RESET_AFTER_VOTE) {
                    /* A local output failure AFTER the last receipt can leave a
                     * pending change at a peer. Preserve this false accept. */
                    assert(applied==(slot==1 ? 0u : 1u));
                    if (applied) blind++;
                } else {
                    assert(applied==0);
                    blocked++;
                }
            }
        }
        Round r=f->cold;
        r.self=n;
        assert(advance(&r,0,f));
        for (unsigned i=0;i<32*8;i++) {
            Round bad=r;
            uint8_t frame[32];
            memcpy(frame,f->offer,32);
            frame[i/8]^=1u<<(i%8);
            assert(!offer(&bad,frame,32,327) && bad.phase==STOPPED);
        }
        const uint8_t *reject[]={f->two_up,f->mixed,f->over,f->roster,f->late_sample,f->replay,f->wrapped};
        for (unsigned i=0;i<sizeof(reject)/sizeof(reject[0]);i++) {
            Round bad=r;
            assert(!offer(&bad,reject[i],32,327));
        }
        Round bad=f->cold;
        bad.self=n;
        assert(observe(&bad,f->other,24,91) && !advance(&bad,1,f));
        bad=r;
        bad.prior[1]=r.prior[0]; /* Both individually legal, simultaneous rise refused */
        assert(!offer(&bad,f->offer,32,327));
        bad=r;
        assert(!offer(&bad,f->offer,32,328));
        bad=r;
        assert(!offer(&bad,f->offer,31,327));
        bad=r;
        bad.session++;
        assert(!offer(&bad,f->offer,32,327));
        bad=r;
        bad.epoch=UINT32_MAX;
        assert(!offer(&bad,f->offer,32,327));
        assert(advance(&r,1,f));
        bad=r;
        assert(receive(&bad,1,1,f) && !receive(&bad,1,1,f));
        bad=r;
        assert(!echo(&bad,READY,2,f->ready[0],24,566));
        bad=r;
        assert(!advance(&bad,2,f)); /* Missing all ready messages */
        for (unsigned s=1;s<=3;s++) {
            if (s<3) for (unsigned p=1;p<n;p++) assert(receive(&r,s,p,f));
            assert(advance(&r,s+1,f));
        }
        bad=r;
        assert(!rollover(&bad,0,640,false));
        bad=r;
        assert(!rollover(&bad,100,0,false));
        bad=r;
        assert(rollover(&bad,100,r.pending[n-1],false));
        assert(!advance(&bad,0,f)); /* previous observation after legitimate rollover */
        assert(!advance(&r,4,f) && r.phase==STOPPED); /* repeated compare */
        const Fixture *pilot=&fixtures[n-1], *handoff=&fixtures[n+1];
        assert(network(pilot,CLEAN,0)==2);
        for (unsigned slot=1;slot<=n;slot++) {
            r=pilot->cold;
            r.self=slot;
            for (unsigned i=0;i<2;i++) {
                const Fixture *pass=i ? handoff : pilot;
                for (unsigned s=0;s<5;s++) {
                    assert(advance(&r,s,pass));
                    if (s>=1 && s<=3 && slot==(s==3 ? r.actor : n))
                        for (unsigned p=1;p<=n;p++)
                            if (p!=slot) assert(receive(&r,s,p,pass));
                }
                assert(r.pending[1]==160 && !r.pending[0] && !r.pending[2]);
                if (!i) {
                    bad=r;
                    assert(rollover(&bad,100,r.pending[slot-1],false));
                    assert(!advance(&bad,0,handoff)); /* no unsolicited remote source */
                    assert(rollover(&r,100,r.pending[slot-1],true));
                } else {
                    assert(!rollover(&r,100,r.pending[slot-1],true));
                }
            }
        }
        printf("N=%u valid memory round, %u adverse cases blocked, %u post-vote residual rises, "
               "256 single-bit flips rejected\n",n,blocked,blind);
    }
    return 0;
}
#endif
