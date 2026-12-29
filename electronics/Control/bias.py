"""Secondary rails from C1, no post or trunk feed. All settings are test candidates."""
from circuit import *


def coil(n, value, mpn, a, b):
    land = "Inductor_SMD:L_Coilcraft_"+mpn[:7]+"-XXX"
    add("L"+str(n),value,mpn,land,"Inductor","1 2",[a,b])


def fuse(n, value, mpn, a, b):
    add("F"+str(n),value,mpn,"Fuse:Fuse_1206_3216Metric","Fuse","1 2",[a,b],
        "Coordinate DC clearing, downstream capacitors and source limit")


def bias():
    sheet("Secondary","Local conversion and protected board feeds",
          "J6815 / J6816 from C1 local 12 V supply    •    Both bucks forced PWM at 1.25 MHz    •    No P3 to P6")
    for j,(rail,output,label,upper) in enumerate([(S,"V5","5","43K"),(V,"V3V3","33","26K4")]):
        n = 740+10*j
        sw,fb,pg,en,ss = [f"B{label}_"+s for s in ("SW","FB","PG","EN","SS")]
        if j==1:
            pg="RAILS_OK"
        block("0"+str(j+1)+"    "+rail, "Validate 10 µF input and 47 µF output effective.",
              "1.5 µH hot peak and saturation unresolved.", "Enable link intentionally absent.")
        if not j:
            power(6815,6816)
            fuse(740,"2 A","0467002.NR",W,"BUCK_12")
        chip(n,"TPS62147RGXR","C2:RGX0011A","VIN SW GND AGND FB VOS PG EN SS MODE FSEL",
             ["BUCK_12",sw,G,G,fb,rail,pg,en,ss,"BUCK_12",G],
             supply="BUCK_12",inputs=(5,6,8,10,11),drain=(7,),supplies=(1,3,4),src=(2,))
        coil(n,"1u5","XAL5030-152ME",sw,rail)
        cap(n+1,"22u","BUCK_12")
        cap(n+2,"22u","BUCK_12")
        cap(n+3,"47u",rail)
        cap(n+4,"47u",rail)
        cap(n+5,"10n",ss)
        div(n+6,rail,fb,upper,"7K")
        res(91501+100*j,"10K", "BUCK_12" if j==0 else "B5_PG",en,omit=True,
            role="No hardware permission to connect logic supply")
        res(91502+100*j,"100K",en,G)
        if j==0:
            res(91503,"10K",rail,pg)
        tp(7400+j,rail)
    block("03    Fault-latched C1 loads", "TPS2553-1 uses active-high enable.",
          "49.9 kΩ trial. Both FAULT outputs veto.", "Read each protected rail at the feed.")
    for j,(a,b) in enumerate([(S,"V5"),(V,"V3V3")]):
        ilim = f"FEED_{j}_ILIM"
        chip(781+j,"TPS2553DBVR-1",SOT+"SOT-23-6","IN GND EN FAULT_N ILIM OUT",
             [a,G,a,"RAILS_OK",ilim,b],supply=a,inputs=(3,),drain=(4,),supplies=(1,2),src=(6,))
        res(785+j,"49K9",ilim,G)
        cap(785+j,"1u",b)
    power(6801,6802,6809)
    tp(7403,"RAILS_OK")
    tp(7404,W)
    tp(7405,G)
    sheet("GateSupply","Power board voltage feedback and fixed-speed cooling",
          "J670 brings back the independent voltage window from Power    •    Keep R91701 open on Power    •    No gate drive rail on Control")
    block("01    Gate voltage status", "U1850 gates MR_OK with LIVE and progress.",
          "Power monitors the local 10.62 V rail at U8200.",
          "An open J670 must inhibit UVLO_D. Disable FPGA pulls.")
    res(8201,"10K","LIVE",G)
    power(670,671)
    res(8207,"10K","BIAS_OK",G,role="Default low on loss of J570 voltage status")
    tp(8207,"BIAS_OK")
    block("02    Two-wire fan","F1401 protects the motor lead. Check stall and startup.",
          "The 12 V fan runs whenever station bias is up.", "Insulate PWM and tach separately. No run veto.")
    fuse(1401,"1 A","0467001.NR",W,"FAN12")
    external(1401,"FAN12","B1401.1","out","Fused motor lead","off","12V / PGND")
    external(1402,G,"B1401.2","return","Motor return","open","12V / PGND")
    tp(1401,"FAN12")
    sheet("Supervision","Board feeds and incoming supply",
          "U740 starts U750    •    U750 PG and the two feed switch faults share RAILS_OK    •    Sense after the protected outputs")
    block("01    Downstream feeds","One window per feed, measured at departure.",
          "Check upstream overvoltage and wire drop.", "A good source cannot prove a remote rail.")
    for j, (rail,low,high) in enumerate([("V5","110K","120K"),("V3V3","69K8","76K8")]):
        n=760+4*j
        uv,ov="UV_"+rail,"OV_"+rail
        div(n,rail,uv,low,"10K")
        div(n+2,rail,ov,high,"10K")
        power_window(704+10*j,V,G,uv,ov,"RAILS_OK")
        tp(760+j,(S,V)[j])
        tp(764+j,rail)
    res(768,"2K2",V,"RAILS_OK")
    tp(762,"RAILS_OK")
    block("02    Incoming 12 V","Detect collapse before logic stops.",
          "Relay dropout depends on coil temperature.", "Screen startup with both coil loads present.")
    power_window(736,V,G,"V12_UV","V12_OV","RAILS_OK")
    div(810,W,"V12_UV","261K","10K")
    div(812,W,"V12_OV","324K","10K")
    tp(8208,"RAILS_OK")
