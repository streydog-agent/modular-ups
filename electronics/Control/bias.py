"""Secondary rails from C1, no post or trunk feed. All settings are test candidates."""
from circuit import *


def efuse(n, feed, command, output, setting, failure):
    ret, limit, slew, mode = [f"E{n}_"+x for x in ("RTN","SET","DVDT","MODE")]
    # Local RTN plane stays isolated from PGND except inside the eFuse.
    chip(n,"TPS26600PWPR",SO+"HTSSOP-16-1EP_4.4x5mm_P0.65mm_EP3.4x5mm_Mask2.66x2.46mm",
         "IN IN UVLO NC OVP MODE SHDN RTN GND IMON ILIM DVDT NC FLT_N OUT OUT EP",
         [feed,feed,ret,X,ret,mode,command,ret,G,X,limit,slew,X,failure,output,output,ret],
         supply=feed, drain=(14,), inputs=(3,5,6,7), supplies=(1,2,9), src=(15,))
    res(n*10,setting,limit,ret)
    res(n*10+1,"402K",mode,ret)
    cap(n*10,"10n",slew,ret)
    cap(n*10+1,"1u",output)


def coil(n, value, mpn, a, b):
    land = "Inductor_SMD:L_Coilcraft_"+mpn[:7]+"-XXX"
    add("L"+str(n),value,mpn,land,"Inductor","1 2",[a,b])


def fuse(n, value, mpn, a, b):
    add("F"+str(n),value,mpn,"Fuse:Fuse_1206_3216Metric","Fuse","1 2",[a,b],
        "Coordinate DC clearing, downstream capacitors and source limit")


def bias():
    sheet("Secondary","Local conversion and protected board feeds",
          "J6815 / J6816 from C1 isolated secondary    •    Both bucks forced PWM at 1.25 MHz    •    No P3 to P6")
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
          "49.9 kΩ trial. Both FAULT outputs veto.", "Monitor the protected outputs independently.")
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
    sheet("GateSupply","Gate bias and fan protection",
          "A fresh arm enables the gate regulator last    •    External fault and rail windows in series with every drive")
    block("01    Four-switch buck-boost", "10.62 V nominal. EN strap open.",
          "ISP = ISN disables the slow current servo.", "EXTVCC and CDC float by design.")
    gp = "V10_STAGE"
    chip(8201,"TPS552892RYQR","C2:RYQ0021A",
         "EN MODE PG CC DITH FSW VIN SW1 PGND SW2 VOUT ISP ISN FB COMP CDC AGND VCC BOOT2 BOOT1 EXTVCC",
         ["GATE_EN","BG_VCC","BIAS_OK",X,G,"FREQ",W,"SW1",G,"SW2",gp,gp,gp,"BG_FB","COMP",
          X,G,"BG_VCC","BOOT2","BOOT1",X],supply=W,inputs=(1,2,5,6,12,13,14),
         drain=(3,),supplies=(7,9,17),src=(11,18),out=(15,19,20))
    res(91701,"1K","AUX_EN","GATE_EN",omit=True,role="Physical gate-rail inhibit")
    res(91702,"10K","GATE_EN",G)
    res(91703,"49K9","FREQ",G,precision=True)
    res(91705,"9K42",gp,"BG_FB",precision=True,mpn="PLT0603Z9421LST1")
    res(91706,"1K2","BG_FB",G,precision=True,mpn="PLT0603Z1201LST1")
    res(91707,"10K","COMP","COMP_C")
    cap(91702,"10n","COMP_C")
    cap(91703,"22p","COMP")
    coil(91701,"4u7","XAL7070-472ME","SW1","SW2")
    cap(91704,"100n","BOOT1","SW1")
    cap(91705,"100n","BOOT2","SW2")
    cap(91701,"10u","BG_VCC")
    block("02    Gate feed and clamp", "Input 20 µF, output 40 µF effective minimum trial.",
          "U8202 has its own RTN. 402 kΩ latch mode.", "MR_OK cannot require DRIVE_OK.")
    for i in range(3):
        cap(91706+i,"22u",W)
    for i in range(4):
        cap(91710+i,"22u",gp)
    cap(91714,"100n",gp)
    efuse(8202,gp,"AUX_EN","V10_AUX","30K1","BIAS_OK")
    res(8201,"10K","AUX_EN",G)
    res(8202,"10K","V10_AUX",G)
    power(670,671)
    block("03    Fan first", "Independent latch-off at nominal 1 A.",
          "Tach and local flow are separate obligations.", "Full speed with PWM lead open needs proof.")
    efuse(1401,W,"FAN_EN","FAN12","12K","RAILS_OK")
    # Permit the motor on V5 before arming, independent of the gate rail.
    res(1401,"1K",S,"FAN_EN")
    res(1402,"10K","FAN_EN",G)
    external(1401,"FAN12","B1401.1","out","Fused motor lead","off","12V / PGND")
    external(1402,G,"B1401.2","return","Motor return","open","12V / PGND")
    external(1403,"FAN_TACH","B1401.3","in","Open collector speed","no edges")
    res(1404,"4K7",V,"FAN_TACH")
    res(1405,"1K","FAN_TACH","TACH_IN")
    cap(1404,"1n","TACH_IN")
    chip(1402,"SN74LVC1G17DCKR",DCK5,"NC A GND Y VCC",[X,"TACH_IN",G,"RPM",V],
         inputs=(2,),out=(4,),supplies=(3,5))
    timer(1403,"RPM","FAN_ALIVE",4,"154K")
    external(1405,"FLOW_WET","Flow.COM","out","Separate physical airflow contact")
    external(1406,"FLOW_OK","Flow.NO","in","Local flow contact, no fan motor echo")
    res(1406,"1K",V,"FLOW_WET")
    res(1407,"10K","FLOW_OK",G)
    sheet("Supervision","Independent supply and reference windows",
          "Open drains require positive rail evidence    •    Loss of V5 withdraws MR_OK with gate bias present")
    for k,(a,b,outs) in enumerate([(S,V,"RAILS_OK"),("V5","V3V3","RAILS_OK")]):
        block("0"+str(k+1)+("    Local logic" if k==0 else "    Power feeds"),
              "Both windows must release before progress.", "Include leakage, actual return and feed drops.")
        for j,(rail,low,high) in enumerate([(a,"110K","120K"),(b,"69K8","76K8")]):
            n = 760+40*k+4*j
            uv,ov = "UV_"+rail,"OV_"+rail
            div(n,rail,uv,low,"10K")
            div(n+2,rail,ov,high,"10K")
            power_window(704+10*j+20*k,V,G,uv,ov,outs)
            tp(760+4*k+j,rail)
        if k==0:
            res(768,"2K2",V,outs)
        tp(762+4*k,outs)
        if k==0:
            power_window(736,V,G,"V12_UV","V12_OV","RAILS_OK")
            div(810,W,"V12_UV","261K","10K")
            div(812,W,"V12_OV","324K","10K")
    block("03    Gate and bias reference", "Target only. 0.05% installed outer arms.",
          "Verify gate-feed drop and ripple.", "Check both BR_REF and BR_BIAS.")
    power_window(8200,V,G,"AUX_UV","AUX_OV","BIAS_OK")
    res(8203,"16K2","V10_AUX","AUX_UV",precision=True,mpn="PLT0603Z1622LST1")
    res(8204,"33R2","AUX_UV","AUX_OV",precision=True,mpn="TNPW060333R2BEEA")
    res(8205,"619R","AUX_OV",G,precision=True,mpn="PLT0603Z6190LST1")
    res(8206,"4K7",V,"BIAS_OK")
    power_window(8290,V,G,"BR_UV","BR_OV","RAILS_OK")
    div(8211,"BR_REF","BR_UV","49K9","10K")
    div(8213,"BR_REF","BR_OV","55K","10K")
    # This plausibility check uses V3V3, independently of the local 2.5 V reference.
    div(8215,V,"BIAS_LO","137K","10K")
    div(8217,V,"BIAS_HI","110K","10K")
    cmp2(8291,V,G,"BIAS_LO","BR_BIAS","BR_BIAS","BIAS_HI","RAILS_OK","RAILS_OK")
    for i,x in enumerate(["AUX_UV","AUX_OV","BIAS_OK","RAILS_OK","V10_AUX"],8205):
        tp(i,x)
