/* #78 S3. Diagnostic candidate. No authorization to program or operate.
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
} guard;

void step(guard *g, sample s);
void frame(uint8_t packet[7], const guard *g, uint8_t index);
bool receive(const uint8_t packet[7], uint8_t expected, profile key, mode state);
#endif
