"""Battery shunt and OR-fed local bias. Both power returns are bonded to P2."""
from parts import *


def auxiliary():
    sheet("Auxiliary", "From a cold battery or live bus  /  supply takeover",
          "Battery tap follows R9670. P1 tap precedes the external branch holders in the reverse direction. Fuse each takeoff at source.",
          "Common return  /  PGND")
    group("01    Fused pack and signed current",
          "Battery cable includes F101 at the jaw.",
          "J7841 and J554 share copper at the star.",
          "R9670 measures both battery branches.",
          "1 to 3 positive. 2 and 4 Kelvin only.")
    port(7840)
    port(7841)
    shunt(9670, "WSK25122L000DEA", "PORT_P", "SNS_HI", "SNS_LO", "BAT_F")
    port(7819)
    port(7820)
    group("02    Fused diode OR",
          "One SMD fuse and one diode per feed.",
          "Check inrush, hot leakage and interruption.",
          "A shorted diode can charge the battery",
          "below fuse pickup even with both relays off.")
    for n, source, tap, value in [(9671, "BAT_F", "AUX_B", 6), (9673, "P1", "AUX_P", 2)]:
        add(f"F{n}", f"{value}A trial", f"045100{value}.MRL", "Fuse:Fuse_Littelfuse-NANO2-451_453",
            "Fuse", "1 2", [source, tap], "Provisional DC duty. Validate I²t and prospective fault.")
        add(f"D{n}", "B510C", "B510C-13-F", DIO + "D_SMC", "Diode", "K A", ["BRICK_IN", tap])
    for n in [9652, 9653]:
        add(f"C{n}", "180u 80V", "EEU-FS1K181", "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm",
            "CP", "+ -", ["BRICK_IN", G])
    group("03    START and MCU hold",
          "A momentary switch pulls START_N low.",
          "Q9650 holds it after boot. A high GPIO",
          "keeps bias alive without starting the bridge.",
          "R97700 physically inhibits remote ON.")
    port(7845)
    port(7846)
    block(97700, "START_N", "REMOTE_N", "Physical auxiliary ON inhibit")
    port(7835)
    r(9655, "100R", "AUX_HOLD", "HOLD_G")
    r(9656, "10k", "HOLD_G", G)
    nfet(9650, "AO3400A", "HOLD_G", "START_N", G, True)
    group("04    Local supply and sense",
          "Negative logic version, trim open.",
          "Bond 3, 4 and 5 to common PGND.",
          "Remote OFF does not isolate the input.",
          "Check standby current and hold-up.")
    ic(9652, "CQB50W8-36S12N", "C1:CQB50W8", "*IN+ REMOTE *IN- %OUT- SENSE- TRIM SENSE+ !OUT+",
       ["BRICK_IN", "REMOTE_N", G, G, G, NC, "V12_LOCAL", "V12_LOCAL"])
    add("C9654", "220u 25V", "25SEPF220M", "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm",
        "CP", "+ -", ["V12_LOCAL", G])
    c(9655, "2u2 50V", "V12_LOCAL", G, "C1210C225K5RACTU", "1210")
    port(7815)
    port(7816)


def gate_bias():
    sheet("GateBias", "Gate supply  /  10.62 V and independent voltage window",
          "U9652 feeds U8201 locally. The early MR_OK request precedes BIAS_OK. The only return to Control on J570 is a 3.3 V status signal.",
          "V12_LOCAL  /  PGND")
    group("01    Arm and convert", "J583 also drives U7803.3 on Boost.",
          "R91701 stays open. R91702 holds EN low.",
          "EXTVCC floats for the internal LDO.",
          "Leave PG open to avoid backfeeding VCC.")
    ic(8201, "TPS552892RYQR", "C1:RYQ0021A",
       "EN MODE =PG =CC DITH FSW *VIN %SW1 *PGND %SW2 !VOUT ISP ISN FB >COMP >CDC *AGND !VCC >BOOT2 >BOOT1 EXTVCC",
       "GATE_EN BG_VCC NC NC PGND BG_FREQ V12_LOCAL BG_SW1 PGND BG_SW2 V10_AUX V10_AUX V10_AUX BG_FB "
       "BG_COMP NC PGND BG_VCC BG_BOOT2 BG_BOOT1 NC")
    r(91701, "4K7", "MR_OK", "GATE_EN", dnp=True, role="Physical gate supply inhibit")
    r(91702, "4K7", "GATE_EN", G)
    r(91703, "49K9", "BG_FREQ", G, True)
    c(91701, "10u 25V", "BG_VCC", G, "GRM31CR71E106KA12L", "1206")
    bypass(8201, "V12_LOCAL")

    group("02    Switches and feedback", "BG_SW1 and BG_SW2 belong to U8201 alone.",
          "Short ISP to ISN and VOUT. No slow current servo.",
          "Check hot saturation, compensation and ripple.")
    add("L91701", "4u7", "XAL7070-472ME", "Inductor_SMD:L_Coilcraft_XAL7070-XXX",
        "L", "1 2", ["BG_SW1", "BG_SW2"])
    for i in (1, 2):
        c(91703+i, "100n 50V", f"BG_BOOT{i}", f"BG_SW{i}", "C0603C104K5RACTU")
    r(91705, "9K42", "V10_AUX", "BG_FB", True, mpn="PLT0603Z9421LST1")
    r(91706, "1K2", "BG_FB", G, True, mpn="PLT0603Z1201LST1")
    r(91707, "10K", "BG_COMP", "BG_COMP_C")
    c(91702, "10n 25V C0G", "BG_COMP_C", G, "C0805C103J3GACTU", "0805")
    c(91703, "22p 50V C0G", "BG_COMP", G, "C0603C220J5GACTU")

    group("03    Input and output storage", "Trial effective minimum 20 µF in, 40 µF out.",
          "V10_AUX feeds U501 and the loss clamp.",
          "Test start, shutdown, short and reverse feed.",
          "Voltage can persist after permission ends.")
    for n in (91706, 91707, 91708, 91710, 91711, 91712, 91713):
        c(n, "22u 25V", "V12_LOCAL" if n < 91710 else "V10_AUX", G, "GRM32ER71E226KE15L", "1210")
    bypass(91714, "V10_AUX")
    r(8202, "10K", "V10_AUX", G)
    test(8209, "V10_AUX")

    group("04    Voltage at the driver", "Sense at U501.19. Both trips sink BIAS_OK.",
          "Pull up here. J670 on Control has 10 kΩ down.",
          "J570 and J571 are on Boost. Check open wires.",
          "This window cannot disconnect VCC.")
    ic(8200, "TPS3700DDCR", SOT + "SOT-23-6", "=OUTA *GND INA+ INB- *VCC =OUTB",
       ["BIAS_OK", G, "AUX_UV", "AUX_OV", V, "BIAS_OK"])
    bypass(8200, V)
    r(8203, "16K2", "V10_AUX", "AUX_UV", True, mpn="PLT0603Z1622LST1")
    r(8204, "78R7", "AUX_UV", "AUX_OV", True)
    r(8205, "590R", "AUX_OV", G, True)
    r(8206, "2K2", V, "BIAS_OK")
    test(8205, "AUX_UV")
    test(8206, "AUX_OV")
