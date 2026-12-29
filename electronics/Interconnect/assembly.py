"""Derive wiring routes and kit quantities. Every terminal is a named native contact."""
from harness import *
from collections import Counter
from itertools import chain
from xml.etree import ElementTree as ET

HOLD="HOLD"
ELSEWHERE={"Power":"C1","Control":"C2","Inverter":"C4"}
SITES=("S01","S02","S03")


def flatten(doc):
    pins={}
    for net in doc.findall("nets/net"):
        word=net.get("name")
        name=NC if word.startswith("unconnected-") else word.split("/")[-1]
        for contact in net.findall("node"):
            ref=contact.get("ref")+"."+contact.get("pin")
            assert ref not in pins,ref
            pins[ref]=name
    return pins


def inspect(doc,out):
    export=flatten(doc)
    comp={item.get("ref"):item for item in doc.findall("components/comp")}
    assert comp.keys()==parts.keys(),(comp.keys()^parts.keys())
    assert len(doc.findall("design/sheet"))==len(pages)+1
    pins=[]
    expected={}
    for ref,p in parts.items():
        row=comp[ref]
        assert row.findtext("value")==p.value
        assert row.find("sheetpath").get("names")=="/"+p.page+"/"
        meta={m.get("name"):m.get("value") for m in row.findall("property")}
        assert "exclude_from_board" in meta and ("exclude_from_bom" not in meta)==bool(p.qty)
        assert (meta["MPN"],meta["Scope"],meta["Release"])==(p.code,p.scope,HOLD)
        for i,pin in p.pins.items():
            pad=ref+"."+i
            expected[pad]=p.nets[i]
            assert export[pad]==expected[pad],(pad,export[pad],expected[pad])
            pins.append([p.scope,p.page,pad,pin,export[pad],p.code,p.note,HOLD])
    assert expected==export
    out("Pins","Scope Sheet Pad Terminal Net Item Function State",pins)
    return export


def links(f,native,out):
    entries=[]
    for which,rows in tables.items():
        for pad,src in rows.items():
            claim,net=src["Link"],src["Net"]
            assert native[which][pad]==net,(pad,net,native[which][pad])
            if (which,pad) in locally:
                other=locally[which,pad].split(".",1)[1]
                assert native[which][other]==net,(pad,other,net,native[which][other])
                conn="Copper"
                ref=other
                far=which+"."+other
                run=net
            else:
                ref,run,far=board[which,pad]
                ref+=".1"
                assert f[ref]==run
                conn="Wire"
                if far.startswith(("Power.","Control.")):
                    m,dest=far.split(".",1)
                    assert tables[m][dest]["Link"]==claim
                    assert native[m][dest]==src["Remote_net"]
                    assert board[m,dest][1:]==(run,which+"."+pad)
                    conn="Pair"
                else:
                    assert far in f or far.startswith(("J101.","Tee.")),far
            entries.append([ELSEWHERE[which],pad,net,src["Direction"],claim,conn,ref,run,
                            far,src["Default"],src["Domain"],HOLD])
    out("Links","Board Pad Net Direction Id Connection Local_or_field Conductor Destination Default Domain State",entries)
    counts=Counter(e[5] for e in entries)
    assert counts["Pair"]==62 and counts["Wire"]==48,counts
    assert counts["Copper"]==0 and len(tables["Control"])==71 and len(tables["Power"])==39
    direct=[]
    for pad,src in tables["Power"].items():
        if not src["Mate"].startswith("Control."):
            continue
        other=src["Mate"].split(".",1)[1]
        a,run,_=board["Power",pad]
        b,run2,_=board["Control",other]
        assert run==run2 and f[a+".1"]==f[b+".1"]
        pair=tables["Control"][other]
        direct.append(["Relay",pad,src["Net"],a+".1",run,b+".1",other,
                       pair["Net"],src["Direction"],src["Change"],HOLD])
    contract=read(ROOT/"docs"/"relay-pairs.csv")
    assert len(direct)==len(contract)==31
    assert {(r["Power"],r["Net_P"],r["Control"],r["Net_C"],r["At_Power"]) for r in contract}=={
        (d[1],d[2],d[6],d[7],d[8]) for d in direct}
    assert len({d[4] for d in direct})==31
    out("Pairs","Source Power Net_P C3_from Conductor C3_to Control Net_C At_Power Function State",direct)


def mates(f,native,out):
    original=read(FIT/"Pins.csv")
    assert len(original)==72
    inv={e["Inverter"]:e for e in read(EL/"Inverter"/"Endpoints.csv")}
    assert len(inv)==20
    seats={}
    # Keep B7 contact geometry frozen. Apply the new population to all three mating faces.
    changed=set()
    for e in original:
        side=e["side"]
        # KiCad annotations require numeric suffixes. B7 labels used A/B suffixes.
        if side in ("A","B") and e["connector"]=="J9105"+side:
            e["connector"]="J"+side+"9105"
        if side!="Cap" and e["pin"] in {f"S{j}" for j in range(3,11)}:
            interlock="INTERLOCK" if side=="INV" else "INTERLOCK_"+side
            e["net"]={"S3":"LOAD_EN","S4":"LOAD_RET","S7":interlock,"S8":"INTERLOCK_R"}.get(e["pin"],NC)
            if e["net"]==NC:
                e["candidate"]=e["candidate"].split(" / ")[0]+" / empty cavity"
            changed.add(e["connector"]+"."+e["pin"])
        pin=e["connector"]+"."+e["pin"]
        if e["side"]=="INV":
            if pin.startswith("JINV."):
                pin=pin.replace("JINV.","JINV1.")
            assert inv[pin]["B7"]==e["connector"]+"."+e["pin"]
        seats[pin]=e
    # Frozen inverter has two additional flush lands. The simplified
    # station has a dielectric face here, no metal or wire to either land.
    unused={"J9191.1":("J9193.1","AC_P2","P2"),"J9192.1":("J9194.1","AC_REF","CLK_R_ISO")}
    for pin,e in inv.items():
        assert native["Inverter"][pin]==e["Net"]
        if pin in unused:
            assert (e["Mate"],e["Remote_net"],e["Net"])==unused[pin]
            assert e["Mate"] not in f and pin not in f and e["Y_mm"]=="172"
        else:
            assert e["Mate"] in f
            assert f[e["Mate"]]==e["Remote_net"],(pin,e["Mate"],e["Remote_net"],f[e["Mate"]])
    panels=[]
    for pin,e in seats.items():
        received=native["Inverter"][pin] if e["side"]=="INV" else f[pin]
        assert (e["net"] in ("blind",NC))==(received==NC),(pin,e["net"],received)
        if pin in changed:
            assert received==e["net"],(pin,e["net"],received)
            if e["side"]=="INV":
                assert inv[pin]["Contact"]==e["candidate"],pin
        panels.append([e["side"],pin,e["Y_mm"],e["Z_mm"],e["net"],received,e["candidate"],
                       "C3" if pin in changed else "B7",HOLD])
    for pin in unused:
        e=inv[pin]
        panels.append(["INV",pin,e["Y_mm"],e["Z_mm"],e["Net"],e["Net"],e["Contact"],"frozen",HOLD])
        panels.append(["A","blank",e["Y_mm"],e["Z_mm"],"blind",NC,"dielectric","C3",HOLD])
    out("Seats","Face Connector Y_mm Z_mm Signal Net Contact Origin State",panels)
    # One row per encounter including empty metal-to-blind passages.
    mat=[]
    def mate(left,a,right,b,kind):
        x=(native["Inverter"] if left=="INV" else f)[a]
        y=f[b]
        yes=NC not in (x,y)
        mat.append([kind,left,a,x,right,b,y,"contact" if yes else "blind",HOLD])
    for site in SITES:
        for a,b,k in joints:
            mate(site,a,site,b,k)
    for a,e in inv.items():
        if a in unused:
            mat.append(["seam","INV",a,e["Net"],"S01","dielectric",NC,"blind",HOLD])
        else:
            mate("INV",a,"S01",e["Mate"],"seam")
    for s1,s2 in [("S01","S02"),("S02","S03"),("S03","Cap")]:
        for a,e in seats.items():
            if e["side"]!="B":
                continue
            b=(a.replace("JB9105","J9107").replace("J1802","J1803") if s2=="Cap" else
               a.replace("JB9105","JA9105").replace("J1802","J1801"))
            assert e["Y_mm"]==seats[b]["Y_mm"] and e["Z_mm"]==seats[b]["Z_mm"]
            mate(s1,a,s2,b,"cap" if s2=="Cap" else "seam")
    assert Counter(q[0] for q in mat)=={"boot":36,"cap":18,"seam":56}
    assert Counter(q[0] for q in mat if q[7]=="contact")=={"boot":18,"cap":6,"seam":36}
    out("Mates","Interface Left Pin_L Net_L Right Pin_R Net_R Status State",mat)
    return mat


def terminations(f):
    for name,net in f.items():
        if net==NC:
            continue
        yield net,name


def holder_tails():
    """The A/B crimp is a permanent joint on FUSED_P, not a new electrical node."""
    rows=read(ROOT/"physical"/"Case"/"TailCuts.csv")
    tails={r["Net"]:r for r in rows}
    assert len(rows)==2 and set(tails)=={"TOOTH_P","FUSED_P"}
    for net,a,b in [("TOOTH_P","F101.1","JAW1.2"),("FUSED_P","F101.2",SPLICE+".A")]:
        r=tails[net]
        assert (r["Item"],r["Sets"],r["AWG"],r["From"],r["To"],r["Revision"])==(HOLDER,"3","14",a,b,HOLD)
        assert 0<float(r["Strip"])<float(r["CutFromOuterFace"])
    assert sum(float(r["CutFromOuterFace"]) for r in rows)<19*25.4
    return tails


def wiring(f,out):
    runs=defaultdict(list)
    points={a+".1":which+"."+pad for (which,pad),(a,_,_) in board.items()}
    for net,point in terminations(f):
        runs[net].append(points.get(point,point))
    assert all(len(v)>=2 for v in runs.values())
    cut=[]
    def run(net,gauge,length,group,n=1,desc="",path=None):
        wire="Station" if not net.startswith("END_") else "Cap"
        sku=("C3-K10" if gauge==10 else "C3-FLEX-"+str(gauge)) if length else "integral"
        cut.append([wire,net,path or " / ".join(runs[net]),group,gauge or "-",length,n,length*n,sku,desc,HOLD])
    tails=holder_tails()
    assert set(runs["TOOTH_P"])=={"JAW1.2","F101.1"}
    assert set(runs["FUSED_P"])=={"F101.2","W101.1"}
    for net,ends in sorted(runs.items()):
        if net in tails:
            tail=tails[net]
            length=tail["CutFromOuterFace"]
            detail="Unfused. Guard at JAW1" if net=="TOOTH_P" else "To SP101 striped side"
            cut.append(["Station",net,tail["From"]+" / "+tail["To"],"FH101 tail",14,length,1,
                        length,HOLDER,detail+". Included in FH101, length from moulded face",HOLD])
            if net=="FUSED_P":
                run(net,*sizes[net],path="W101.1 / "+SPLICE+".B")
            continue
        if net in sizes:
            run(net,*sizes[net])
        elif net.startswith(("POST_","TOOTH_","CABLE_","DEAD","RT_")):
            run(net,0,0,"jaw / adjacent",desc="Local contact or component lead")
        elif net in ("TIP501","CAP501","TIP1101","CAP1101","BUS_TAP"):
            run(net,0,0,"integral",desc="FEC engagement or captive tap")
        elif net in ("MOTOR","MOTOR_N"):
            run(net,0,0,"vendor lead",desc="Two connected motor leads, remaining ends insulated")
        elif net in ("INTERLOCK_A","INTERLOCK_MID"):
            run(net,24,60,"seam")
        else:
            run(net,24,90,"local",len(ends)-1,"Insulated branch points, no paired wires in a single crimp")
    run("PITCH_P1",*sizes["PITCH_P1"],path="JA9105.P1 / W9601.P1 / JB9105.P1")
    for net,source in [("CANH","Control.J7403.1"),("CANL","Control.J7402.1"),
                       ("LOAD_EN","Control.J2611.1"),("LOAD_RET","Control.J2613.1"),
                       ("INTERLOCK_B","Control.J90070.1"),("INTERLOCK_R","Control.J90071.1")]:
        assert source in runs[net]
    assert set(runs)=={r[1] for r in cut}-{"PITCH_P1"}
    out("Wires","Scope Net Terminals Group AWG mm_each Segments mm_total Material Note State",cut)
    return cut


def inventory(f,out):
    cut=wiring(f,out)
    rows=list(extras)
    for p in parts.values():
        if p.qty:
            rows.append([p.scope,p.ref,p.code,p.value,p.qty,"ea"])
    for el in cut:
        if el[7] and el[8]!=HOLDER:
            rows.append([el[0],el[1],el[8],"AWG"+str(el[4])+" copper cable allowance",el[7],"mm"])
    counts=Counter()
    refs=defaultdict(list)
    bom=[]
    for group,ref,code,name,count,unit in rows:
        quantity=(3 if group=="Station" else 1)*count
        assert code not in (LAND,MATE,"") and count>0
        counts[code,unit]+=quantity
        refs[code,unit].append(group+"/"+ref)
        bom.append([group,ref,code,name,unit,count,quantity,HOLD])
    assert counts[PPT,"ea"]==24 # 12 on station faces plus 12 at boot. C4 owns two more.
    assert counts[FEMALE,"ea"]==34 and counts[MALE,"ea"]==36
    assert counts[SPRING,"ea"]==12 and counts[FLAT,"ea"]==14
    assert counts["0314010.MXP","ea"]==counts["0031.1631","ea"]==counts["0031.1613","ea"]==6
    for key in ("0314020.MXP","01500603Z","19164-0077","BU-111-2","BU-111-0"):
        assert counts[key,"ea"]==3 and (key,"mm") not in counts
    assert counts["C3-CLIP-SLEEVE","ea"]==6
    assert counts[CUT,"ea"]==27
    assert counts["C3-RH050-PAIR","ea"]==3
    assert counts["D2F-01","ea"]==3
    assert counts["C3-THERM-FIX","ea"]==27 and counts[NTC,"ea"]==9
    assert counts["PTF564K9900BYEK","ea"]==12
    assert counts["C3-PWM-SLEEVE","ea"]==6
    for retired in ("C3-AIR","C3-PULSE","D6F-W04A1","D6F-CABLE2","L-53GD",
                    "C3-CLIP-P","C3-CLIP-N","C3-SOURCE-314"):
        assert all(sku!=retired for sku,_ in counts)
    for key in ("RH02522R00FE02","RH0505R600FE02","LTO100F3R900FTE3","G9EJH-1-P-E DC12","G2R-1A-E DC12"):
        assert counts[key,"ea"]==0,key
    out("BOM","Scope Reference Item Function Unit Each Kit State",sorted(bom))
    out("Kit","Item Unit Quantity Locations State",
        [[sku,unit,n," | ".join(refs[sku,unit]),HOLD] for (sku,unit),n in sorted(counts.items())])
    return counts
