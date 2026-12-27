#ifndef FD_TRIAL_H
#define FD_TRIAL_H
#include "monitor.h"

/* Offline comparison only. The extension attests time/equality of an
 * unchanged 48-byte command. Neither packet can grant physical authority. */
typedef struct {
    uint32_t session, next;
    uint16_t ceiling[6], active;
    uint8_t count;
    bool prepared, latched, use_witness;
} Appointment;

typedef struct {
    uint32_t session, epoch;
    unsigned ready_us, edge_us, age0_us, age2_us, witness_ns;
    bool issuer, supplies, roster, continuous, capture, interlocks;
} EvidenceAtEdge;

bool reserve(Appointment *, Receiver *, const Evidence *, unsigned count,
             const uint8_t *ceiling, unsigned length, uint32_t epoch,
             unsigned status_ms, unsigned diag_ms);
bool compare(Appointment *, const EvidenceAtEdge *, const uint8_t *command,
             unsigned length, const uint8_t *stamp, unsigned stamp_length);
bool encode_trial(const Appointment *, const uint16_t *requests,
                  uint8_t command[48], uint8_t stamp[12]);
#endif
