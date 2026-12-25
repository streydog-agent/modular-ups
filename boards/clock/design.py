"""Isolated clock articles. Positions on PCB in mm and schematic in 50 mil units."""
from dataclasses import dataclass


@dataclass
class Part:
    ref: str
    value: str
    footprint: str
    functions: str
    signals: str
    types: str
    mm: tuple         # center or connector pad 1 x/y, rotation, silk x/y
    sch: tuple
    role: str

    def pins(self):
        types = dict(i="input", o="output", b="bidirectional", p="power_in",
                     s="power_out", a="passive", n="no_connect")
        return {str(i): (f, sig, types[t]) for i, (f, sig, t) in enumerate(
            zip(self.functions.split(), self.signals.split(), self.types, strict=True), 1)}


@dataclass
class Article:
    key: str
    size: tuple
    title: str
    headers: tuple
    notes: tuple
    parts: list


C08 = "Capacitor_SMD:C_0805_2012Metric"
C12 = "Capacitor_SMD:C_1206_3216Metric"
R08 = "Resistor_SMD:R_0805_2012Metric"
R20 = "Resistor_SMD:R_2010_5025Metric"
XO = "Oscillator:Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm"
SO = "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm"
DW = "Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm"
LINK = "CLK5_ISO CLK_A CLK_B CLK_R_ISO"
H = "CLK3_H HEAD_RET"
P = "CLK5_ISO CLK_R_ISO"


def passive(ref, value, fp, nets, mm, sch, role):
    return Part(ref, value, fp, "1 2", nets, "aa", mm, sch, role)


def wire(ref, label, functions, nets, types, mm, sch, role):
    n = len(types)
    fp = f"Connector_Wire:SolderWire-0.15sqmm_1x0{n}_P4mm_D0.5mm_OD1.5mm"
    return Part(ref, label, fp, functions, nets, types, mm, sch, role)


def iso(head, x, y, sch):
    """TI SLLSF22I Fig 5-2. Strap pin 4 /RE, pin 5 DE. Never use a duplex variant."""
    ref = "U3801" if head else "U1801"
    signals = ("CLK3_H HEAD_RET - CLK3_H CLK3_H CLK_TX - HEAD_RET" if head else
               "V3V3 PGND CLK_RX PGND PGND PGND - PGND")
    signals += " CLK_R_ISO - - CLK_A CLK_B - CLK_R_ISO CLK5_ISO"
    return [
        Part(ref, "ISO1450DW", DW,
             "VCC1 GND1 R RE_N DE D NC GND1 GND2 NC NC A B NC GND2 VCC2",
             signals, "ppoiiinppnnbbnpp", (x, y, 0, x, y-6.4), sch,
             "Fixed TX" if head else "Fixed RX"),
        passive("C3801" if head else "C1801", "100n X7R", C08, H if head else "V3V3 PGND",
                (x-8, y-3.81, -90, x-8, y-6.4), (sch[0], 75), "VCC1 bypass"),
        passive("C3802" if head else "C1802", "100n X7R", C08, P,
                (x+8, y-3.81, -90, x+7.5, y-6.4), (sch[0], 88), "VCC2 bypass"),
        passive("C3803" if head else "C1803", "1u X7R", C08, P,
                (x+10.6, y-6.75, -90, x+10.6, y-9.2) if head else (52, 12, -90, 51, 14.8),
                (sch[0], 101), "Link decoupling"),
    ]


def termination(ref, mm, sch):
    return passive(ref, "120R 1% 0.5W", R20, "CLK_A CLK_B", mm, sch, "A/B end termination")


head = Article("ClockHead", (77, 40), "S18   /   100 kHz reference transmitter",
               ("01    Local supply and oscillator", "02    Decades and reset", "03    Isolated driver"),
               ("Input boundary assumes regulated 3.3 V, active-high power-on reset and a separate protected floating 5 V.",
                "Divide by 2, 5, 5 and 2 in that order. /RE and DE are high. J3801 runs only to the first clock sidecar.",
                "External supply, protection, sequencing and insulation require verification. No link to dock power, CAN or chassis."),
               [
    wire("J3804", "Logic + POR", "VDD GND RST", H+" CLK_RST", "sso",
         (5, 12, -90, 5, 9), (41, 40), "External regulator and active-high reset"),
    Part("X3801", "ASE 10MHz 3V3", XO, "OE GND OUT VDD", H+" XO_10M CLK3_H",
         "ipop", (20, 16.38, 0, 20, 13.7), (41, 61), "CMOS reference"),
    passive("C3805", "100n X7R", C08, H, (16.5, 16.38, -90, 16.5, 19.1), (41, 79), "XO bypass"),
    passive("C3807", "4u7 X7R", C12, H, (9.5, 14, -90, 9.5, 10.5), (41, 92), "Logic bulk"),
    Part("U3805", "74HC390D", SO,
         "CP0A MRA Q0A CP1A Q1A Q2A Q3A GND Q3B Q2B Q1B CP1B Q0B MRB CP0B VCC",
         "XO_10M CLK_RST CLK_2 CLK_2 - - CLK_10 HEAD_RET CLK_50 - - CLK_10 CLK_TX CLK_RST CLK_50 CLK3_H",
         "iioiooopoooioiip", (30, 20, 0, 30, 26.5), (116, 36),
         "Two ripple counters with falling-edge clocks"),
    passive("R3803", "10k 1%", R08, "CLK3_H CLK_RST", (12.5, 20, -90, 12.5, 22.7),
            (116, 75), "Pull reset high if external drive is open"),
    passive("C3804", "100n X7R", C08, H, (32.475, 12.5, 0, 32.475, 10.7), (116, 88), "HC390 bypass"),
    wire("J3805", "Isolated 5 V in", "5ISO RISO", P, "ss", (65, 10, 90, 65, 3.5), (116, 104),
         "External isolated current-limited 5 V"),
    *iso(True, 49, 20, (192, 36)),
    passive("C3806", "10u X7R", C12, P, (62.5, 13.25, -90, 61.5, 8.8),
            (192, 114), "TX bulk per SLLSF22I section 9.3"),
    termination("R3801", (61, 20, 90, 61, 24.8), (116, 118)),
    wire("J3801", "To first sidecar", "5ISO A B RISO", LINK, "aaaa", (72, 26, 90, 72, 11.5),
         (41, 104), "Harness to sidecar, 1 to 1"),
])


tap = Article("ClockTap", (68, 16), "M18   /   Passive through path and isolated receiver",
              ("01    Incoming sidecar", "02    Local receive only", "03    Outgoing sidecar"),
              ("J1801 and J1802 share four straight-through nets. Neither a terminator nor a repeater fits here.",
               "V3V3 and PGND are local to one source. J1805 is a temporary boundary for the future phase logic.",
               "This receiver cannot qualify phase or enable conversion. Keep the isolated return floating."),
              [
    wire("J1801", "From head", "5ISO A B RISO", LINK, "saas", (56, 14, 90, 59.5, 1.6),
         (41, 42), "Incoming sidecar harness"),
    *iso(False, 43, 8, (116, 36)),
    wire("J1802", "To next", "5ISO A B RISO", LINK, "aaaa", (63, 14, 90, 59.5, 14.4),
         (192, 42), "Outgoing sidecar harness"),
    wire("J1805", "Local RX logic", "VDD RX GND", "V3V3 CLK_RX PGND", "sas",
         (27, 4, -90, 27, 1.6), (41, 78), "Local 3.3 V, clock output and local return"),
])


tail = Article("ClockTail", (15, 19), "S18   /   Floating far-end termination",
               ("01    End-cap harness", "02    Passive load", "03    J1803 cavities"),
               ("J1806 pad 1 connects to the A contact of J1803. J1806 pad 2 connects to the B contact.",
                "Leave both supply contacts physically vacant at J1803. Fit this board only in the final cap.",
                "This terminates only the clock pair. The CAN terminator remains separate."),
               [
    wire("J1806", "Cap harness", "A B", "CLK_A CLK_B", "aa", (3.2, 11.5, 90, 3.2, 5.2),
         (41, 52), "Pad 1 to J1803.2 and pad 2 to J1803.3"),
    termination("R1803", (10.4, 9.5, 90, 10.4, 5.2), (116, 52)),
])

articles = [head, tap, tail]

# Soldered pigtails preserve cap plug J107 contact numbering on the harness drawing.
service = Article("Service", (54,36), "H04   /   Coded operating end cap",
                  ("01    CAN termination", "02    HEALTH code", "03    DOCK code"),
                  ("Only J107 contacts S1, S2, S7, S8, S9 and S10 have copper. Preserve isolated returns.",
                   "P1 through P4 and the RUN pairs remain unconnected. Keep the clock terminator on its own card.",
                   "No protective credit. Omit this entire card from storage covers. No earth or power connection."),
                  [
    wire("J1301","J107  S1 / S2","S1 S2","CANH CANL","aa",
         (11,30,90,6,28),(41,42),"S1 CANH and S2 CANL"),
    Part("TP1301","CAN access","TestPoint:TestPoint_2Pads_Pitch2.54mm_Drill0.8mm",
         "CANH CANL","CANH CANL","aa",(19,29.27,90,19,31.9),(41,62),
         "Unpowered continuity only"),
    passive("R1301","120R 1% 0.5W",R20,"CANH CANL",(25,28,90,30,28),(41,84),
            "Far end CAN termination"),
    wire("J1302","J107  S7 / S8","S7 S8","HEALTH_F_B HEALTH_R","aa",
         (11,19,90,6,17),(116,42),"S7 HEALTH forward and S8 return"),
    passive("R1302","2k20 1%",R08,"HEALTH_F_B HEALTH_R",(25,17,90,30,17),(116,62),
            "HEALTH code at nominal 2 mA"),
    wire("J1303","J107  S9 / S10","S9 S10","DOCK_F_B DOCK_R","aa",
         (11,8,90,6,6),(192,42),"S9 DOCK forward and S10 return"),
    passive("R1303","3k32 1%",R08,"DOCK_F_B DOCK_R",(25,6,90,30,6),(192,62),
            "DOCK code at nominal 1 mA"),
])
articles.append(service)
