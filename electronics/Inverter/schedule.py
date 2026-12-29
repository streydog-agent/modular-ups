"""Generated pin and assembly schedules, always carrying the design hold."""
import io
from circuit import G, F, ROOT, products, rows
import csv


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
        # B7 locates the cavities. The C4 assignment can supersede older pin names there.
        remote={"P2":"AP2_METAL","INTERLOCK":"INTERLOCK_A","REF_TEST":"TEST_A",
                "CLK_A":"CLK_P_A","CLK_B":"CLK_N_A","CLK_R_ISO":"ARF_METAL"}.get(name,name)
        assert (item["Y_mm"],item["Z_mm"])==(mate["Y_mm"],mate["Z_mm"])
        action={"P1":"F2101.1", "P2":"INV90001.DCN",
                "S1":"R2205.1", "S2":"R2205.2", "S3":"U9122.1", "S4":"U9122.2",
                "S7":"S90007.11", "S8":"R9115.2", "C1":"R2207.1",
                "C2":"R2206.1", "C3":"R2206.2", "C4":"R2207.2"}.get(pin, "empty")
        assert (action=="empty") == (name=="NC")
        contact="43020-1200 / empty cavity" if name=="NC" else item["candidate"]
        ports.append([ref+"."+pin,name,mate["connector"].replace("J9105A","JA9105")+"."+pin,remote,item["connector"]+"."+pin,
                      item["Y_mm"],item["Z_mm"],contact,action,"C4","HOLD"])
    assert len(ports)==18
    for i,(net,remote,z,pick) in enumerate([(G,"AC_P2",24,"J9106.P2"),(F,"AC_REF",36,"JINV1.C4")]):
        ref=f"J{9191+i}"
        assert products[ref].nets["1"]==net
        ports.append([ref+".1",net,f"J{9193+i}.1",remote,"new challenge",172,z,
                      "2.30 mm flush target",pick,"C4","HOLD"])
    return csvfile("Inverter,Net,Mate,Remote_net,B7,Y_mm,Z_mm,Contact,Destination,Owner,State",ports)


def category(ref):
    p=products[ref]
    if p.fit=="LAND":
        return "Harness land"
    if not p.land:
        return "Wired"
    return "Passive" if ref.startswith("R") else "PhotoMOS"


def assembly(board):
    bom, netlist, install=[], [], []
    for ref in sorted(products):
        p=products[ref]
        pins=" ".join(f"{n}={board.wires[ref][n]}" for n in p.pads)
        netlist.append([ref,p.fit,p.value,p.land,pins,"HOLD",p.page,p.duty,p.bypass])
        bom.append([ref,p.value,p.mpn,p.land,int(p.fit=="FIT"),p.fit,category(ref),p.page,"HOLD"])
        if p.fit=="FIT" and ref not in ("J9106","JINV1","W90001"):
            install.append([ref,p.mpn,1,p.duty,category(ref),"HOLD"])
    # Expand port aggregates once. Additional pieces do not alter the device count.
    hardware=[
        ("J9106","1327FP",1,"P1 housing"),
        ("J9106","1327G6FP",1,"P2 housing"),
        ("J9106","261G3-LPBK",2,"P1 and P2 contacts"),
        ("J9106","43020-1200",1,"Signal housing with six empty cavities"),
        ("J9106","43031-0002",6,"S1 through S4 plus S7 and S8"),
        ("JINV1","P70-1000045R",4,"C1 through C4 springs"),
        ("J402","SXH-001T-P0.6",2,"Two RC terminals. Verify crimp and wire gauge"),
        ("S90007 S90008","D4DS-K1",2,"One key per switch. Check actuation and retention"),
        ("S9150","ZB4BS844",1,"Red latching stop operator"),
        ("S9150","ZB4BZ009",1,"Stop collar"),
        ("J9301 J9302 W90001","12 AWG three-conductor flexible cord",1,"Field cord including W90001 earth"),
        ("QF90001","TH35-7.5 rail segment",1,"Breaker retention and clearances"),
    ]
    install.extend([ref,mpn,qty,duty,"Assembly","HOLD"] for ref,mpn,qty,duty in hardware)
    for ref,duty in [
        ("F2101","Fuse holder, insulated DC pair, matched crimp ends and shrouds"),
        ("J402 J9106","Signal and retained remote harness with strain relief"),
        ("INV90001","PE hardware, captive socket blank, GFCI access and ventilated restraint"),
        ("S90008","Mechanical lock and seat hardware"),
        ("QF90001","Branch enclosure, cord grips and PE bonding"),
        ("J9191 J9192","Low-energy carrier, two captive targets and wire transitions"),
    ]:
        install.append([ref,"Unselected",1,duty,"Mechanical gap","HOLD"])
    return {
        "BOM.csv":csvfile("Ref,Value,Candidate_MPN,Footprint,Kit,Population,Class,Sheet,State",bom),
        "Netlist.csv":csvfile("Ref,Population,Value,Footprint,Pin_nets,State,Sheet,Function,Bypass",netlist),
        "Installation.csv":csvfile("Ref,Candidate_MPN,Kit,Function,Class,State",install),
        "Endpoints.csv":endpoints(),
    }
