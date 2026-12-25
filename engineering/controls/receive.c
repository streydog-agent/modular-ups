#include "monitor.h"
/* Receive only. The host supplies physical order and the last persistent session.
   No transport interrupt, drive, relay or flash writes exist here. */
static uint16_t read16(const uint8_t *p) { return p[0] | (p[1]<<8); }
static uint32_t read32(const uint8_t *p) {
    return read16(p) | ((uint32_t)read16(p+2)<<16);
}
uint32_t crc32c(const uint8_t *p, unsigned n) {
    uint32_t r=UINT32_MAX;
    while(n--) {
        r^=*p++;
        for(unsigned j=0;j<8;j++) r=(r>>1)^((r&1u)?0x82f63b78u:0u);
    }
    return ~r;
}
static bool reject(Receiver *r) { r->latched=true; return false; }
bool cold(Receiver *r, const Node *order, const Node *scan, unsigned n, uint32_t session,
          uint32_t last_session, bool manual, bool proven_dead) {
    *r=(Receiver){0};
    if (!n || n>16 || !manual || !proven_dead || session<=last_session) return reject(r);
    for (unsigned i=0;i<n;i++) {
        Node x=scan[i], y=order[i];
        if (!x.serial || !x.calibration || !x.firmware || x.serial!=y.serial ||
            x.firmware!=y.firmware || x.calibration!=y.calibration ||
            x.slot!=(i*(n==14?5:1))%n || x.slot!=y.slot ||
            x.min_mv<10400 || x.max_mv>31500 || x.min_mv>x.max_mv ||
            x.max_ma<=900 || x.max_ma>10000 || x.max_ma!=y.max_ma ||
            x.min_mv!=y.min_mv || x.max_mv!=y.max_mv) return reject(r);
        for (unsigned j=0;j<i;j++) if (scan[j].serial==x.serial) return reject(r);
        r->nodes[i]=x;
    }
    r->n=n; r->session=session; r->initialized=true;
    return true;
}
bool inspect(Receiver *r, const uint8_t *p, unsigned len, uint32_t age_us,
             uint32_t status_age_ms, uint32_t diag_age_ms, bool acknowledged, bool decayed) {
    if (!r->initialized || r->latched || len!=48 || age_us>=3000 ||
        status_age_ms>=60 || diag_age_ms>=300 || !acknowledged ||
        read32(p)!=r->session || read16(p+4)!=(uint16_t)(r->seq+1u) ||
        p[42]!=4 || p[43] || crc32c(p,44)!=read32(p+44)) return reject(r);
    unsigned en=read16(p+6), off=read16(p+8);
    if ((en|off)>>r->n) return reject(r);
    uint16_t pending[16]={0};
    uint32_t sum_uw=0;
    uint64_t drop=0;   /* microW times microohm divided by 46e6 gives microvolts */
    for (int i=15;i>=0;i--) {
        unsigned a=read16(p+10+2*i), mask=1u<<i;
        if (a && (i>=r->n || !(en&mask) || (off&mask))) return reject(r);
        if (i>=r->n) continue;
        Node node=r->nodes[i];
        unsigned peak=a>r->old[i]?a:r->old[i];
        if (peak>9000 || peak+900u>node.max_ma) return reject(r);
        unsigned uw=peak ? (peak+100)*node.max_mv:0;
        if (uw>(node.max_mv<=24400 ? 216000000u:208000000u)) return reject(r);
        sum_uw+=uw;
        drop+=(uint64_t)sum_uw*400;
        pending[i]=(uint16_t)(decayed?a:peak);
    }
    drop+=(uint64_t)sum_uw*400; /* head */
    if (sum_uw>2944000000u || drop>190000ULL*46000000) return reject(r);
    for (unsigned i=0;i<16;i++) r->old[i]=pending[i];
    r->seq=read16(p+4);
    return true;
}
