/* Independent host-side fault and extraction test. Inputs are synthetic. */
#include "witness.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void sample(uint8_t *p,int v,int i)
{
    memset(p,0,12);
    p[0]=1; p[1]=3;
    p[3]=(uint16_t)v >> 4; p[4]=(uint16_t)v << 4;
    p[6]=(uint16_t)i >> 4; p[7]=(uint16_t)i << 4;
    uint16_t a=0xffff;
    for (int k=0;k<9;k++) {
        a^=(uint16_t)p[k]<<8;
        for (int j=0;j<8;j++) a=(a & 0x8000u) ? (uint16_t)(a<<1)^0x1021u : (uint16_t)(a<<1);
    }
    p[9]=a>>8; p[10]=a;
    assert(checkword(p)==a);
}

int main(void)
{
    uint8_t p[12];
    for (int j=-2048;j<=2047;++j) {
        witness w={0};
        sample(p,j,-1-j);
        bool ok=abs(j)<2000 && abs(-1-j)<2000;
        assert(receive(&w,p,false)==ok);
        if (ok && w.seen) assert(w.current.vi==j*(-1-j));
    }
    for (int source=0;source<32;source++) {
        sample(p,300+source,-639+source*10);
        for (int bit=0;bit<96;bit++) {
            witness w={0};
            p[bit/8]^=1<<(bit%8);
            assert(!receive(&w,p,false) && w.invalid);
            p[bit/8]^=1<<(bit%8);
            assert(!receive(&w,p,true) && !w.live && !w.echo);
        }
    }
    for (int hz=57;hz<=63;++hz) {
        for (int sign=-1;sign<=1;sign+=2) {
            witness w={0};
            int rises=0;
            for (int j=0;j<39063;j++) {
                double t=6.283185307179586*hz*j/3906.25;
                sample(p,(int)(1200.*sin(t)),(int)(sign*80.*sin(t)));
                bool high=w.live;
                assert(receive(&w,p,(j/4)%2));
                if (!high && w.live) ++rises;
                if (j>140) {
                    assert(w.previous.vi*sign>0 && w.previous.v2>0 && w.previous.i2>0);
                    assert(w.previous.n>=61 && w.previous.n<=69);
                }
            }
            assert(abs(10*hz-rises)<=1);
            /* Stopped waveform with healthy challenge, then a resumed sine. */
            sample(p,0,0);
            for (int j=0;j<90;j++) receive(&w,p,((j+39063)/4)%2);
            assert(w.invalid && !w.echo && !w.live);
            sample(p,800,10);
            assert(!receive(&w,p,false));
        }
    }
    for (int fixed=0;fixed<2;fixed++) {
        witness w={0};
        sample(p,0,0);
        for (int j=0;j<32;j++) assert(receive(&w,p,(j/4)%2));
        for (int j=0;j<12;j++) receive(&w,p,fixed);
        assert(w.invalid && !w.echo);
    }
    puts("AC1 witness: 4096 signed endpoints, 3072 paired bit-fault and retry checks, 14 waveforms, two stuck commands. HOLD.");
}
