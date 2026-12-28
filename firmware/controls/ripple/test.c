#include "ripple.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>

static uint32_t x[60000];
static struct calibration cal[2] = {{2048,33000},{2048,33000}};
static struct measurement result[2];
static struct current_window w;

static uint32_t pair(unsigned a, unsigned b) {return a | (b << 16);}

static void check(unsigned n)
{
    assert(current_begin(&w,cal,UINT32_MAX));
    assert(current_push(&w,x,n/2,UINT32_MAX));
    assert(current_push(&w,x+n/2,n-n/2,0));
    assert(current_finish(&w,n,result));
    for (unsigned c = 0; c < 2; ++c) {
        double sum = 0, squares = 0, ac = 0;
        for (unsigned i=0;i<n;i++) {
            double d = (double)((x[i] >> (c * 16)) & 65535) - cal[c].zero;
            sum += d;
            squares += d*d;
        }
        for (unsigned i=0;i<n;i++) {
            double d = (double)((x[i] >> (c * 16)) & 65535) - cal[c].zero - sum/n;
            ac += d*d;
        }
        double k = cal[c].span_ma / 4096.0;
        assert(fabs(result[c].mean_ma - k * sum/n) <= .501);
        assert(fabs(result[c].total_rms_ma - k*sqrt(squares/n)) <= 1.01);
        assert(fabs(result[c].ripple_rms_ma - k*sqrt(ac/n)) <= 1.01);
    }
}

int main(void)
{
    for (unsigned i=0;i<30000;i++) {
        double t = 6.283185307179586 * i / 1200000;
        x[i] = pair(lround(3041 + 175*sin(120*t) + 33*cos(100000*t)),
                    lround(1676 + 40*sin(200000*t)));
    }
    check(30000);
    for (int c=0;c<2;c++)
        printf("%d mean %d mA, total %u mA, AC %u mA\n",c,result[c].mean_ma,
               result[c].total_rms_ma,result[c].ripple_rms_ma);
    /* Steady forward and reverse current can have zero AC RMS. */
    for(unsigned i=0;i<32;i++) x[i]=pair(4000,1000);
    check(32);
    assert(result[0].mean_ma > 15000 && result[1].mean_ma < -8000);
    assert(!result[0].ripple_rms_ma && !result[1].ripple_rms_ma);
    assert(!current_finish(&w,32,result)); /* no replay */
    for(unsigned t=0;t<5;t++) {
        assert(current_begin(&w,cal,13));
        assert(current_push(&w,x,4,13));
        if (t<2) assert(!current_push(&w,x,4,t ? 15 : 13));
        if (t==2) assert(!current_push(&w,x,60000,14));
        if (t==3) assert(!current_push(&w,x,0,14));
        assert(!current_finish(&w,8,result));
    }
    for(unsigned i=0;i<2;i++) {
        for(unsigned j=0;j<3;j++) {
            unsigned bad = j==0 ? 0 : (j==1 ? 4095 : 4096);
            x[1] = i ? pair(3000,bad) : pair(bad,3000);
            assert(current_begin(&w,cal,2));
            assert(!current_push(&w,x,2,2));
            assert(!current_finish(&w,2,result));
        }
    }
    cal[0].zero=0;
    assert(!current_begin(&w,cal,0));
    cal[0]=(struct calibration){1,65535};
    cal[1]=(struct calibration){4094,65535};
    for(unsigned i=0;i<60000;i++) x[i]=pair(4094,1);
    check(60000);
    for(unsigned j=0;j<80;j++) {
        for(unsigned c=0;c<2;c++)
            cal[c]=(struct calibration){1+rand()%4094,30000+rand()%5000};
        unsigned n=2+rand()%59999;
        for (unsigned i=0;i<n;i++) x[i]=pair(1+rand()%4094,1+rand()%4094);
        check(n);
    }
    printf("Integer moments vs double precision, clipping, invalid calibration, stale/gap/short blocks and full scale passed. State %zu bytes.\n",sizeof(w));
}
