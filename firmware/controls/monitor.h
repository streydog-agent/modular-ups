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
/* All limits are already derated for the admitted service window. */
typedef struct { uint16_t mean_ma, rms_ma, peak_ma; } Rating;
typedef struct { uint16_t ac_rms_ma, above_mean_ma; bool verified; } Ripple;
enum PowerMode { CURRENT_ONLY=1, PHYSICAL_POWER=2 };
typedef struct {
    uint32_t id;
    Rating post, boost, branch;
    enum PowerMode power_mode;
    uint32_t power_mw;
} BoardSpec;
/* Inputs to the host replay. No built-in battery, bus or scheduling limits.
   The path is uniform for all installed stations within one cold roster. */
typedef struct {
    uint16_t post_min_mv, post_max_mv, bus_min_mv, bus_max_mv;
    uint16_t loop_uohm;
    uint32_t export_mw, rise_uv, command_us, status_ms, diagnostic_ms;
} PathSpec;
enum PolicyMode { USE_QUALIFIED=1, USER_LIMIT=2 };
typedef struct {
    uint32_t serial, calibration, firmware;
    uint16_t min_mv, max_mv, max_ma;
    uint8_t slot;
    uint32_t pack_id, profile_id;
    BoardSpec board;
    PathSpec path;
    uint32_t policy_revision;
    enum PolicyMode policy;
    uint16_t programmed_ma; /* USER_LIMIT with zero means isolate this pack. */
} Node;
/* Independent local evidence for one command interval. Never populated from
   the command frame. Post-current bounds include every takeoff. */
typedef struct {
    uint32_t serial, pack_id, profile_id, session;
    uint16_t seq;
    uint32_t board_id, policy_revision, age_us, valid_for_us;
    bool verified, fresh, revoked, isolated;
    /* Continuous discharge bounds at the current temperature, SoC and age. */
    uint16_t characterized_ma, bms_ma;
    /* Conservative simultaneous post readings and sag model. */
    uint16_t post_low_mv, loaded_high_mv, current_low_ma, current_high_ma;
    uint16_t floor_mv, margin_mv, resistance_high_mohm;
    /* System evidence including temperature, waveform and protection limits. */
    uint16_t wiring_ma, thermal_ma, converter_ma, reachable_command_ma;
    uint16_t auxiliary_high_ma, tracking_ma, branch_hot_ma, efficiency_high_permille;
    uint16_t branch_floor_mv;
    Ripple post, boost, branch;
    /* Independently verified setting, readback, timely cutoff and auxiliary interruption.
       Both bounds refer to total current, for the same pack and policy revision. */
    bool pickup_proven;
    uint16_t nontrip_ma, arrest_ma;
} Evidence;
typedef struct {
    uint32_t battery_ma, system_ma, post_ma, boost_ma, command_ma;
    uint32_t branch_mean_ma, branch_mw;
    bool isolated;
} CurrentBudget;
/* Returns all zeros for missing or invalid evidence. No actuator interface. */
CurrentBudget budget(const Node *, const Evidence *);
bool valid_spec(const Node *);
bool same_board(const BoardSpec *, const BoardSpec *);
typedef struct {
    Node nodes[16];
    uint32_t session;
    uint16_t seq, old[16], old_upper[16], old_high_mv[16], old_efficiency[16], old_floor_mv[16];
    uint8_t n;
    bool latched, initialized;
} Receiver;
bool cold(Receiver *, const Node *, const Node *, unsigned n, uint32_t session,
          uint32_t last_session, bool manual, bool proven_dead);
bool inspect(Receiver *, const Evidence *, unsigned count, const uint8_t *, unsigned len, uint32_t age_us,
             uint32_t status_age_ms, uint32_t diag_age_ms, bool acknowledged, bool decayed);
unsigned authorized_w(void);
#endif
