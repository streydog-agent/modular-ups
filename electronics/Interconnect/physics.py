"""C3 offline dimensional checks. Inputs are stress assumptions, never ratings."""
from assembly import *
from itertools import product
from math import exp,pi,log,hypot
import re,os


def fmt(number):
    return f"{number:.6f}"


def screen(out):
    rows=[]
    def report(group,test,val,unit,premise):
        rows.append([group,test,fmt(val),unit,premise,HOLD])
    # Cold selector and bank. Use net C and load together for the FIRE interval.
    cmin,cmax=.00324,.00648
    big=2*68*1.05
    q=26.8
    report("charge","worst initial",q/(2*68*.95),"A","No diode or wire drop")
    report("charge","one resistor short",q/(68*.95),"A","Below 0.5 A source cartridge")
    report("charge","one short surviving body",q**2/(68*.95),"W","Held into a short. See TS9671/2")
    report("charge","both healthy shorted store",q**2/(4*68*.95),"W/body","Both thermal elements necessary")
    report("charge","upper energy",cmax*q*q/2,"J","Maximum capacitance, no diode credit")
    report("charge","99 percent",log(100)*big*cmax,"s","RC only, plus contact travel")
    report("charge","key-out discharge",log(q/.30)*330*1.05*cmax,"s","Healthy dump only, verify rebound separately")
    report("charge","dump open",log(q/.30)*22000*1.01*cmax,"s","Only R9673, neglect leakage")
    report("charge","dump initial",q*q/(.95*330),"W","Only under intact key-out NC")
    report("charge","meter attenuation",10e6/(10e6+4*330e3),"V/V","Differential measurement with both protected leads")
    report("charge","one resistor short on one 66 V test lead",66/(330e3*.99)*1e6,"uA","Contact-to-case fault trial")
    raw=float(next(e for e in read(EL/"Power"/"PowerLoads.csv") if e["Screen"]=="U9672 with release")["High"])/1000
    for voltage in (25.9,26.8,11):
        bleed=22000*.99
        eq=bleed*big/(bleed+big)
        for name,leak,load in [("specified proxy",.00189,raw),("hot",.012,raw),("high draw",.012,.10)]:
            final=((voltage-1)/big-leak)*eq
            start=final*(1-exp(-4.5/(eq*cmax)))
            last=5.5+1+10.1*load
            sec=cmin*bleed*log((start+(leak+load)*bleed)/(last+(leak+load)*bleed))
            report("launch",str(voltage)+" V "+name,max(0,sec*1000),"ms",
                   "4.5 s charge, 1 V per diode, 10.1 ohm, 5.5 V stop, excludes ramp and ESR")
    report("charge","remembered positive during FIRE",q/(68*.95+10*.99),"A",
           "CHG+ welded, both S0 poles closed. At S0 release the negative return must open")
    report("charge","floating closed idle",q*(.00189+q/22000),"W",
           "Held charge example. Zero requires physical boot withdrawal")
    report("charge","source switch static room",28-q,"V","Reject 29.2 V and any excursion past 28 V")
    # Thermal and diagnostic load.
    for condition,volts in [("flow lower",2.5/2*25/15),("flow upper",5*30/54.9*25/15)]:
        report("air",condition,volts,"V","D6F after 10 k / 15 k, 2.5 V reference and local 5 V")
    for probe,ratio in [("hot",.4),("cold",.75)]:
        r=20000*ratio/(1-ratio)-2*4990
        tc=1/(1/298.15+log(r/10000)/3977)-273.15
        report("jaw",probe+" threshold",r,"ohm","Two 4.99 k thermal arms included")
        report("jaw",probe+" proxy",tc,"degC","B25/85 3977 K, no thermal lag or production spread")
    for label,r in [("wire short",0),("NTC short",9980),("25 C",19980),("DIAG hot",1/(1/19980+1/3300)),("open",1e15)]:
        report("jaw",label,r/(20000+r),"V/V","Nominal accepted ratio 0.4 to 0.75")
    # Weak cold bias must separate both relay sets without using equal terminal voltage.
    for name,arm in [("local",22),("bank",7.8)]:
        report(name,"maximum cold weld signal",3.381/(4400*.99)*arm*1.05,"V",
               "Vs 0.625 V threshold, one welded precharge")
        report(name,"one bias resistor failed short",3.381/(2200*.99)*arm*1.05,"V","Open challenge diode cannot prove positive")
        report(name,"A gap current needed",(.625+.33)/150e3,"A","Minimum A bleed only. Also debit the front and sense loads")
    report("contact","positive arm threshold",5*10/16-2.5,"V","Cold bias or initial actual arm current")
    report("contact","negative arm threshold",2.5-5*10/20.7,"V","Resistor-only threshold before error")
    report("contact","positive weak stimulus",3.3-.9-.00015*4400,"V","At A, 150 uA aggregate drain, 0.9 V steering")
    report("contact","excess weak loading",3.3-.9-.0005*4400,"V","At A, 500 uA aggregate drain denies positive gap")
    report("contact","adverse sign",2.5*2*.001+2.5*.0005+.004+.006,"V","Assumed threshold, reference, comparator, INA error")
    # U31200 senses actual R502 through U505. 1 M pull contributes during a disconnected sensor.
    values=[]
    for signs in product((-1,1),repeat=7):
        a,b,c,d,e,h,k=signs
        vr=2.5*(1+.0005*a)
        fraction=(10000*(1+.01*b))/(10000*(1+.01*b)+9090*(1+.01*c))
        threshold=vr*fraction+.005*d
        ratio=1000*(1+.01*e)/(1e6*(1-.01*e))
        equivalent=(threshold+(threshold-5)*ratio)
        values.append((equivalent-.25-.012*h)/(.25*(1+.0115*k)))
    tmin,tmax=min(values),max(values)
    report("trip","low pickup",tmin,"A","U31200, +/-1% R, 0.05% BR_REF, 5 mV comparator, 12 mV and 1.15% U505 path")
    report("trip","high pickup",tmax,"A","Test above both limits. Not a speed or clipping result")
    good=26.8/(7.8*.95)
    bad=(25.9-2.0)/(3.9*1.05+.3)*exp(-.005/((3.9*1.05+.30)*.0384))
    report("trip","cold pilot maximum",good,"A","Two arms -5%, no other impedance")
    report("trip","one short at 5 ms",bad,"A","23.9 V effective, 4.395 ohm, C=38.4 mF, no loads")
    report("trip","weak source misses",18/(3.9*1.05+.3),"A","Low net source, high single arm")
    assert good<tmin<tmax<bad
    for volts in [26.8,52.5]:
        for dt in (.0005,.005,.12,6.61):
            report("trip",f"one arm {volts} V {dt:g} s",volts**2/(3.9*.95)*dt,"J",
                   "Persistent short in other arm, before any opening delay")
    # C1 U8101 freewheel.
    report("release","COM at normal upper",12.51+13.6,"V","8 V SMBJ worst clamp comparison")
    report("release","output high",12.51+13.6+1.4,"V","Plus internal diode")
    report("release","pulse high",21.5+13.6+1.4,"V","D8101 also clamping, before overshoot, compare 40 V")
    report("release","COM slew",.65/1.5,"V/us","1.5 uF minimum effective, compare 0.5 V/us")
    report("release","derated COM",.65/1.0,"V/us","1.0 uF falsifies slew")
    for henry in (.1,1.,5.):
        i1=12.51/(275*.9*(1-.00393*48))
        i2=12.51/(120*.9*(1-.00393*48))
        report("release",f"magnetic energy {henry:g} H",.5*henry*(3*i1*i1+2*i2*i2),"J",
               "3 G2R and 2 G9EJH simultaneously, -25 C copper trial")
        report("release",f"one G9 {henry:g} H",1e3*henry/(120*.9)*log(1+12.51/8),"ms",
               "Fixed 8 V reverse approximation, before mechanical travel and capacitor")
    # Cable and thermal limits
    report("thermal","weak bias direct run",26.8**2/150000+52.5**2*(1/150000+1/47000+6/380000),"W",
           "Two A bleeds, one B bleed and six new INA input proxies. Carry 0.15 W per station")
    report("thermal","retained current refs",3.381**2/2020,"W","1 k, 10, 10, 1 k. No duty discount")
    report("thermal","driver charge step",12.51**2*30.3e-6/2,"J","AC12 entry via 10 ohm, first pulse, check 2512 rating")
    report("thermal","additional charge at fan edge",12.51/10,"A","Above even 0.95 A fan low trip without motor. Check actual controlled dV/dt")
    report("thermal","fan pulse ramp",30.3e-6*12.51/(.95-.695-.075)*1000,"ms",
           "Minimum additional linear AC12 slew interval at simultaneous stress")
    out("Screens","Group Check Value Unit Conditions State",rows)


def loads(out):
    rows=[]
    for name,v,r,c,time_ms,tol,drop in [
            ("K402",20,22,.001503,40.96,.175,.030),
            ("legacy K501 pilot short test",20,7.8,.0866,2193.621,.290,.15),
            ("legacy K501 pilot 50 mV drift",20,7.8,.0866,3460.301,.290,.05),
            ("legacy K501 pilot 150 mV drift",20,7.8,.0866,3460.301,.290,.15),
            ("K501 excessive C",20,7.8,.145,3460.301,.290,.15),
            *[(f"direct K501 {mf} mF",20,7.8,mf/1000,3460.301,.290,.15) for mf in (1,10,20,40,80,100)],
            ("K501 follower",35,7.8,1e-6,16.466,.290,.15),
            ("K501 follower excess C",35,7.8,10e-6,16.466,.290,.15)]:
        follower="follower" in name
        sense=r*.95
        load=4*249*1.01+15
        arm_current=v/(load+sense)
        discharge=150e3*1.01 if follower else load+1.05*r
        earliest=.949*time_ms-(.8 if follower else 0)
        change=v*(1-exp(-1e-3*earliest/(discharge*c)))
        room=change-2*tol-drop
        rows.append([name,*map(fmt,(v,c*1e6,arm_current*1000,sense*arm_current*1000,earliest,change*1000,room*1000)),
                     "distinguishable trial" if room>0 else "reject",HOLD])
    assert all(rows[i][-2]=="distinguishable trial" for i in (0,2,5,11))
    assert all(rows[i][-2]=="reject" for i in (1,3,4,10,12))
    out("Loaded","Trial Initial_V C_uF Pull_mA Arm_mV Available_ms Droop_mV Room_mV Screen State",rows)


def equalizer(out):
    rows=[]
    for name,v,u,r,c,leak,ms,failed in [
            ("earliest",35,25,166,1e-6,.001,2,False),("late",52.5,24,166,1e-6,.001,5,False),
            ("excess leakage",52.5,24,166,1e-6,.002,5,False),("excess C",52.5,24,166,100e-6,.001,5,False),
            ("D504 short",52.5,24,162,.00132455,.000,52.8,True),
            ("one resistor short",52.5,24,81,.00132455,.000,52.8,True),
            ("dark hypothetical",52.5,0,162,.00132455,.000,52.8,True),
            ("stuck drive",52.5,0,162,1e6,0.,1000,True),
            ("off-state fault",66,0,162,1e6,0.,1000,True)]:
        diff=v-u
        tau=r*c
        t=ms*.001
        final=leak*r+(diff-leak*r)*exp(-t/tau)
        q=(diff-leak*r)*c*(1-exp(-t/tau))+leak*t
        heat=(diff-leak*r)**2*c/2*(1-exp(-2*t/tau))+leak**2*r*t+2*leak*(diff-leak*r)*tau*(1-exp(-t/tau))
        eligible=not failed and final<.26903 and (v-final-u)>.625
        rows.append([name,*map(fmt,(v,u,r,c*1e6,leak*1000,ms,diff/r,final*1000,q*v,heat/2 if r>100 else heat)),
                     "conditional" if eligible else "reject",HOLD])
    assert all(r[-2]=="reject" for r in rows[2:])
    out("Follower","Case P1_V Initial_A_V Ohm C_uF Leakage_mA Time_ms I0_A Gap_mV Source_J Worst_arm_J Screen State",rows)
    # NTS input capacitance and RC-off input current versus voltage are
    # unknown. Do not inherit the retired bulk bank or its auxiliary budget.
    # Keep that fixture in separate rows to reproduce the old failure.
    loads=[]
    def trial(role,mf,endpoint,station=1.85,delay=5.75,r=8.49):
        current=(endpoint+station)/1e3
        asym=26.8-current*r
        tau=r*mf/1000
        voltage=lambda ms:asym*(1-exp(-ms/1000/tau))
        gap=26.8-voltage(delay*1000)
        margin=.279030-.010-gap
        # U8186 samples at the end of U8184. This trial assumes the
        # FIRST_FLOW edge coincides with physical make. See C1 Limits.md.
        v90,v114=voltage(90),voltage(114.03)
        slope=2.027<=v114<=13.884 and v90>=2
        outcome="reject slope" if not slope else "reject gap" if margin<=0 else "conditional"
        loads.append([role,*map(fmt,(mf,r,endpoint,station,current*1000,delay,v90,v114,gap*1000,margin*1000)),
                      outcome,HOLD])
        return outcome
    direct={}
    for r in (7.41,8.49):
        for mf in (1,5,10,20,40,80,100,145):
            for ma in (0,1,10,40):
                direct[r,mf,ma]=trial("direct sensitivity",mf,ma,r=r)
    for role,endpoint,station in [("pilot",27.085632,1.85),("budget",28.15,1.85),("former",28.8,1.85),
                                 ("three connected",27.085632,1.2+3*.65),("hot",31.8,1.85)]:
        for delay in (5.40,5.75):
            trial("legacy "+role,86.6,endpoint,station,delay)
    assert loads[-9][-2]=="conditional" and loads[-5][-2]=="reject gap"
    assert direct[7.41,20,1]=="reject slope" and direct[8.49,20,1]=="conditional"
    assert direct[8.49,10,1]=="reject slope" and direct[8.49,40,40]=="reject gap"
    out("Pilot","Scenario Total_mF Path_ohm C4_mA Station_mA Total_mA Time_s V90_V V114_V Gap_mV Room_mV Screen State",loads)


def clearing(out):
    data=[]
    def add(name,volts,ohm,melt,duration,where):
        amps=volts/ohm
        data.append([name,*map(fmt,(volts,ohm*1000,amps,melt,1000*melt/amps**2,duration,amps**2*duration)),where,HOLD])
    for r in (.035,.080,.200):
        add("post to S0",26.8,r,631,.020,"F101, 20 A before 250 A S0")
        add("after start fuse",26.8,r+.5,.639,.020,"F9672, cold cartridge resistance included")
    for r in (.005,.020,.080,.110,.300,1.):
        add("backfeed OUT_F",52.5,r,206,.005,"F1101 plus F501 if path includes both")
    add("pilot arm single short",26.8,3.9*.95,206,6.61,"Neither fuse is a pulse timer")
    add("equalizer failed short",52.5,164,206,1,"Both fuses see far below their rating")
    out("Clearing","Fault V Loop_mohm Prospective_A Nominal_melt_A2s Constant_ratio_ms Time_s Applied_A2s Barrier State",data)
    rows=[]
    for n in read(FIT/"Paths.csv"):
        if n["route"] not in ("pitch x3 load","export","approach"):
            continue
        rows.append([n["case"],n["route"],n["rms_A"],n["total_mohm"],n["air_nH"],n["heat_W"],n["room_mohm"],HOLD])
    for name,mm,area,i in [("jaw pair",1300,5.26,17.5),("boot and breaker pair",370,5.26,17.5),
                          ("branch wire",560,2.08,5.837033),("clock foreign return",120,.205,17.511)]:
        r=.017241*(1+.00393*65)*mm/1000/area
        rows.append(["85C copper only",name,fmt(i),fmt(1000*r),"-",fmt(i*i*r),"-",HOLD])
    for i in (5.837033,6.75,7.5,8.4375,10):
        for limit in (.5,.9):
            heat=i*i*.021
            rows.append([f"FEC {limit}W limit","hot link alone",fmt(i),"21","-",fmt(heat),fmt(1000*(limit/i**2-.021)),HOLD])
    out("Copper","Case Path RMS_A R_mohm Air_nH W Room_mohm State",rows)


def physical(out):
    data=[]
    # Same fixed geometries as C2. Projected courtyard, no placement.
    for which,sheets,budget in [("Control",["ClipP","ClipN","Limit","Consent","Challenge","Return","Reference","TestWinding","TestExport"],34900),
                               ("Power",["PoleTest","ExportTest","DeadTests"],15282)]:
        total=0
        extra=0
        count=0
        unavailable=set()
        source=read(EL/which/"Netlist.csv")
        for item in source:
            if item["Sheet"] not in sheets:
                continue
            lib,fp=item["Footprint"].split(":")
            path=EL/which/(lib+".pretty")/(fp+".kicad_mod")
            if not path.exists():
                path=Path(os.getenv("KICAD9_FOOTPRINT_DIR","/usr/share/kicad/footprints"))/(lib+".pretty")/(fp+".kicad_mod")
            pts=[]
            for content in re.split(r'\(fp_',path.read_text())[1:]:
                if '(layer "F.CrtYd")' not in content:
                    continue
                points=[tuple(map(float,pair)) for pair in re.findall(r'\((?:start|end|center|mid|xy)\s+([-\d.]+)\s+([-\d.]+)\)',content)]
                if content.startswith("circle"):
                    (x,y),(a,t)=points[:2]
                    radius=hypot(a-x,t-y)
                    points=[(x-radius,y-radius),(x+radius,y+radius)]
                pts.extend(points)
            if not pts:
                unavailable.add(fp)
                continue
            dx,dy=[max(col)-min(col) for col in zip(*pts)]
            extra+=dx*dy
            count+=1
        if which=="Control":
            total=sum(float(i["Sum_mm2"]) for i in read(EL/which/"Size.csv"))
        else:
            # Historical B7 small-device proxy plus the new C3 subset. Never
            # use this to claim the other C1 equipment fits.
            total=extra+3876.482784+1650
        for fraction in (.35,.5,.6):
            data.append([which,count,fmt(extra),fmt(total),budget,fraction,fmt(fraction*budget-total),
                         " ".join(sorted(unavailable)) or "-",HOLD])
    out("Area","Board New_boxes New_mm2 Screen_mm2 B7_mm2 Utilization Room_mm2 Unmeasured State",data)


def evaluate(out):
    screen(out)
    loads(out)
    equalizer(out)
    clearing(out)
    physical(out)


if __name__=="__main__":
    evaluate(lambda n,h,rows:print(n,len(rows),rows[:8] if n in ("Loaded","Pilot","Area") else ""))
