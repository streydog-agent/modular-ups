/* #78 S4. Diagnostic candidate. No authorization to program or operate.
 * One call per millisecond. The independent comparator, reset and one-shots
 * drive the final hardware clear and enables. A level cannot be a fresh edge. */
#ifndef TAP_SEQUENCE_H
#define TAP_SEQUENCE_H
#include <stdbool.h>
#include <stdint.h>

typedef enum { NO_KEY, H_HEAD, H_REMOTE, L_REMOTE } profile;
typedef enum { INIT, REST, TEST, RETURN, ISSUE, VERIFY, WAIT, STROKE,
               COLD, RELEASE, RUN, LOCK } mode;
typedef struct {
    profile key;
    bool arm, press, hp, hn, post, live, zero;
    bool post_dead, post_live;
    uint16_t cell_mv;
    int16_t total_ma, cold_ma;
} sample;
typedef struct {
    mode state;
    profile key;
    uint16_t age, stable, absent, expires;
    int32_t sum_a, sum_c;
    int16_t a0, c0, post_ma, branch_ma;
    bool arm_edge, fire_edge, pilot, seen_live;
    uint8_t phase, phase_ticks, lock_age;
    bool locked, lost_live;
} guard;

void step(guard *g, sample s);
void frame(uint8_t packet[7], const guard *g, uint8_t index);
bool receive(const uint8_t packet[7], uint8_t expected, profile key, mode state);
/* Separate head supervisor contract. Losing a proof after acceptance latches
 * refusal. power_allowed() must also be evaluated between received frames. */
typedef struct {
    profile key;
    mode state;
    uint8_t next, count, age_ms;
    bool failed, lock_seen;
} monitor;
typedef struct {
    bool stop_a_ok, stop_b_ok, post_ok, held_proved, lock_cold, run_valid;
} evidence;
bool observe(monitor *m, const uint8_t p[7], evidence e);
bool power_allowed(monitor *m, evidence e, uint8_t elapsed_ms);
#endif
