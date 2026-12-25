/* Offline diagnostics. No pin, flash, CAN transmit or actuator interface. */
#ifndef MONITOR_H
#define MONITOR_H
#include <stdint.h>
#include <stdbool.h>
enum mode { C, B, T, Z };
extern const uint8_t registers[4][4];
typedef struct {
    uint32_t serial, version;
    int32_t c_offset_uv, b_offset_uv, c_ppm, b_ppm, series_ohm, pullup_ohm;
} Calibration;
typedef struct {
    uint32_t start_us, token;
    int32_t code;
    uint16_t falling_us;
    uint8_t edges, readback[4];
    bool rail, flushed, high_before, high_after, unchanged, on_time;
} Shot;
typedef struct {
    Calibration cal[2];
    uint32_t next_us, token, last_us;
    int32_t contact_uv[2], challenge_uv[2], drop_uv[2], ntc_ohm[2];
    uint8_t slot, frames;
    bool initialized, latched;
} Monitor;
bool begin(Monitor *, const Calibration [2], const uint32_t [2], const Shot [2], bool external_zero);
bool acquire(Monitor *, const Shot [2]);
bool check_age(Monitor *, uint32_t now_us);
uint32_t crc32c(const uint8_t *, unsigned);
typedef struct {
    uint32_t serial, calibration, firmware;
    uint16_t min_mv, max_mv, max_ma;
    uint8_t slot;
} Node;
typedef struct {
    Node nodes[16];
    uint32_t session;
    uint16_t seq, old[16];
    uint8_t n;
    bool latched, initialized;
} Receiver;
bool cold(Receiver *, const Node *, const Node *, unsigned n, uint32_t session,
          uint32_t last_session, bool manual, bool proven_dead);
bool inspect(Receiver *, const uint8_t *, unsigned len, uint32_t age_us,
             uint32_t status_age_ms, uint32_t diag_age_ms, bool acknowledged, bool decayed);
unsigned authorized_w(void);
#endif
