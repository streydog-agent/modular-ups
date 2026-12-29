"""C2 station data. All terminal numbers are physical, NC pins stay in the design."""
from dataclasses import dataclass, field
from pathlib import Path
from collections import defaultdict
import csv

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REVIEW = ROOT / "verification/distributed/review"
G, V, S, W, I, F, X = "PGND V3V3_LOCAL V5_LOCAL V12_LOCAL ISO5 CLK_R_ISO NC".split()
SO = "Package_SO:"
SOT = "Package_TO_SOT_SMD:"
DCK5, DCK6 = SOT+"SOT-353_SC-70-5", SOT+"SOT-363_SC-70-6"
DGK = SO+"VSSOP-8_3x3mm_P0.65mm"
DCU = "WireHands:DCU0008"
S8 = SO+"SOIC-8_3.9x4.9mm_P1.27mm"
DW = SO+"SOIC-16W_7.5x10.3mm_P1.27mm"
PW = SO+"TSSOP-14_4.4x5mm_P0.65mm"
WIRE = "WireHands:SolderWirePad_1x01_SMD_1x2mm"
PAD = "TestPoint:TestPoint_Pad_D1.5mm"
DBV = SOT+"SOT-23-5"
DDF = SOT+"Texas_DDF0008A_SOT-8_1.6x2.9mm_P0.65mm"
products, diagrams, terminals = {}, {}, {}
loads = defaultdict(set)
current = None
section = None


@dataclass
class Diagram:
    heading: str
    note: str
    columns: list = field(default_factory=list)


@dataclass
class Device:
    ref: str
    value: str
    mpn: str
    land: str
    name: str
    pads: dict
    nets: dict
    types: dict
    page: str
    fit: str
    duty: str
    left: tuple
    bypass: str = ""


def rows(file):
    with file.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def sheet(key, heading, note):
    global current
    assert key not in diagrams
    diagrams[key] = Diagram(heading, note)
    current = key


def block(title, *notes):
    global section
    section = []
    diagrams[current].columns.append((title, notes, section))


def add(ref, value, mpn, land, name, pads, nets, duty="", *, ids=None, fit="FIT",
        left=None, out=(), drain=(), inputs=(), io=(), supplies=(), src=(), bypass=""):
    assert ref not in products, ref
    padlist = pads.split() if isinstance(pads, str) else pads
    wires = nets.split() if isinstance(nets, str) else nets
    keys = list(map(str, ids if ids is not None else range(1, len(padlist)+1)))
    assert len(keys) == len(padlist) == len(wires) == len(set(keys)), (ref, padlist, wires)
    assert all(w and " " not in w for w in wires), (ref, wires)
    if left is None:
        left = keys[:(len(keys)+1)//2]
    left = tuple(map(str, left))
    assert len(left) == len(set(left)) and set(left) <= set(keys)
    types = dict.fromkeys(keys, "passive")
    for kind, numbers in (("input", inputs), ("bidirectional", io), ("output", out),
                          ("open_collector", drain), ("power_in", supplies), ("power_out", src)):
        for n in numbers:
            assert types[str(n)] == "passive", (ref, n)
            types[str(n)] = kind
    for number, signal in zip(keys, wires):
        if signal != X:
            loads[signal].add(current)
        else:
            if types[number] == "passive":
                types[number] = "no_connect"
    product = products[ref] = Device(ref, value, mpn, land, name, dict(zip(keys, padlist)),
                                    dict(zip(keys, wires)), types, current, fit,
                                    duty or diagrams[current].columns[-1][0], left, bypass)
    section.append(ref)
    return product


def chip(n, mpn, land, pins, nets, duty="", *, bypass=True, supply=V, ground=G, **kwargs):
    ref = "U"+str(n)
    p = add(ref, mpn, mpn, land, mpn.split("#")[0], pins, nets, duty, **kwargs)
    if bypass:
        dec(n if "C"+str(n) not in products else "8"+str(n), supply, ground, ref)
    return p


metric = {"0603": "1608", "0805": "2012", "1206": "3216", "1210": "3225", "2512": "6332"}


def res(n, val, a, b, *, size="0603", precision=False, mpn=None, omit=False, role=""):
    # Yageo family ordering candidates. Installed ratio/temperature errors require proof.
    vendor = "RT"+size+"BRD07" if precision else "RC"+size+"FR-07"
    value = val+(" 0.1%" if precision else " 1%")
    if omit:
        value = "OPEN "+val
    return add("R"+str(n), value, mpn or vendor+val.upper()+"L",
               f"Resistor_SMD:R_{size}_{metric[size]}Metric", "Resistor", "1 2", [a,b], role,
               fit="DNP" if omit else "FIT")


def div(n, source, mid, upper, lower, ground=G, **kwargs):
    res(n, upper, source, mid, precision=True, **kwargs)
    res(n+1, lower, mid, ground, precision=True, **kwargs)


caps = {
    "22p": ("0603", "50V C0G", "C0603C220J5GACTU"),
    "1n": ("0603", "50V C0G", "C0603C102J5GACTU"),
    "10n": ("0805", "25V C0G", "C0805C103J3GACTU"),
    "100n": ("0603", "50V X7R", "C0603C104K5RACTU"),
    "1u": ("0805", "25V X7R", "GRM21BR71E105KA99L"),
    "4u7": ("0805", "16V X7R", "GRM21BR71C475KA73L"),
    "10u": ("1206", "25V X7R", "GRM31CR71E106KA12L"),
    "22u": ("1210", "25V X7R", "GRM32ER71E226KE15L"),
    "47u": ("1210", "10V X7R", "GRM32ER71A476KE15L"),
}


def cap(n, value, a, b=G, *, link="", role=""):
    size, rating, mpn = caps[value]
    return add("C"+str(n), value+" "+rating, mpn, f"Capacitor_SMD:C_{size}_{metric[size]}Metric",
               "Capacitor", "1 2", [a,b], role, bypass=link)


def dec(n, supply=V, ground=G, link=None):
    cap(n, "100n", supply, ground, link=link or "U"+str(n), role="Pin bypass")


def fet(n, gate, source, drain, mpn="BSS138LT1G"):
    return add("Q"+str(n), mpn, mpn, SOT+"SOT-23", "PMOS" if "84" in mpn else "NMOS",
               "G S D", [gate,source,drain], inputs=(1,))


def diode(n, k, a, mpn="BAV21W-7-F"):
    return add("D"+str(n), mpn, mpn, "Diode_SMD:D_SOD-123", "Diode", "K A", [k,a])


def tp(n, net):
    add("TP"+str(n), net, "Probe land", PAD, "Pad", "P", [net], "Guarded cold service", fit="LAND")


def endpoint(ref, net, dest, direction, domain, default, purpose, remote=None, route=None,
             owner="C3", land=WIRE):
    pad = ref+".1"
    assert pad not in terminals
    target = remote or net
    terminals[pad] = [pad,net,dest,target,route or "C2-"+ref,"HOLD",domain,direction,default,purpose,owner]
    add(ref, dest, "Wire land", land, "Wire", "P", [net], purpose, fit="LAND")


def external(n, net, dest, direction, purpose, default="low", domain="3V3 / PGND", **kwargs):
    endpoint("J"+str(n), net, dest, direction, domain, default, purpose, **kwargs)


def power(*numbers):
    for n in numbers:
        k, net, c1, remote, route, direction, domain, default, purpose = pairs[str(n)]
        land = "C1:Wire18" if n in (6815,6816) else WIRE
        endpoint(k,net,"Power."+c1+".1",direction,domain,default,purpose,remote,route,"C1",land)


def cur(num):
    return products["U"+str(num)]


# Independent of the live C1 generator. Check reciprocal links against both exports.
pairs = {}
for entry in rows(ROOT/"docs"/"relay-pairs.csv"):
    key = entry["Control"].split(".")[0]
    index = key.lstrip("JTP")
    signal, remote = entry["Net_C"], entry["Net_P"]
    site = entry["Power"].split(".")[0]
    route = {**{str(n):f"B{n-669:04d}" for n in range(670,678)},"681":"B0012","682":"B0013"}
    direction = {"in":"out","out":"in","return":"return","both":"both"}[entry["At_Power"]]
    dtype, off = "3V3 / PGND", "low"
    if index in ("670","671","674","681","683","684","6801","6802","6815","6816"):
        dtype = {"670":"3V3","671":"3V3","6815":"12V","6816":"12V"}.get(index,"5V")+" / PGND"
    if index in ("6801","6809","6815"):
        off="absent"
    if key.startswith("TP") or index.startswith("752") or index=="677":
        dtype, off = "Kelvin / analog", "invalid"
    if index in ("671","6802","6816"):
        off = "open inhibits"
    if index == "674":
        off = "wired veto"
    if index in ("675","681"):
        off = "no edges"
    note={"TEST_REQ":"Enrollment pulse only, R97702 open","AUX_HOLD":"MCU auxiliary hold only","JOIN_REQ":"Output resistor switch",
          "PRE_REQ":"Local resistor switch","K_OUT_REQ":"Output relay",
          "MAIN_REQ":"Input relay","SNS_HI":"R9670 Kelvin positive",
          "SNS_LO":"R9670 Kelvin negative","OUT_KP":"R502 Kelvin positive",
          "OUT_KN":"R502 Kelvin negative"}.get(signal,signal)
    pairs[index]=(key,signal,site,remote,route.get(index,"C1-"+site),direction,dtype,off,note)

def timer(n, signal, result, code, setting, *, once=False):
    """LTC6993 Table 1. No shared capacitor, reset or supply-dependent timing input."""
    base = f"T{n}_"
    chip(n, "LTC6993IS6-"+("1" if once else "2")+"#TRMPBF", SOT+"TSOT-23-6",
         "TRIG GND SET DIV VCC OUT", [signal,G,base+"SET",base+"DIV",V,result],
         inputs=(1,4),supplies=(2,5),out=(6,))
    a,b = {2:("976K","182K"),3:("1M","280K"),4:("1M","392K"),5:("1M","523K"),7:("1M","887K")}[code]
    res(10*n, setting, base+"SET", G)
    res(10*n+1,a,V,base+"DIV")
    res(10*n+2,b,base+"DIV",G)


def schmitt(n, a, b, ya, yb):
    chip(n,"SN74LVC2G17DCKR",DCK6,"A1 GND A2 Y2 VCC Y1",
         [a,G,b,yb,V,ya],inputs=(1,3),out=(4,6),supplies=(2,5))


def and3(n, a, b, c, y):
    chip(n,"SN74LVC1G11DCKR",DCK6,"A GND B Y VCC C",[a,G,b,y,V,c],
         inputs=(1,3,6),out=(4,),supplies=(2,5))


def cmp2(n, vin, gnd, neg1, pos1, neg2, pos2, out1, out2, device="TLV9022DGKR"):
    chip(n, device, DGK, "Y1 IN1- IN1+ GND IN2+ IN2- Y2 VCC",
         [out1,neg1,pos1,gnd,pos2,neg2,out2,vin],supply=vin,ground=gnd,
         inputs=(2,3,5,6),drain=(1,7),supplies=(4,8),left=(2,3,6,5))


def cmp4(n, vin, gnd, inputs, outputs):
    a,b,c,d = outputs
    chip(n, "TLV9024PWR", PW, "Y2 Y1 VCC I1- I1+ I2- I2+ I3- I3+ I4- I4+ GND Y4 Y3",
         [b,a,vin,*inputs,gnd,d,c], supply=vin,ground=gnd,
         inputs=range(4,12),drain=(2,1,14,13),supplies=(3,12),left=range(4,12))


def power_window(n, vin, ground, uv, ov, out, mpn="TPS3700DDCR"):
    chip(n,mpn,SOT+"SOT-23-6","OUTA GND INA+ INB- VCC OUTB",
         [out,ground,uv,ov,vin,out],supply=vin,ground=ground,drain=(1,6),inputs=(3,4),
         supplies=(2,5),left=(3,4,2))
