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
    returns={G,F}
    for r,p in b.wires.items():
        if r.startswith("C") and p[2] in returns:
            uF[p[1]]+=capacitor_uF(b.values[r])
    assert 300<uF[I]<400/1.2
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
    add(S,"Key contacts",20)
    add(S,"Four 560 ohm keyed switch drives, even with LED short",39,0)
    add(S,"S3 short through R2607",11,0)
    add(S,"Interlock including shorted loop, divider and comparator",3)
    add(V,"Interlock open drain pull",1)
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
    add(I,"Open probes",.5)
    budget=[[a,z,f"{i:.3f}",f"{j:.3f}","HOLD"] for a,z,i,j in items]
    ledger=[]
    v={S:5.061708,V:3.380588,"V10_AUX":10.739489,I:5.29}
    for slot,role in ((2,"key"),(3,"member")):
        amps={k:sum(e[slot] for e in items if e[0]==k)/1000 for k in v}
        assert amps[S]<.686 and amps[V]<2 and amps[I]<.400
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
            # plus 70% incremental conversion.
            links=.36+v[I]*a[I]/.70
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
            total=links+low+gate+fan+power+extra
            assert low/10.84<2 and links/10.84<1
            ledger.append([role,stage,*[f"{n:.4f}" for n in [*a.values(),low,gate,links,fan,power,
                                                               extra,total,total/12,total*.25]],"HOLD"])
    capitals=[]
    for k in (W,"BUCK_12","LINK12",V,"VDDA",S,"V3V3","V5","V10_STAGE","V10_AUX","FAN12","AC12","COM_CLAMP","COIL12",I):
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


def line_trials(b):
    # Wire voltage and temperature allocations are test hypotheses, not guarantees.
    r=ohms(b.values["R2607"])
    low=(4.71-1.50-.30)/(r*1.01)
    short=5.29/(r*.99)
    contact=(4.71-1.50-.20)/(ohms(b.values["R2611"])*1.01)
    assert low>.005 and short<.011 and contact>.005 and 5.29*short<.056
    assert all(b.models[k]=="VO14642AABTR" for k in ("K2601","K2602","K90070","K90071"))
    # C3 topology.py tests alternate return paths across the complete chain.
    for pos,neg in (("K2601","K2602"),("K90070","K90071")):
        assert b[pos+".2"]==b[neg+".2"] and b[neg+".4"]==G
        assert b[pos+".4"]!=G and b[pos+".6"]!=b[neg+".6"]
    print(f"S3 LED lower screen {low*1000:.3f} mA, short {short*1000:.3f} mA, "
          f"keyed switch LED lower screen {contact*1000:.3f} mA")
    # TLV9022 SNOSDA3H sections 5.3 and 6.4.1.1. Only R90104 pulls to 3V3.
    assert b.models["U9012"]=="TLV9022DGKR" and b.models["U704"]=="TPS3700DDCR"
    v5_min,v5_max=4.71,5.29
    assert 1.65 < v5_min < v5_max < 5.5
    pull=ohms(b.values["R90104"])
    assert .0001 < (3.15-.175)/(pull*1.01) < 3.45/(pull*.99) < .001
    # MachXO2 LVCMOS33 input, no internal pulls. 100 uA combined leakage
    # is a sensitivity, pending the actual gates, board, bias and temperature.
    assert .175<.85 and 3.15-.0001*pull*1.01>2 and 3.45<3.6
    # The 400 mV U704 window is a separate qualification, independent
    # of comparator behavior. Stress extremes are not authorized setpoints.
    uv,ov=[.4*(1+ohms(b.values[f"R{i}"])/ohms(b.values[f"R{i+1}"])) for i in (760,762)]
    assert v5_min < uv < 5 < ov < v5_max
    # Derive the source and window from exported values. Include a +/-10 mV
    # input error per comparator and full rail sensitivity. A series resistance
    # below 100 ohms is a stress point, not a contact quality requirement.
    values=[ohms(b.values[f"R{n}"]) for n in range(90100,90104)]
    # Stress shorted end plus reference and 100 uA reserved for comparator.
    assert 5.29/(.99*values[0])+5.29/(.99*sum(values[1:]))+.0001 < .003
    result=[]
    for name,end,wire,expect in [("chain",2200,100,True),("open",None,0,False),
              ("short",0,100,False),("substituted code",2200,0,True),
              ("extra 3k",2200,3000,False),("old 3k32",3320,0,False)]:
        levels,currents,margins=[],[],[]
        for corners in product((.99,1.01),repeat=5):
            feed,hi,mid,lo=[a*z for a,z in zip(values,corners)]
            for vcc,delta,line in product((v5_min,v5_max),(-.010,.010),(0 if wire==100 else wire,wire)):
                r=None if end is None else end*corners[-1]+line
                level=vcc if r is None else vcc*r/(feed+r)
                bound=vcc*lo/(hi+mid+lo),vcc*(lo+mid)/(hi+mid+lo)
                assert (bound[0]+delta<level<bound[1]-delta)==expect
                levels.append(level/vcc)
                currents.append(0 if r is None else 1000*vcc/(feed+r))
                margins.append(min(level-bound[0]-delta,bound[1]-delta-level))
        if name=="chain":
            assert abs(min(currents)-4710/4544)<1e-9 and abs(max(currents)-5290/4356)<1e-9
            assert min(margins)>.12
            print(f"S7 {min(currents):.4f} to {max(currents):.4f} mA, "
                  f"minimum window margin {min(margins)*1000:.2f} mV")
        result.append([name,end if end is not None else "open",wire,f"{min(levels):.5f}",
                       f"{max(levels):.5f}",f"{min(currents):.5f}",f"{max(currents):.5f}",int(expect),"HOLD"])
    return result


def tables(b,record,write):
    record("Startup","Ref Pin Pad Net Level Type Pull Other_drivers_or_ports Reset_or_blank State",defaults(b),write)
    budget,ledger,capacitors=costed_rails(b)
    raw=next(float(r["High"]) for r in rows(HERE.parent/"Power/PowerLoads.csv") if r["Screen"]=="U9672 with release")
    record("Allowances","Rail Load Key_mA Member_mA State",budget,write)
    record("Supply","Role Stage V5_A V3V3_A V10_A ISO5_A Bucks_W Gate_W ISO_W Fan_W Power_W "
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
    record("Interlock","Trial End_ohm Wire_ohm_max Min_fraction Max_fraction Min_mA Max_mA Accepted State",
           line_trials(b),write)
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
