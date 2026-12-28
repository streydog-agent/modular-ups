"""Replace station and endpoint loads at their own power boundaries and repeat B6 static balance."""
from importlib.util import spec_from_file_location,module_from_spec
from math import hypot,sqrt
from circuit import HERE,rows
from screens import D,OLD,table


def load(tag,file):
    spec=spec_from_file_location(tag,D/file)
    module=module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def balance_kit(demand,required_oem):
    b2=load("baseline2","protection/check.py")
    bank=load("endpoint_bank","storage/bank.py")
    b2.apply_b2()
    b=b2.b1
    b.PHASE_R=.001*1.0275
    bank.DCL=.002683282
    old_sources=[b.PRIMARY[True],b.PRIMARY[False],1e3*(b.bias.GUARD+b.bias.AFTER+b.bias.PRE)]
    # C3 values from Control Reconcile, keyed to B6. Keep C4 independently testable before C3 publication.
    profiles={"B6":(*old_sources,0.),"run":(25.3156,22.9153,73.18908,.15),
              "run_trial":(22.998,20.5977,73.18908,.15)}
    target=[r for r in rows(HERE.parent/"Control/Reconcile.csv") if r["Prior"]=="B6"]
    for r in target:
        if r["Stage"] in profiles:
            a,bv,c,d=profiles[r["Stage"]]
            assert abs(a-float(r["Key_W"]))<1e-5 and abs(bv-float(r["Member_W"]))<1e-5
            assert abs(c-float(r["Prior_raw_mA"])-float(r["Extra_raw_per_station_mA"]))<1e-5
    delivered=[]
    source=[]
    seam=3*hypot(26.8*540/64*1.01/46,.60)
    lines=(.002*9+.004*14)*(seam/3)**2
    old=next(r for r in rows(D/"stability/Power.csv") if r["case"]=="B7 adverse")
    # Source current command is the winding path. Converter biases are parallel at each split.
    for stage,(key,member,extra_mA,hv) in profiles.items():
        b.PRIMARY.update({True:key,False:member})
        b.bias.GUARD=extra_mA/1000-b.bias.AFTER-b.bias.PRE
        b.solve.cache_clear()
        available=0.
        for leader,qty in [(True,1),(False,2)]:
            all_cases=[b.solve(v,540/64*scale,leader,branch_contact=.010+.110-.0970575,ripple=.6)
                       for v in (25.9,26.8) for scale in (.99,1.01)]
            net=min(r["net"] for r in all_cases)-hv
            hot=max(all_cases,key=lambda r:r["loss"])
            available+=qty*net
            source.append([stage,"key" if leader else "member",qty,b.PRIMARY[leader],b.PRIMARY[leader]/.8,
                           extra_mA,hv,max(r["total"] for r in all_cases),max(r["aux"] for r in all_cases),
                           max(r["v"]*r["total"] for r in all_cases),hot["loss"]+hv,net])
        overhead=OLD if stage=="B6" else demand["main"]
        def solve(dock,eta,oem,aux=overhead):
            bank.AUX=aux
            q=bank.steady([(.0064/.0068,.4)]*6,dock,1.,eta,oem)
            return q,available-lines-q["P"]
        for name,dock,eta,oem in [("BUILT",.070,.91,450.),("Power stage",.070,.90,450.),
                                  ("Efficiency loss",.070,.88,450.),("Low transfer",.070,.85,450.),
                                  ("Resistance trial",.060,.90,450.),
                                  ("450 useful above OEM rating",.070,.91,required_oem),
                                  ("Shorter path above OEM rating",.040,.91,required_oem)]:
            if stage=="B6" and name!="BUILT":
                continue
            q,room=solve(dock,eta,oem)
            if stage=="B6":
                assert abs(room-float(old["headroom_DC_W"]))<1e-5
                assert abs(available-float(old["source_low_W"]))<1e-5
            def rms(x):
                return sqrt(float((x*x).mean()))
            delivered.append([stage,name,oem,eta,dock*1000,available,lines,q["path"],q["feed"],
                              q["bleed"],q["heat"],overhead,q["P"],room,float(q["pin"].min()),
                              rms(q["src"]),rms(q["load"]),seam])
        if stage=="run":
            assert delivered[-7][13]>0 and delivered[-2][2]>450
    baseline=next(row for row in delivered if row[:2]==["run","BUILT"])
    return {"BankOptions.csv":bank_options(bank,baseline),
            "Sources.csv":table("Station_case,Role,Count,Out12_W,Brick_input_W,Raw_mA,Branch_direct_W,Post_max_A,Brick_max_A,Post_max_W,Loss_max_W,Net_min_W",source),
            "Delivery.csv":table("Station_case,Trial,OEM_W,Efficiency,Dock_mohm,Source_min_W,Trunk_W,Dock_W,Collector_W,Bleed_DCL_W,Bank_heat_W,C4_W,After_trunk_W,DC_room_W,OEM_pin_min_V,F2101_rms_A,F2401_rms_A,SUM_upper_A",delivered)}

def bank_options(bank,baseline):
    """Challenge the six-can choice under C4 loads. No transient or rating credit."""
    supply,trunk,bank.AUX=baseline[5],baseline[6],baseline[11]
    options=[]
    for n in range(6,0,-1):
        for path in (.070,.035):
            for eta in (.91,.90):
                for mixed in range(2 if n>1 else 1):
                    # B3 expresses each element as a fraction of its older 6.8 mF.
                    # Use C4 limits here. The mixed trial stresses one low-Z branch.
                    parts=[(.0064/.0068,.40)]*n
                    if mixed:
                        parts[0]=(.0144/.0068,.05)
                    q=bank.steady(parts,path,1.,eta,450.)
                    pin=float(q["pin"].min())
                    crest=max(sqrt(float((i*i).mean())) for i in q["current"])
                    room=supply-trunk-q["P"]
                    options.append([n,"one low Z" if mixed else "endurance",path*1000,eta,
                                    float(q["c"].sum())*1000,1000*float(q["bus"].max()-q["bus"].min()),
                                    pin,crest,q["heat"],room])
    assert abs(options[0][6]-baseline[14])<1e-8 and abs(options[0][-1]-baseline[13])<1e-8
    assert all(row[6]<45 for row in options if row[0]==1)
    return table("Cans,Case,Dock_mohm,Efficiency,Effective_mF,Bus_pp_mV,Pin_min_V,"
                 "Worst_can_rms_A,Bank_heat_W,DC_room_W",options)
