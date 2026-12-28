#include "round.h"
#include "crc_table.h"

/* All reads are little endian and independent of struct packing. */
static uint16_t u16(const uint8_t *p) {
    return p[0] | ((uint16_t)p[1]<<8);
}
static uint32_t u32(const uint8_t *p) {
    return u16(p) | ((uint32_t)u16(p+2)<<16);
}
static uint32_t crc(unsigned id, const uint8_t *p, unsigned size) {
    uint32_t r=UINT32_MAX;
    for (unsigned j=0;j<2;j++,id>>=8) r=(r>>8)^table[0][(id^r)&255u];
    while (size--) r=(r>>8)^table[0][(*p++^r)&255u];
    return ~r;
}
static bool envelope(const Round *r, unsigned id, const uint8_t *p, unsigned size) {
    return p && r->session && r->epoch && r->epoch<UINT32_MAX &&
        (r->n==3 || r->n==4) && r->self && r->self<=r->n &&
        r->leader && r->leader<=r->n &&
        u32(p)==(uint32_t)r->session && u32(p+4)==r->session>>32 &&
        u32(p+8)==r->epoch && u32(p+size-4)==crc(id,p,size-4);
}

bool stop(Round *r) {
    r->phase=STOPPED;
    for (unsigned i=0;i<CHANNELS;i++) r->pending[i]=0;
    return false;
}

/* Called only after the previous boundary. A remote handoff is a single
 * cold-prescribed event after independent tracking and no-load confirmation.
 * remaining_us is the local guard to the next slot, never a new lease. */
bool rollover(Round *r, unsigned remaining_us, unsigned measured_ticks, bool handoff) {
    if (r->phase!=ACTED || !r->self || r->self>r->n || r->n>CHANNELS ||
        r->epoch>=UINT32_MAX-1 || remaining_us<10 || remaining_us>350 ||
        measured_ticks!=r->pending[r->self-1] || (handoff && !r->origin))
        return stop(r);
    for (unsigned i=0;i<CHANNELS;i++) r->prior[i]=r->pending[i];
    r->epoch++;
    r->transfer=handoff;
    if (handoff) {
        r->origin=0;
        r->age=123;
    }
    r->phase=IDLE;
    return true;
}

bool observe(Round *r, const uint8_t *p, unsigned len, unsigned arrival) {
    /* The cold prescription selects pilot telemetry or the inverter. Each
     * receiver also needs a trusted acquisition timestamp and independent veto. */
    if (r->phase!=IDLE || !r->pilot || r->pilot>r->n ||
        (r->origin && r->origin!=r->pilot) || arrival>91 || len!=24 ||
        !envelope(r,OBS+r->origin,p,len) || p[12]!=r->age ||
        r->age!=(r->origin ? 68u : 123u) || u16(p+13)==UINT16_MAX ||
        p[19]!=(r->origin ? 0x1f : 0x5f) ||
        (u16(p+15)==0x8000)!=!!r->origin || (u16(p+17)==0x8000)!=!!r->origin)
        return stop(r);
    r->observation=u32(p+20);
    r->phase=OBSERVED;
    return true;
}

/* Non-leaders wait for the whole vector. The leader checks its local copy
 * through the same code. No previous protocol encoding can select a duty. */
bool offer(Round *r, const uint8_t *p, unsigned len, unsigned arrival) {
    if (r->phase!=OBSERVED || arrival<220 || arrival>327 || len!=32 ||
        !envelope(r,OFFER,p,len) || u32(p+12)!=(r->roster^r->observation) ||
        p[24]!=r->n || p[25]!=r->origin || u16(p+26)!=r->age || r->age>125)
        return stop(r);
    unsigned rising=0;
    bool decreased=false;
    for (unsigned i=0;i<CHANNELS;i++) {
        unsigned q=u16(p+16+2*i);
        if (q>(r->n==4 ? 400u : DRY_CAP) || q>r->ceiling[i] ||
            (r->origin && (q>160 || (q && i+1!=r->pilot))) ||
            (r->transfer && q>r->prior[i]) || q>(unsigned)r->prior[i]+STEP ||
            (q && i>=r->n)) return stop(r);
        if (q>r->prior[i]) {
            if (rising) return stop(r);
            rising=i+1;
        } else if (q<r->prior[i]) {
            decreased=true;
        }
        r->pending[i]=q;
    }
    /* Serialize upward changes. Never couple an increase to an assumed
     * decrease elsewhere. Hardware must still catch a member dropping. */
    if (rising && decreased) return stop(r);
    r->actor=rising ? rising : r->leader; /* audit no-rise rounds at leader */
    r->tag=u32(p+28);
    r->ready=r->stored=r->seen=0;
    r->phase=PREPARED;
    return true;
}

static unsigned extra(const Round *r) { return r->n==4 ? 100 : 0; }
static unsigned peers(const Round *r, unsigned observer) {
    return ((1u<<r->n)-1u) ^ (1u<<(observer-1));
}

bool echo(Round *r, unsigned kind, unsigned sender, const uint8_t *p,
          unsigned len, unsigned arrival) {
    unsigned observer=kind==SEEN ? r->actor : r->leader;
    if (r->self!=observer || !sender || sender>r->n || sender==observer ||
        (kind!=READY && kind!=STORED && kind!=SEEN) ||
        len!=(kind==READY?24u:20u) || !envelope(r,kind+sender,p,len) ||
        u32(p+12)!=r->tag) return stop(r);
    unsigned i=sender-1, mask=1u<<i;
    unsigned start=kind==READY ? 375 : kind==STORED ? 730+extra(r) : 1050+2*extra(r);
    start+=100*(i-(sender>observer));
    unsigned *set=kind==READY ? &r->ready : kind==STORED ? &r->stored : &r->seen;
    unsigned phase=kind==READY ? PREPARED : kind==STORED ? ARMED : TESTED;
    if (r->phase!=phase || (*set&mask) || arrival<start ||
        arrival>start+(kind==READY ? 91 : 83)) return stop(r);
    if (kind==READY && (u16(p+16)<r->pending[i] || u16(p+18)!=0x005f))
        return stop(r);
    *set|=mask;
    return true;
}

bool commit(Round *r, const uint8_t *p, unsigned len, unsigned arrival) {
    if (r->phase!=PREPARED || len!=20 || arrival<605+extra(r) ||
        arrival>688+extra(r) || !envelope(r,COMMIT,p,len) || u32(p+12)!=r->tag ||
        (r->self==r->leader && r->ready!=peers(r,r->leader))) return stop(r);
    r->phase=ARMED;
    return true;
}

bool pulse(Round *r, unsigned a, unsigned b, unsigned now, bool valid) {
    unsigned slot=1015+2*extra(r);
    if (!valid || r->phase!=ARMED || now<slot-2 || now>slot+2 ||
        a!=10 || b!=12 ||
        (r->self==r->leader && r->stored!=peers(r,r->leader)))
        return stop(r);
    r->phase=TESTED;
    return true;
}

bool compare(Round *r, unsigned now) {
    unsigned slot=1360+3*extra(r);
    /* Consume exactly once. There is no further command frame or wire pulse
     * to receive. Only the sole proposed rising member can use the ballots. */
    if (r->phase!=TESTED || !r->self || r->self>r->n || r->n>CHANNELS || now<slot-2 || now>slot+2 ||
        !r->actor || r->actor>r->n ||
        (r->self==r->actor && r->seen!=peers(r,r->actor)) ||
        (r->pending[r->self-1]>r->prior[r->self-1] && r->self!=r->actor) ||
        r->age+now+10>slot+137) return stop(r);
    r->phase=ACTED;
    return true;
}
