#include "monitor.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static Shot good(enum mode m, unsigned t) {
    Shot s={.start_us=5000u*t,.token=t,.code=m==B?809370:m==T?4192206:0,
        .falling_us=3100,.edges=1,.rail=true,.flushed=true,.high_before=true,
        .high_after=true,.unchanged=true,.on_time=true};
    memcpy(s.readback,registers[m],4);
    return s;
}
static void adc(void) {
    Calibration k[2]={{5,1,0,0,0,0,9980,20000},{7,1,0,0,0,0,9980,20000}};
    uint32_t id[]={5,7};
    Shot z[]={good(Z,0),good(Z,0)};
    Monitor m;
    assert(!begin(&m,k,id,z,false));
    z[1].code=15000;
    assert(!begin(&m,k,id,z,true));
    z[1]=good(Z,0); k[1].serial=5;
    assert(!begin(&m,k,id,z,true));
    k[1].serial=7; assert(begin(&m,k,id,z,true));
    for (unsigned t=1;t<=16;t++) {
        enum mode mode=((enum mode[]){C,C,B,B,C,C,T,T})[m.slot];
        Shot p[]={good(mode,t),good(mode,t)};
        for(unsigned side=0;side<2;side++) for(unsigned i=0;i<14;i++) {
            Shot q[]={p[0],p[1]};
            Shot *s=q+side;
            switch(i) {
                case 0:s->edges=2;break;
                case 1:s->edges=0;break;
                case 2:s->falling_us=2799;break;
                case 3:s->falling_us=3451;break;
                case 4:s->token--;break;
                case 5:s->high_after=false;break;
                case 6:s->rail=false;break;
                case 7:s->unchanged=false;break;
                case 8:s->readback[2]^=1;break;
                case 9:s->code=-8388608;break;
                case 10:s->code=8388607;break;
                case 11:s->start_us-=5000;break;
                case 12:s->flushed=false;break;
                case 13:s->on_time=false;break;
            }
            Monitor f=m;
            assert(!acquire(&f,q) && !acquire(&f,p) && f.latched);
        }
        if(t%2==0) {
            for(unsigned i=0;i<2;i++) {
                Monitor f=m;
                Shot q[]={p[0],p[1]};
                q[i].code=mode==T?2792499:mode==C?7400000:0;
                assert(!acquire(&f,q));
                if(mode==B) {
                    f=m; q[i].code=1300000;
                    assert(!acquire(&f,q));
                }
                if(m.slot==5) {
                    f.challenge_uv[i]=300000; assert(!acquire(&f,q));
                    f=m; q[i].code=700000; /* bracket moves >5 mV */
                    assert(!acquire(&f,q));
                }
            }
        }
        assert(acquire(&m,p));
        assert(check_age(&m,5000*t)==(t==16));
    }
    assert(m.ntc_ohm[1]>=9998 && m.ntc_ohm[1]<=10002);
    assert(check_age(&m,129999) && !check_age(&m,130000));
    puts("PASS dual clamp 2 frames, 448 token fault injections, bracket, challenge, NTC and expiry");
}
static void put(uint8_t *p, uint32_t x, unsigned n) {
    for(unsigned i=0;i<n;i++) p[i]=(uint8_t)(x>>(i*8));
}
static void seal(uint8_t *p) { put(p+44,crc32c(p,44),4); }
static bool receive(Receiver *r, const uint8_t *p) {
    return inspect(r,p,48,2999,59,299,true,false);
}
static void can(void) {
    assert(crc32c((const uint8_t *)"123456789",9)==0xe3069283u);
    Node n[16];
    Receiver r;
    for (unsigned i=0;i<16;i++) n[i]=(Node){1+i,45,12,24000,24400,10000,i};
    assert(!cold(&r,n,n,16,7,7,true,true));
    assert(!cold(&r,n,n,16,8,7,false,true));
    assert(!cold(&r,n,n,16,8,7,true,false));
    for (unsigned i=0;i<16;i++) {
        Node x[16]; memcpy(x,n,sizeof x);
        x[i].firmware++;
        assert(!cold(&r,n,x,16,8,7,true,true));
        x[i]=n[(i+1)%16];
        assert(!cold(&r,n,x,16,8,7,true,true));
    }
    assert(cold(&r,n,n,16,8,7,true,true));
    uint8_t p[48]={8,0,0,0,1,0,1};
    p[42]=4; put(p+10,8752,2); seal(p);
    for (unsigned bit=0;bit<384;bit++) {
        Receiver f=r;
        p[bit/8]^=1u<<(bit%8);
        assert(!receive(&f,p));
        p[bit/8]^=1u<<(bit%8);
        assert(!receive(&f,p));
    }
    for(unsigned i=0;i<5;i++) {
        Receiver f=r;
        assert(!inspect(&f,p,i==0?47:48,i==1?3000:0,i==2?60:0,i==3?300:0,i!=4,false));
    }
    for(unsigned j=0;j<6;j++) {
        Receiver f=r;
        uint8_t q[48]; memcpy(q,p,48);
        q[((int[]){0,4,6,8,42,43})[j]]^=1;seal(q);
        assert(!receive(&f,q));
    }
    assert(receive(&r,p)); Receiver f=r;
    assert(!receive(&f,p)); /* replay */
    p[4]=2;put(p+10,8753,2);seal(p); f=r;assert(!receive(&f,p));
    put(p+10,0,2);put(p+6,0,2);seal(p);
    assert(receive(&r,p) && r.old[0]==8752);
    p[4]=3;seal(p);
    assert(inspect(&r,p,48,0,0,0,true,true) && !r.old[0]);
    put(p+6,65535,2);p[4]=4;
    for(unsigned i=0;i<16;i++) put(p+10+2*i,8752,2);
    seal(p);f=r;assert(!receive(&f,p)); /* total */
    for(unsigned i=0;i<16;i++) put(p+10+2*i,7000,2);
    seal(p);f=r;assert(!receive(&f,p)); /* 2771.84 W but far tap too high */
    for(unsigned i=0;i<16;i++) put(p+10+2*i,5000,2);
    seal(p);assert(receive(&r,p));
    r.seq=65535; p[4]=0; seal(p);assert(receive(&r,p));
    assert(!authorized_w());
    puts("PASS receive only, CRC-32C and 384 single-bit errors, age, latch, wrap, ACK, roster, decay, current, total and path vetoes");
}
int main(void) { adc(); can(); return 0; }
