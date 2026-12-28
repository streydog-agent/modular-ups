"""Conditioned electrical comparisons, generated from component values. No safety or operating credit."""
from collections import Counter, defaultdict
import math
from circuit import G,V,S,W,I,X,ROOT,rows
from behavior import ohms
from schedule import csvfile

D=ROOT/"verification/distributed"
HI={V:3.43,S:5.13,I:5.29,W:12.51,"FLOAT":12.6}
OLD=27.923746


def table(header,observations):
    def item(x):
        return f"{x:.6f}" if isinstance(x,float) else x
    return csvfile(header+",Decision",([*map(item,row),"HOLD"] for row in observations))


def loads(b):
    accounts=[]
    charged=set()
    def charge(rail,qty,ma,description,source,refs=None):
        if refs is not None:
            assert not charged.intersection(refs),refs
            charged.update(refs)
        accounts.append((rail,description,qty,ma,ma*qty,HI[rail]*ma*qty/1000,source))
    def devices(rail,prefix,ma,description,source="trial allocation",excepting=()):
        refs=sorted(r for r,x in b.models.items() if r.startswith("U") and
                    x.startswith(prefix) and r not in excepting)
        assert refs,prefix
        charge(rail,len(refs),ma,description,source,refs)
    devices(V,"STM32",110,"U2202 at 120 MHz with peripherals")
    charge(V,1,15,"X2202 8 MHz plus output load","trial allocation")
    devices(V,"SN74",.15,"Discrete logic including dynamic switching")
    # Do not take a load credit before measuring new transitions and fan-out.
    charge(V,8,.15,"Switching reserve","Retain the allowance of eight retired gates/packages")
    devices(V,"LTC6993",.25,"Monostables","LTC6993 electrical table plus margin")
    devices(V,"TPS3808",.02,"Supply reset and dwell")
    devices(V,"TPS3700",.05,"Local windows",excepting=("U2544",))
    devices(I,"TPS3700",.05,"Field window",excepting=tuple(f"U{x}" for x in (2540,2541,2542,2441)))
    devices(V,"TMCS1123",14.5,"Hall sensors","B4 SBOSA24D")
    devices(V,"AMC3330",41,"Isolated voltage channels","SBASA34B §5.9 no external load")
    charge(V,1,2,"U3300 additional pilot supply allowance","SBASA34B §5.9 at 1 mA")
    devices(V,"INA241",3.2,"Shunt amplifiers","INA241 electrical table")
    devices(V,"MCP3204",1,"U2103 sequential converter")
    devices(V,"TLP2361",1,"RUN receiver output sides","B5 Table 8")
    devices(V,"TPSI3052",40,"Gate bias including transformer drive","26 mA typical trial raised to 40")
    devices(V,"ISO1042",3.5,"CAN logic side","ISO1042 supply at dominant")
    charge(I,1,73.4,"CAN secondary at 60 ohm burden","ISO1042 dominant incl termination")
    for rail in (S,V):
        refs=[r for r,x in b.models.items() if x.startswith("TLV9061") and b[r+".5"]==rail]
        charge(rail,len(refs),1.2,"TLV9061 buffers","trial including output load",refs)
    devices(S,"OPA388",3,"Difference amplifiers including output load")
    for family,n in (("TLV9020",1),("TLV9022",2),("TLV9024",4)):
        devices(S,family,.035*n,family+" comparator packages","35 uA per channel")
    devices(S,"LTC1968",3.0,"True RMS channels","B4 plus margin")
    devices(S,"REF50",1.5,"Reference quiescent")
    for sig,volts in (("REF3",3.),("REF25",2.5)):
        total=0
        for ref,p in b.wires.items():
            if not ref.startswith("R") or p["1"]!=sig:
                continue
            rs=ohms(b.values[ref])
            if ref!="R2740":
                target=p["2"]
                while target!=G:
                    leg,=[r for r,item in b.wires.items() if r.startswith("R") and item["1"]==target]
                    rs+=ohms(b.values[leg])
                    target=b[leg+".2"]
            total+=volts*1.001*1e3/(.999*rs)
        extra=1.0 if sig=="REF3" else .1
        assert total+extra<10
        charge(S,1,total+extra,sig+" from REF50","Ladders at adverse ratio plus ADC, input and dynamic allowance")
    # Every resistor fed straight from either buck: assume it can sink into zero volts.
    # Exclude stiff output feedback arms only after proving their lower connection.
    for rail in (V,S):
        draw=0
        for r,p in b.wires.items():
            if not r.startswith("R") or p["1"]!=rail:
                continue
            draw+=1000*HI[rail]/(.99*ohms(b.values[r]))
        charge(rail,1,draw,"All direct feeds, pull-ups, bleeds and LED resistors",
               "Conservative short of each receiving node, simultaneous")
    low=[r for r,p in b.wires.items() if r.startswith("R") and p["2"]==G and
         b.values[r].split()[0] in ("10K","47K","100K") and
         any(p["1"] in b.wires[k].values() for k in ["U2202"])]
    charge(V,len(low),.35,"MCU-loaded pull downs","10 k at 3.43 V, excludes switch wetting above")
    charge(V,1,25,"Other logic loads, drive pull downs and sampling","trial allocation")
    charge(S,1,10,"Miscellaneous amplifier loads and diagnostic currents","trial allocation")
    charge(I,1,1000*HI[I]/(110*.99),"Isolated 110 ohm preload","R2535")
    charge(I,1,10,"Field monitor and LED","U2545 and dividers")
    charge("FLOAT",2,1000*HI["FLOAT"]/.99*(1/560+2/1500),"Mirror converter outputs",
           "Both floating preloads, both optocouplers on each")
    devices(W,"EC2SA",30,"CAN and two mirror modules, primary overhead","Additional to transformed load")
    devices(W,"D6F",15.6,"Return duct velocity at 10 k load","15 mA at 25 C plus load")
    devices(W,"TPL7407",.1,"COM feed and logic inputs")
    devices(W,"UCC27511",5,"Dedicated G9EN sink driver")
    devices(W,"TPS26600",2,"Motor switch")
    charge(W,5,1000*HI[W]/(5700*.99),"Actuator positive gates","All PFET controls on")
    charge(W,1,5,"V12 supervision and pull networks","trial allocation")
    devices(W,"TPS62147",0,"Local bucks","80 percent below includes both converters")
    devices(W,"CQB50",0,"12 V converter","80 percent below and loss separate")
    devices(W,"TPS26630",0,"Bias control","Included in 55 V parasitic below")
    devices(S,"AQY",0,"Probe and bleed emitters","V5 feed sum above")
    devices(S,"VO617",0,"Proof emitters","Local, floating, DRAIN or ISO5 source counted separately")
    assert charged=={r for r in b.wires if r.startswith("U")},set(b.models)-charged
    result={"RailLoads.csv":table("Rail,Contributor,Count,mA_each,mA_sum,Output_W,Basis",accounts)}
    watts={rail:sum(a[5] for a in accounts if a[0]==rail) for rail in HI}
    assert all(watts[key]/HI[key]<2 for key in (S,V))
    assert watts[I]<2 and watts["FLOAT"]/2<2
    g9,g9en,sfs=[12.51**2/(r*.90) for r in (120.,28.8,400.)]
    report=[]
    demand={}
    for name,n,k,h,motor in [
            ("logic",0,0,0,0),("spin",0,0,0,3),("ready",0,0,0,1),("poles",2,0,0,1),
            ("feed",2,1,0,1),("pre",3,1,0,1),("overlap",4,1,0,1),("main",3,1,0,1),
            ("remote",3,1,2,1),("one cut",3,1,3,1),("AC",3,1,4,1),("stall",3,1,4,3)]:
        coils=n*g9+k*g9en+h*sfs
        fan=12.51*.230*motor
        buck=(watts[V]+watts[S])/.8
        floating=(watts[I]+watts["FLOAT"])/.70
        total12=watts[W]+coils+fan+buck+floating
        brick=total12/.80
        peak=brick/31.77
        upstream=.005*55+.2*peak**2
        total=brick+upstream
        demand[name]=total
        report.append([name,watts[V],watts[S],buck,floating,watts[W],coils,fan,total12,total12/11.49,
                       brick-total12,peak,upstream,total,total-OLD,total/46.5,1.84-peak])
        assert total12<50 and total12/11.49<4.17 and peak<1.84
    result["Supply.csv"]=table("State,V3V3_W,V5_W,Bucks_in_W,Isolated_in_W,Direct12_W,Coil_W,Fan_W,Out12_W,Out12_max_A,Brick_loss_W,UV_in_A,Parasitic_W,Total_W,Above_B4_AC_W,At_46V5_A,ILIM_margin_A",report)
    return result,demand


def dark(b):
    upper=26.8
    data=[]
    def branch(name,n,ma,basis):
        data.append([name,n,ma,n*ma,basis])
    branch("Bank DCL",6,3*math.sqrt(10000*80)/1000,"Five minutes at 20 C only")
    branch("Permanent bleeds",6,upper/(22*.99),"One 22k per can")
    for title,count,arms in [("Can pickups",6,[150,150,10]),("Fuses lower",1,[150,160,10]),
                        ("Fuses upper",1,[150,140,10]),("ADC",1,[95.3,95.3,10]),
                        ("Veto",1,[84.5,84.5,10]),("UV",1,[261,10]),("OV",1,[453,10])]:
        branch(title,count,upper/(sum(arms)*.999),"Nominal tap with 0.1 percent low series")
    branch("eFuse",1,1.7,"Trial maximum supply, recovery and reverse mode unproved")
    branch("Current pickups",6,.045,"INA241 operating current used for unpowered sensitivity")
    branch("Other leakage",1,.5,"Stray, early dielectric, blocking and clamp sensitivity only")
    total=sum(r[3] for r in data)
    assert total<28.8 and len([r for r in b.models.values() if r=="LLS1K103MELC"])==6
    result={"Dark.csv":table("Contributor,Count,mA_each,mA_sum,Basis",data)}
    table_data=[]
    marginal=1.2
    # C3 changed the premise. Charge one OUT_F 47k and INA input while S02 alone is live.
    limit=30.-marginal-.65
    for v in (upper,24.):
        for label,c4,n in [("B8 reserve",28.8,0),("C3 trial",total,1),("C3 new ceiling",limit,1),
                            ("C3 at old ceiling",28.8,1),("Early dielectric",31.8,1),
                            ("High leakage",40.,1),("All three in error",total,3)]:
            ma=c4+marginal+.65*n
            assert v/(47*.99)+.070<.65
            for seconds in (5.40,5.75,5.97):
                r=8.49
                drop=r*ma/1e3
                gap=drop+(v-drop)*math.exp(-seconds/(r*.0866))
                room=279.030-gap*1e3-10
                if seconds==5.75 and v==upper:
                    assert (room>0 and ma<=30)==(label in ("C3 trial","C3 new ceiling","B8 reserve")),label
                table_data.append([label,v,c4,ma,30-ma,seconds,gap*1e3,gap*1e3+10,room])
    result["Launch.csv"]=table("Trial,Start_V,C4_mA,All_mA,Room_to_30mA,Wait_s,Gap_mV,Worst_indicated_mV,Room_at_279m030_mV",table_data)
    return result


def energy(b,demand):
    trials=[]
    # Capacitor side of an open fuse, or a single surviving drain. No parallel credit.
    for name,c,u,r,delay in [("Can alone",.0144,66.,22000*1.01,1341.),
                        ("Can and intact monitor",.0144,66.,1/(1/22220+1/310310),1341.),
                        ("Drain B",.010,52.5,910*1.05+50,60.),("Drain A",.010,52.5,910*1.05+50+68.1*1.01,60.)]:
        for leak in (0.,.0002,.0004):
            floor=leak*r
            v=floor+(u-floor)*math.exp(-delay/(c*r))
            t=c*r*math.log((u-floor)/(1-floor)) if floor<1 else "unreachable"
            trials.append([name,c*1e3,u,r,leak*1e6,c*u*u/2,u*u/r,delay,v,t])
    result={"Discharge.csv":table("Store,mF,Start_V,Hot_ohm,Infeed_uA,Stored_J,Initial_W,Wait_s,Residual_V,To_1V_s",trials)}
    gap_lo=1.22/2*(3*10/(9.76+10)-1.5)
    gap_hi=1.22/2*(3*16/(12.7+16)-1.5)
    assert .010<gap_lo<gap_hi<.110
    dock=[]
    timer=85.6/50*8**7/1e6
    for cap in (.010,.015):
        for start,i,r in [(47.6,.0015,40),(52.5,.0015,42),(52.5,.0025,42),(52.5,.0015,21)]:
            final=i*r
            for err,dwell in ((0.,.300),(.010,.420)):
                threshold=gap_hi-err
                if threshold>final and final>gap_lo+err:
                    t=-r*cap*math.log((threshold-final)/(start-final))
                    launch=.040+t+dwell+.005
                    room=timer*.949-launch
                else:
                    launch=room="unreachable"
                dock.append([start,cap*1000,i*1000,r,start/r,start**2/r,.5*cap*start**2,
                             final*1e3,err*1e3,dwell,launch,room])
    assert dock[0][-1]>0 and dock[3][-1]<0
    result["Dock.csv"]=table("Feed_V,Cap_mF,Off_mA,Series_ohm,Peak_A,Pulse_W,Minimum_heat_J,Final_mV,Error_mV,Dwell_s,Make_requested_s,Room_to_early_timeout_s",dock)
    ac=[]
    for volts in (116.4,120.,123.6):
        for count,rcontact in ((0,0.),(1,.1),(2,.01),(2,.10),(2,.20)):
            r=4/36+count*2*rcontact+.0036+.030
            current=(450-.100)/volts
            protected=(volts-current*r)*current
            needed=.1+volts*(volts-math.sqrt(volts**2-4*r*450))/(2*r)
            ac.append([volts,count,rcontact,r,current,protected,needed,450-protected])
    assert abs(ac[3][5]-441.762)<.001
    result["Outlet.csv"]=table("Source_V,Stages,Contact_ohm,Series_ohm,OEM_A,Outlet_from_450_W,OEM_for_450_W,Loss_W",ac)
    from kit import balance_kit
    result.update(balance_kit(demand,ac[3][6]))
    heat=[]
    for supply,eta in [(demand["AC"],.91),(demand["AC"],.85),(demand["stall"],.85)]:
        converter=450*(1/eta-1)
        fixed=2.46+15.003124**2*.011307+13.106025**2*.070
        outlet=450-ac[3][5]
        for name,watts in [("Inverter DC and guard",supply+fixed+outlet),("OEM duct",converter),
                           ("Combined heat only",converter+supply+fixed+outlet)]:
            cfm=watts/(1.2*1005*15)*2118.88
            heat.append([name,supply,eta,watts,cfm])
    result["Heat.csv"]=table("Location,Control_W,OEM_efficiency,Heat_W,CFM_at_15K",heat)
    return result


def measurements(b):
    def ratio(ref):
        a,c=map(lambda r:ohms(b.values[f"R{r}"]),(ref,ref+1))
        return c/(a+c)
    def pair(ref):
        return (3*ratio(ref),3*ratio(ref+2))
    data=[]
    for base,gain,start,shunt,vos in [("SUM",50,21300,.0002,10),("LOAD",200,21304,.0002,8),
                                      ("AUX",50,21308,.002,10)]:
        scale=gain*shunt
        lsb=3/4096/scale
        low,high=pair(start)
        lead=.189*(1.2*45-.8*25)
        error=(lead+vos)*1e-6/shunt+2.5*lsb
        data.append([base,scale,(low-1.5)/scale,(high-1.5)/scale,lsb,lead,vos,error])
    result={"Current.csv":table("Channel,V_per_A,Hard_low_A,Hard_high_A,A_per_count,Link_error_uV,Input_offset_uV,Untrimmed_zero_error_A",data)}
    assert data[1][-1]>.1
    data=[]
    fc=1/(2*math.pi*11340.2*math.sqrt(10.068e-9*4.7e-9))
    q=.5*math.sqrt(10.068/4.7)
    for freq in (60,120,666+2/3,2040,12000,24000,100000):
        x=freq/fc
        gain=1/math.hypot(1-x*x,x/q)
        lag=math.atan2(x/q,1-x*x)/2/math.pi/freq
        group=(1+x*x)*gain**2/(q*2*math.pi*fc)
        data.append([freq,fc,q,gain,lag*1e6,group*1e6])
    result["Filters.csv"]=table("Stimulus_Hz,Pole_Hz,Q,Gain,Lag_us,Group_delay_us",data)
    ratios=[]
    for label,v1,v2,span in [
            ("BANK_RANGE 1/20.06",3*ratio(2167)*20.06,3*20.06,"bank V"),
            ("PIN_LIVE 3.01/203.01",3*ratio(2778)-1.5,3*ratio(3068)-1.5,"ADC offset V"),
            ("GAP_A",(3*ratio(2706)-1.5)*.61,(3*ratio(2708)-1.5)*.61,"contact V"),
            ("GAP_B",(3*ratio(2726)-1.5)*.61,(3*ratio(2728)-1.5)*.61,"contact V"),
            ("POST",(3*ratio(2808)-1.5)*.61,(3*ratio(2815)-1.5)*.61,"contact V"),
            ("Dead AC",(3*ratio(3062)-1.5)*222,(3*ratio(3064)-1.5)*222,"instant V"),
            ("AC clipping",(3*ratio(3066)-1.5)*222,(3*ratio(3068)-1.5)*222,"instant V"),
            ("Supply",2.5*222*ratio(3240),2.5*222*ratio(3242),"RMS V"),
            ("EARTH_OK",3*ratio(3305),3*ratio(3307),"detector V"),
            ("Return flow",6*ratio(2571),6*ratio(2573),"sensor V"),
            ("Cradle tag",3*ratio(2637),3*ratio(2639),"tag V")]:
        ratios.append([label,v1,v2,span])
    ratios.append(["OEM alarm",ratios[1][1]*203.01/3.01,ratios[1][2]*203.01/3.01,"input V"])
    ratios.append(["Contact low/high",3*ratio(2763)*21,3*ratio(2761)*21,"pick V"])
    ratios.append(["Thermal hot/open",3.34*ratio(2580),3.34*ratio(2582),"sensor V"])
    result["Windows.csv"]=table("Receiver,Lower,Upper,Unit",ratios)
    result["Agreement.csv"]=table("Pilot_V,Bank_V,SUM_A,Correction_mohm,Residual_mV,Room_in_160_mV",
        [[47.206,47.350,1.,r,-144.-r,160.-144.-r] for r in (13.707,19.307)])
    # A differential ratio bound is separate from reference offset, ADC and clock skew.
    lo=1+19.06*.999/1.001
    hi=1+19.06*1.001/.999
    data=[]
    for ppm,offset_mv,counts in ((1000,1.6,2.5),(200,.2,1.5)):
        for ratio_error in ((hi-20.06)/20.06,200e-6):
            error=47.6*(ratio_error+ppm/1e6)+20.06*(offset_mv*.001+counts*3/4096)
            data.append([ppm,ratio_error*1e6,offset_mv,counts,1000*error,75-1000*error])
    assert lo<20.06<hi and data[0][-1]<0<data[-1][-1]
    result["BankError.csv"]=table("Reference_ppm,Gain_ppm,Offset_mV,ADC_counts,Worst_mV,Room_to_75_mV",data)
    burden=[]
    t=2.5*10/(47.5+.412+10)
    a=(120/222)*10/24.4
    c=.375*14.4/24.4
    for drift,margin in [(0.,0.),(.015,.004),(.03,.010)]:
        worst=(t+margin)/(1-drift)
        early=(t-margin)/(1+drift)
        current=(early-a*123.6/120)/c*3.75
        burden.append([drift,margin,t,450*worst**2/(4*a*c)+.1,current*123.6,
                       current*(123.6-current*(4/36+.4+.0036+.03))])
    assert burden[1][3]<450<burden[2][3]
    result["Burden.csv"]=table("Gain_error,Offset_V,Threshold_V,Late_max_VA,Early_source_at_123V6_W,Early_outlet_at_123V6_W",burden)
    return result


def fuses():
    trial=[]
    for ref,case,amps in [("F2101","B6 46 V upper",15.003124),("F2101","B6 45 V upper",15.331780),
                         ("F2101","B6 41 V upper",16.807851),("F2101","B6 trial RMS",11.174954),
                         ("F2401","BUILT 91 percent",13.106025),
                         ("F2401","45 V unbuffered 85 percent",450/.85/45*math.sqrt(1.5))]:
        for rating,r in ((20,.00355),(25,.00235)):
            for ambient in (20,40,70,125):
                thermal=1-.001*(ambient-25)
                limit=rating*.75*thermal
                trial.append([ref,case,rating,amps,ambient,thermal,limit,limit-amps,amps**2*r,
                              amps**2*r*2,25+1000*(1-amps/(rating*.75))])
    result={"LinkHeat.csv":table("Ref,Challenge,Link_A,Required_A,Ambient_C,Chart_factor,Screen_A,Room_A,Cold_W,Double_R_W,Max_ambient_C_fit",trial)}
    challenge=[]
    for r in (.006,.010,.033,.066,.070):
        amps=66/r
        challenge.append([r,amps,10000-amps,1000-amps,400-amps])
    result["LinkFault.csv"]=table("Loop_ohm,Prospective_A,Room20_125V_A,Room25_75V_A,Room25_125V_A",challenge)
    return result


def savings(d):
    # Replacement cases change the same end input. No credit for unapproved economizing.
    out=[]
    for name,remove,replace,proof in [
            ("One G9EN",12.51**2/(28.8*.9),0.,"Not allowed, dedicated DC interruption"),
            ("PWM economizer illustration",12.51**2/(28.8*.9),12.51**2*.50/(28.8*.9),
             "No holding, dropout or suppression approval"),
            ("Remove both witness supplies",2*12.51*.03+2*12.6**2/.99*(1/560+2/1500)/.70,0.,
             "Not allowed, field isolation and mirror fault separation"),
            ("One G9EJH",12.51**2/(120*.9),0.,"No alternate isolation evidence"),
            ("Motor from nominal power",12.51*.23,2.76,"Check motor curve and stall detection")]:
        save=(remove-replace)/.8
        out.append([name,remove,replace,save,d['AC']-save,proof])
    return {"Trade.csv":table("Comparison,From12_W,To12_W,Ideal_bank_reduction_W,Before_feed_recalc_W,Condition",out)}


def run(b):
    result,demand=loads(b)
    result.update(dark(b))
    result.update(energy(b,demand))
    result.update(measurements(b))
    result.update(fuses())
    result.update(savings(demand))
    from transient import run as transition
    result.update(transition(demand))
    return result
