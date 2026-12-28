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
