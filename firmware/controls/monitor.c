#include "monitor.h"

const uint8_t registers[4][4] = {
    {0x0a,0x80,0,0}, {1,0x81,0,0}, {0xa1,0x80,0xc0,0}, {0xea,0x80,0,0}
};
static bool valid(const Shot *s, enum mode m, uint32_t token, uint32_t start) {
    for (unsigned i=0; i<4; i++) if (s->readback[i]!=registers[m][i]) return false;
    return s->rail && s->flushed && s->high_before && s->high_after && s->unchanged &&
        s->on_time && s->token==token && s->start_us==start && s->edges==1 &&
        s->falling_us>=2800 && s->falling_us<=3450 &&
        s->code > -8388608 && s->code < 8388607;
}
static bool outside(int x, int limit) { return x < -limit || x > limit; }
static bool trip(Monitor *m) { m->latched=true; m->frames=0; return false; }
static int microvolts(int code, int scale, int offset, int ppm) {
    int64_t nominal=(int64_t)code*scale/8388608;
    return (int)((nominal-offset)*(1000000LL+ppm)/1000000);
}
bool begin(Monitor *m, const Calibration cal[2], const uint32_t id[2], const Shot zero[2], bool external_zero) {
    *m=(Monitor){0};
    if (!external_zero || id[0]==id[1]) return trip(m);
    for (unsigned j=0;j<2;j++) {
        Calibration k=cal[j];
        if (!id[j] || k.serial!=id[j] || k.version!=1 || outside(k.c_offset_uv,500) ||
            outside(k.b_offset_uv,1000) || outside(k.c_ppm,5000) || outside(k.b_ppm,5000) ||
            k.series_ohm<9980 || k.series_ohm>11000 || k.pullup_ohm<19900 || k.pullup_ohm>20100 ||
            !valid(zero+j,Z,0,zero[0].start_us) ||
            outside(microvolts(zero[j].code,64000,k.c_offset_uv,k.c_ppm),100)) return trip(m);
        m->cal[j]=k;
    }
    m->next_us=zero[0].start_us+5000u; m->token=1; m->initialized=true;
    return true;
}
bool acquire(Monitor *m, const Shot data[2]) {
    static const enum mode seq[]={C,C,B,B,C,C,T,T};
    if (!m->initialized || m->latched || m->slot>=8) return trip(m);
    for (unsigned j=0;j<2;j++) {
        const Shot *s=data+j;
        if (!valid(s,seq[m->slot],m->token,m->next_us)) return trip(m);
        if (!(m->slot&1)) continue;
        Calibration k=m->cal[j];
        if (m->slot==1 || m->slot==5) {
            int c=microvolts(s->code,64000,k.c_offset_uv,k.c_ppm);
            if (outside(c,54999)) return trip(m);
            if (m->slot==1) m->contact_uv[j]=c;
            else {
                int base=(c+m->contact_uv[j])/2, step=m->challenge_uv[j]-base;
                if (outside(c-m->contact_uv[j],5000) || step<145000 || step>250000) return trip(m);
                m->drop_uv[j]=(int)(1000000LL*base/990119);
            }
        } else if (m->slot==3) {
            int b=microvolts(s->code,2048000,k.b_offset_uv,k.b_ppm);
            if (b<100000 || b>310000) return trip(m);
            m->challenge_uv[j]=b;
        } else {
            if (s->code<3000000 || s->code>5600000) return trip(m);
            int ntc=(int)((int64_t)k.pullup_ohm*s->code/(8388608-s->code))-k.series_ohm;
            if (ntc<3020 || ntc>27348) return trip(m);
            m->ntc_ohm[j]=ntc;
        }
    }
    m->next_us+=5000u; m->token++;
    m->slot=(m->slot+1)%8;
    if (!m->slot) {
        if (m->frames<2) m->frames++;
        m->last_us=m->next_us-5000u;
    }
    return true;
}
bool check_age(Monitor *m, uint32_t now_us) {
    if (!m->initialized || m->latched) return false;
    if (m->frames && now_us-m->last_us>=50000u) return trip(m);
    return m->frames==2;
}
unsigned authorized_w(void) { return 0; }
