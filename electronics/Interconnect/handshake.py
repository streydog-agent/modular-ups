"""Check that the actual two relay paths match the station interface.

Offline examples use imposed observations, never manufacturing authority.
No gate model here duplicates the C2 event tests.
"""
from itertools import product


def evaluate(native, docs, out):
    p, c, w = (native[b] for b in ("Power","Control","Interconnect"))
    def series(pins, ref, a, b):
        assert (pins[ref+".1"],pins[ref+".2"]) == (a,b), ref
    # No station test injection. A cold resistance screen cannot demonstrate line timing.
    for name,refs in (("Interconnect",("R1801","R1802")),("Inverter",("R2205","R2206"))):
        for ref in refs:
            load=docs[name].find(f"components/comp[@ref='{ref}']")
            assert load.findtext("value").split()[0]=="120R" and load.find("property[@name='dnp']") is None
    # A stuck START may leave control power on. It cannot directly drive any coil.
    assert (w["S9672.1"],w["S9672.3"]) == ("START_N","START_RETURN")
    series(p,"R9655","AUX_HOLD","HOLD_G")
    series(p,"R9656","HOLD_G","PGND")
    assert [p["Q9650."+str(i)] for i in (1,2,3)]==["HOLD_G","PGND","START_N"]
    assert c["U701.62"]=="AUX_HOLD" and p["U9652.2"]=="REMOTE_N"
    for i,ref in enumerate(("TS9410","TS9411","TS414","TS415","TS503","TS504","TS9413","TS9414","TS9415")):
        nodes=("LOCAL_NC","TH1","TH2","COOL_TEST","COOL_A","COOL_B","TH3","TH4","TH5","FAULT_N")
        series(w,ref,nodes[i],nodes[i+1])
    for ref,a,b in (("R97700","START_N","REMOTE_N"),("R97701","MAIN_REQ","COIL_G0"),
                    ("R90188","K_OUT_REQ","COIL_G1"),("R90190","PRE_REQ","A_EN"),
                    ("R97702","TEST_REQ","TEST_IN"),
                    ("R90198","JOIN_REQ","B_EN"),("JP401","LV_IN","L_IN")):
        series(p,ref,a,b)
        assert docs["Power"].find(f"components/comp[@ref='{ref}']/property[@name='dnp']") is not None
    for channel, name, k, coil in ((0,'A','K402.8','BYP_K'),(1,'B','K501.4','OUT_K_LOW')):
        driver=f"U{90137+channel}"
        assert p[driver+".1"]==name+"_EN" and p[driver+".5"]==name+"_SRC"
        assert p[driver+".8"]==name+"_DRV"
        sink=f"Q{8101+channel}"
        assert p[sink+".1"]==f"COIL_G{channel}" and p[sink+".3"]==p[k]==coil
    # Pair of individual analog readings, no standalone voltage-difference receiver.
    for j,(source,out_net,adc) in enumerate([("BAT_F","VRAW_A_IN",9),("L_IN","VLV_A",12),
                                           ("HV_LOCAL","VHV_A",13),("P1","VBUS_A",14)]):
        mid,div,buf=[f"{prefix}_{j}" for prefix in ("MID","DIV","BUF")]
        for i,(a,b) in enumerate(((source,mid),(mid,div),(div,"PGND"))):
            r=f"R{312+3*j+i}"
            series(p,r,a,b)
            val=docs["Power"].findtext(f"components/comp[@ref='{r}']/value").split()[0].lower()
            assert val==("10k" if i==2 else "158k"),(r,val)
        assert [p[f"U{310+j}.{i}"] for i in (1,3,4)]==[buf,div,buf]
        series(p,f"R{340+j}",buf,out_net)
        assert c[f"U701.{adc}"]==out_net
    # Test terminal amplifier polarity, both trip inputs, and channels in the RMS stream.
    for amp,component,neg,pos,raw,rc,adc,mcu in [
            ("U8401","INA241A3","MAIN_N","MAIN_P","POST_I","R721","POST_ADC",10),
            ("U505","INA241A2","BR_IN_N","BR_IN_P","BR_I","R723","BR_ADC",22)]:
        assert docs["Control"].findtext(f"components/comp[@ref='{amp}']/value").startswith(component)
        assert [c[f"{amp}.{i}"] for i in (1,3,5,6,7,8)]==[neg,"PGND",raw,"V3V3_LOCAL","V3V3_LOCAL",pos]
        series(c,rc,raw,adc)
        assert c[f"U701.{mcu}"]==adc
    for r,a,b in (("R8401","SNS_HI","MAIN_P"),("R8402","SNS_LO","MAIN_N"),
                  ("R530","OUT_KP","BR_IN_P"),("R531","OUT_KN","BR_IN_N")):
        series(c,r,a,b)
    assert [c[f"U530.{k}"] for k in (5,7,8,10)]==["BR_I","POST_I","BR_I","POST_I"]
    assert [c[f"U531.{k}"] for k in (1,3,4)]==["FAST_TRIP","POST_I","PACK_SET"]
    assert c["U1802.62"]=="JOIN_CMD" and c["U1923.12"]=="JOIN_REQ"
    # Hypothetical closure budget. No positive arm or release is issued.
    rows=[]
    for mode,delta,err,move,r in product(("local","join"),(0,.02,.164,.8),(.025,.213),(.0,.060),(.005,.020,.080)):
        upper=abs(delta)+err+move
        rows.append([mode,delta,err,move,r,round(upper/r,4),"HOLD"])
    out("Pickup","Mode Indicated_V Assumed_error_V Motion_V Path_ohm Upper_current_A State",rows)
    return len(rows)
