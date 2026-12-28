"""Inverter primitives, adapted from C2. All terminal numbers are physical, NC pins stay in the design."""
from dataclasses import dataclass, field
from pathlib import Path
from collections import defaultdict
import csv

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REVIEW = ROOT / "verification/distributed/review"
G, V, S, W, I, F, X = "P2 V3V3 V5 V12 ISO5 CLK_R_ISO NC".split()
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
            if types[number] == "passive" and padlist[keys.index(number)] == "NC":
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


def timer(n, signal, result, code, setting, *, once=False):
    """LTC6993 Table 1. No shared capacitor, reset or supply-dependent timing input."""
    base = f"T{n}_"
    chip(n, "LTC6993IS6-"+("1" if once else "2")+"#TRMPBF", SOT+"TSOT-23-6",
         "TRIG GND SET DIV VCC OUT", [signal,G,base+"SET",base+"DIV" if code else G,V,result],
         inputs=(1,4),supplies=(2,5),out=(6,))
    res(10*n, setting, base+"SET", G)
    if code==0:
        return
    a,b = {1:("976K","102K"),6:("1M","681K"),2:("976K","182K"),3:("1M","280K"),4:("1M","392K"),5:("1M","523K"),7:("1M","887K")}[code]
    res(10*n+1,a,V,base+"DIV")
    res(10*n+2,b,base+"DIV",G)


def schmitt(n, a, b, ya, yb):
    chip(n,"SN74LVC2G17DCKR",DCK6,"A1 GND A2 Y2 VCC Y1",
         [a,G,b,yb,V,ya],inputs=(1,3),out=(4,6),supplies=(2,5))


def inv2(n, a, b, ya, yb):
    # DCK6. Pair sections only within one function and one A/B channel.
    chip(n,"SN74LVC2G14DCKR",DCK6,"A1 GND A2 Y2 VCC Y1",
         [a,G,b,yb,V,ya],inputs=(1,3),out=(4,6),supplies=(2,5))


def nor2(n,a,b,y):
    chip(n,"SN74LVC1G02DCKR",DCK5,"A B GND Y VCC",[a,b,G,y,V],
         inputs=(1,2),supplies=(3,5),out=(4,))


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


def pull(n, name, source=V, val="10K"):
    res(n,val,source,name)


def down(n, name, val="10K"):
    res(n,val,name,G)


def hold(n, source, output, role, *, val="1K", low=True):
    """Fabrication stop. This unpopulated series component is a real open circuit."""
    res(n,val,source,output,omit=True,role=role)
    if low:
        down(n+1,output)


def signal(n, mpn, a,b, *, role="", fit="FIT", pads="A B", ids=None):
    return add("S"+str(n),mpn,mpn,"",mpn,pads,[a,b],role,ids=ids,fit=fit)


def shunt(n,mpn,force,base,end):
    return add("R"+str(n),mpn,mpn,
               "C1:CSS4J_4026R" if "4026R" in mpn else "WireHands:CSS4J_4026_K_Q01",
               "CSS4J","F+ K+ K- F-",[force,base+"_KP",base+"_KN",end],
               "Separate Kelvin pickups at inner lands")


def fuse(n,amps,a,b):
    large=amps>=20
    return add("F"+str(n),f"{amps}A   324",f"0324{amps:03}.MXP",
               "C4:LF324_20A" if large else "C1:Littelfuse_324_Axial","Fuse","IN OUT",[a,b],
               "Trial link only. DC clearing and thermal coordination required")


def fuse12(n,amps,a,b):
    add("F"+str(n),f"{amps}A",f"0467{amps:03}.NR","Fuse:Fuse_1206_3216Metric","Fuse","IN OUT",[a,b],
        "Conditional local protection, check available current")


def highcap(n,a,b=G,link=""):
    add("C"+str(n),"2u2 100V X7R","C1210C225K1RACTU","Capacitor_SMD:C_1210_3225Metric",
        "Capacitor","1 2",[a,b],"Verify effective minimum across bias and temperature",bypass=link)


def can(n,value,mpn,land,a,b=G):
    add("C"+str(n),value,mpn,"Capacitor_THT:CP_Radial_"+land,"Polar","+ -",[a,b])


def inv(n,a,y):
    chip(n,"SN74LVC1G14DCKR",DCK5,"NC A GND Y VCC",[X,a,G,y,V],
         inputs=(2,),supplies=(3,5),out=(4,))


def gate(n,a,b,y, *,either=False):
    chip(n,"SN74LVC1G"+("32" if either else "08")+"DCKR",DCK5,"A B GND Y VCC",[a,b,G,y,V],
         inputs=(1,2),supplies=(3,5),out=(4,))


def nand8(n,values,result):
    as_list=values.split()
    assert 2<=len(as_list)<=8
    p=as_list+[V]*(8-len(as_list))
    chip(n,"SN74HCS30PWR",PW,"A B C D E F GND Y_N NC NC G H NC VCC",
         [*p[:6],G,result,X,X,*p[6:],X,V],inputs=(1,2,3,4,5,6,11,12),out=(8,),
         supplies=(7,14),left=(1,2,3,4,5,6,11,12,7))


def allof(n,values,result):
    vals=values.split()
    if len(vals)==2:
        gate(n,*vals,result)
    elif len(vals)==3:
        and3(n,*vals,result)
    elif len(vals)<=7:
        # A single triple 3-input package implements 4–7 inputs. Unused
        # inputs are tied high within the same channel. No shared interlock.
        vals.extend([V]*(7-len(vals)))
        triples(n,(*vals[:3],f"GA{n}"),(*vals[3:6],f"GB{n}"),
                (f"GA{n}",f"GB{n}",vals[6],result))
    else:
        nand8(n,values,f"NG{n}")
        inv(n+1,f"NG{n}",result)


def dff(n,d,clk,clear,q,qbar=X):
    chip(n,"SN74LVC1G74DCUR",DCU,"CLK D QB GND Q CLR_N PRE_N VCC",
         [clk,d,qbar,G,q,clear,V,V],inputs=(1,2,6,7),out=(3,5),supplies=(4,8),left=(1,2,6,7))


def ref(n, rail, *, voltage=3):
    # REF50 family uses pin 5 TRIM/NR, not a ground. Use V5 for Vref headroom.
    chip(n,"REF"+("5030" if voltage==3 else "5025")+"AIDR",S8,
         "DNC VIN TEMP GND TRIM VOUT NC DNC",[X,S,X,G,X,rail,X,X],
         supply=S,supplies=(2,4),src=(6,))
    cap(n*10,"10u",rail)


def buffer(n,source,output,supply=S):
    chip(n,"TLV9061IDBVR",DBV,"OUT V- IN+ IN- V+",[output,G,source,output,supply],
         supply=supply,inputs=(3,4),out=(1,),supplies=(2,5))


caps.update({
    "68p":("0603","50V C0G","C0603C680J5GACTU"),
    "4n7":("0805","25V C0G","C0805C472J3GACTU"),
})
def logic(n, model, pins, groups, assignments):
    """One package per call. A tuple gives inputs then output for each physical gate."""
    wires, ins, outs, left = {7:G,14:V}, [], [], []
    assert 0 < len(assignments) <= len(groups)
    for i,group in enumerate(groups):
        entry = assignments[i] if i<len(assignments) else [G]*(len(group)-1)+[X]
        assert len(entry) == len(group), (n,entry)
        wires.update(zip(group,entry))
        ins.extend(group[:-1])
        outs.append(group[-1])
    # On a package with three three-input gates, put supplies on the output side.
    chip(n,model,PW,pins,[wires[k] for k in range(1,15)],
         inputs=ins,out=outs,supplies=(7,14),left=ins)


def triples(n,*terms):
    logic(n,"SN74HCS11PWR","1A 1B 2A 2B 2C 2Y GND 3Y 3A 3B 3C 1Y 1C VCC",
          [(1,2,13,12),(3,4,5,6),(9,10,11,8)],terms)


def two(n,*terms,op="08"):
    logic(n,f"SN74LVC{op}APWR","1A 1B 1Y 2A 2B 2Y GND 3Y 3A 3B 4Y 4A 4B VCC",
          [(1,2,3),(4,5,6),(9,10,8),(12,13,11)],terms)


def invert(n,*terms):
    logic(n,"SN74LVC14APWR","1A 1Y 2A 2Y 3A 3Y GND 4Y 4A 5Y 5A 6Y 6A VCC",
          [(1,2),(3,4),(5,6),(9,8),(11,10),(13,12)],terms)


def dual(n,a,b):
    # Order per section is clear low / data / rising clock / Q / complementary Q.
    def seq(clr,d,clk,q,qn):
        return [clr,d,clk,V,q,qn]
    chip(n,"SN74LVC74APWR",PW,"1CLR_N 1D 1CLK 1PRE_N 1Q 1Q_N GND 2Q_N 2Q 2PRE_N 2CLK 2D 2CLR_N VCC",
         seq(*a)+[G]+seq(*b)[::-1]+[V],inputs=(1,2,3,4,10,11,12,13),
         out=(5,6,8,9),supplies=(7,14),left=(1,2,3,4,13,12,11,10))



def isolated_voltage(n,base,sample,high_ret,diagnostic):
    """AMC3330 SBASA34B fig 7-5. No sharing of generated high-side rails."""
    top=base+"_DC"
    reg=base+"_LDO"
    low=base+"_REG"
    chip(n,"AMC3330DWER","C4:DWE0016A",
         "DOUT DG_H LDI_H NC LDO_H INP INN HGND GND OUTN OUTP VDD LDO_L DIAG DG_L DIN",
         [top,high_ret,top,X,reg,sample,high_ret,high_ret,G,base+"_M",base+"_P",V,low,diagnostic,G,low],
         bypass=False,supplies=(3,9,12,15,16),out=(10,11),src=(1,5,13),inputs=(6,7),drain=(14,))
    for j,(rail,ground,values) in enumerate([(V,G,["1n","1u"]),(low,G,["100n"]),
                                             (top,high_ret,["1n","1u"]),(reg,high_ret,["1n","100n"])]):
        for i,v in enumerate(values):
            cap(n*10+j*2+i,v,rail,ground,link=f"U{n}")


def diff(n, pos, neg, midpoint, result):
    """Unity differential receiver centered on a low-impedance local reference."""
    a=result+"_N"
    b=result+"_P"
    for i,(u,v) in enumerate([(neg,a),(result,a),(pos,b),(midpoint,b)]):
        res(10*n+i,"10K",u,v,precision=True,mpn="RT0603BRD0710KL")
    chip(n,"OPA388IDBVR",DBV,"OUT V- IN+ IN- V+",[result,G,b,a,S],supply=S,
         inputs=(3,4),supplies=(2,5),out=(1,))


def half(n,plus,minus,result):
    # V = REF_HALF + (plus - minus) / 2. Separate attenuation and feedback arms.
    pos,neg=result+"_SUM_P",result+"_SUM_M"
    for i,(val,u,v) in enumerate([("20K",minus,neg),("10K",result,neg),("20K",plus,pos),
                                   ("10K","HALF_REF",pos)]):
        res(n*10+i,val,u,v,precision=True)
    chip(n,"OPA388IDBVR",DBV,"OUT V- IN+ IN- V+",[result,G,pos,neg,S],supply=S,
         inputs=(3,4),supplies=(2,5),out=(1,))
