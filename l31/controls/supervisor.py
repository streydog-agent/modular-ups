"""Pure offline review of decoded evidence records. No I/O or actuators."""
from dataclasses import dataclass, replace
from enum import Enum
from math import isfinite


class Kit(Enum):
    COMPACT = "Battery_L31"
    UPGRADE = "Upgrade_L31"
    FIXTURE = "Instrument_L31"


class Basis(Enum):
    AS_DRAWN = "as drawn"
    HYPOTHESIS = "synthetic proofs only"


@dataclass(frozen=True)
class State:
    kit: Kit
    basis: Basis = Basis.AS_DRAWN
    phase: str = "LOCKED"
    first_fault: str = ""
    attempt: int = 0
    session: int = 0
    seen_edge: bool = False
    elapsed_ms: int = 0
    last_absent_ms: int = 0


@dataclass(frozen=True)
class Evidence:
    # A positive token is an independently qualified, fresh proof, never a command.
    proofs: frozenset[str] = frozenset()
    code: str = ""
    blank: bool | None = None
    pod: bool | None = None
    session: int = 0
    cap_mf: float | None = None
    leakage_ma: float | None = None
    elapsed_ms: int | None = None
    stable_ms: int | None = None
    pulse_age_ms: int | None = None
    status_age_ms: int | None = None
    upstream_ac: bool | None = None
    contact_ms: int | None = None
    current_ma: float | None = None   # worst absolute plus error, both poles and starter
    hold_ms: int | None = None
    local_v: float | None = None     # max absolute plus error, all local reservoirs


def names(line):
    return frozenset(line.split())


COMMON = names("AUX12_all P3 P4 no_alternate_return valid_clocks fresh diagnostics "
               "guarded dry dock_locked cap_code head_code head_key grip_key "
               "service_key_captive roster_order wear_ok polarity continuity "
               "thermal_all no_backfeed watchdogs starter_inhibited FX_clear")
STOP = names("stop_A stop_B STOP_N bias_A bias_B health_A health_B no_active_trip")
OPEN_AC = names("AC1_open AC2_open downstream_dead")
OPEN_DC = names("J401_off INV_MAIN_open INV_PRE_open cutout_open remote_off")
OFF = names("gates_inhibited U401_off Q_ISO_off main_open pre_open K_OUT_open "
            "force_pos_open force_neg_open K_SEN_all_open K_START_pos_open "
            "K_START_neg_open bias_off no_weld no_stimuli")
DEAD = names("all_sources_isolated case_test both_sides_all_opens independent_test "
             "branches_dead AUX_storage_dead all_tees_dead head_dead no_rebound "
             "LV_IN_dead LV_FAST_dead LEG_H_dead HV_LOCAL_dead dumps_restored")
MODEL = names("J405_isolated J405_fuses monitor_ready seat_A seat_B J404_model "
              "J404_assembly 120V_key limiter_valid setting_echo W_VA_peak "
              "independent_protection ordered_budget reserve voltage_recovery")
ACTIVE = names("RUN_A RUN_B hard_A hard_B command_fresh status_fresh diag_fresh "
               "clamp_both PATH_OK Q_ISO_OK K_OUT_OK port_locked source_healthy "
               "frames_valid DUMP_PROOF_open local_bleeds_open")
BUS = names("main_closed pre_open all_tees_agree AUX_normal_all starter_zero "
            "K_START_pos_open K_START_neg_open")
INV = names("INV_MAIN_closed INV_PRE_open cutout_closed telemetry_model "
            "telemetry_running no_alarm waveform_monitor")
COLD_PHASES = {"LOCKED", "EMPTY", "COLD", "READY"}
ENERGY = {"PRECHARGE", "BUS", "INV_PRE", "PROVE", "PROVEN", "CLOSING", "RUN"}
LINE = {"PROVE", "PROVEN", "CLOSING", "RUN"}
RECOVERY = {"ISOLATING", "DISCHARGE", "TRIPPED"}

# A row is a record at a boundary. RESET, ARM and LOCAL_RESET are distinct events.
ROUTES = {
    ("LOCKED", "EMPTY_PROOF"): ("EMPTY", names("empty cover_locked")),
    ("EMPTY", "COLD_RECHECK"): ("LOCKED", names("roster_invalidated")),
    ("LOCKED", "COLD_PROOF"): ("COLD", names("battery_present new_order J406_head_dead")),
    ("COLD", "RESET"): ("READY", names("reset_edge stopped_challenge end_challenge "
                                      "health_challenge fixture_excluded")),
    ("READY", "ARM"): ("PRECHARGE", names("arm_edge single_source discharge_recheck "
                                          "bank_bleeds_open local_bleeds_open "
                                          "DUMP_PROOF_open barrier_proved")),
    ("PRECHARGE", "TAIL"): ("BUS", names("K_PRE_feedback residual_with_error "
                                         "direction slope energy convergence")),
    ("BUS", "DC_CHECK"): ("INV_PRE", names("J401_off_proved fresh_limit_check")),
    ("INV_PRE", "DC_READY"): ("PROVE", names("INV_PRE_feedback INV_residual "
                                             "INV_current INV_timeout_ok INV_voltage")),
    ("PROVE", "WAIT"): ("PROVE", names("startup_monitored")),
    ("PROVE", "AC_STABLE"): ("PROVEN", names("waveform_in_window")),
    ("PROVEN", "LOCAL_RESET"): ("CLOSING", names("local_edge no_voltage_release_A "
                                                 "no_voltage_release_B")),
    ("CLOSING", "CLOSED"): ("RUN", names("AC1_closed AC2_closed time_qualified")),
    ("RUN", "SAMPLE"): ("RUN", names("AC1_closed AC2_closed")),
    ("ISOLATING", "DECAY"): ("DISCHARGE", names("gates_inhibited correct_decay "
                                                 "local_draw_off starter_zero "
                                                 "before_separation both_poles")),
    ("DISCHARGE", "DEAD"): ("LOCKED", names("after_separation both_poles "
                                             "contact_deadline_ok")),
}
for phase in ENERGY:
    ROUTES[phase, "STOP"] = ("ISOLATING", frozenset())
ROUTES["TRIPPED", "INSPECT"] = ("ISOLATING", names("fault_cleared inspected"))


def required(state, event):
    p = state.phase
    need = COMMON | STOP | ROUTES[p, event][1]
    if p in COLD_PHASES or p == "DISCHARGE":
        need |= OFF | OPEN_AC | OPEN_DC | DEAD
        need |= names("bank_bleeds_open") if event == "ARM" else names("NC_bleeds_closed")
        # At ARM, recheck zero voltage after bleeds change state.
        if event == "ARM":
            need -= {"dumps_restored"}
        count = 20 if state.kit == Kit.UPGRADE else 6
        need |= {f"can_{i+1}_dead" for i in range(count)}
        if state.kit == Kit.UPGRADE:
            need |= names("pod_dead J406_head_dead J406_pod_dead pod_no_rebound")
    if p in {"COLD", "READY"} | ENERGY:
        need |= MODEL | {"battery_present"}
    if event == "ARM" or p in ENERGY:
        count = 20 if state.kit == Kit.UPGRADE else 6
        need |= {f"bleed_{i+1}_open" for i in range(count)}
        need |= {f"{node}_bleed_open" for node in ("LV_IN","LV_FAST","LEG_H","HV_LOCAL")}
    if event == "COLD_PROOF":
        need |= names("K3501_open")
    if p == "RUN":
        need |= names("AC1_closed AC2_closed")
    if p in ENERGY:
        need |= ACTIVE | names("bank_bleeds_open")
    if p in ENERGY - {"PRECHARGE"}:
        need |= BUS
    if p in {"PRECHARGE", "BUS"}:
        need |= OPEN_DC
    if p == "INV_PRE":
        need |= names("remote_off INV_MAIN_open cutout_closed")
    if p in LINE:
        need |= INV
    if p in ENERGY - {"CLOSING", "RUN"} or p in {"ISOLATING", "TRIPPED"}:
        need |= OPEN_AC
    if p in {"ISOLATING", "TRIPPED"}:
        need |= OPEN_DC | names("isolation_supervised")
    if state.kit == Kit.UPGRADE:
        need |= names("pod_key pod_fuse head_fuse S3601")
        if p in {"COLD", "READY"} | ENERGY | RECOVERY:
            need |= names("K3501_locked pod_captive")
    else:
        need |= names("blank_key K3501_open")
    return need


def within(value, low, high):
    return type(value) in (int, float) and isfinite(value) and low <= value <= high


def reject(state, event, x):
    p = state.phase
    if state.kit == Kit.FIXTURE:
        return "FX01 lockout"
    if state.basis != Basis.HYPOTHESIS:
        return "DNP and qualification hold"
    if (p, event) not in ROUTES:
        return "invalid transition"
    if state.kit not in (Kit.COMPACT, Kit.UPGRADE):
        return "unknown kit"
    upgrade = state.kit == Kit.UPGRADE
    if x.code != state.kit.value or x.blank is not (not upgrade) or x.pod is not upgrade:
        return "ID / blank / pod disagreement"
    missing = required(state, event) - x.proofs
    if missing:
        return "missing " + ", ".join(sorted(missing))
    for a, b in (("AC1_open", "AC1_closed"), ("AC2_open", "AC2_closed"),
                 ("NC_bleeds_closed", "bank_bleeds_open"), ("K3501_locked", "K3501_open"),
                 ("INV_MAIN_open", "INV_MAIN_closed"), ("main_open", "main_closed"),
                 ("cutout_open", "cutout_closed"), ("empty", "battery_present")):
        if {a, b} <= x.proofs:
            return "conflicting proof"
    if p not in LINE and x.upstream_ac is not False:
        return "unexpected or unknown AC"
    if p in COLD_PHASES | {"DISCHARGE"}:
        if not within(x.local_v, 0, 0.5) or x.local_v >= 0.5:
            return "local voltage"
    if p in {"COLD", "READY"} | ENERGY:
        lo, hi = (120, 160) if upgrade else (32, 50)
        if not within(x.cap_mf, lo, hi) or not within(x.leakage_ma, 0, 1):
            return "bank window"
    if p in {"COLD", "READY"} | ENERGY and type(x.session) is not int:
        return "invalid session"
    if event == "COLD_PROOF":
        if type(x.session) is not int or x.session <= state.session:
            return "session reuse"
    elif p in {"COLD", "READY"} | ENERGY and x.session != state.session:
        return "session change"
    if event == "TAIL" and not (within(x.elapsed_ms, 100, 32000)
                                 and within(x.hold_ms, 100, x.elapsed_ms)):
        return "tail timing"
    if p in LINE:
        if not within(x.status_age_ms, 0, 599):
            return "status timeout"
        if p == "PROVE":
            if not within(x.elapsed_ms, state.elapsed_ms, 10000):
                return "startup timing"
            if event == "WAIT" and x.elapsed_ms in (10000, state.elapsed_ms):
                return "startup timeout"
            if event == "AC_STABLE" and not within(x.stable_ms, 1000, x.elapsed_ms - state.last_absent_ms):
                return "unstable AC"
        if x.upstream_ac is not True:
            if (x.upstream_ac is not False or event != "WAIT" or state.seen_edge
                    or "waveform_in_window" in x.proofs):
                return "AC loss"
        elif not within(x.pulse_age_ms, 0, 39) or "waveform_in_window" not in x.proofs:
            return "pulse timeout or invalid waveform"
    if p in {"ISOLATING", "DISCHARGE"}:
        if not (within(x.current_ma, 0, 10) and within(x.hold_ms, 200, 60000)):
            return "current or dwell"
        if p == "DISCHARGE" and not (within(x.contact_ms, 0, 100)
                                     and within(x.elapsed_ms, x.hold_ms, 60000)):
            return "isolation or bleed timeout"
    return ""


def advance(state, event, evidence):
    """One decoded boundary observation. A rejection never advances an attempt."""
    why = reject(state, event, evidence)
    if why:
        return replace(state, phase="TRIPPED", first_fault=state.first_fault or why), why
    phase = ROUTES[state.phase, event][0]
    last_absent = state.last_absent_ms if event == "WAIT" else 0
    if event == "WAIT" and evidence.upstream_ac is False:
        last_absent = evidence.elapsed_ms
    return replace(state, phase=phase, last_absent_ms=last_absent,
                   first_fault="" if event == "RESET" else state.first_fault,
                   session=evidence.session if event == "COLD_PROOF" else state.session,
                   attempt=state.attempt + (event == "ARM"),
                   seen_edge=phase == "PROVE" and (state.seen_edge or evidence.upstream_ac),
                   elapsed_ms=evidence.elapsed_ms if event == "WAIT" else 0), ""
