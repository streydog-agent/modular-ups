"""C1 signed current, voltage, and contact differential channels."""
from parts import *


def reference(n, voltage, supply, out):
    # E grade only. Pad 1 is EN on REF50xxEI. Other grades mark the pad DNC.
    ic(n, "REF50" + voltage + "EID", S8, "EN *VIN TEMP *GND NR >VOUT NC DNC",
       [supply, supply, NC, G, NC, out, NC, NC])
    c(n, "1u 25V", supply, G, "C0805C105K3RACTU", "0805")
    r(n, "1R1", out, out + "_ESR")
    c(n + 1, "4u7 25V", out + "_ESR", G, "C1206C475K3RACTU", "1206")


def op(n, mpn, supply, positive, negative, out):
    ic(n, mpn, SOT + "SOT-23-5", ">OUT *V- IN+ IN- *V+",
       [out, G, positive, negative, supply])
    bypass(n, supply)


def legs():
    sheet("Legs", "Two signed legs  /  independent local veto",
          "Kelvin pickoffs before the controller RC.  Test offset, common mode, ESL and fault capture at the actual pins.",
          "SYS5  /  PGND")
    for i in (1, 2):
        group(f"0{i}    Leg {i}  /  ± current", f"Depart R59{i}.2 and .3 independently.",
              "I positive from L_IN to winding.", "1.25 V + 50 mV/A nominal.", "470 nF is a matching trial only.")
        p, m, out = f"LEG{i}_P", f"LEG{i}_N", f"LEG{i}_I"
        a = 5810 + 10 * (i - 1)
        r(a, "1R", f"B{i}_K", p)
        r(a + 1, "1R", f"A{i}_K", m)
        c(a, "470n 25V", p, m, "C0805C474K3RACTU", "0805")
        ina(5800 + i, S, G, p, m, "LEG_2V5", out)
        test(5800 + i, out)
    group("03    Reference and limits", "REF5025E only. Check grade and pad 1.",
          "Leg window 1.101 to 2.075 V.", "Low reference or lost rail denies run.")
    reference(5805, "25", S, "LEG_2V5")
    divider(5830, "2k05", "10k", "LEG_2V5", "LEG_HI")
    divider(5832, "12k7", "10k", "LEG_2V5", "LEG_LO")
    test(5805, "LEG_2V5")
    group("04    Open-drain trip", "A and C trip high current. B and D trip reverse.",
          "One low output pulls nFAULT low.", "LEG_OK receiver on Control defaults low.",
          "A missing 5 V rail is a separate veto.")
    cmp4(5803, S, G, [
        ("LEG1_I", "LEG_HI", "LEG_OK"), ("LEG_LO", "LEG1_I", "LEG_OK"),
        ("LEG2_I", "LEG_HI", "LEG_OK"), ("LEG_LO", "LEG2_I", "LEG_OK"),
    ])
    r(5803, "3k3", S, "LEG_OK")
    ic(5804, "SN74LVC1G07DCKR", DCK5, "NC A *GND =Y *VCC", [NC, "LEG_OK", G, "NFAULT_D", S])
    bypass(5804)
    port(584)
    port(583)
    r(5812, "10k", "MR_OK", G, role="Override internal MR pullup on wire loss")


def voltage():
    sheet("Voltage", "Post-cut voltage pickups  /  ADC drives",
          "Sense referenced to the local star only.  PC1 is bipolar around V3V3 / 2.  The four other pickups share a 32.6 to 1 ratio.",
          "V3V3  /  PGND")
    group("01    Main input  /  PC1", "Only downstream of K8101 P and N.",
          "0.5 × V3V3 + 0.05 × BAT_RAW.", "Saturation or an open pickup is invalid.")
    divider(333, "10k", "10k", V, "HALF_3")
    op(301, "TLV9061IDBVR", V, "HALF_3", "REF165", "REF165")
    r(305, "200k", "BAT_RAW", "RAW_P", True, "0805")
    r(307, "10k", "RAW_P", "REF165", True)
    r(306, "200k", G, "RAW_N", True, "0805")
    r(308, "10k", "RAW_N", "VRAW_A", True)
    op(303, "TLV9061IDBVR", V, "RAW_P", "RAW_N", "VRAW_A")
    r(330, "100R", "VRAW_A", "VRAW_A_IN")
    port(7817)
    group("02    Front and winding", "PC3 monitors PROT. PA0 monitors L_IN.",
          "An open JP401 isolates the winding.", "Each upper arm must withstand a shorted mate.")
    for i, (source, out, j) in enumerate([
        ("PROT", "VPROT_A", 7818), ("L_IN", "VLV_A", 7807),
        ("HV_LOCAL", "VHV_A", 7808), ("P1", "VBUS_A", 7810),
    ]):
        if i == 2:
            group("03    Local HV and P1", "PA1 before D504. PA2 after both cuts.",
                  "U312 feeds the independent COMP1 path.", "Confirm ADC settling and pilot margin.")
        div, mid, buf = f"DIV_{i}", f"MID_{i}", f"BUF_{i}"
        n = 312 + 3 * i
        r(n, "158k", source, mid, True, "0805")
        r(n + 1, "158k", mid, div, True, "0805")
        r(n + 2, "10k", div, G, True, "0805")
        c(320 + i, "22p C0G", div, G, "C0603C220J5GACTU")
        op(310 + i, "TLV9061IDBVR", V, div, buf, buf)
        r(340 + i, "100R", buf, out)
        port(j)
    group("04    Sensor supply and access", "No connection to an unswitched post.",
          "TP302.5 retired with VTEE_A.", "Never borrow the return for a current path.")
    port(7809)
    c(305, "1u 25V", V, G, "C0805C105K3RACTU", "0805")
    add("TP302", "Analog probes", "probe land", "C1:Probe6", "Probe6", "PROT LV HV P1 NC GND",
        ["VPROT_A", "VLV_A", "VHV_A", "VBUS_A", NC, G], "Isolated instrumentation only", "LAND")
    port(7819)
    port(7820)
    port(7821)
    port(7822)


def differential(n, plus, minus, ref, out):
    ic(n, "INA149AID", S8, "REFB IN- IN+ *V- REFA >OUT *V+ NC",
       [ref, minus, plus, G, ref, out, "V12_LOCAL", NC])
    bypass(n, "V12_LOCAL")


def arm(n, value, start, end):
    """Vishay TNPU0603 e3. H = 0.02%, A = 0.05%, W = 2 ppm/K, Z = 5 ppm/K."""
    code = value.upper().ljust(4,"0")
    assert code in "6K98 10K0 11K5 10K2 26K7 20K0 30K0 49K9".split()
    tol, letter = ("0.02%", "H") if 5921 <= n <= 5925 else ("0.05%", "A")
    tcr = "Z" if code in {"26K7", "30K0", "49K9"} else "W"
    r(n, value + " " + tol, start, end, mpn="TNPU0603" + code + letter + tcr + "EA00")


def ratio(n, top, bottom, start, mid, end=G):
    arm(n, top, start, mid)
    arm(n+1, bottom, mid, end)


def gaps():
    sheet("Residual", "Contact residuals  /  direct Kelvin checks",
          "Never infer pole state from residual voltage.  Independently qualify cold gaps, minimum loop resistance and pickup time.",
          "12 V  /  PGND")
    group("01    Common reference A", "Join REFA and REFB at each receiver.",
          "12 V keeps the internal divider in range.", "Validate common mode and off-state leakage.")
    reference(5900, "50", "V12_LOCAL", "GAP_5")
    ratio(5901, "10k", "10k", "GAP_5", "GAP_MID")
    differential(5903, "PROT", "LV_IN", "GAP_BIAS", "LOCAL_GAP")
    differential(5904, "LOCAL_SW", "OUT_F", "GAP_BIAS", "BANK_GAP")
    group("02    Gain and limits", "Local ±152.87 mV. Bank ±279.47 mV.",
          "G = 4 about 2.5 V before comparison.", "A buffers the midpoint. D follows PGND.")
    ic(5902, "OPA4192IPWR", PW14, ">OUTA A- A+ *V+ B+ B- >OUTB >OUTC C- C+ *V- D+ D- >OUTD",
       ["GAP_BIAS", "GAP_BIAS", "GAP_MID", "V12_LOCAL", "LOCAL_GAP", "LOC_FB", "LOC_G4",
        "BANK_G4", "BANK_FB", "BANK_GAP", G, G, "GAP_SPARE", "GAP_SPARE"])
    bypass(5902, "V12_LOCAL")
    ratio(5930, "30k", "10k", "LOC_G4", "LOC_FB", "GAP_BIAS")
    ratio(5928, "30k", "10k", "BANK_G4", "BANK_FB", "GAP_BIAS")
    ratio(5910, "6k98", "11k5", "GAP_5", "LOC_HI")
    ratio(5912, "11k5", "6k98", "GAP_5", "LOC_LO")
    ratio(5914, "10k2", "26k7", "GAP_5", "BANK_HI")
    ratio(5916, "26k7", "10k2", "GAP_5", "BANK_LO")
    group("03    Make permission", "Positive windows feed final hardware gates.",
          "Control must also prove both physical poles.", "Reject high-Z POR and reference transients.")
    ic(5905, "TLV1824PWR", PW14, "=B =A *V+ A- A+ B- B+ C- C+ D- D+ *GND =D =C",
       ["LOCAL_PRE_OK", "LOCAL_PRE_OK", "V12_LOCAL", "LOC_G4", "LOC_HI", "LOC_LO",
        "LOC_G4", "BANK_G4", "BANK_HI", "BANK_LO", "BANK_G4", G, "BANK_PRE_OK", "BANK_PRE_OK"])
    bypass(5905, "V12_LOCAL")
    r(5905, "3k3", V, "LOCAL_PRE_OK")
    r(5906, "3k3", V, "BANK_PRE_OK")
    port(7838)
    port(588)
    test(5903, "LOCAL_GAP")
    test(5904, "BANK_GAP")
    group("04    Independent K501 B", "Separate pickup and reference. Output to PC0.",
          "0.5 V + 1.198 × (LOCAL_SW − OUT_F) near make.", "Qualify ±10 mV installed at the contact.")
    reference(5920, "25", "V12_LOCAL", "GAP_REF_B")
    differential(5922, "LOCAL_SW", "OUT_F", "GAP_REF_B", "GAP_B")
    op(5924, "OPA192IDBVR", "V12_LOCAL", "GAP_B", "B_FB", "B_G4")
    ratio(5924, "49k9", "10k", "B_G4", "B_FB", "GAP_REF_B")
    arm(5921, "20k", "B_G4", "B1_ATTN")
    arm(5922, "20k", "B1_ATTN", "B2_ATTN")
    arm(5923, "10k", "B2_ATTN", G)
    op(5923, "OPA388IDBVR", V, "B2_ATTN", "B_BUF", "B_BUF")
    r(5926, "100R", "B_BUF", "BANK_GAP_A")
    port(7839)
