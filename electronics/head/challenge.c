/* Challenge ordering, coherent capture, UART timing and terminal refusal. */
#include <assert.h>
#include <stdio.h>
#include "readback.h"

static observation sample_io(uint16_t bits)
{
    return (observation){.scan={bits,bits|0x8000,bits},.scan_us=80,
                        .uart_ok=true,.clock_ok=true,.p2_ok=true,
                        .live_session=true,.meter_ok=true,.timing_ok=true};
}

static uint16_t pack(readback r)
{
    return (uint16_t)(r.post | r.cold_ready<<1 | r.cold_open<<2 | r.n_proof<<3 |
                      r.lock<<4 | r.valid<<5 | r.clk<<6 | r.dc<<7 |
                      r.cut_a_ok<<8 | r.arm_a<<9 | r.edm_a<<10 |
                      r.cut_b_ok<<11 | r.arm_b<<12 | r.edm_b<<13 | r.train<<14);
}

int main(void)
{
    readback r;
    for (unsigned k=0;k<32768;++k) {
        observation t=sample_io((uint16_t)k);
        assert(unpack_io(&t,&r) && pack(r)==k);
        for (unsigned j=0;j<3;++j) {
            for (unsigned n=0;n<16;++n) {
                observation u=t;
                u.scan[j]^=(uint16_t)(1u<<n);
                assert(unpack_io(&u,&r)==(n==14 && j!=1));
            }
            observation u=t;
            u.tail[j]=1;
            assert(!unpack_io(&u,&r));
        }
    }
    guard g={.key=H_HEAD,.state=COLD,.seen_live=true};
    uint8_t p[7];
    receiver a={.q.frames={.key=H_HEAD,.state=COLD,.next=255}};
    observation o=sample_io(0x3fc3);
    o.when=UINT32_MAX-4000u;
    o.frame_start=o.when-6750u;
    o.packet=p;
    frame(p,&g,255);
    observe_inputs(&a,&o);
    assert(!a.q.frames.failed && a.q.frames.count==1);
    o.packet=NULL;
    for (unsigned i=1;i<=6;++i) {
        o.when+=1000;
        observe_inputs(&a,&o);
        assert(!a.q.frames.failed);
    }
    frame(p,&g,0);
    o.when+=1000;
    o.frame_start+=7000;
    o.packet=p;
#define REFUSE(field,value) do { \
    observation fault=o; receiver b=a; fault.field=(value); \
    observe_inputs(&b,&fault); assert(b.q.frames.failed && !b.q.requested && !b.q.clear); \
    observe_inputs(&b,&o); assert(b.q.frames.failed); \
} while(0)
    REFUSE(scan[1],0x3fc3);
    REFUSE(when,o.when+21u);
    REFUSE(scan_us,101u);
    REFUSE(frame_start,o.frame_start-801u);
    REFUSE(p2_ok,false);
    REFUSE(uart_ok,false);
    REFUSE(clock_ok,false);
    REFUSE(live_session,false);
    REFUSE(meter_ok,false);
    REFUSE(timing_ok,false);
    for (unsigned i=0;i<7;++i) {
        p[i]^=1;
        REFUSE(packet,p);
        p[i]^=1;
    }
    observe_inputs(&a,&o);
    assert(!a.q.frames.failed && a.q.frames.count==2);
    o.packet=NULL;
    for (unsigned i=1;i<=10;++i) {
        o.when+=1000;
        observe_inputs(&a,&o);
        assert(a.q.frames.failed==(i==10));
    }
    puts("IO1 checked 32768 capture words, 1671168 scan perturbations and timed refusal.");
    return 0;
}
