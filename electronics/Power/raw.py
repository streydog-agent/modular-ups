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
    sheet("GateBias", "Gate supply  /  10 V linear regulator",
          "U9652 feeds U501 locally. Request bias before granting PWM. J570 reports 3.3 V status only. Never mix with the old supply wiring.",
          "V12_LOCAL  /  PGND")
    group("01    Local input",
          "V12_LOCAL comes from U9652.",
          "D8201 keeps the other loads from rapidly",
          "draining C91706 during shutdown.",
          "Check cold drop and hot reverse leakage.")
    add("D8201", "STPS2L25U", "STPS2L25U", DIO+"D_SMB", "Diode",
        "K A", ["BG_IN", "V12_LOCAL"], "Retain the LDO input during 12 V loss")
    c(91706, "22u 25V", "BG_IN", G, "GRM32ER71E226KE15L", "1210")

    group("02    Request and inhibit",
          "J583 also drives U7803.3 on Boost.",
          "R91701 stays open. R91702 holds EN low.",
          "Removing the request turns off the LDO.",
          "Charge can remain on V10_AUX.")
    r(91701, "4K7", "MR_OK", "GATE_EN", dnp=True, role="Physical gate supply inhibit")
    r(91702, "4K7", "GATE_EN", G)

    group("03    Driver supply",
          "OUT feeds U501.19 and R510 to VCCA.",
          "1.24 V x (1 + 18k / 2k55) = 9.993 V.",
          "Sense at C91710. Bond pad 7 to PGND.",
          "Place both ceramic caps by the LDO.")
    ic(8201, "TPS7A2501DRVR", "C1:DRV0006A", "!OUT FB =PG EN *GND *IN *EP",
       "V10_AUX BG_FB BIAS_OK GATE_EN PGND BG_IN PGND")
    divider(91705, "18K", "2K55", "V10_AUX", "BG_FB")
    c(91710, "2u2 50V", "V10_AUX", G, "C1210C225K5RACTU", "1210")

    group("04    Status to Control",
          "Open drain PG returns on J570 to J670.",
          "R8207 pulls down at the FPGA input.",
          "PG can be false with BG_IN absent.",
          "U501 has its own VCC undervoltage stop.")
    r(8206, "10K", V, "BIAS_OK")
    test(8209, "V10_AUX")
