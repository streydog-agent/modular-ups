"""Power armatures, downstream front, precharge, opposing output cuts."""
from parts import *
from raw import chassis, axial_fuse


def g2r(n, a, b, sink):
    add(f"K{n}", "G2R-1A-E DC12", "G2R-1A-E DC12", "C1:G2R_1A_E", "G2R",
        "A1 COM NO NO COM A2", ["COIL12", a, b, b, a, sink], ids="1 3 4 5 6 8".split())


def g9(n, a, b, sink):
    add(f"K{n}", "G9EJH-1-P-E DC12", "G9EJH-1-P-E DC12", "C1:G9EJH_1_P_E", "G9EJH",
        "DC+ DC- A1 A2", [a, b, "COIL12", sink])


def main():
    sheet("Front", "Battery disconnects  /  main path and front breaker",
          "K8101 cuts positive, K8102 cuts negative.  Both armatures isolate the raw side.  Permanent P2 remains on PGND through J554.",
          "PORT_N    ║    PGND")
    group("01    Two normally open poles", "Never gang the blade pads as separate poles.",
          "No permanent sense return across K8102.", "Charge auxiliary ahead of these contacts.")
    g2r(8101, "RAW_POST_PWR", "BAT_RAW", "MAIN_P_K")
    g2r(8102, N, G, "MAIN_N_K")
    add("U402", "SM30T39CAY", "SM30T39CAY", DIO + "D_SMC", "BiTVS", "1 2", ["BAT_RAW", G])
    gate_diode(401, "VS", "BAT_RAW", "LM74930 VS steering and reverse protection trial")
    c(403, "100n 100V", "VS", G, "C0805C104K1RACTU", "0805")
    c(404, "220n 50V", "CAP", "VS", "C0805C224K5RACTU", "0805")
    group("02    Opposing front FETs", "Shared source MID. Both tabs are live.",
          "Verify Miller charge and thermal interfaces.", "Shunt pad 1 is the SH_C force input.")
    nfet(401, "CSD19536KCS", "HG", "BAT_RAW", "MID")
    nfet(402, "CSD19536KCS", "DG", "SH_C", "MID")
    r(403, "10R", "HG_DRV", "HG")
    r(418, "1M", "HG", "MID")
    r(419, "1M", "DG", "MID")
    c(401, "1n C0G 100V", "HG", G, "C0805C102J1GACTU", "0805")
    c(402, "1u 100V", "MID", G, "C1210C105K1RACTU", "1210")
    shunt(401, "CSS4J-4026R-1L00F", "SH_C", "SNS_HI", "SNS_LO", "PROT")
    r(402, "50R", "SNS_HI", "CS_P", True)
    group("03    Breaker  /  fast short", "RTN pad 25 floats. MODE tracks VS.",
          "Enable must drop under external veto.", "The timer is a trial. No fault retry.")
    ic(401, "LM74930QRGERQ1", "C1:RGE0024T",
       ">DGATE A SW UVLO OV EN MODE NC TMR IMON ILIM =FLT *GND >HGATE OUT OVCLAMP NC ISCP CS- CS+ NC *VS >CAP C RTN",
       ["DG", "MID", NC, "UV", "OV", "EN_FRONT", "VS", NC, "TMR", NC, "ILIM",
        "FRONT_OK", G, "HG_DRV", "MID", G, NC, "SH_C", "SNS_LO", "CS_P", NC, "VS", "CAP", "SH_C", NC])
    r(405, "47k", "EN_FRONT", G)
    r(412, "36k5", "ILIM", G, True)
    c(405, "68n 50V", "TMR", G, "C1206C683K5RACTU", "1206")
    r(413, "100k", "TMR", G)
    group("04    VS thresholds", "Nominal 8.98 V UV rise, 36.72 V OV rise.",
          "These limits are outside the operating policy.", "Require positive post and rail supervision.")
    r(406, "69k8", "VS", "UV_TOP", True)
    r(407, "69k8", "UV_TOP", "UV", True)
    r(408, "10k", "UV", G, True)
    r(409, "301k", "VS", "OV_TOP", True)
    r(410, "301k", "OV_TOP", "OV", True)
    r(411, "10k", "OV", G, True)
    r(404, "3k3", V, "FRONT_OK")
    r(417, "100k", "FRONT_OK", G)
    port(7837)


def local():
    sheet("Input", "Winding supply  /  soft charge and local tank",
          "Local precharge only, with both export drives off.  Keep JP401 open.  C551 through C553 and D501 stay on Power.",
          "PROT  /  PGND")
    group("01    Timed series path", "K401 charges through the cooled 22 Ω body.",
          "Require match and thermal proof before bypass.", "A welded K401 defeats timed release.")
    g2r(401, "PROT", "PRE_R", "PRE_K")
    chassis(414, "22R 25W", "RH02522R00FE02", "PRE_R", "LV_IN")
    group("02    Bypass", "Separate local guard measures the physical gap.",
          "Fit only after minimum surge resistance is proved.", "JP401 has no fitted bridge.")
    g2r(402, "PROT", "LV_IN", "BYP_K")
    add("JP401", "OPEN", "no link fitted", "C1:OpenCut", "Link", "1 2", ["LV_IN", "L_IN"],
        "Prohibited force link. Never populate. Separate lands only.", "DNP")
    group("03    Winding reservoir", "Local bypass serves both phases.",
          "Prove hot ESR, ripple and seat dimensions.", "No force lead to Control.")
    c(551, "2u2 100V", "L_IN", G, "C1210C225K1RACTU", "1210")
    cp(552, "L_IN")
    cp(553, "L_IN")
    group("04    Bidirectional stress", "D501 catches negative winding swing.",
          "D506 is the separate positive TVS trial.", "Connect both anodes. Prove surge and recovery.")
    add("D501", "STPS30100ST", "STPS30100ST", "PowerCard:TO-220-3_Horizontal_Bonded",
        "DualAnode", "A K A", [G, "L_IN", G])
    add("D506", "LDP01-35AY", "LDP01-35AY", SOT + "TO-263-2",
        "DualTVS", "A K A", [G, "L_IN", G])


def export():
    sheet("Export", "Export  /  two electronic cuts and two switched paths",
          "Positive export crosses both pairs and both field fuses.  F501, J104.1 and F1101 lie in series between J7842 and J7843.",
          "OUT_AN    →    P1")
    group("01    Signed current and local pair", "Positive current from D504 through R502.",
          "Force pads 1 and 3. Sense pads 2 and 4.", "Common source A floats with respect to P2.")
    shunt(502, "WSK25125L000DEA", "OUT_AN", "OUT_KP", "OUT_KN", "OUT_K")
    nfet(90007, "IPP023N10N5", "A_G1", "OUT_K", "A_SRC")
    nfet(90008, "IPP023N10N5", "A_G2", "LOCAL_SW", "A_SRC")
    bidirectional("D90008", "54", "OUT_K", "LOCAL_SW")
    group("02    Main and bank precharge", "K502 is in parallel with K501 only.",
          "Neither branch bypasses an export pair.", "Verify polarity and no hot interruption.")
    g9(501, "LOCAL_SW", "OUT_F", "OUT_K_LOW")
    g9(502, "LOCAL_SW", "RES_HI", "BANK_K")
    for n, a, b in [(503, "RES_HI", "RES_MID"), (504, "RES_MID", "OUT_F")]:
        add(f"R{n}", "3R9 100W", "LTO100F3R900FTE3", THT + "TO-247-2_Vertical", "R",
            "1 2", [a, b], "Thermally bonded LTO100. Qualify repeated pulse and one-arm short.")
    port(7842)
    group("03    Trunk pair", "From F1101 through pair B to P1.",
          "F501 protects the station lead from the other end.", "J554 on Boost remains the P2 bond.")
    port(7843)
    nfet(90009, "IPP023N10N5", "B_G1", "TEE_F", "B_SRC")
    nfet(90010, "IPP023N10N5", "B_G2", "P1", "B_SRC")
    bidirectional("D90009", "54", "TEE_F", "P1")
    port(7844)

    sheet("IsolatedDrive", "Independent commands  /  floating export gates",
          "TPSI3052 three-wire mode.  Active-high commands.  Both DNP straps physically open.  The two source islands never share a rail.",
          "3V3    ║    A and B")
    for j, ab in enumerate("AB"):
        name = "local" if not j else "trunk"
        u = 90137 + j
        k = 90191 + 10*j
        m = 90200 + 10*j
        src, mid, hi, drv, en = [ab + "_" + s for s in ("SRC", "MID", "HIGH", "DRV", "EN")]
        group(f"0{1+2*j}    Enable {ab}  /  {name}", "Local source reference at pin 5.",
              "Check both undervoltage states.", "20 kΩ PXFR trial.")
        block(90190 if not j else 90198, "DRIVE_" + ab, en, f"Physical inhibit on driver {ab}")
        r(m, "10k", en, G)
        r(m + 1, "20k", f"PX{ab}", G)
        c(k, "2u2 25V", V, G, "C0805C225K3RACTU", "0805")
        bypass(k + 1, V)
        ic(u, "TPSI3052QDWZRQ1", "C1:DWZ0008A", "EN PXFR *VDDP *VSSP *VSSS >VDDM >VDDH >VDRV",
           [en, f"PX{ab}", V, G, src, mid, hi, drv])
        group(f"0{2+2*j}    Gate {ab}  /  two switches", "Keep effective capacitance ratio ≥3.",
              "Check charged gate decay after supply loss.", "Separate each gate resistor and bleed.")
        c(k+2, "2u2 100V", hi, mid, "CKG57KX7R2A225M335JH", "2220")
        c(k+3, "15u 16V", mid, src, "CKG57KX7R1C156M335JH", "2220")
        for a in (1, 2):
            r(m + 2 * a, "2R2", drv, f"{ab}_G{a}")
            r(m + 2 * a + 1, "200k", f"{ab}_G{a}", src)


def coils():
    sheet("Coils", "Actuators  /  six low-side channels",
          "Fan must already be moving.  Logic returns use PGND.  Raw battery negative must stay physically isolated from these coil returns.",
          "V12_LOCAL  /  PGND")
    group("01    Unheld coil feed", "Only the coils and their clamp share F8101.",
          "Verify fuse clearing and release timing.", "COM uses a separate series Zener.")
    axial_fuse(8101, "0324.750MXP", "V12_LOCAL", "COIL12", "750mA")
    add("D8101", "SMBJ13A", "SMBJ13A-E3/52", DIO + "D_SMB", "TVS", "K A", ["COIL12", G])
    c(8101, "1u 50V", "COIL12", G, "C1206C105K5RACTU", "1206")
    bypass(8102, "COIL12")
    add("D8102", "SMBJ8.0A", "SMBJ8.0A-E3/52", DIO + "D_SMB", "TVS", "K A", ["COM_CLAMP", "COIL12"],
        "TPL7407 common diode return via series Zener")
    for n in (8103,8104):
        c(n, "2u2 100V", "COM_CLAMP", G, "C1210C225K1RACTU", "1210")
    bypass(8105, "COM_CLAMP")
    group("02    TPL7407 sinks", "1 and 2 control independent main poles.",
          "3 and 4 drive K401 and K402.", "5 and 6 drive K501 and K502. Leave 7 low.")
    inputs = "P_DRIVE N_DRIVE PRE_DRIVE MAIN_DRIVE K_OUT_DRV BANK_DRV".split()
    ic(8101, "TPL7407LPWR", PW16,
       "IN1 IN2 IN3 IN4 IN5 IN6 IN7 *GND *COM =OUT7 =OUT6 =OUT5 =OUT4 =OUT3 =OUT2 =OUT1",
       [*inputs, G, G, "COM_CLAMP", NC, "BANK_K", "OUT_K_LOW", "BYP_K", "PRE_K", "MAIN_N_K", "MAIN_P_K"])
    for i, net in enumerate(inputs):
        r(8110 + i, "10k", net, G)
    group("03    Physical output inhibit", "The common link also blocks K502.",
          "No hot override via either command.", "Do not infer make from coil current.")
    block(90188, "EXPORT_ARM", "ISO_EN", "Inhibit both mechanical export paths")
    r(90189, "10k", "ISO_EN", G)
    port(7834)
    r(8134, "10k", "K_OUT_REQ", G)
    port(587)
    r(8137, "10k", "BANK_PRE_REQ", G)
    group("04    Precharge case trips", "Field thermal cutouts in series.",
          "Prove all bodies, both opens and stuck cold.", "An open cable removes contact permission.")
    r(8138, "220R", V, "THERM_FEED")
    port(7863)
    port(7864)
    r(8139, "3k9", "PRE_COOL", G)

def pickups():
    from ports import witness, dead
    from measure import differential
    sheet("PoleTest","Current-limited cold gap and loaded arm tests",
          "Only behind K8101 and the two export barriers.  Separate signs across R414 and the two LTOs.  No new main joints.",
          "PGND only")
    group("01    Weak positive challenge","Cold A − B must exceed 0.625 V.",
          "An open diode or measured short inhibits.", "Never treat equality as an open gap.")
    for j,a in enumerate(["PROT","LOCAL_SW"]):
        n=31700+5*j
        r(n,"2k2",V,a+"_D1",size="1206")
        r(n+1,"2k2",a+"_D1",a+"_D2",size="1206")
        gate_diode(n,a,a+"_D2","Cold bias. Two limits and a steering diode")
        r(n+2,"150k",a,G,size="1206")
    r(31710,"47k","OUT_F",G,size="1206")
    divider(31711,"6k","10k","GAP_5","ARM_H")
    divider(31713,"10k7","10k","GAP_5","ARM_L")
    divider(31715,"10k","6k","GAP_5","ARM_REV")
    group("02    Signed steps","Positive at initial arm current.",
          "Negative while sinking after arm release.", "D504 must block under real reverse voltage.")
    for i,(a,b,net) in enumerate([("PRE_R","LV_IN","L_ARM"),("RES_HI","OUT_F","B_ARM"),
                                 ("OUT_AN","HV_LOCAL","D_ARM")]):
        differential(31700+i,a,b,"GAP_BIAS",net)
    group("03    Physical sign comparators","Local and bank pickups are independent.",
          "All positive wires default low at Control.", "Measure actual signs and overdrive recovery.")
    for j,channels in enumerate([
          [("ARM_H","LOCAL_GAP"),("ARM_H","BANK_GAP"),("ARM_H","L_ARM"),("ARM_H","B_ARM")],
          [("L_ARM","ARM_L"),("B_ARM","ARM_L"),("ARM_H","D_ARM"),("BANK_GAP","ARM_REV")]]):
        signals=witness[4*j:4*j+4]
        n=31703+j
        a,b,c1,d=channels
        ic(n,"TLV1824PWR",PW14,"=B =A *V+ A- A+ B- B+ C- C+ D- D+ *GND =D =C",
           [signals[1],signals[0],"V12_LOCAL",*a,*b,*c1,*d,G,signals[3],signals[2]])
        bypass(n,"V12_LOCAL")
        for k,tag in enumerate(signals):
            r(31720+j*4+k,"2k2",V,tag)
    group("04    Control harness","Low-voltage field proof only.",
          "Join by the 11 additional C3 conductors.", "No change to any of the 44 existing pairs.")
    for i in range(len(witness)):
        port(31700+i)
    sheet("ExportTest","Proof burden and follower equalisation",
          "The only extra export path is a timed, limited branch across K501. Both opposed pairs, R502 and both field links stay in series.",
          "LOCAL_SW  /  OUT_F")
    group("01    Switched arm load","Apply only for post-release proof.",
          "Positive actual step must precede each pilot.", "Prove hot pulse and stuck-on limits.")
    for j,(cmd,node) in enumerate([("L_LOAD","PRE_R"),("B_LOAD","RES_HI")]):
        n=31730+j*10
        r(n,"22k",cmd,G)
        points=[node]+[cmd+str(i) for i in range(1,5)]
        for k in range(4):
            r(n+k+1,"249R",points[k],points[k+1],size="2512")
        nfet(n,"BSS123,215",cmd,points[-1],G,True)
    group("02    Timed follower only","Independent 3V3 permission, both pairs.",
          "A stuck SSR must still be current limited.", "Do not use at unproved terminal voltage.")
    r(31750,"22k","EQ_REQ",G)
    logic3(31705,[("EQ_REQ","ALLOW_A","ALLOW_B","EQ_DRIVE")])
    r(31751,"10k","EQ_DRIVE",G)
    nfet(31750,"2N7002-7-F","EQ_DRIVE","EQ_K",G,True)
    r(31752,"470R",S,"EQ_LED",size="1206")
    ic(31706,"VO14642AABTR","Package_DIP:SMDIP-6_W7.62mm","A K NC S1 NC S2",
        ["EQ_LED","EQ_K",NC,"EQ_IN",NC,"EQ_OUT"],"Follower equalization, test 60 V rating")
    r(31753,"82R","OUT_F","EQ_IN",size="2512",role="Timing, hot pulse and fault endurance unqualified")
    r(31754,"82R","EQ_OUT","LOCAL_SW",size="2512",role="Second independent limit")
    group("03    Cold four-wire points", "Separate force and sense points on both arms.",
          "No connected instrument in normal use.", "Access only after independent isolation.")
    for j,net in enumerate(("RES_HI","RES_MID","RES_MID","OUT_F")):
        for k in range(2):
            test(31700+2*j+k,net)
    sheet("DeadTests","Guarded high-impedance points  /  independent service access",
          "No common instrument return. Require live-dead-live, open lead checks, uncertainty and rebound. No automatic dead claim.",
          "Separate energy islands")
    for i,net in enumerate(dead):
        if not i%4:
            group(f"0{1+i//4}    Protected points {1+i} to {min(len(dead),i+4)}",
                  "Two 330 kΩ elements at each source.",
                  "A reading only covers its own conductor.", "Also check every field fuse tab and case.")
        r(31800+2*i,"330K",net,"LIMIT_"+net,True,"1206")
        r(31801+2*i,"330K","LIMIT_"+net,"CHECK_"+net,True,"1206")
        port(31800+i)
