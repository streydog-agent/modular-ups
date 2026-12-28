#ifndef UPS_DRY_ROUND_H
#define UPS_DRY_ROUND_H
#include <stdint.h>
#include <stdbool.h>

/* Memory-only B5 fixture. No pin, timer, bus, flash or actuator operations.
 * The host supplies independent time, commissioned identity and actual health.
 * Slot IDs are one-based commissioned IDs. 0 is the inverter. */
enum Kind { OBS=0x20, OFFER=0x40, COMMIT=0x50, READY=0x100, STORED=0x120,
            SEEN=0x140, REPORT=0x180 };
enum Phase { IDLE, OBSERVED, PREPARED, ARMED, TESTED, ACTED, STOPPED };
enum { CHANNELS=4, DUTY_DENOM=1600, DRY_CAP=640, STEP=16 };

typedef struct {
    uint64_t session;
    uint32_t epoch, roster, tag, observation;
    uint16_t prior[CHANNELS], pending[CHANNELS], ceiling[CHANNELS];
    unsigned n, self, leader, pilot, origin, age;
    bool transfer;
    unsigned phase, ready, stored, seen, actor;
} Round;

bool rollover(Round *r, unsigned remaining_us, unsigned measured_ticks, bool handoff);
bool observe(Round *r, const uint8_t *p, unsigned len, unsigned arrival);
bool offer(Round *r, const uint8_t *p, unsigned len, unsigned arrival);
bool echo(Round *r, unsigned kind, unsigned sender, const uint8_t *p,
          unsigned len, unsigned arrival);
bool commit(Round *r, const uint8_t *p, unsigned len, unsigned arrival);
bool pulse(Round *r, unsigned a, unsigned b, unsigned now, bool valid);
bool compare(Round *r, unsigned now);
bool stop(Round *r);
#endif
