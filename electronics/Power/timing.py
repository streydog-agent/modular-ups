"""Final hardware contact gates and non-retriggerable time limits.
Order is by physical package. A logic4 entry is (A, B, Y).
Logic3 entries are (A, B, C, Y). DFFs are (clear_n, D, clock, Q, Q_n).
"""
from parts import *


def permission():
    sheet("Permission", "Direct veto  /  staged contact commands",
          "Contact authorization precedes gate-bias proof.  A physical cold wake is mandatory.  U401 fault and PROT voltage qualify later stages.",
          "3V3  /  PGND")
    group("01    Requests from Control", "All received requests default low.",
          "K501 and K502 requests appear on Coils.", "Reject a request asserted before wake.")
    for n in (7830, 7831, 7832, 7833, 7835, 7836):
        port(n)
        r(8100 + n - 7800, "10k", ports[f"J{n}"]["Net"], G)
    group("02    Unconditional veto", "5 V inputs only at tolerant LVC pins.",
          "Both main poles depend on common proofs.", "No software-only actuator enables.")
    logic3(8140, [
        ("ISO_POST_OK", "WAKE_PROVED", "LEG_OK", "RAW_ARM"),
        ("RAW_ARM", "PRE_COOL", "CONTACT_ARM", "CONTACT_OK"),
        ("CONTACT_OK", "TIMERS_OK", "FRONT_REQ", "FRONT_CMD"),
    ])
    logic4(8141, "08", [
        ("CONTACT_OK", "FRONT_CMD", "P_DRIVE"),
        ("CONTACT_OK", "FRONT_CMD", "N_DRIVE"),
        ("CONTACT_OK", "FRONT_CMD", "EN_FRONT"),
        ("FRONT_CMD", "FRONT_OK", "FRONT_LIVE"),
    ])
    group("03    Front qualified", "21.79 V PROT comparison is a live screen.",
          "LM74930 FLT and timeout sink the same node.", "Check startup and low-supply behavior.")
    divider(8142, "27k4", "10k", "LEG_2V5", "FRONT_LO")
    cmp2(8142, S, G, ("FRONT_LO", "DIV_0", "FRONT_OK"),
         ("FRONT_LO", "DIV_1", "LV_UP"))
    r(8144, "3k3", V, "LV_UP")
    ic(8143, "SN74LVC1G07DCKR", DCK5, "NC A *GND =Y *VCC", [NC, "TIMERS_OK", G, "FRONT_OK", V])
    bypass(8143, V)
    group("04    Output arm", "Common physical inhibit R90188 on Coils.",
          "Independent final gates and DNP links.", "Drive commands do not prove FET conduction.")
    logic3(8144, [
        ("FRONT_LIVE", "MAIN_DRIVE", "PRE_N", "EXPORT_ARM"),
        ("CONTACT_OK", "ISO_EN", "ALLOW_A", "DRIVE_A"),
        ("CONTACT_OK", "ISO_EN", "ALLOW_B", "DRIVE_B"),
    ])
    logic4(8145, "08", [
        ("DRIVE_A", "DRIVE_B", "PAIRS_REQ"),
        ("PAIRS_REQ", "ISO_EN", "OUT_ARM"),
        ("K_OUT_REQ", "OUT_ARM", "OUT_MAKE_N"),
        ("MAIN_REQ", "FRONT_LIVE", "LOC_MAKE_N"),
    ])


def timed():
    sheet("Timeout", "Non-retriggerable guards  /  two precharge branches",
          "The request must stay present.  The first falling edge consumes that request.  Only a new cold WAKE cycle clears the used flags.",
          "3V3  /  PGND")
    group("01    One attempt per wake", "Do not overlap K401 and K502.",
          "No permission while PWM or EN is high.", "Prove bounce races at the logical inputs.")
    inv(8150, [
        ("PRE_REQ", "PRE_N"), ("BANK_PRE_REQ", "BANK_N"),
        ("CMD_OR_EN", "PWM_IDLE"), ("LOC_TIME", "END_LOCAL"),
        ("BANK_TIME", "END_BANK"), ("SLOPE_WIN", "END_SLOPE"),
    ])
    logic4(8151, "32", [
        ("EN_PWM", "CMD_DIG", "CMD_OR_EN"),
        ("PRE_REQ", "BANK_PRE_REQ", "ANY_PRE"),
        ("NO_BANK", "SLOPE_PASS", "SLOPE_OR_SKIP"),
    ])
    dff(8152, ("WAKE_PROVED", V, "PRE_REQ", "LOC_TRY", NC),
        ("WAKE_PROVED", V, "BANK_PRE_REQ", "BANK_TRY", "NO_BANK"), V, G)
    dff(8153, ("WAKE_PROVED", "LOC_TRY", "PRE_N", NC, "LOCAL_FRESH"),
        ("WAKE_PROVED", "BANK_TRY", "BANK_N", NC, "BANK_FRESH"), V, G)
    group("02    K401 limit", "402 kΩ SET. 263.455 ms nominal.",
          "Includes initial make and transfer.", "Abort late bypass even on a leaky bank.")
    timer(8154, "LOC_TRY", "LOC_TIME", V, G, 5, "402k")
    logic3(8155, [
        ("PRE_REQ", "LOCAL_FRESH", "LOC_TIME", "LOCAL_SLOT"),
        ("BANK_N", "FRONT_LIVE", "PWM_IDLE", "LOC_INTERLOCK"),
        ("LOCAL_SLOT", "LOC_INTERLOCK", "TIMERS_OK", "PRE_DRIVE"),
    ])
    group("03    K502 limit", "150 kΩ SET. 6.291 s nominal.",
          "5.75 s match plus 100 ms handover trial.", "No extra pulse after contact bounce.")
    timer(8157, "BANK_TRY", "BANK_TIME", V, G, 7, "150k")
    logic3(8158, [
        ("BANK_PRE_REQ", "BANK_FRESH", "BANK_TIME", "BANK_SLOT"),
        ("PRE_N", "OUT_ARM", "PWM_IDLE", "BANK_INTERLOCK"),
        ("BANK_SLOT", "BANK_INTERLOCK", "TIMERS_OK", "BANK_DRV"),
    ])
    group("04    Timeout latch", "Sample a held request at pulse expiry.",
          "An illegal carrier during precharge trips.", "No software clear on the active wake.")
    dff(8159, ("WAKE_PROVED", "PRE_REQ", "END_LOCAL", NC, "LOCAL_OK"),
        ("WAKE_PROVED", "BANK_PRE_REQ", "END_BANK", NC, "TOTAL_OK"), V, G)
    logic4(8160, "08", [
        ("ANY_PRE", "CMD_OR_EN", "BAD_PWM"),
        ("PRE_REQ", "BANK_PRE_REQ", "OVERLAP"),
        ("LOCAL_OK", "TOTAL_OK", "TIME_OK_LOCAL"),
        ("FLOW_OK", "RISE_OK", "RISE_VALID"),
    ])
    dff(8161, ("WAKE_PROVED", V, "BAD_PWM", NC, "IDLE_OK"),
        ("WAKE_PROVED", V, "OVERLAP", NC, "SPLIT_OK"), V, G)
    logic3(8162, [
        ("IDLE_OK", "SPLIT_OK", "TIME_OK_LOCAL", "CMD_OK"),
        ("CMD_OK", "RISE_VALID", "WAKE_PROVED", "TIMERS_OK"),
    ])


def slope():
    sheet("Slope", "Bank rise  /  missing-make and slope veto",
          "Power observes a positive drop and a live switched end.  Control separately checks 2 to 14 V by 90 ms at PA2.  Neither observation proves isolation.",
          "3V3  /  PGND")
    group("01    Sense the charged end", "RES_HI is the load side of K502.",
          "OPEN and both rails require challenge.", "P1 pickup after the branch fuses.")
    r(8170, "174k", "RES_HI", "RES_M", True, "0805")
    r(8171, "174k", "RES_M", "RES_DIV", True, "0805")
    r(8172, "10k", "RES_DIV", G, True)
    divider(8173, "392k", "10k", "LEG_2V5", "SLOPE_LO")
    divider(8175, "48k7", "10k", "LEG_2V5", "SLOPE_HI")
    cmp4(8170, S, G, [
        ("VBUS_A", "RES_DIV", "FLOW"), ("SLOPE_HI", "RES_DIV", "FLOW"),
        ("SLOPE_LO", "VBUS_A", "RISING"), ("VBUS_A", "SLOPE_HI", "RISING"),
    ])
    r(8177, "3k3", V, "FLOW")
    r(8178, "3k3", V, "RISING")
    group("02    Prove first make", "94 ms nominal from bank request.",
          "A late pulse cannot clear a missing make.", "Test output prebias and broken pickup.")
    timer(8180, "BANK_TRY", "MAKE_WIN", V, G, 5, "143k")
    logic4(8181, "08", [
        ("BANK_DRV", "FLOW", "FIRST_FLOW"),
        ("BANK_PRE_REQ", "NO_FLOW", "MISSED"),
        ("LOCAL_PRE_OK", "LV_UP", "MATCHED_LV"),
        ("MATCHED_LV", "PRE_DRIVE", "LOC_AT_MAKE"),
    ])
    inv(8182, [("MAKE_WIN", "END_MAKE"), ("MAIN_DLY", "MAIN_NCLK"),
               ("MAIN_NCLK", "MAIN_CLK"), ("OUT_DLY", "OUT_NCLK"), ("OUT_NCLK", "OUT_CLK"), ("RISING", "RISE_BAD")])
    group("03    Bounded slope", "114 ms nominal from observed flow.",
          "Use this as a later hardware rejection.", "2.027 to 13.884 V ideal comparator span.")
    timer(8184, "MADE", "SLOPE_WIN", V, G, 5, "174k")
    dff(8185, ("WAKE_PROVED", V, "FIRST_FLOW", "MADE", "NO_FLOW"),
        ("WAKE_PROVED", "MISSED", "END_MAKE", NC, "FLOW_OK"), V, G)
    dff(8186, ("WAKE_PROVED", "RISING", "END_SLOPE", "SLOPE_PASS", NC),
        ("WAKE_PROVED", "RISE_BAD", "END_SLOPE", NC, "RISE_OK"), V, G)
    group("04    Hard make apertures", "Require the physical residual at pickup.",
          "The contact itself still needs verification.", "Post-make current may exceed this window.")
    logic4(8188, "08", [("BANK_PRE_OK", "SLOPE_OR_SKIP", "BANK_AT_MAKE")])
    for i, (a, b) in enumerate([("MAIN_REQ", "MAIN_DLY"), ("K_OUT_REQ", "OUT_DLY")]):
        r(8190+i, "10k", a, b)
        c(8192+i, "10n 50V", b, G, "C0603C103K5RACTU")
    dff(8189, ("LOC_MAKE_N", "LOC_AT_MAKE", "MAIN_CLK", "LOC_MATCH", NC),
        ("OUT_MAKE_N", "BANK_AT_MAKE", "OUT_CLK", "OUT_MATCH", NC), V, G)
    logic3(8190, [
        ("LOC_MAKE_N", "LOC_MATCH", "CONTACT_OK", "MAIN_DRIVE"),
        ("OUT_MAKE_N", "OUT_MATCH", "CONTACT_OK", "K_OUT_DRV"),
    ])
