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
static bool same_path(const PathSpec *a, const PathSpec *b) {
    return a->post_min_mv==b->post_min_mv && a->post_max_mv==b->post_max_mv &&
           a->bus_min_mv==b->bus_min_mv && a->bus_max_mv==b->bus_max_mv &&
           a->loop_uohm==b->loop_uohm && a->export_mw==b->export_mw &&
           a->rise_uv==b->rise_uv && a->command_us==b->command_us &&
           a->status_ms==b->status_ms && a->diagnostic_ms==b->diagnostic_ms;
}
static bool reject(Receiver *r) { r->latched=true; return false; }
bool cold(Receiver *r, const Node *order, const Node *scan, unsigned n, uint32_t session,
          uint32_t last_session, bool manual, bool proven_dead) {
    *r=(Receiver){0};
    if (!order || !scan || !n || n>16 || !manual || !proven_dead || session<=last_session) return reject(r);
    for (unsigned i=0;i<n;i++) {
        Node x=scan[i], y=order[i];
        if (!x.serial || !x.calibration || !x.firmware || x.serial!=y.serial ||
            x.firmware!=y.firmware || x.calibration!=y.calibration ||
            x.slot!=(i*(n==14?5:1))%n || x.slot!=y.slot ||
            !same_path(&x.path,&y.path) || !same_path(&x.path,&order[0].path) ||
            !x.pack_id || !x.profile_id || x.pack_id!=y.pack_id || x.profile_id!=y.profile_id ||
            !valid_spec(&x) || !same_board(&x.board,&y.board) ||
            x.policy!=y.policy || x.policy_revision!=y.policy_revision ||
            x.programmed_ma!=y.programmed_ma || !x.max_ma || x.max_ma!=y.max_ma ||
            x.min_mv!=y.min_mv || x.max_mv!=y.max_mv) return reject(r);
        for (unsigned j=0;j<i;j++) if (scan[j].serial==x.serial || scan[j].pack_id==x.pack_id) return reject(r);
        r->nodes[i]=x;
    }
    r->n=(uint8_t)n; r->session=session; r->initialized=true;
    return true;
}
bool inspect(Receiver *r, const Evidence *samples, unsigned count, const uint8_t *p, unsigned len, uint32_t age_us,
             uint32_t status_age_ms, uint32_t diag_age_ms, bool acknowledged, bool decayed) {
    const PathSpec *path=&r->nodes[0].path;
    if (!r->initialized || r->latched || !samples || count!=r->n || !p || len!=48 || age_us>=path->command_us ||
        status_age_ms>=path->status_ms || diag_age_ms>=path->diagnostic_ms || !acknowledged ||
        read32(p)!=r->session || read16(p+4)!=(uint16_t)(r->seq+1u) ||
        p[42]!=4 || p[43] || crc32c(p,44)!=read32(p+44)) return reject(r);
    unsigned en=read16(p+6), off=read16(p+8);
    if ((en|off)>>r->n) return reject(r);
    uint16_t pending[16]={0}, upper[16]={0}, volts[16]={0}, eta[16]={0}, floor_mv[16]={0};
    uint64_t sum_uw=0;
    uint64_t drop=0;   /* Sum of µW × µΩ. Divide by minimum bus µV to obtain µV.
                          At most 17 loops × 16 sources × 65535² µW × 65535 µΩ fits uint64_t. */
    for (int i=15;i>=0;i--) {
        unsigned a=read16(p+10+2*i), mask=1u<<i;
        if (a && (i>=r->n || !(en&mask) || (off&mask))) return reject(r);
        if (i>=r->n) continue;
        Node node=r->nodes[i];
        const Evidence *e=&samples[i];
        if (e->session!=r->session || e->seq!=read16(p+4)) return reject(r);
        CurrentBudget b=budget(&node,e);
        if (b.isolated) {
            if ((en&mask) || r->old_upper[i] || r->old[i]) return reject(r);
            drop+=sum_uw*path->loop_uohm; /* Downstream power still traverses this tee. */
            continue;
        }
        /* A narrower interval can release the old voltage reservation only
           after decay. Never let history mask invalid evidence in this frame. */
        if (!b.command_ma) return reject(r);
        Evidence held=*e;
        if (r->old_high_mv[i]>held.loaded_high_mv) held.loaded_high_mv=r->old_high_mv[i];
        if (r->old_efficiency[i]>held.efficiency_high_permille)
            held.efficiency_high_permille=r->old_efficiency[i];
        if (r->old_floor_mv[i] && r->old_floor_mv[i]<held.branch_floor_mv)
            held.branch_floor_mv=r->old_floor_mv[i];
        b=budget(&node,&held);
        if (!b.command_ma || a>b.command_ma || r->old[i]>b.command_ma) return reject(r);
        /* Retain the larger current including its original tracking uncertainty
           until acknowledged decay. A tighter limit can revoke an old command. */
        unsigned next=a ? a+e->tracking_ma : 0;
        unsigned peak=a>r->old[i]?a:r->old[i];
        unsigned hi=peak ? peak+e->tracking_ma : 0;
        if (r->old_upper[i]>hi) hi=r->old_upper[i];
        if (hi>b.boost_ma) return reject(r);
        /* The local pack trip must contain the pack limit even on a stuck
           command. Board and branch trips have separate independent proofs. */
        uint32_t pack=b.battery_ma;
        if (node.policy==USER_LIMIT && node.programmed_ma<pack) pack=node.programmed_ma;
        if (!e->pickup_proven || !e->nontrip_ma || e->nontrip_ma>e->arrest_ma ||
            e->arrest_ma>pack || e->current_high_ma>e->nontrip_ma ||
            hi+e->auxiliary_high_ma>e->nontrip_ma) return reject(r);
        upper[i]=(uint16_t)(decayed?next:hi);
        volts[i]=upper[i] ? (decayed?e->loaded_high_mv:held.loaded_high_mv) : 0;
        eta[i]=upper[i] ? (decayed?e->efficiency_high_permille:held.efficiency_high_permille) : 0;
        floor_mv[i]=upper[i] ? (decayed?e->branch_floor_mv:held.branch_floor_mv) : 0;
        /* Round contributions up. Worst 16-station sum exceeds 32 bits. */
        uint64_t uw=((uint64_t)hi*held.loaded_high_mv*held.efficiency_high_permille+999u)/1000u;
        sum_uw+=uw;
        drop+=(uint64_t)sum_uw*path->loop_uohm;
        pending[i]=(uint16_t)(decayed?a:peak);
    }
    drop+=(uint64_t)sum_uw*path->loop_uohm; /* head */
    if (sum_uw>(uint64_t)path->export_mw*1000u ||
        drop>(uint64_t)path->rise_uv*path->bus_min_mv*1000u) return reject(r);
    for (unsigned i=0;i<16;i++) {
        r->old[i]=pending[i];
        r->old_upper[i]=upper[i];
        r->old_high_mv[i]=volts[i];
        r->old_efficiency[i]=eta[i];
        r->old_floor_mv[i]=floor_mv[i];
    }
    r->seq=read16(p+4);
    return true;
}
