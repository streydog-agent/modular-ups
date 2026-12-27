#include "review.h"

/* TI typical 4 A/V per leg. 2950 mV nominal through 100+9+9530 ohm
   into 10k || 170k. Full scale = 23600 * 170000 / 343502 mA.
   Compare at 1/1600 TIM1 resolution rounding down. Reject unreachable demands. */
bool dp_nominal(uint16_t sum_ma, uint16_t *timer_compare) {
    uint64_t norm=(uint64_t)sum_ma*(170000u+18u*(100u+9u+9530u));
    uint64_t full=2950ull*8u*170000u;
    *timer_compare=0;
    if(norm>full) return false;
    *timer_compare=(uint16_t)(norm*1600u/full);
    return !sum_ma || *timer_compare;
}

static bool stop(DPReview *r) {
    r->rx.latched=true;
    for(unsigned i=0;i<3;i++) r->timer_compare[i]=0;
    return false;
}

bool dp_bind(DPReview *r, const Node *order, const Node *scan, const DPBinding *profiles,
             unsigned n, uint32_t session, uint32_t last, bool manual, bool dead) {
    *r=(DPReview){0};
    if((n!=1 && n!=3) || !profiles ||
       !cold(&r->rx,order,scan,n,session,last,manual,dead)) return stop(r);
    unsigned occupied=0;
    for(unsigned i=0;i<n;i++) {
        DPBinding b=profiles[i];
        bool vacancy=scan[i].policy==USER_LIMIT && scan[i].programmed_ma==0;
        if(vacancy!=b.vacant || b.serial!=scan[i].serial || b.calibration!=scan[i].calibration ||
           b.count!=n || b.position!=i+1 || !b.logic_id || b.fb<251 || b.fb>262)
            return stop(r);
        r->fixed[i]=b;
        if(!vacancy) occupied++;
    }
    return occupied || stop(r);
}

bool dp_observe(DPReview *r, const DPProof *q, unsigned n, uint64_t now_us, bool global_proof) {
    if(!global_proof || !q || !r->rx.initialized || r->rx.latched || n!=r->rx.n ||
       (n!=1 && n!=3) || now_us<r->latest_us ||
       !r->seen || now_us-r->issue_us>=3000u) return stop(r);
    if(now_us>UINT64_MAX/1000u || q[0].capture_ns<=r->last_ns ||
       q[0].capture_ns>now_us*1000u || now_us*1000u-q[0].capture_ns>=10500u)
        return stop(r);
    for(unsigned i=0;i<n;i++) {
        DPBinding b=r->fixed[i], x=q[i].measured;
        if(x.serial!=b.serial || x.calibration!=b.calibration || x.logic_id!=b.logic_id ||
           x.fb!=b.fb || x.count!=b.count || x.position!=b.position || x.vacant!=b.vacant ||
           !q[i].head_p40 || !q[i].history_intact || q[i].capture_ns!=q[0].capture_ns ||
           !q[i].through_path || !q[i].independent_veto || q[i].session!=r->rx.session ||
           q[i].seq!=r->rx.seq) return stop(r);
        if(b.vacant) {
            if(!q[i].isolated || !q[i].standby || q[i].leg1 || q[i].leg2) return stop(r);
        } else if(q[i].isolated || !q[i].clock || !q[i].command_calibrated ||
                  !q[i].balance || !q[i].leg1 || !q[i].leg2 || q[i].standby)
            return stop(r);
    }
    r->last_ns=q[0].capture_ns;
    r->latest_us=now_us;
    return true;
}

/* Compare an already-observed conversion interval. This cannot bootstrap one.
   Reserve the previous current until independent measured decay. No age
   credit is granted for local receipt when the issue timestamp is unknown. */
bool dp_frame(DPReview *r, const DPProof *q, const Evidence *samples, unsigned n,
              const uint8_t *frame, unsigned len, uint64_t issued_us, uint64_t now_us,
              unsigned status_ms, unsigned diag_ms, bool acknowledged,
              bool decay_measured, bool global_proof) {
    DPReview next=*r;
    next.issue_us=issued_us;
    next.seen=true;
    if(issued_us>now_us || now_us-issued_us>=3000u ||
       (r->seen && (issued_us<=r->issue_us || now_us-r->issue_us>=3000u)) ||
       !inspect(&next.rx,samples,n,frame,len,(uint32_t)(now_us-issued_us),
                status_ms,diag_ms,acknowledged,decay_measured) ||
       !dp_observe(&next,q,n,now_us,global_proof)) return stop(r);
    for(unsigned i=0;i<n;i++) {
        uint16_t request=(uint16_t)(frame[10+2*i] | ((unsigned)frame[11+2*i]<<8));
        if(!dp_nominal(request,&next.timer_compare[i])) return stop(r);
    }
    *r=next;
    return true;
}
