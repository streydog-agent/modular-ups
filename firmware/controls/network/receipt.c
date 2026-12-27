/* No peripheral access or actuator outputs. All timing values are observed
 * by the caller. A failed check consumes the appointment and latches stop. */
#include "receipt.h"
#include "crc_table.h"

static uint16_t le16(const uint8_t *p) { return (uint16_t)(p[0]|(p[1]<<8)); }
static uint32_t le32(const uint8_t *p) { return le16(p)|((uint32_t)le16(p+2)<<16); }
static bool reject(Appointment *a) {
    a->latched=true;
    a->prepared=false;
    return false;
}

bool reserve(Appointment *a, Receiver *r, const Evidence *e, unsigned n,
             const uint8_t *ceiling, unsigned len, uint32_t epoch,
             unsigned status_ms, unsigned diag_ms) {
    /* The existing receiver evaluates a componentwise upper vector once
       ahead of the slot. Keep every old reservation until separately proven
       decay. Age/validity must cover the full forecast plus extinction. */
    if (a->latched || a->prepared || !r || !e || !ceiling || len!=48 ||
        (n!=3 && n!=4 && n!=6) || !r->initialized || r->latched ||
        epoch==UINT32_MAX || !epoch || epoch!=a->next || !a->session || a->session!=r->session ||
        a->count!=n || le16(ceiling+4)!=(uint16_t)epoch || status_ms>55 || diag_ms>295 ||
        !(a->active&1) || (a->active>>n) || le16(ceiling+6)!=a->active ||
        le16(ceiling+8)!=((1u<<n)-1u-a->active)) return reject(a);
    for (unsigned i=0;i<n;i++) {
        unsigned bound=le16(ceiling+10+2*i);
        if (!!bound != !!(a->active&(1u<<i)) ||
            e[i].age_us>=e[i].valid_for_us || e[i].valid_for_us-e[i].age_us<=4100u)
            return reject(a);
        a->ceiling[i]=(uint16_t)bound;
    }
    if (!inspect(r,e,n,ceiling,len,0,status_ms,diag_ms,true,false)) return reject(a);
    a->prepared=true;
    return true;
}

static uint32_t feed(uint32_t state, const uint8_t *p, unsigned n) {
    /* All inputs are multiples of four. No unaligned word dereference. */
    for (unsigned i=0;i<n;i+=4) {
        uint32_t x=state^le32(p+i);
        state=table[3][x&255u]^table[2][(x>>8)&255u]^table[1][(x>>16)&255u]^table[0][x>>24];
    }
    return state;
}

static void put16(uint8_t *p,uint16_t v) {
    p[0]=(uint8_t)v;
    p[1]=(uint8_t)(v>>8);
}
static void put32(uint8_t *p,uint32_t v) {
    put16(p,(uint16_t)v);
    put16(p+2,(uint16_t)(v>>16));
}

/* Head fixture. Bounds have already been reserved, the C function only
 * serializes a complete request and optional equality witness in memory. */
bool encode_trial(const Appointment *a,const uint16_t *requests,uint8_t p[48],uint8_t mark[12]) {
    if(!a || !requests || !p || !a->prepared || a->latched || !a->session || !a->next ||
       a->next==UINT32_MAX || (a->count!=3 && a->count!=4 && a->count!=6) ||
       (a->use_witness ? !mark : mark!=0 || a->next>=65536u)) return false;
    unsigned en=0;
    for(unsigned i=0;i<a->count;i++) {
        unsigned v=requests[i];
        if(v) {
            if(!(a->active&(1u<<i)) || v<8 || v>a->ceiling[i]) return false;
            en|=1u<<i;
        }
    }
    put32(p,a->session);
    put16(p+4,(uint16_t)a->next);
    put16(p+6,(uint16_t)en);
    put16(p+8,(uint16_t)((1u<<a->count)-1u-en));
    for(unsigned i=0;i<16;i++) put16(p+10+2*i,(i<a->count)?requests[i]:0);
    p[42]=4;
    p[43]=0;
    put32(p+44,~feed(UINT32_MAX,p,44));
    if(a->use_witness) {
        put32(mark,a->session);
        put32(mark+4,a->next);
        put32(mark+8,~feed(feed(UINT32_MAX,mark,8),p,44));
    }
    return true;
}

bool compare(Appointment *a, const EvidenceAtEdge *q, const uint8_t *p, unsigned len,
             const uint8_t *mark, unsigned mlen) {
    if (a->latched || !a->prepared || !q || !p || len!=48 ||
        !a->session || !a->next || a->next==UINT32_MAX ||
        (a->count!=3 && a->count!=4 && a->count!=6) ||
        !q->issuer || !q->supplies || !q->roster || !q->continuous || !q->capture || !q->interlocks ||
        q->session!=a->session || q->epoch!=a->next ||
        !q->ready_us || q->ready_us>500 || q->edge_us<506 || q->edge_us>514 ||
        q->age0_us<q->edge_us+67u || q->age0_us>q->edge_us+69u ||
        q->age2_us<q->edge_us+42u || q->age2_us>q->edge_us+44u || q->witness_ns>=10500 ||
        le32(p)!=q->session || le16(p+4)!=(uint16_t)q->epoch || p[42]!=4 || p[43] ||
        ~feed(UINT32_MAX,p,44)!=le32(p+44)) return reject(a);
    if(a->use_witness) {
        if(!mark || mlen!=12 || le32(mark)!=q->session || le32(mark+4)!=q->epoch ||
           ~feed(feed(UINT32_MAX,mark,8),p,44)!=le32(mark+8)) return reject(a);
    } else if(mark || mlen || q->epoch>=65536u) return reject(a);
    uint16_t enabled=le16(p+6), off=le16(p+8);
    if ((enabled|off)!=(1u<<a->count)-1u || (enabled&off) || (enabled&~a->active)) return reject(a);
    for (unsigned i=0;i<16;i++) {
        unsigned value=le16(p+10+2*i);
        if (value) {
            if (i>=a->count || !(enabled&(1u<<i)) || value<8u || value>a->ceiling[i])
                return reject(a);
        } else if (enabled&(1u<<i)) return reject(a);
    }
    a->prepared=false;
    ++a->next;
    return true;
}
