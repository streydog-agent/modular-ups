/* B4 recipient review of the unchanged B5 RAM protocol. No I/O except files. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "round.h"
#include "fixtures.h"

/* Latest reservations and earliest compare including cold transition. */
static void round_three(Round *state, const Fixture *f, int reset) {
    Round *leader=state+2;
    for (unsigned i=0;i<3;i++) {
        assert(observe(state+i,f->sample,24,91));
        assert(offer(state+i,f->offer,32,327));
    }
    for (unsigned i=0;i<2;i++)
        assert(echo(leader,READY,i+1,f->ready[i],24,466+100*i));
    for (unsigned i=0;i<3;i++) assert(commit(state+i,f->commit,20,688));
    for (unsigned i=0;i<2;i++)
        assert(echo(leader,STORED,i+1,f->stored[i],20,813+100*i));
    for (unsigned i=0;i<3;i++) assert(pulse(state+i,10,12,1015,true));
    unsigned rising = leader->actor;
    unsigned vote=1133;
    for (unsigned i=0;i<3;i++) {
        if (i+1==rising) continue;
        assert(echo(state+rising-1,SEEN,i+1,f->seen[i],20,vote));
        vote+=100;
    }
    if (reset) {
        assert(rising==2 && vote==1333 && leader->phase==TESTED);
        assert(!stop(leader));  /* t=1234, final on-wire vote already delivered */
    }
    for (unsigned i=0;i<3;i++) assert(compare(state+i,1358)==(!reset || i!=2));
    if (reset) assert(state[1].pending[1]==state[1].prior[1]+16);
}

static void init(Round *state, const Fixture *f) {
    for (unsigned i=0;i<3;i++) {
        state[i]=f->cold;
        state[i].self=i+1;
    }
}

int main(void) {
    Round state[3];
    const Fixture *pilot=fixtures+2;
    const Fixture *handoff=fixtures+4;
    init(state,pilot);
    round_three(state,pilot,1);
    init(state,pilot);
    round_three(state,pilot,0);
    for (unsigned i=0;i<3;i++)
        assert(rollover(state+i,128,state[i].pending[i],true));
    assert(pilot->sample[13]+256*pilot->sample[14]==24000);
    assert(handoff->sample[13]+256*handoff->sample[14]==48000);
    round_three(state,handoff,0);
    assert(state[1].pending[1]==160); /* Physical agreement is an external input. */
    puts("B5 alone accepts 24 to 48 V if given handoff, and one post-vote rise after leader loss.");

    /* Drive the actual B5 parser from the independent B4 electrical trace. */
    init(state,pilot);
    for (unsigned i=0;i<3;i++) {
        state[i].epoch=1;
        memset(state[i].prior,0,sizeof state[i].prior);
        for (unsigned j=0;j<3;j++) state[i].ceiling[j]=600;
    }
    unsigned seen=0, transitions=0;
    while (1) {
        int next=getchar();
        if (next==EOF) break;
        assert(next==0 || next==1);
        Fixture packet={0};
        assert(fread(packet.sample,24,1,stdin)==1);
        assert(fread(packet.offer,32,1,stdin)==1);
        assert(fread(packet.commit,20,1,stdin)==1);
        assert(fread(packet.ready,24,2,stdin)==2);
        assert(fread(packet.stored,20,2,stdin)==2);
        assert(fread(packet.seen,20,3,stdin)==3);
        round_three(state,&packet,0);
        for (unsigned i=0;i<3;i++)
            assert(rollover(state+i,128,state[i].pending[i],next));
        transitions+=next;
        seen++;
    }
    assert(!ferror(stdin) && transitions==1 && !state[0].origin && seen>10000);
    printf("%u successive B4 electrical appointments applied at all three B5 recipients.\n",seen);
    return 0;
}
