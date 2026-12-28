"""The detachable bank, start guard, eFuse and isolated twelve-volt source.
All references to N below are the raw post negative, never the local star.
"""
from parts import *


def axial_fuse(n, part, a, b, rating):
    fp = "C1:Littelfuse_324_Axial"
    add(f"F{n}", rating, part, fp, "Fuse", "1 2", [a, b],
        "3AB 324 soldered axial. No clips or holder. Verify DC clearing and local heating.")


def chassis(n, val, mpn, a, b):
    add(f"R{n}", val, mpn, "C1:RH025_Wire", "R", "1 2", [a, b],
        "Chassis resistor. Two captive leads end at the numbered Power lands. C3 secures and cools.", "CHASSIS")


def primary():
    sheet("RawIn", "Raw post  /  reverse barrier and aggregate shunt",
          "Battery after fused S0 poles only.  Both Q9673 and Q9674 reference PORT_N.  RTN pad 13 must float.",
          "PORT_P  /  PORT_N")
    group("01    Fused S0 output", "J101.1 and .2 downstream of S0.",
          "No permanent negative bond to P2.", "Verify clamp stress and reverse conditions.")
    port(7840)
    port(7841)
    add("D9671", "SM30T39CAY", "SM30T39CAY", DIO + "D_SMC", "BiTVS", "1 2", ["PORT_P", N])
    c(9678, "150n 100V", "PORT_P", N, "C1206C154K1RACTU", "1206")
    bsc(9673, "PORT_P", "DIR_P", "ADG")
    r(10670, "1M", "ADG", "PORT_P")
    shunt(9670, "WSK25122L000DEA", "DIR_P", "AKP", "AKN", "PRE_P")
    group("02    Isolating post FET", "PRE_P feeds its own guard before Q9674.",
          "RAW_POST_PWR feeds both main and brick.", "Do not rely on a gate command for reverse isolation.")
    bsc(9674, "RAW_POST_PWR", "PRE_P", "AHG")
    r(10690, "1M", "AHG", "RAW_POST_PWR")
    r(10750, "1k", "AHG", "RAMP9670")
    c(9690, "1n C0G 100V", "RAMP9670", N, "C0805C102J1GACTU", "0805")
    c(9679, "150n 100V", "RAW_POST_PWR", N, "C1206C154K1RACTU", "1206")
    r(9678, "2k2", "RAW_POST_PWR", "BLED0", size="1206")
    r(9679, "2k2", "BLED0", N, size="1206")
    group("03    LM74800 and hard inhibit", "Open R97700 fixes EN low.",
          "OV pulled high on loss of authorization.", "VS can be live with BREF off. Check OV loss.")
    ic(9670, "LM74800QDRRRQ1", "C1:DRR0012E", ">DGATE A VSNS SW OV EN *GND >HGATE OUT *VS >CAP C RTN",
       ["ADG", "PORT_P", "DIR_P", "DIR_P", "RAW_BLOCK", "POST_EN", N, "AHG",
        "RAW_POST_PWR", "DIR_P", "CAP9670", "DIR_P", NC])
    c(9670, "220n 100V", "DIR_P", N, "C1206C224K1RACTU", "1206")
    c(9680, "220n 50V", "CAP9670", "DIR_P", "C0805C224K5RACTU", "0805")
    block(97700, "POST_GATED", "POST_EN", "Cold post barrier. No paste or bridge.")
    r(10710, "10k", "POST_EN", N)
    r(10730, "47k", B, "RAW_BLOCK")
    nfet(9677, "2N7002-7-F", "POST_EN", "RAW_BLOCK", N, True)
    group("04    Local guard tap", "F9673 does not protect the main path.",
          "R9683 sees the entire pre-clearing pulse.", "Measure case rise and fault clearing.")
    axial_fuse(9673, "0324.375MXP", "PRE_P", "BIAS_F", "375mA")
    chassis(9683, "10R 25W", "RH02510R00FE02", "BIAS_F", "BIAS_R")
    gate_diode(9683, "BIAS_IN", "BIAS_R", "No return from FIRE to PRE_P")
    c(9683, "1u 100V", "BIAS_IN", N, "C1210C105K1RACTU", "1210")
    r(9684, "100k", "BIAS_IN", "BIAS_EN")
    r(9685, "100k", "BIAS_EN", N)


def start():
    sheet("Launch", "Detached start  /  hold the release",
          "Two-pole center-off selector and charge bank are field parts.  SW.2 and .5 float at center.  The charge island has no local return.",
          "DETACHED  /  PORT_N")
    group("01    Floating charge island", "F_START → D9667 → positive 68 Ω → SW.3.",
          "SW.6 has a separate 68 Ω return.", "No route from either pad to BREF or PORT_N.",
          "Keep separate from the two FIRE lands.")
    port(7861)
    gate_diode(9667, "CHARGE_D", "CHARGE_F")
    port(7862)
    group("02    FIRE supply", "SW.1 from floating bank positive.",
          "SW.4 connects bank negative only in FIRE.", "The late stroke must follow a valid PG.")
    port(7845)
    port(7846)
    chassis(9668, "10R 25W", "RH02510R00FE02", "FIRE_P", "FIRE_R")
    gate_diode(9668, "BIAS_IN", "FIRE_R")
    r(9669, "100k", "FIRE_P", N)
    group("03    Release supply", "10 µH boost to X3120 A1.",
          "PFM output at 2.5 mA requires test.", "Open R97701 disables both active drives.")
    ic(9660, "TPS61046YFFR", "C1:YFF0006", "*VIN *GND FB SW EN >VOUT",
       [B, N, "REL_FB", "REL_SW", "REL_EN", "RELEASE_24"], ids="A1 A2 B1 B2 C1 C2".split())
    add("L9660", "10uH", "XAL4030-103MEC", "Inductor_SMD:L_Coilcraft_XAL4030-XXX",
        "L", "1 2", [B, "REL_SW"])
    divider(9660, "287k", "10k", "RELEASE_24", "REL_FB", N, False)
    c(9660, "2u2 25V", B, N, "C0805C225K3RACTU", "0805")
    c(9661, "2u2 100V", "RELEASE_24", N, "C1210C225K1RACTU", "1210")
    block(97701, "REL_DRIVE", "REL_EN", "Cold release barrier. No paste or bridge.")
    r(9662, "10k", "REL_EN", N)
    group("04    Return isolation", "Q9660 must remove current with charged A1.",
          "D9660 clamps the floating coil locally.", "Verify dropout despite diode recirculation.")
    port(7847)
    port(7848)
    gate_diode(9660, "RELEASE_24", "RELEASE_K")
    nfet(9660, "2N7002-7-F", "REL_SINK", "RELEASE_K", N, True)
    r(9663, "100R", "REL_HARD", "REL_SINK")
    r(9664, "10k", "REL_SINK", N)


def supply():
    sheet("RawBias", "Raw power good  /  independent references",
          "PG starts the input qualification only.  The separate 200 ms supervisor and two reference checks precede any post request.",
          "BREF  /  PORT_N")
    group("01    BREF regulator", "TPS7A1650 fixed 5 V. FB pad 2 is DNC.",
          "10 nF on DELAY gives 11.93 ms typical.", "Verify LTC6993 startup before FIRE.")
    ic(9672, "TPS7A1650DRBR", "C1:DRB0008B", "!OUT DNC =PG *GND EN NC DELAY *IN *EP",
       [B, NC, "PG_RAW", N, "BIAS_EN", NC, "DELAY_RAW", "BIAS_IN", N])
    c(9681, "10n 50V", "DELAY_RAW", N, "C0603C103K5RACTU")
    r(9692, "10k", B, "PG_RAW")
    for n in (9672, 9693, 9694, 9695):
        c(n, "10u 16V", B, N, "CGA5L1X7R1C106K160AC", "1206")
    r(9691, "4k7", B, N)
    group("02    Independent delay", "Cold release ignores BGOOD.",
          "Post authorization requires it.", "Do not rely on unpowered comparator states.")
    ic(9674, "TLV809EA46DBZR", SOT + "SOT-23", "*GND >RESET *VDD", [N, "BGOOD", B])
    bypass(9674, B, N)
    for n, net, cn in [(9673, "REF3", 9684), (9676, "W_REF", 9692)]:
        ic(n, "REF35300QDBVR", SOT + "SOT-23-6", "*GND *GND EN *VIN NC >VREF",
           [N, N, "BGOOD", B, NC, net])
        for k, a in [(n, B), (cn, net)]:
            c(k, "220n 50V", a, N, "C0805C224K5RACTU", "0805")
    group("03    Reference cross-check", "The lower of two close references must",
          "exceed the divided higher one.", "Correlated drift remains undetected.")
    divider(9686, "22R", "2k", "W_REF", "RL", N)
    divider(9688, "22R", "2k", "REF3", "RH", N)
    cmp2(9675, B, N, ("RL", "REF3", "REF_OK"), ("RH", "W_REF", "REF_OK"))
    r(9690, "10k", B, "REF_OK")
    group("04    S0 transfer screen", "Before stroke require V_CELL below POR_LO.",
          "After make require V_CELL above POR_HI.", "Neither lever nor residual proves both poles.")
    divider(9693, "1M", "10k", B, "POR_LO", N)
    divider(9695, "49k9", "10k", B, "POR_HI", N)
    cmp2(9697, B, N, ("V_CELL", "POR_LO", "POST_DARK"), ("POR_HI", "V_CELL", "POST_LIVE"))
    r(9697, "10k", B, "POST_DARK")
    r(9698, "10k", B, "POST_LIVE")


def rawguard():
    sheet("RawSense", "Battery guard  /  analog limit and key",
          "The two Kelvin leads are separate from force copper.  HEALTH falls on excess current, reverse current or a source outside its coded voltage range.",
          "BREF  /  PORT_N")
    group("01    Whole-post current", "R9670 upstream of both takeoffs.",
          "1.5 V + 0.1 V/A nominal.", "Positive from DIR_P toward PRE_P.")
    r(97000, "4R7", "AKP", "AIP", True, "1206", mpn="TNPW12064R70BEEA")
    r(97001, "4R7", "AKN", "AIN", True, "1206", mpn="TNPW12064R70BEEA")
    gate_diode(97000, "AIP", "AIN")
    gate_diode(97001, "AIN", "AIP")
    ina(97000, B, N, "AIP", "AIN", "REF3", "AI")
    divider(97002, "49k9", "4k99", "AIP", "V_CELL", N)
    r(97004, "54k9", "AIN", N, True)
    group("02    Captive program key", "High profile 21k5 UV and 2k OV.",
          "Limit code in series before R97020.", "Zero physically excludes start and S0.")
    for n in range(7856, 7861):
        port(n)
    divider(97020, "590R", "10k", "OC_K", "I_SET", N)
    r(97022, "10k", "REF3", "RAW_UV", True)
    r(97023, "10k", "RAW_OV", N, True)
    divider(97024, "10k", "9k53", "REF3", "NEG", N)
    group("03    Wired veto", "Any low removes post permission.",
          "A missing key collapses the thresholds.", "Do not credit a second software limit here.")
    cmp4(97002, B, N, [
        ("AI", "I_SET", "HEALTH"), ("NEG", "AI", "HEALTH"),
        ("RAW_UV", "V_CELL", "HEALTH"), ("V_CELL", "RAW_OV", "HEALTH"),
    ])
    r(97028, "3k3", B, "HEALTH")
    r(97038, "10k", "AI", "M_AI")
    r(97037, "10k", "REF3", "M_REF3")
    group("04    ADS pickups", "Separate dividers avoid ADC loading of UV.",
          "1 kΩ nominal lower arm per pickup.", "These channels provide no hard permission.")
    for n, tap, net in [(97050, "PRE_P", "M_V_CELL"), (97054, "RAW_POST_PWR", "V_POST")]:
        m = f"PT{n}"
        r(n, "68k1", tap, m, True)
        r(n + 1, "68k1", m, net, True)
        r(n + 2, "2k", net, N, True)
        r(n + 3, "2k", net, N, True)
        c(n, "1n C0G", net, N, "C0603C102J5GACTU")


def handover():
    sheet("Acquisition", "Cold transfer  /  one physical attempt",
          "Independent cam on the last part of FIRE travel.  No automatic trigger from a rising supply, held contact, released veto or returning post.",
          "BREF  /  PORT_N")
    group("01    Cam positions", "S0 lever and selector cams are positional.",
          "They confer no welded-pole immunity.", "Dry contacts only. No P2, frame or chassis.",
          "A lost feed invalidates KEYED.")
    r(97200, "220R", B, "ARM_FEED", size="1206")
    port(7849)
    for n in range(7850, 7855):
        port(n)
        r(97201 + n - 7850, "3k3", ports[f"J{n}"]["Net"], N)
    c(97200, "10n", "STROKE", N, "C0603C103K5RACTU")
    group("02    Actual rising edge", "D samples the prior low eligibility.",
          "TRIED persists after a raw interlock trip.", "Late comparator proof is required after make.")
    inv(97201, [
        ("STROKE", "STROKE_N"), ("STROKE_N", "FIRE_EDGE"),
        ("LEVER_ON", "NOT_ON"), ("LEVER_OFF", "NOT_OFF"),
        ("PG_RAW", "PG_LOW"), ("PG_LOW", "RAW_READY"),
    ], B, N)
    logic3(97202, [
        ("LEVER_OFF", "NOT_ON", "POST_DARK", "COLD_OPEN"),
        ("RAW_READY", "KEYED", "STROKE_N", "AT_REST"),
        ("LEVER_ON", "NOT_OFF", "POST_LIVE", "S0_LIVE"),
    ], B, N)
    logic4(97203, "08", [
        ("COLD_OPEN", "AT_REST", "HAD_LOW"),
        ("FRESH", "NOT_TRIED", "START_D"),
        ("RAW_READY", "KEYED", "BASIC_OK"),
        ("SAFE_RAW", "BASIC_OK", "RAW_CLEAR_N"),
    ], B, N)
    group("03    First stroke only", "S0 must transfer inside the launch pulse.",
          "Both startup timers are non-retriggerable.", "A late make never extends the pulse.")
    dff(97204, ("RAW_READY", B, "HAD_LOW", "FRESH", NC),
        ("RAW_READY", B, "FIRE_EDGE", NC, "NOT_TRIED"))
    dff(97205, ("RAW_CLEAR_N", "START_D", "FIRE_EDGE", "LAUNCH", NC),
        ("RAW_READY", B, "FIRST_MAKE", "S0_SEEN", "NO_MAKE"))
    logic3(97206, [
        ("LAUNCH", "FIRE_WIN", "S0_LIVE", "FIRST_MAKE"),
        ("S0_SEEN", "S0_LIVE", "CENTER", "TRANSFER"),
        ("BGOOD", "REF_OK", "HEALTH", "SOURCE_OK"),
    ], B, N)
    group("04    Bounded exceptions", "Each 262144 × 4 µs nominal.",
          "Neither extends bank energy.", "SET-open and held outputs need fault tests.")
    timer(97210, "LAUNCH", "FIRE_WIN", B, N, 6, "200k")
    timer(97220, "S0_SEEN", "ACQ_WIN", B, N, 6, "200k")

    sheet("RawLatch", "Raw veto  /  irreversible running handover",
          "After each first proof the corresponding bypass disappears.  The active-low clear on U97205.1 kills release, post and acquisition together.",
          "BREF  /  PORT_N")
    group("01    Record progression", "Clocks come from first valid proof.",
          "No permission depends on I²C.", "The raw side survives a secondary reset.")
    logic3(97230, [
        ("TRANSFER", "SOURCE_OK", "LAUNCH", "POST_VALID"),
        ("EF_OK", "PRIMARY_HIGH", "POST_HIGH", "PRIMARY_OK"),
        ("PRIMARY_OK", "POST_VALID", "ACTIVE", "POWER_LIVE"),
    ], B, N)
    dff(97231, ("RAW_READY", B, "POST_VALID", NC, "NO_POST"),
        ("RAW_READY", B, "POWER_LIVE", "PRI_SEEN", "NO_PRI"))
    logic3(97232, [
        ("ACTIVE", "POST_VALID", "SAFE_RAW", "POST_GATED"),
        ("POWER_LIVE", "RUN_OK", "COLD_TIME", "TAKEOVER"),
        ("ACTIVE", "RAW_CLEAR_N", "REL_EN", "REL_HARD"),
    ], B, N)
    group("02    Loss after first proof", "A low interlock immediately clears launch.",
          "Authorize once per cold guard episode.", "Exercise hazard races at each handover.")
    logic4(97233, "32", [
        ("NO_MAKE", "S0_LIVE", "MAKE_SAFE"),
        ("NO_POST", "POST_VALID", "POST_SAFE"),
        ("NO_PRI", "PRIMARY_OK", "PRI_SAFE"),
        ("NOT_ACQ", "RUN_OK", "KICK_SAFE"),
    ], B, N)
    logic4(97234, "08", [
        ("MAKE_SAFE", "POST_SAFE", "INPUT_SAFE"),
        ("PRI_SAFE", "KICK_SAFE", "RUN_SAFE"),
        ("INPUT_SAFE", "RUN_SAFE", "SAFE_RAW"),
        ("EDGE_OK", "PERMIT_RAW", "RUN_OK"),
    ], B, N)
    dff(97235, ("RAW_READY", B, "TAKEOVER", "ACQUIRED", "NOT_ACQ"),
        ("RAW_READY", B, "WAKE_CLK", "STROKE_OK", NC))
    group("03    Release and post", "Raw windows expire even if FIRE stays held.",
          "Once acquired, RUN_OK loss dominates.", "Physical inhibits are on Launch and RawIn.")
    logic4(97236, "32", [
        ("FIRE_WIN", "ACQ_WIN", "COLD_TIME"),
        ("COLD_TIME", "ACQUIRED", "TIME_OK"),
    ], B, N)
    logic4(97237, "08", [
        ("LAUNCH", "TIME_OK", "ACTIVE"),
        ("ACTIVE", "RAW_CLEAR_N", "REL_DRIVE"),
        ("PRI_SEEN", "ACQUIRED", "WAKE_CLK"),
        ("STROKE_OK", "POWER_LIVE", "WAKE_RAW"),
    ], B, N)
    group("04    Live-edge watchdog", "EDGE_RAW is a qualified MCU pulse train.",
          "First acquisition requires both isolator inputs.", "SET-open is not a bounded failure.")
    timer(97240, "EDGE_RAW", "EDGE_OK", B, N, 2, "200k", True)
    r(97244, "10k", "EDGE_RAW", N)
    r(97245, "10k", "PERMIT_RAW", N)


def telemetry():
    sheet("Barrier", "Isolation  /  active permission and readback",
          "Four logic channels plus an isolated, read-only-in-authority ADC path.  Neither barrier is an alternate battery return.",
          "PORT_N    ║    PGND")
    group("01    Logic isolator", "F grade has low failsafe outputs.",
          "A and B go to Control. C and D return.", "No unpowered high earns a permit.")
    ic(97320, "ISO6742FDWR", W16,
       "*VCC1 *GND1 INA INB >OUTC >OUTD EN1 *GND1 *GND2 EN2 IND INC >OUTB >OUTA *GND2 *VCC2",
       [B, N, "POWER_LIVE", "WAKE_RAW", "EDGE_RAW", "PERMIT_RAW", B, N,
        G, S, "LOCAL_PERMIT", "EDGE_KEEP", "WAKE_PROVED", "ISO_POST_OK", G, S])
    bypass(97320, B, N)
    bypass(97321)
    group("02    Secondary terminals", "Two AHCT outputs to the isolator.",
          "Prove a prior low at WAKE_PROVED.", "The raw latch cannot be cleared by software.")
    for n in range(7811, 7815):
        port(n)
    r(97320, "10k", "EDGE_KEEP", G)
    r(97321, "10k", "LOCAL_PERMIT", G)
    r(97322, "10k", "ISO_POST_OK", G)
    r(97323, "10k", "WAKE_PROVED", G)
    group("03    Post ADC  /  address 0x48", "Check ready, sequence, scaling and age.",
          "Channel 0 is signed current plus bias.", "Separate channels for PRE_P and RAW_POST_PWR.")
    ic(97330, "ADS1015IDGSR", V10,
       "ADDR =ALERT *GND AIN0 AIN1 AIN2 AIN3 *VDD ~SDA SCL",
       [N, NC, N, "M_AI", "M_V_CELL", "V_POST", "M_REF3", B, "RAW_D", "RAW_C"])
    bypass(97330, B, N)
    r(97330, "3k9", B, "RAW_D")
    r(97331, "3k9", B, "RAW_C")
    group("04    Isolated I²C", "3k9 per side on Power only.",
          "Check pullups with either supply missing.", "Open-drain lines must never source a grant.")
    ic(97331, "ISO1540DR", S8, "*VCC1 ~SDA1 ~SCL1 *GND1 *GND2 ~SCL2 ~SDA2 *VCC2",
       [B, "RAW_D", "RAW_C", N, G, "RAW_SCL", "RAW_SDA", V])
    bypass(97331, B, N)
    bypass(97332, V)
    r(97332, "3k9", V, "RAW_SDA")
    # Both sides have separate pullups, including the secondary clock.
    r(97333, "3k9", V, "RAW_SCL")
    port(585)
    port(586)


def brick():
    sheet("Auxiliary", "Guarded auxiliary  /  load before the brick",
          "F9671 and an external reverse MOSFET precede the TPS26630.  Primary capacitor charging must finish before the active-low remote command.",
          "RAW_POST_PWR  /  PORT_N")
    group("01    Protected tap", "No direct connection around R9670.",
          "Q9662 discharges the blocking gate.", "Verify Ciss and overload on the actual lot.")
    axial_fuse(9671, "0324006.MXP", "RAW_POST_PWR", "TAP_F", "6A")
    bsc(9661, "TAP_F", "EF_IN", "EF_BG")
    nfet(9662, "2N7002-7-F", "EF_DRV", "EF_BG", "TAP_F", True)
    c(9640, "100n 100V", "TAP_F", N, "C0805C104K1RACTU", "0805")
    c(9641, "100n 100V", "EF_IN", N, "C0805C104K1RACTU", "0805")
    r(9638, "22k1", "TAP_F", "EF_UVT", True)
    divider(9640, "49k9", "10k", "EF_UVT", "EF_UV", N)
    r(9639, "18k7", "BRICK_IN", "EF_PGT", True)
    divider(9642, "52k3", "10k", "EF_PGT", "EF_PGTH", N)
    group("02    Latch on overcurrent", "MODE open. OVP grounded. Keep IMON open.",
          "SHDN low with BREF absent.", "No retry on lost PGOOD or FLT.")
    ic(9640, "TPS26630RGER", QFN + "Texas_RGE0024H_VQFN-24-1EP_4x4mm_P0.5mm_EP2.7x2.7mm",
       "*IN *IN >B_GATE >DRV *IN_SYS UVLO OVP *GND dVdT ILIM MODE SHDN IMON =FLT PGTH =PGOOD !OUT %OUT NC NC NC NC NC NC *EP",
       ["EF_IN", "EF_IN", "EF_BG", "EF_DRV", "TAP_F", "EF_UV", N, N,
        "EF_DV", "EF_LIM", NC, "EF_SHDN", NC, "EF_FLT_N", "EF_PGTH", "EF_PG",
        "BRICK_IN", "BRICK_IN", NC, NC, NC, NC, NC, NC, N])
    c(9642, "47n 50V", "EF_DV", N, "C0603C473K5RACTU")
    r(9644, "4k02", "EF_LIM", N, True)
    divider(9645, "2k2", "10k", "EF_DRIVE", "EF_SHDN", N, False)
    r(9647, "10k", B, "EF_FLT_N")
    r(9648, "10k", B, "EF_PG")
    group("03    Prove actual voltage", "Independent V_POST readback has a tiny span.",
          "Use distinct direct dividers for logic.", "Any primary power loss blocks acquisition.")
    divider(9650, "100k", "10k", "RAW_POST_PWR", "POST_DIV", N)
    divider(9652, "100k", "10k", "BRICK_IN", "PRIMARY_DIV", N)
    cmp2(9650, B, N, ("POR_HI", "POST_DIV", "POST_HIGH"),
         ("POR_HI", "PRIMARY_DIV", "PRIMARY_HIGH"))
    r(9654, "10k", B, "POST_HIGH")
    r(9655, "10k", B, "PRIMARY_HIGH")
    logic4(9651, "08", [
        ("POST_EN", "POST_HIGH", "EF_DRIVE"),
        ("EF_PG", "EF_FLT_N", "EF_OK"),
        ("POWER_LIVE", "EF_DRIVE", "BRICK_GO"),
    ], B, N)
    group("04    Cincon  /  negative logic", "Remote ON requires actual line and PGOOD.",
          "Pin 2 floats for OFF. Trim pin 6 floats.", "Cold electronics can remain live before the cuts.")
    for n in [9652, 9653]:
        add(f"C{n}", "180u 80V", "EEU-FS1K181", "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm", "CP", "+ -", ["BRICK_IN", N])
    nfet(9650, "2N7002-7-F", "BRICK_GO", "REMOTE_N", N, True)
    r(9656, "10k", "BRICK_GO", N)
    ic(9652, "CQB50W8-36S12N", "C1:CQB50W8", "*IN+ REMOTE *IN- %OUT- SENSE- TRIM SENSE+ !OUT+",
       ["BRICK_IN", "REMOTE_N", N, G, G, NC, "V12_LOCAL", "V12_LOCAL"])
    add("C9654", "220u 25V", "25SEPF220M", "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm",
        "CP", "+ -", ["V12_LOCAL", G])
    c(9655, "2u2 50V", "V12_LOCAL", G, "C1210C225K5RACTU", "1210")
    port(7815)
    port(7816)
