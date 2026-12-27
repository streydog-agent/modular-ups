#ifndef SYNC_REVIEW_H
#define SYNC_REVIEW_H
#include "monitor.h"
/* Offline comparison only. No transmitter, timer, flash or drive interface. */
typedef struct {
    uint32_t serial, calibration, logic_id;
    uint16_t fb;
    uint8_t count, position;
    bool vacant;  /* Cold service identity retained, explicit zero user policy. */
} DPBinding;
typedef struct {
    DPBinding measured;
    uint32_t session;
    uint16_t seq;
    bool through_path, isolated, clock, standby, independent_veto;
    bool leg1, leg2, balance, command_calibrated;
    bool head_p40, history_intact;
    uint64_t capture_ns;  /* Time of independent common result, even for a vacancy. */
} DPProof;
typedef struct {
    Receiver rx;
    DPBinding fixed[3];
    uint64_t latest_us, issue_us, last_ns;
    uint16_t timer_compare[3];
    bool seen;
} DPReview;

bool dp_bind(DPReview *, const Node *, const Node *, const DPBinding *, unsigned n,
             uint32_t session, uint32_t last, bool manual, bool dead);
bool dp_observe(DPReview *, const DPProof *, unsigned n, uint64_t now_us, bool global_proof);
bool dp_frame(DPReview *, const DPProof *, const Evidence *, unsigned n, const uint8_t *, unsigned len,
              uint64_t issued_us, uint64_t now_us, unsigned status_ms, unsigned diag_ms,
              bool acknowledged, bool decay_measured, bool global_proof);
bool dp_nominal(uint16_t sum_ma, uint16_t *timer_compare);
#endif
