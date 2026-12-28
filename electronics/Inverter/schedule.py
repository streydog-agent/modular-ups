"""Generated pin and assembly schedules, always carrying the design hold."""
import io
from circuit import *


def csvfile(columns,lines):
    f=io.StringIO(newline="")
    w=csv.writer(f,lineterminator="\n")
    w.writerow(columns.split(","))
    for line in lines:
        assert len(line)==len(columns.split(",")),line
        w.writerow(line)
    return f.getvalue()


def endpoints():
    data=rows(ROOT/"verification/distributed/fit/Pins.csv")
    other={r["pin"]:r for r in data if r["side"]=="A"}
    ports=[]
    for item in data:
        if item["side"]!="INV":
            continue
        pin=item["pin"]
        ref="JINV1" if item["connector"]=="JINV" else "J9106"
        mate=other[pin]
        name=products[ref].nets[pin]
        assert ("BUS48" if name=="P1" else name)==item["net"]==mate["net"]
        assert (item["Y_mm"],item["Z_mm"])==(mate["Y_mm"],mate["Z_mm"])
        action={"P1":"F2101.1 upstream of SUM","P2":"P2 permanent, NT91001.1",
                "S1":"U2201.13","S2":"U2201.12","S3":"U9122.1","S4":"U9122.3",
                "S5":"U9123.1","S6":"U9123.3","S7":"S90007.11","S8":"R9115.2 / U9121.3",
                "S9":"S90008.11","S10":"R9116.2","S11":"empty","S12":"empty","C1":"R2207.1",
                "C2":"R2206.1","C3":"R2206.2","C4":"R2207.2 / U2201.9"}[pin]
        ports.append([ref+"."+pin,name,mate["connector"]+"."+pin,mate["net"],item["connector"]+"."+pin,
                      item["Y_mm"],item["Z_mm"],item["candidate"],action,"C4","HOLD"])
    assert len(ports)==18
    for i,(net,remote,z,pick) in enumerate([(G,"AC_P2",24,"J9106.P2"),(F,"AC_REF",36,"JINV1.C4")]):
        ref=f"J{9191+i}"
        assert products[ref].nets["1"]==net
        ports.append([ref+".1",net,f"J{9193+i}.1",remote,"new challenge",172,z,
                      "2.30 mm flush target",pick,"C4","HOLD"])
    return csvfile("Inverter,Net,Mate,Remote_net,B7,Y_mm,Z_mm,Contact,Destination,Owner,State",ports)


def controller():
    p=products["U2202"]
    remarks={
        2:"Fresh operator edge after AC_VALID and both physical gap tests",
        4:"Manual yoke, fresh field and DC preconditions for INV_REQ",
        5:"8 MHz bypass to 120 MHz CPU, APB2 120 MHz",
        7:"Wired reset. Hard clear, no refresh of retained start history",
        8:"Watch A execution renewal, external 256 us nominal",
        9:"Watch B separate progress, external 256 us nominal",
        10:"Reset input, hardware also asserts NRST",
        11:"Fresh hand action after powered S7 and cold proof",
        12:"Active-low RUN A raw. EXTI0 timestamp",
        13:"Active-low RUN B raw. EXTI1 timestamp",
        18:"PA4 GPIO active-low CS, MCP3204",
        19:"AF5 SPI1 SCK at 937.5 kHz",
        20:"AF5 SPI1 MISO",
        21:"AF5 SPI1 MOSI",
        22:"TLV9020 hard high veto",
        23:"ADC2_IN11 signed post-cut L-N, 1/222 V/V plus 1.5 V",
        24:"Cold contact and quiet proofs after valid LIMIT test",
        25:"ADC1_IN12 signed average line current, 0.100 V/A plus 1.5 V",
        34:"Replaces retired dump NC. S7 one-way code, before 1988",
        35:"Dual hardware burden challenge only, disarmed",
        36:"Both independent limits. Never authority alone",
        38:"Require qualified probe before FEED_REQ",
        39:"Require actual barrier output before PRE_REQ",
        40:"Both residual and dwell conditions before MAIN_REQ",
        41:"Require actual loaded bypass after PRE_REQ release",
        42:"Guard first stage, requires new AC consent",
        43:"Guard second stage only after prior stage proof",
        45:"AF9 FDCAN1_RX, 60 MHz kernel",
        46:"AF9 FDCAN1_TX, ISO CAN FD 1/5 Mbit/s",
        49:"SWD only, isolated cold fixture",
        50:"SWD only, isolated cold fixture",
        51:"Release JTAG and confirm tach edges",
        55:"Both AC stages released witnesses and actual outlet voltage",
        56:"Release debug function and measure actual receipt",
        57:"Release debug function and measure actual receipt",
        59:"Outlet guard and initial gap proofs before AC consent",
        60:"Require first NC mirror release with outlet quiet before B",
        61:"BOOT0 10k down, no grant role"}
    output=[]
    for pin,signal in p.nets.items():
        n=int(pin)
        role=p.types[pin]
        default="command low" if role=="output" else "absent invalid"
        if n in (18,46):
            default="high"
        if role in ("power_in","no_connect") or signal==X:
            default="none"
        output.append([p.ref,pin,p.pads[pin],signal,role,default,remarks.get(n,signal),"HOLD"])
    return csvfile("Device,Pin,Pad,Net,Mode,Default,Function,State",output)


def footprints(b):
    from math import hypot
    from collections import Counter
    from native import library_file
    import re
    # Bounding rectangles on the native library only. No PCB or placement is implied.
    area=[]
    for name,count in sorted(Counter(b.footprints.values()).items()):
        if not name:
            continue
        xy=[]
        for block in re.split(r'\(fp_',library_file(name).read_text())[1:]:
            if '(layer "F.CrtYd")' not in block:
                continue
            pts=[tuple(map(float,q)) for q in re.findall(
                r'\((?:start|end|center|mid|xy)\s+([-\d.]+)\s+([-\d.]+)\)',block)]
            if block.startswith("circle"):
                (x,y),(a,t)=pts[:2]
                r=hypot(a-x,t-y)
                pts=[(x-r,y-r),(x+r,y+r)]
            xy.extend(pts)
        if not xy:
            # The C1 Kelvin land has F.Fab, and some older lands omit F.CrtYd.
            for pin in re.split(r'\(pad\s+"',library_file(name).read_text())[1:]:
                x,y,w,h=map(float,re.search(r'\(at\s+([-\d.]+)\s+([-\d.]+)[^)]*\)\s*\(size\s+([-\d.]+)\s+([-\d.]+)',pin).groups())
                xy.extend([(x-w/2,y-h/2),(x+w/2,y+h/2)])
            source="Pad extent only"
        else:
            source="Courtyard"
        assert xy,name
        dx,dy=[max(a)-min(a) for a in zip(*xy)]
        assert dx>0 and dy>0
        area.append([name,count,f"{dx:.3f}",f"{dy:.3f}",f"{count*dx*dy:.3f}",source,"HOLD"])
    print(f"Module lower box sum {sum(float(p[4]) for p in area):.1f} mm2")
    return csvfile("Library_land,Count,X_mm,Y_mm,Sum_mm2,Basis,State",area)


def assembly(b):
    from collections import Counter
    parts,netlist,wires=[],[],[]
    install=[]
    def account(ref,mpn,n,detail,cat):
        install.append([ref,mpn,n,detail,cat,"HOLD"])
    counts=Counter()
    for ref,p in sorted(b.wires.items()):
        fit=b.assembly[ref]
        land=b.footprints[ref]
        if fit=="DNP":
            cat="DNP"
        elif fit=="LAND":
            cat="Probe" if ref.startswith("TP") else "Harness land" if ref.startswith("J") else "Star"
        elif not land:
            cat="Wired"
        elif ref.startswith(("U","Q","D","X")):
            cat="Active"
        elif ref.startswith(("K","F")) and not ref.startswith("FB"):
            cat="Relay or link"
        else:
            cat="Passive"
        counts[cat]+=1
        parts.append([ref,b.values[ref],b.models[ref],land,int(fit=="FIT"),fit,cat,b.sheets[ref],"HOLD"])
        nets=" ".join(f"{i}={v}" for i,v in products[ref].nets.items())
        assert dict(x.split("=") for x in nets.split())==p
        netlist.append([ref,fit,b.values[ref],land,nets,"HOLD",b.sheets[ref],b.purposes[ref],b.bypass[ref] or ""])
        if fit=="FIT" and ref not in ("J9106","JINV1"):
            account(ref,b.models[ref],1,b.purposes[ref],cat)
        if ref in terminals:
            remote,section=terminals[ref]
            assert b[remote]==b[ref+".1"]
            wires.append([ref+".1",remote,b[remote],section,land,"HOLD"])
    for ref,mpn,qty,purpose in [
            ("J9106","1327FP",1,"P1 housing"),("J9106","1327G6FP",1,"P2 housing"),
            ("J9106","261G3-LPBK",2,"P1 and P2 contacts"),
            ("J9106","43020-1200",1,"Signal housing, S11 and S12 empty"),
            ("J9106","43031-0002",10,"Signal pins"),("JINV1","P70-1000045R",4,"C1 through C4 springs"),
            ("J402","SXH-001T-P0.6",2,"JST XH remote contacts, confirm exact mating variant"),
            ("U2572","ZHR-3",1,"Velocity probe housing"),
            ("U2572","SZH-002T-P0.5",3,"Velocity probe contacts, AWG26"),
            ("S90007 S90008 S90012","D4DS-K1",3,"Dedicated actuators, not locks"),
            ("S9150 S9151 S9152","ZB4BS844",1,"Red latching operator, verify third NC block"),
            ("S2630","ZB4BA3",1,"DC operator"),("S2631","ZB4BA2",1,"Reset operator"),
            ("S2632","ZB4BA3",1,"Separate attended outlet operator"),
            ("S2630 S2631 S2632 S9150","ZB4BZ009",4,"Operator collars"),
            ("K2401","16 mm2 flexible insulated pair",1,"Two 14–22 mm2 leads, M4 at both ends"),
            ("K2401","16 mm2 M4 copper compression lug",4,"Check stud fit and cover"),
            ("QF90001","TH35-7.5 rail segment",1,"Breaker retention and clearances")]:
        account(ref,mpn,qty,purpose,"Assembly")
    for ref,n,note in [
            ("W_END",1,"Short paired harness per WireEnds plus field-only jumpers, clamps and strain relief"),
            ("INV90001",1,"PE bond hardware, separate captive blank, GFCI access and approved cradle"),
            ("S90009 S90010",1,"Dedicated profile tongue, tag and OFF/ON yoke, no appliance modification"),
            ("S90008 S90012",2,"Fail-secure mechanical locks retain dock and power outlet through total power loss"),
            ("Q98705..Q98712",2,"Separate guarded DC heat spreaders and eight insulated interfaces"),
            ("R2401..R2404",4,"Resistor thermal interfaces and sink, pulse and continuing drain"),
            ("B2560",1,"Guarded duct, retainer and calibrated U2572 nozzle"),
            ("C2111..C2116",6,"Snap-in restraints and vent clearance"),
            ("Inverter",1,"Board set and fire, voltage, clearance and service barriers, no placement")]:
        account(ref,"Unselected",n,note,"Mechanical gap")
    print("Symbols",dict(sorted(counts.items())),"fitted",sum(r[4] for r in parts),
          "installed units before unselected mechanical gaps",sum(r[2] for r in install if r[4]!="Mechanical gap"))
    return {"BOM.csv":csvfile("Ref,Value,Candidate_MPN,Footprint,Kit,Population,Class,Sheet,State",parts),
            "Netlist.csv":csvfile("Ref,Population,Value,Footprint,Pin_nets,State,Sheet,Function,Bypass",netlist),
            "Installation.csv":csvfile("Ref,Candidate_MPN,Kit,Function,Class,State",install),
            "WireEnds.csv":csvfile("Board,Field,Net,Conductor,Land,State",wires),
            "Size.csv":footprints(b),"Endpoints.csv":endpoints(),"MCU.csv":controller(),
            "Aperture.csv":aperture(b)}


def aperture(b):
    # DS21298E, Figure 6-1. SPI mode zero. Different LOAD padding allows 24 clocks.
    intervals=[]
    data=[(1,5,-123.0),(3,5,-95.5),(0,5,-68.0),(2,3,-43.0)]
    first=[round(120*us)-128*(pad+6) for ch,pad,us in data]
    for k,(ch,pad,us) in enumerate(data):
        word=(0b11000|ch)<<(24-pad-5)
        discard=5-pad
        cs=first[k]
        end=cs+24*128+24
        margin=((first[(k+1)%4]+(15000 if k==3 else 0)-end)/120)*1000-725.
        assert margin>0 and end<0
        for code in range(4096):
            received=(code<<discard)+((1<<discard)-1)
            assert (received>>discard)&4095==code
            assert not (received>>(12+discard))&1
        intervals.append([ch,b[f"U2103.{ch+1}"],f"{word:06X}",discard,cs,us,end,f"{margin:.3f}","HOLD"])
    return csvfile("CH,Net,Tx_hex,Shift_right,Start_tick,Sample_us,End_tick,High_margin_ns,State",intervals)
