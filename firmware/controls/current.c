#include "monitor.h"

/* Host-only discharge model. A design goal supplies no current rating. */
static uint32_t smaller(uint32_t a, uint32_t b) { return a < b ? a : b; }

static bool rated(Rating r) { return r.mean_ma && r.rms_ma && r.peak_ma; }
static bool same(Rating a, Rating b) {
    return a.mean_ma==b.mean_ma && a.rms_ma==b.rms_ma && a.peak_ma==b.peak_ma;
}
bool same_board(const BoardSpec *a, const BoardSpec *b) {
    return a->id==b->id && a->power_mode==b->power_mode && a->power_mw==b->power_mw &&
           same(a->post,b->post) && same(a->boost,b->boost) && same(a->branch,b->branch);
}
bool valid_spec(const Node *n) {
    const BoardSpec *s=&n->board;
    const PathSpec *p=&n->path;
    return p->post_min_mv && p->post_min_mv<=n->min_mv && n->min_mv<=n->max_mv &&
           n->max_mv<=p->post_max_mv && p->bus_min_mv && p->bus_min_mv<=p->bus_max_mv &&
           p->loop_uohm && p->export_mw && p->rise_uv &&
           p->command_us && p->status_ms && p->diagnostic_ms &&
           s->id && rated(s->post) && rated(s->boost) && rated(s->branch) &&
           ((s->power_mode==PHYSICAL_POWER && s->power_mw) ||
            (s->power_mode==CURRENT_ONLY && !s->power_mw)) &&
           n->policy_revision && (n->policy==USER_LIMIT ||
                                  (n->policy==USE_QUALIFIED && !n->programmed_ma));
}

/* RMS(total)^2 = mean^2 + RMS(zero-mean AC)^2. All operands are whole mA.
   Binary search rounds down. Every square is at most 65535^2. */
static uint32_t allowed_mean(Rating r, Ripple wave) {
    if (!wave.verified || wave.ac_rms_ma>=r.rms_ma || wave.above_mean_ma>=r.peak_ma) return 0;
    uint32_t square = (uint32_t)r.rms_ma*r.rms_ma -
                      (uint32_t)wave.ac_rms_ma*wave.ac_rms_ma;
    uint32_t lo=0, hi=smaller(r.mean_ma, (uint32_t)r.peak_ma-wave.above_mean_ma);
    while (lo<hi) {
        uint32_t mid=(lo+hi+1u)/2u;
        if (mid*mid<=square) lo=mid;
        else hi=mid-1u;
    }
    return lo;
}

CurrentBudget budget(const Node *n, const Evidence *e) {
    CurrentBudget b = {0};
    if (!n || !e || !valid_spec(n) || !e->verified || !e->fresh || e->revoked ||
        e->age_us>=e->valid_for_us || e->policy_revision!=n->policy_revision ||
        e->board_id!=n->board.id || !n->serial || !n->pack_id || !n->profile_id || !n->max_ma ||
        n->serial!=e->serial || n->pack_id!=e->pack_id || n->profile_id!=e->profile_id ||
        !n->calibration || !n->firmware || e->current_low_ma>e->current_high_ma)
        return b;

    /* No credit for zero demand without independent proof of isolation,
       including auxiliary paths. An active roster cannot hot-swap a pack. */
    if (n->policy==USER_LIMIT && !n->programmed_ma) {
        b.isolated=e->isolated && !e->current_high_ma;
        return b;
    }
    if (e->isolated || e->post_low_mv<n->min_mv || e->post_low_mv>e->loaded_high_mv ||
        e->loaded_high_mv>n->max_mv ||
        !e->floor_mv || !e->resistance_high_mohm || !e->characterized_ma || !e->bms_ma ||
        !e->wiring_ma || !e->thermal_ma || !e->converter_ma || !e->reachable_command_ma ||
        e->branch_floor_mv<n->path.bus_min_mv || e->branch_floor_mv>n->path.bus_max_mv ||
        !e->branch_hot_ma || !e->auxiliary_high_ma || !e->tracking_ma ||
        !e->efficiency_high_permille || e->efficiency_high_permille>1000u)
        return b;

    /* A sag estimate can only tighten independently verified capability. */
    uint32_t floor = e->floor_mv < n->min_mv ? n->min_mv : e->floor_mv;
    floor += e->margin_mv;
    if (e->post_low_mv < floor) return b;
    uint32_t sag = e->current_low_ma +
        (e->post_low_mv - floor) * 1000u / e->resistance_high_mohm;
    b.battery_ma = smaller(smaller(n->max_ma, e->bms_ma), smaller(e->characterized_ma, sag));

    /* Use the verified minimum branch voltage through recovery and shutdown.
       Keep microWatts until the final division to avoid double rounding. */
    const BoardSpec *s=&n->board;
    b.branch_mean_ma=smaller(allowed_mean(s->branch,e->branch),e->branch_hot_ma);
    uint64_t max_uw=(uint64_t)b.branch_mean_ma*e->branch_floor_mv;
    if (s->power_mode==PHYSICAL_POWER && (uint64_t)s->power_mw*1000u<max_uw)
        max_uw=(uint64_t)s->power_mw*1000u;
    b.branch_mw=(uint32_t)(max_uw/1000u);
    uint64_t from_output=max_uw*1000u /
                         ((uint32_t)e->loaded_high_mv*e->efficiency_high_permille);
    uint32_t converter=smaller(allowed_mean(s->boost,e->boost),e->converter_ma);
    if (from_output<converter) converter=(uint32_t)from_output;
    uint32_t path=smaller(allowed_mean(s->post,e->post),smaller(e->wiring_ma,e->thermal_ma));
    b.system_ma=smaller(path, converter + e->auxiliary_high_ma);
    b.post_ma=smaller(b.battery_ma, b.system_ma);
    if (n->policy==USER_LIMIT) b.post_ma=smaller(b.post_ma,n->programmed_ma);
    if (e->current_high_ma > b.post_ma || b.post_ma <= e->auxiliary_high_ma) return b;
    b.boost_ma = b.post_ma - e->auxiliary_high_ma;
    if (b.boost_ma > e->tracking_ma)
        b.command_ma = smaller(b.boost_ma - e->tracking_ma, e->reachable_command_ma);
    return b;
}
