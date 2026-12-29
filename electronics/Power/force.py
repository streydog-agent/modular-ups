"""The two relay contacts and their separate bidirectionally blocking precharge branches."""
from parts import *


def chassis(n, val, a, b):
    add(f"R{n}", f"{val}R 25W", f"RH025{val}R00FE02", "C1:RH025_Wire", "R", "1 2", [a, b],
        "Chassis resistor, captive leads. Check pulse, case and thermal stop.", "CHASSIS")


def g2r(n, a, b, sink):
    add(f"K{n}", "G2R-1A-E DC12", "G2R-1A-E DC12", "C1:G2R_1A_E", "G2R",
        "A1 COM NO NO COM A2", ["V12_LOCAL", a, b, b, a, sink], ids="1 3 4 5 6 8".split())


def g9(n, a, b, sink):
    add(f"K{n}", "G9EJH-1-P-E DC12", "G9EJH-1-P-E DC12", "C1:G9EJH_1_P_E", "G9EJH",
        "DC+ DC- A1 A2", [a, b, "V12_LOCAL", sink])


def local():
    sheet("Input", "Battery connection  /  precharge and pulse load",
          "Test after K402 pickup. Both precharges, inverter and bridge off. Only the pilot holds K501 from dead closure. JP401 and R97702 stay open.",
          "BAT_F    →    L_IN")
    group("01    Input relay", "K402 bypasses the resistor path.",
          "Renew the voltage match through pickup.", "Paired pins are one blade per side.",
          "Do not interrupt fault current on rating alone.")
    g2r(402, "BAT_F", "LV_IN", "BYP_K")
    add("JP401", "OPEN", "no link fitted", "C1:OpenCut", "Link", "1 2", ["LV_IN", "L_IN"],
        "Prohibited force link. Never populate. Separate lands only.", "DNP")
    group("02    Resistor switch A", "PRE_REQ drives the isolated A gates.",
          "Common sources block either polarity off.",
          "Full enhancement only. R414 sets current.", "Limit duration and verify temperature.")
    bsc(90007, "A_SRC", "BAT_F", "A_G1")
    bsc(90008, "A_SRC", "PRE_R", "A_G2")
    chassis(414, 22, "PRE_R", "LV_IN")
    group("03    Bypass and clamps", "Local bypass serves both phases.",
          "D501 catches negative winding swing.",
          "D506 is the separate positive TVS trial.",
          "Check both anodes, surge and recovery.")
    c(551, "2u2 100V", "L_IN", G, "C1210C225K1RACTU", "1210")
    cp(552, "L_IN")
    cp(553, "L_IN")
    add("D501", "STPS30100ST", "STPS30100ST", "PowerCard:TO-220-3_Horizontal_Bonded",
        "DualAnode", "A K A", [G, "L_IN", G])
    add("D506", "LDP01-35AY", "LDP01-35AY", SOT + "TO-263-2",
        "DualTVS", "A K A", [G, "L_IN", G])

    group("04    Timed test command", "Control times one pulse. No hot K501 close.",
          "R97702 breaks the request at the receiver.",
          "R419 pulls IN+ low. IN− stays at PGND.",
          "Check 12 V ramp and unpowered pin states.")
    port(7836)
    block(97702, "TEST_REQ", "TEST_IN", "Physical inhibit for battery test pulse")
    r(419, "10k", "TEST_IN", G)
    ic(415, "UCC27511ADBVR", SOT + "SOT-23-6", "*VDD >OUTH >OUTL *GND IN- IN+",
       ["V12_LOCAL", "TEST_RISE", "TEST_FALL", G, G, "TEST_IN"])
    bypass(415, "V12_LOCAL")
    c(416, "1u 50V", "V12_LOCAL", G, "C1206C105K5RACTU", "1206")
    r(416, "47R", "TEST_RISE", "TEST_G")
    r(417, "10R", "TEST_FALL", "TEST_G")
    r(418, "10k", "TEST_G", G)
    group("05    Pack pulse load", "R415 is chassis mounted with TS415.",
          "D415 limits drain transients at Q415.",
          "Measure the step at R9670 and BAT_F.",
          "A stuck switch needs physical interruption.")
    add("R415", "5R6 50W 1%", "RH0505R600FE02", "C1:RH025_Wire", "R", "1 2", ["L_IN", "TEST_D"],
        "Chassis pulse load. Lead pads only. TS415 on resistor body. Verify mounting and pulse curve.", "CHASSIS")
    bsc(415, G, "TEST_D", "TEST_G")
    add("D415", "SMBJ48A", "SMBJ48A-E3/52", DIO + "D_SMB", "TVS", "K A", ["TEST_D", G])


def export():
    sheet("Export", "Shared bus connection  /  live-bus precharge",
          "For an appointed follower, keep the converter off and equalize through the 164 Ω path before requesting K501. Observe both signed shunts.",
          "HV_LOCAL    →    P1")
    group("01    Output relay", "K501 positive pole faces local output.",
          "Close only after sustained voltage match.",
          "Leave resistor on through contact pickup.",
          "No reverse interruption credit.")
    g9(501, "HV_LOCAL", "OUT_AN", "OUT_K_LOW")
    group("02    Resistor switch B", "JOIN_REQ drives the isolated B gates.",
          "Off blocks both directions. Check shorts.",
          "The two resistors also limit a stuck switch.",
          "No simultaneous input precharge.")
    bsc(90009, "B_SRC", "HV_LOCAL", "B_G1")
    bsc(90010, "B_SRC", "RES_HI", "B_G2")
    chassis(503, 82, "RES_HI", "RES_MID")
    chassis(504, 82, "RES_MID", "OUT_AN")
    group("03    Signed bus current", "R502 senses both branches.",
          "Export positive. Follower precharge negative.",
          "Force pads 1 and 3. Sense pads 2 and 4.",
          "P1 auxiliary current bypasses this shunt.")
    shunt(502, "WSK25125L000DEA", "OUT_AN", "OUT_KP", "OUT_KN", "OUT_F")
    port(7821)
    port(7822)
    group("04    External fuse holders", "J7842 via F501 and F1101 to J7843.",
          "Route J7843 directly to the J7844 tee.",
          "J554 on Boost remains the P2 bond.",
          "Check each side for stored energy.")
    port(7842)
    port(7843)
    port(7844)

    sheet("IsolatedDrive", "Floating gate drives  /  two limited paths",
          "TPSI3052 three-wire mode. Active-high commands. Both DNP straps physically open. The source islands never share a rail.",
          "3V3    ║    A and B")
    for j, ab in enumerate("AB"):
        name = "input" if not j else "bus join"
        u = 90137 + j
        k = 90191 + 10*j
        m = 90200 + 10*j
        src, mid, hi, drv, en = [ab + "_" + s for s in ("SRC", "MID", "HIGH", "DRV", "EN")]
        group(f"0{1+2*j}    Enable {ab}  /  {name}", "Local source reference at pin 5.",
              "Check both undervoltage states.", "20 kΩ PXFR trial.")
        port(7831 if j else 7832)
        block(90198 if j else 90190, "JOIN_REQ" if j else "PRE_REQ", en,
              f"Physical inhibit on resistor switch {ab}")
        r(m, "10k", en, G)
        r(m + 1, "20k", f"PX{ab}", G)
        c(k, "2u2 25V", V, G, "C0805C225K3RACTU", "0805")
        bypass(k + 1, V)
        ic(u, "TPSI3052QDWZRQ1", "C1:DWZ0008A", "EN PXFR *VDDP *VSSP *VSSS >VDDM >VDDH >VDRV",
           [en, f"PX{ab}", V, G, src, mid, hi, drv])
        group(f"0{2+2*j}    Gate {ab}  /  two switches", "Keep effective capacitance ratio ≥3.",
              "Check charged gate decay after supply loss.", "Separate each gate resistor and bleed.")
        c(k+2, "2u2 100V", hi, mid, "CKG57KX7R2A225M335JH", "CKG57K")
        c(k+3, "15u 16V", mid, src, "CKG57KX7R1C156M335JH", "CKG57K")
        for a in (1, 2):
            r(m + 2 * a, "2R2", drv, f"{ab}_G{a}")
            r(m + 2 * a + 1, "200k", f"{ab}_G{a}", src)


def coils():
    sheet("Coils", "Input and output coils  /  two low-side switches",
          "Only qualified Control commands may energize these coils. Pull-downs follow the open commissioning links. Confirm dropout and clamp timing.",
          "V12_LOCAL  /  PGND")
    for i, terminal, link, contact, command, sink in [
        (0,7833,97701,"K402","MAIN_REQ","BYP_K"), (1,7834,90188,"K501","K_OUT_REQ","OUT_K_LOW")
    ]:
        gate = f"COIL_G{i}"
        group(f"0{1+i}    {contact} winding", "12 V coil, switched negative.",
              "Diode returns current on release.", "A shorted MOSFET can keep a coil held.",
              "Default low even with the command open.")
        port(terminal)
        block(link, command, gate, f"Physical {contact} command inhibit")
        r(8110+i, "10k", gate, G)
        nfet(8101+i, "AO3400A", gate, sink, G, True)
        gate_diode(8101+i, "V12_LOCAL", sink, f"{contact} winding return")
    group("03    Local reservoir", "Check both-coil overlap with fans, logic and driver bias.",
          "No energy isolation through this clamp.", "Confirm hot rail and interruption transients.")
    c(8101, "1u 50V", "V12_LOCAL", G, "C1206C105K5RACTU", "1206")
    bypass(8102,"V12_LOCAL")
    add("D8103","SMBJ13A","SMBJ13A-E3/52", DIO+"D_SMB","TVS","K A",["V12_LOCAL",G])
