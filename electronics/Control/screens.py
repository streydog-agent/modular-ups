"""Conditional electrical and package screens. Retain explicit uncertainty and counterexamples."""
from collections import Counter, defaultdict
from itertools import product
from math import hypot
import re

from behavior import ohms
from circuit import HERE, V, S, W, G, F, I, X, rows
from native import library_file


def capacitor_uF(v):
    a=re.fullmatch(r"(\d+)([pnu])(\d*)",v.split()[0])
    return float(a[1]+"."+a[3])*dict(p=1e-6,n=1e-3,u=1)[a[2]]


def direct_caps(b):
    uF=defaultdict(float)
    returns={G,F,"RUN_RET"}
    for r,p in b.wires.items():
        if r.startswith("C") and p[2] in returns:
            uF[p[1]]+=capacitor_uF(b.values[r])
    assert 300<uF[I]<400/1.2 and 47<uF["RUN15"]<134/1.2
    return uF


def footprint_screen(b):
    # No placement. Sum package-level rectangles bounding the footprint courtyards.
    by_land=Counter(b.footprints.values())
    result=[]
    for k,n in sorted(by_land.items()):
        xy=[]
        for block in re.split(r'\(fp_',library_file(k).read_text())[1:]:
            if '(layer "F.CrtYd")' not in block:
                continue
            pts=[tuple(map(float,q)) for q in re.findall(
                r'\((?:start|end|center|mid|xy)\s+([-\d.]+)\s+([-\d.]+)\)',block)]
            if block.startswith("circle"):
                (x,y),(a,t)=pts[:2]
                r=hypot(a-x,t-y)
                pts=[(x-r,y-r),(x+r,y+r)]
            xy.extend(pts)
        assert xy,k
        dx,dy=[max(x)-min(x) for x in zip(*xy)]
        a=n*dx*dy
        assert dx>0 and dy>0 and a>0
        result.append([k,n,f"{dx:.3f}",f"{dy:.3f}",f"{a:.3f}","HOLD"])
    print(f"Library courtyard boxes {sum(float(z[-2]) for z in result):.1f} mm² before layout allowances")
    return result


def costed_rails(b):
    cap=direct_caps(b)
    power_data={r["Screen"]:r for r in rows(HERE.parent/"Power"/"PowerLoads.csv")}
    def c1_draw(key,side="Low"):
        return float(power_data[key][side])
    for key,limit in (("J7801 SYS5 tally",40),("J7809 V3V3 tally",110),("J570 V10_AUX stimulus",99)):
        assert c1_draw(key,"High")<=limit

    items=[]
    # Planning envelopes, no per-pin current or temperature guarantee.
    def add(net,description,leader,member=None):
        items.append([net,description,leader,leader if member is None else member])
    add(S,"C1 shared 5 V feed",40)
    add(S,"ISOW7741 2 x 169 mA at 70 mA each",338)
    add(S,"Panel excitation including J7643 short",40)
    add(S,"Sensors and references",50)
    add(S,"Key contacts and S7 stops",20)
    add(S,"Four keyed injector LEDs",28,0)
    add(S,"AHCT and unassigned losses",40)
    add(V,"C1 shared 3V3 feed",110)
    add(V,"Jaw logic and ISO channels 2 x 50 mA trial",100)
    add(V,"C3 steps, timers, wetting loads and midpoint",75)
    add(V,"CPU and 16 MHz",175)
    add(V,"MachXO2 and 100 MHz",500)
    add(V,"Local optics and serial interfaces",40)
    add(V,"External gates and timers",175)
    add(V,"References and analog",55)
    add(V,"All wetting and pull loads",75)
    add("V10_AUX","C1 A2 gate screen",99)
    add(I,"Preload sensitivity",5290/(110*.99))
    add(I,"CAN dominant trial",73.4)
    add(I,"Clock active trial",162,4.5)
    add(I,"C1 proof, voltage windows and optocoupler",30,13)
    add(I,"S7 and S9 field current, references and optical receipts",28)
    add(I,"Open probes",.5)
    add("RUN15","Shared 1 kΩ preload",15780/990,0)
    add("RUN15","Both drivers plus both pulses and switching stress",2*(1.8+6+.5),0)
    budget=[[a,z,f"{i:.3f}",f"{j:.3f}","HOLD"] for a,z,i,j in items]
    ledger=[]
    v={S:5.061708,V:3.380588,"V10_AUX":10.739489,I:5.29,"RUN15":15.78}
    for slot,role in ((2,"key"),(3,"member")):
        amps={k:sum(e[slot] for e in items if e[0]==k)/1000 for k in v}
        assert amps[S]<.686 and amps[V]<2 and amps[I]<.400 and amps["RUN15"]<.134
        # Carry A2's logic stress where larger. No reclamation of legacy power.
        amps[S]=max(amps[S],.686+.238)
        amps[V]=max(amps[V],1.263473+.075)
        for stage in ("probe","fan_start","run_trial","run","warm","cold","overlap_fault"):
            a=amps.copy()
            if stage=="run_trial":
                # Sensitivity only. Conditions in Budget.md, not release limits.
                a[S]=.686
                a[V]=1.263473+.025
            # AUX_EN has risen before either line challenge. Retain the
            # full gate-rail allowance during both even with PWM denied.
            if stage=="fan_start":
                a["V10_AUX"]=0
            if stage in ("probe","fan_start"):
                a[I]-=157.5e-3 if role=="key" else 0
            if stage=="probe" and role=="key":
                a[S]+=.03
                a[I]+=.03965
            assert a[I]<.4 and a[I]*v[I]<2
            # The 12 V converter debit includes 30 mA no-load as an upper screen
            # plus 70% incremental conversion. Follower RUN is held off.
            links=.36+v[I]*a[I]/.70
            run=.36+v["RUN15"]*a["RUN15"]/.70 if role=="key" else .012
            low=(v[S]*a[S]+v[V]*a[V])/0.80
            gate=v["V10_AUX"]*a["V10_AUX"]/.80
            fan=(8.28 if stage in ("fan_start","overlap_fault") else 2.76)+.06+12.51*(.015+(.012 if stage=="run_trial" else .060))
            # The loaded release test must precede entry to run. K502 must
            # be off. All diagnostic rail allowances otherwise remain.
            main_only=c1_draw("C1 direct 12V 23 C")-12.51**2/(120*.9)
            power={"run":main_only,"run_trial":main_only,"fan_start":.24,"probe":.24,"warm":c1_draw("C1 direct 12V 23 C"),
                   "cold":c1_draw("C1 direct 12V -25 C"),
                   "overlap_fault":c1_draw("C1 direct 12V -25 C","High")}[stage]
            extra=1.1
            total=links+run+low+gate+fan+power+extra
            assert low/10.84<2 and (links+run)/10.84<1
            ledger.append([role,stage,*[f"{n:.4f}" for n in [*a.values(),low,gate,links,run,fan,power,
                                                               extra,total,total/12,total*.25]],"HOLD"])
    capitals=[]
    for k in (W,"BUCK_12","LINK12",V,"VDDA",S,"V3V3","V5","V10_STAGE","V10_AUX","FAN12","AC12","COM_CLAMP","COIL12",I,"RUN15"):
        peer=("SYS5" if k=="V5" else k)+" direct capacitors"
        c1=c1_draw(peer) if peer in power_data else 0
        capitals.append([k,f"{cap[k]:.4f}",f"{c1:.4f}",f"{cap[k]+c1:.4f}","HOLD"])
    return budget,ledger,capitals


def pickup(b):
    for n,value in enumerate(("16K2","1K15","10K2","5K11"),8600):
        assert b.models["R"+str(n)]=="TNPU0603"+value+"HWEA00"
    result=[]
    for n,wire in [(8600,"GAP_LO"),(8602,"GAP_HI")]:
        top,bot=[ohms(b.values["R"+str(n+i)]) for i in (0,1)]
        assert b.wires[f"R{n}"]=={1:"BR_REF",2:wire}
        assert b.wires[f"R{n+1}"]=={1:wire,2:G}
        nominal=2.5*bot/(top+bot)
        apparent=(nominal*1.0001-.500)/1.198
        assert .279<=abs(apparent)<.280
        # Stress: 100 K TCR, reference envelope, 5 V CMRR extrapolation,
        # ±2 mV offset and 75 dB PSRR. Repeat at 50 dB to expose uncertainty.
        for cmrr in (60,50):
            tapped=[]
            for t,bm,ref,pol in product((-1,1),repeat=4):
                u=top*(1+t*.0004)
                l=bot*(1+bm*.0004)
                x=2.5*(1+ref*.0005)*l/(l+u)
                error=.002+nominal*10**(-cmrr/20)+1.71*10**(-75/20)
                tapped.append(((x+pol*error)*1.0001-.5)/1.198)
            e=max(abs(i-apparent) for i in tapped)
            result.append([wire,cmrr,f"{nominal:.8f}",f"{apparent*1000:.5f}",
                           f"{e*1000:.5f}",f"{10-e*1000:.5f}","HOLD"])
    return result


def shared_run(b):
    # Positive current trial, isolated series LEDs, separate returns. Equivalent
    # open-branch calculation deliberately gives no credit for reverse clamps.
    assert b["U2607.5"]==b["U2608.5"]=="RUN15"
    assert b["U2607.8"]==b["U2608.8"]=="RUN_RET"
    assert b["Q2601.3"]=="S4_T" and b["Q2701.3"]=="S6_T"
    assert b["R2607.2"]=="S3_B" and b["R2707.2"]=="S5_B"
    assert ohms(b.values["R2607"])==ohms(b.values["R2707"])==1820
    for a,d in (("U90112","S3"),("U90118","S5")):
        assert b[a+".1"]==d+"_B" and b[a+".3"]==d+"_A"
    low=(14.22-.90-4*1.90-.10)/1820/1.002
    high=(15.78-.30-4*1.15)/1820/.998
    short=(15.78-.30-3*1.15)/1820/.998
    assert low>.003 and high<.006 and short>.006
    shared_drop=(28e-6*.012+2*200e-9)/(47e-6*.8)
    assert shared_drop<.06
    led=[]
    for name,power,a,b0,bridge,opens,expected in [
            ("quiet",1,0,0,0,"",0),("A only",1,1,0,0,"",1),("B only",1,0,1,0,"",2),
            ("supply missing",0,1,1,0,"",0),("S3 open",1,1,0,0,"A",0),
            ("S5 open",1,0,1,0,"B",0),("S4 to S6 short on A",1,1,0,1,"",3),
            ("S4 to S6 short on B",1,0,1,1,"",3),("two outputs",1,1,1,0,"",3)]:
        aa=power and (a or bridge and b0) and "A" not in opens
        bb=power and (b0 or bridge and a) and "B" not in opens
        assert int(aa)+2*int(bb)==expected
        led.append([name,power,a,b0,bridge,opens or "-",int(aa),int(bb),"HOLD"])
    print(f"RUN direct arms {1000*low:.3f}…{1000*high:.3f} mA before shunts, "
          f"one short {1000*short:.3f} mA, simultaneous droop {1000*shared_drop:.2f} mV")
    return led


def tables(b,record,write):
    record("Startup","Ref Pin Pad Net Level Type Pull Other_drivers_or_ports Reset_or_blank State",defaults(b),write)
    budget,ledger,capacitors=costed_rails(b)
    raw=next(float(r["High"]) for r in rows(HERE.parent/"Power/PowerLoads.csv") if r["Screen"]=="U9672 with release")
    record("Allowances","Rail Load Key_mA Member_mA State",budget,write)
    record("Supply","Role Stage V5_A V3V3_A V10_A ISO5_A RUN15_A Bucks_W Gate_W ISO_W RUN_W Fan_W Power_W "
           "Reserve_W Brick_output_W At_12V_A Brick_loss_80pct_W State",ledger,write)
    # Compare station-only 12 V inputs, never the separate inverter overhead.
    deltas=[]
    for case,k,m,p0 in [("B6",23.716795,19.503974,.065),("B8",23.800795,19.503974,.062)]:
        for stage in ("run_trial","run","warm","cold","overlap_fault"):
            key,member=[float(r[-4]) for r in ledger if r[1]==stage]
            gain=(key-k)+2*(member-m)
            deltas.append([case,stage,*[f"{x:.6f}" for x in
                        (k,m,key,member,key-k,member-m,gain,gain/.8,p0*1000,raw-p0*1000)],"HOLD"])
    record("Reconcile","Prior Stage Prior_key_W Prior_member_W Key_W Member_W Added_key_W Added_member_W "
           "Added_kit_W Added_before_80pct_brick_W Prior_raw_mA Extra_raw_per_station_mA State",deltas,write)
    record("DirectCaps","Net Control_uF Power_uF Combined_uF State",capacitors,write)
    record("Pickup","Channel CMRR_dB Nominal_V Differential_mV C2_stress_mV Left_for_C1_and_wire_mV State",
           pickup(b),write)
    record("RunFaults","Trial Powered Gate_A Gate_B Return_bridge Open_leg Conduct_A Conduct_B State",
           shared_run(b),write)
    record("Size","Library_land Count Courtyard_X_mm Courtyard_Y_mm Sum_mm2 State",footprint_screen(b),write)


def defaults(b):
    rows_out=[]
    for ref in ("U701","U1802"):
        mcu=ref=="U701"
        for pin,net in sorted(b.wires[ref].items()):
            pad=b.pin_names[ref][pin]
            kind=b.pin_types[ref][pin]
            io="Local 3V3"
            source=[]
            strap=[]
            if net not in (V,S,G,X,"VDDA"):
                for contact in sorted(b.points(net)):
                    r,n=contact.split(".")
                    if r==ref:
                        continue
                    if r.startswith("R"):
                        other=b.wires[r][3-int(n)]
                        if other in (G,S,V,"VDDA") and b.assembly[r]=="FIT":
                            strap.append(f"{r} {b.values[r].split()[0]} to {other}")
                    if b.pin_types[r][int(n)] in ("output","open_collector","bidirectional") or r.startswith("J"):
                        source.append(contact)
            if kind=="power_in":
                off="Supply must be valid"
                io=net
            elif net==X:
                off="No connection"
                io="NC"
            elif mcu:
                off="Reset mux, no authorization"
                if (8<=pin<=14) or pin in (17,18,22,23):
                    io="Analog within VDDA"
                    off="Invalid until challenged"
                if pin in (49,50,51,56,57):
                    off="Debug mux, isolate before release"
                if pin in (43,44):
                    off="Disable UCPD dead-battery paths before use"
                if pin==61:
                    off="Low inhibits, independent flash selection required"
                if pin in (40,41,42,52,53,54,55,62):
                    off="Low request, no autonomous restart"
            else:
                off="High impedance with weak bias during blank, verify startup"
                if pin in (27,31,32,48,49):
                    off="Dual use, check contention, physical cut until configured"
                if pin in (76,77):
                    off="Dedicated open drain, require both plus progress"
                if pin in (81,82,90,91,94,95):
                    off="Configuration or JTAG only, isolated cold fixture"
                if pin in (85,86):
                    off="Release line, soft open drain after configuration"
                    strap.append("3K9 on Power to protected V3V3")
            if kind=="output" and pin!=95 and net not in ("CK_INIT_N","CK_DONE"):
                assert strap,(ref,pin)
            rows_out.append([ref,pin,pad,net,io,kind," / ".join(strap) or "-",
                             " ".join(source) or "-",off,"HOLD"])
    return rows_out
