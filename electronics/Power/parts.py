"""Pin-ordered C1 schematic primitives. Names are physical pins, including EP and NC.
All net identities are electrical. No implied electrical connection through a note or bus.
"""
from dataclasses import dataclass, field
from ports import ports
from collections import defaultdict

SO = "Package_SO:"
SOT = "Package_TO_SOT_SMD:"
QFN = "Package_DFN_QFN:"
CAP = "Capacitor_SMD:"
RES = "Resistor_SMD:"
DIO = "Diode_SMD:"
THT = "Package_TO_SOT_THT:"
S8 = SO + "SOIC-8_3.9x4.9mm_P1.27mm"
W8 = SO + "SOIC-8_7.5x5.85mm_P1.27mm"
W16 = SO + "SOIC-16W_7.5x10.3mm_P1.27mm"
DDF = SOT + "SOT-23-8"
DCK5 = SOT + "SOT-353_SC-70-5"
DCK6 = SOT + "SOT-363_SC-70-6"
TS6 = SOT + "TSOT-23-6"
PW14 = SO + "TSSOP-14_4.4x5mm_P0.65mm"
PW16 = SO + "TSSOP-16_4.4x5mm_P0.65mm"
V8 = SO + "VSSOP-8_3x3mm_P0.65mm"
V10 = SO + "VSSOP-10_3x3mm_P0.5mm"
TDSON = "Package_SON:Infineon_PG-TDSON-8_6.15x5.15mm"
TO220 = THT + "TO-220-3_Vertical"
WIRE = "WireHands:SolderWirePad_1x01_SMD_1x2mm"
FORCE = "PowerCard:Power_5x8"
G = "PGND"
N = "PORT_N"
B = "BREF"
S = "SYS5"
V = "V3V3"
NC = "NC"


@dataclass
class Sheet:
    title: str
    subtitle: str
    domain: str
    panels: list = field(default_factory=list)


@dataclass
class Part:
    ref: str
    value: str
    mpn: str
    footprint: str
    symbol: str
    pins: dict
    nets: dict
    page: str
    population: str
    role: str


parts = {}
pages = {}
crossings = defaultdict(set)
current = ""
column = None


def sheet(name, title, subtitle, domain):
    global current
    assert name not in pages
    current = name
    pages[name] = Sheet(title, subtitle, domain)


def group(title, *notes):
    global column
    column = []
    pages[current].panels.append((title, notes, column))


def add(ref, val, mpn, fp, symbol, pins, nets, role="", pop="FIT", ids=None):
    assert ref not in parts, ref
    names = pins.split() if isinstance(pins, str) else pins
    seq = nets.split() if isinstance(nets, str) else nets
    if ids is None:
        ids = list(map(str, range(1, len(names) + 1)))
    assert len(seq) == len(names) == len(ids), (ref, names, seq, ids)
    p = Part(ref, val, mpn, fp, symbol, dict(zip(ids, names)), dict(zip(ids, seq)), current,
             pop, role or pages[current].panels[-1][0])
    parts[ref] = p
    column.append(ref)
    for net in seq:
        assert net and " " not in net, (ref, net)
        if net != NC:
            crossings[net].add(current)
    return p


def ic(ref, mpn, fp, pinout, nets, role="", ids=None):
    return add("U" + str(ref), mpn, mpn, fp, mpn, pinout, nets, role, ids=ids)


def port(n):
    ref = "J" + str(n)
    row = ports[ref]
    fp = FORCE if row["Domain"] == "force" else WIRE
    if ref in {"J7815", "J7816"}:
        fp = "C1:Wire18"
    return add(ref, row["Mate"], "wire termination", fp,
               "Wire", "P", [row["Net"]], row["Change"], "LAND")


def test(n, net):
    return add("TP" + str(n), net, "probe land", "TestPoint:TestPoint_Pad_D1.5mm",
               "Probe", "P", [net], "Isolated probe access only", "LAND")


metric = {"0603": "1608", "0805": "2012", "1206": "3216", "1210": "3225", "2512": "6332", "2220": "5750"}


def r(n, val, a, b, precise=False, size="0603", role="", mpn=None, dnp=False):
    # Yageo thick-film RC or precision RT, type code comes from the series table.
    if mpn is None:
        mpn = ("RT" + size + "BRD07" if precise else "RC" + size + "FR-07") + val.upper() + "L"
    fp = RES + f"R_{size}_{metric[size]}Metric"
    val += " 0.1%" if precise else ""
    return add(f"R{n}", val, mpn, fp, "R", "1 2", [a, b], role, "DNP" if dnp else "FIT")


def divider(n, top, bottom, a, tap, g=G, precise=True):
    r(n, top, a, tap, precise)
    r(n + 1, bottom, tap, g, precise)


def block(n, a, b, role):
    r(n, "0R", a, b, dnp=True, mpn="RC0603JR-070RL", role=role)


def c(n, val, a, b, mpn, size="0603", role=""):
    fp = "C1:C_CKG57K_6x5" if size == "CKG57K" else CAP + f"C_{size}_{metric[size]}Metric"
    return add(f"C{n}", val, mpn, fp, "C", "+ -", [a, b], role)


def bypass(n, v=S, g=G):
    c(n, "100n 50V", v, g, "C0603C104K5RACTU", role="Local supply bypass")


def cp(n, a, b=G):
    add(f"C{n}", "56u 80V W", "GYC1K560MCW1GS", "C1:CP_GYC_10x12.5_W", "CP", "+ -", [a, b])


def gate_diode(n, cathode, anode, role=""):
    return add(f"D{n}", "MURS120", "MURS120T3G", DIO + "D_SMB", "Diode", "K A",
               [cathode, anode], role)


def bidirectional(ref, v, a, b):
    mpn = f"SMCJ{v}CA"
    add(ref, mpn, mpn + "-E3/57T", DIO + "D_SMC", "BiTVS", "1 2", [a, b])


def bsc(n, s, d, g):
    return add(f"Q{n}", "BSC035N10NS5", "BSC035N10NS5ATMA1", TDSON,
               "NMOS_TDSON", "S S S G D", [s, s, s, g, d])


def nfet(n, mpn, gate, drain, source, smd=False):
    if smd:
        return add(f"Q{n}", mpn, mpn, SOT + "SOT-23", "NMOS_SOT", "G S D", [gate, source, drain])
    return add(f"Q{n}", mpn, mpn, TO220, "NMOS_TO220", "G D S", [gate, drain, source])


def shunt(n, mpn, a, p, m, b):
    if mpn.startswith("WSK"):
        suffix = "119" if "5L000" in mpn else "221"
        fp = f"C1:WSK2512_T{suffix}"
        return add(f"R{n}", mpn, mpn, fp, "Vishay_4T", "F+ K+ F- K-", [a, p, b, m])
    return add(f"R{n}", mpn, mpn, "C1:CSS4J_4026R", "Bourns_4T", "F+ K+ K- F-", [a, p, m, b])


def ina(n, supply, gnd, positive, negative, bias, out):
    ic(n, "INA241A3IDDFR", "C1:DDF0008A", "IN- GND REF1 GND >OUT *VS REF2 IN+",
       [negative, gnd, gnd, gnd, out, supply, bias, positive])
    bypass(n, supply, gnd)


def cmp4(n, v, g, channels):
    # TLV9024 physical pad order is B A V+ A- A+ B- B+ C- C+ D- D+ GND D C.
    a, b, c1, d = channels
    ic(n, "TLV9024PWR", PW14, "=B =A *V+ A- A+ B- B+ C- C+ D- D+ *GND =D =C",
       [b[2], a[2], v, *a[:2], *b[:2], *c1[:2], *d[:2], g, d[2], c1[2]])
    bypass(n, v, g)


def cmp2(n, v, g, a, b):
    # Entries are IN-, IN+, OUT. All comparator outputs require external pulls.
    ic(n, "TLV9022DDFR", DDF, "=A A- A+ *GND B+ B- =B *V+",
       [a[2], a[0], a[1], g, b[1], b[0], b[2], v])
    bypass(n, v, g)


def timer(n, trig, output, v, g, code, k, wd=False):
    hi, lo = {2: ("976k", "182k"), 5: ("1M", "523k"), 6: ("1M", "681k"), 7: ("1M", "887k")}[code]
    setpin, divpin = f"SET{n}", f"DIV{n}"
    ic(n, "LTC6993IS6-" + ("2" if wd else "1") + "#TRMPBF", TS6, "TRIG *GND SET DIV *V+ >OUT",
       [trig, g, setpin, divpin, v, output], f"DIVCODE {code} / SET {k}")
    bypass(n, v, g)
    r(n, k, setpin, g)
    divider(n + 1, hi, lo, v, divpin, g, False)


def logic4(n, fn, gates, v=V, g=G):
    family = "HC" if v == B else "LVC"
    mpn = f"SN74{family}{fn}" + ("A" if family == "LVC" else "") + "PWR"
    assert fn in ("08", "32", "00")
    a, b, c1, d = list(gates) + [(g, g, NC)] * (4 - len(gates))
    ic(n, mpn, PW14, "1A 1B >1Y 2A 2B >2Y *GND >3Y 3A 3B >4Y 4A 4B *VCC",
       [*a, *b, g, c1[2], *c1[:2], d[2], *d[:2], v])
    bypass(n, v, g)


def logic3(n, gates, v=V, g=G):
    family = "HC11" if v == B else "LVC11A"
    a, b, c1 = list(gates) + [(g, g, g, NC)] * (3 - len(gates))
    ic(n, f"SN74{family}PWR", PW14, "1A 1B 2A 2B 2C >2Y *GND >3Y 3A 3B 3C >1Y 1C *VCC",
       [a[0], a[1], *b, g, c1[3], *c1[:3], a[3], a[2], v])
    bypass(n, v, g)


def inv(n, gates, v=V, g=G):
    mpn = "SN74HC14PWR" if v == B else "SN74LVC14APWR"
    a, b, c1, d, e, f = list(gates) + [(g, NC)] * (6 - len(gates))
    ic(n, mpn, PW14, "1A >1Y 2A >2Y 3A >3Y *GND >4Y 4A >5Y 5A >6Y 6A *VCC",
       [*a, *b, *c1, g, *d[::-1], *e[::-1], *f[::-1], v])
    bypass(n, v, g)


def dff(n, a, b, v=B, g=N):
    # Clear_n, D, CLK, Q, Q_n. Unused PRE_n tied HIGH.
    mpn = "SN74HC74PWR" if v == B else "SN74LVC74APWR"
    ic(n, mpn, PW14,
       "~{1CLR} 1D 1CLK ~{1PRE} >1Q >~{1Q} *GND >~{2Q} >2Q ~{2PRE} 2CLK 2D ~{2CLR} *VCC",
       [*a[:3], v, *a[3:], g, b[4], b[3], v, b[2], b[1], b[0], v])
    bypass(n, v, g)
