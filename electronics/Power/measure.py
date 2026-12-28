"""C1 signed current, and voltage channels."""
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
    sheet("Voltage", "Four voltage readings  /  battery, input, storage and P1",
          "Each ratio is 32.6 to 1 nominal. Compare the two sides of each relay with error and latency included. The buffers use the switched logic rail.",
          "V3V3  /  PGND")
    for i, (source, out, j, pin, where) in enumerate([
        ("BAT_F", "VRAW_A_IN", 7817, "PC1", "Battery after R9670"),
        ("L_IN", "VLV_A", 7807, "PA0", "After the open JP401"),
        ("HV_LOCAL", "VHV_A", 7808, "PA1", "Local output and COMP1"),
        ("P1", "VBUS_A", 7810, "PA2", "Shared bus"),
    ]):
        group(f"0{i+1}    {where}  /  {pin}", "Observe input range at zero supply.",
              "Do not assume a steady node proves contact.", "Test open, saturated and back-powered states.")
        div, mid, buf = f"DIV_{i}", f"MID_{i}", f"BUF_{i}"
        n = 312 + 3 * i
        r(n, "158k", source, mid, True, "0805")
        r(n + 1, "158k", mid, div, True, "0805")
        r(n + 2, "10k", div, G, True, "0805")
        c(320 + i, "22p C0G", div, G, "C0603C220J5GACTU")
        op(310 + i, "TLV9061IDBVR", V, div, buf, buf)
        r(340 + i, "100R", buf, out)
        port(j)
    group("05    Supply and probes", "V3V3 from Control.", "Prove peak ADC error and settling.",
          "Never use the test return for force current.")
    port(7809)
    c(305, "1u 25V", V, G, "C0805C105K3RACTU", "0805")
    add("TP302", "Analog probes", "probe land", "C1:Probe6", "Probe6", "BAT LV HV P1 NC GND",
        ["VRAW_A_IN", "VLV_A", "VHV_A", "VBUS_A", NC, G], "Isolated instrumentation only", "LAND")
