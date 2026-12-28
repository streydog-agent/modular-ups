"""Signed shunts, pack DAC and separate voltage pickups. All threshold links stay open."""
from circuit import *


def reference(n, vin, ground, output):
    chip(n,"REF5025EID",S8,"EN VIN TEMP GND NR VOUT NC DNC",
         [vin,vin,X,ground,X,output,X,X],inputs=(1,),supplies=(2,4),out=(6,),bypass=False)
    cap(n,"1u",vin,ground,link=f"U{n}")


def ina(n, model, rail, negative, positive, output):
    chip(n,"INA241A"+model+"IDDFR",DDF,"IN- GND REF2 GND_R OUT VS REF1 IN+",
         [negative,G,G,G,output,rail,rail,positive],supply=rail,
         inputs=(1,3,7,8),out=(5,),supplies=(2,4,6),left=(8,1,3,7))



def measure():
    sheet("Shunts","Signed terminal currents and battery limit",
          "Both channels 100 mV/A around V3V3_LOCAL/2    •    DMA keeps the DC values and derives ripple RMS separately")
    block("01    Battery Kelvin pair", "R9670 includes the auxiliary tap.",
          "INA241A3, 50 V/V. Positive is discharge.", "PC2 and PC4 use the same scale.")
    power(8401,8402)
    res(8401,"1R","SNS_HI","MAIN_P")
    res(8402,"1R","SNS_LO","MAIN_N")
    cap(8400,"1n","MAIN_P","MAIN_N")
    ina(8401,"3",V,"MAIN_N","MAIN_P","POST_I")
    res(721,"100R","POST_I","POST_ADC")
    cap(721,"1n","POST_ADC")
    tp(8407,"POST_I")
    tp(8408,"POST_ADC")
    block("02    Independent lower user limit", "PA4 DAC1_OUT1 to PA3 ADC1_IN4.",
          "The comparator sees the unaveraged signal.", "High FAST_TRIP cuts locally and at Q570.")
    res(8403,"22K","PACK_DAC",G)
    res(541,"10K","PACK_DAC","PACK_SET",precision=True)
    cap(537,"100n","PACK_SET")
    res(722,"10K","PACK_SET","SET_ADC",precision=True)
    cap(722,"1n","SET_ADC")
    chip(531,"TLV3201AIDBVR",DBV,"OUT GND IN+ IN- VCC",["FAST_TRIP",G,"POST_I","PACK_SET",V],
         inputs=(3,4),out=(1,),supplies=(2,5),left=(3,4))
    power(682)
    for i,y in [(8403,"PACK_DAC"),(8405,"PACK_SET"),(8406,"SET_ADC"),(1216,"FAST_TRIP")]:
        tp(i,y)
    block("03    Export Kelvin pair", "R502 sees the relay and follower precharge.",
          "INA241A2, 20 V/V. Positive is export.", "Check reverse headroom and transient settling.")
    power(1203,1202)
    res(530,"1R","OUT_KP","BR_IN_P")
    res(531,"1R","OUT_KN","BR_IN_N")
    cap(530,"1n","BR_IN_P","BR_IN_N")
    ina(505,"2",V,"BR_IN_N","BR_IN_P","BR_I")
    res(723,"100R","BR_I","BR_ADC")
    cap(723,"1n","BR_ADC")
    tp(1211,"BR_I")
    tp(1214,G)
    tp(1224,"BR_ADC")
    sheet("Trip","Terminal fault veto",
          "R535 and R546 absent    •    Zero current is midrail    •    The hard trip sees DC and transients without the RMS window")
    block("01    Unqualified positive thresholds","Open upper links force both trips at idle.",
          "Ratios illustrate ADC headroom only.", "Validate actual pack, wire and fuse limits.")
    for n,wire in [(535,"BR_PK_REF"),(546,"MAIN_PK_REF")]:
        res(n,"1K",V,wire,precision=True,omit=True,role="Unqualified positive trip threshold")
        res(n+1,"10K",wire,G,precision=True)
        tp(1212+(n==546),wire)
    block("02    Independent polarity checks","Branch must allow measured follower inrush.",
          "Pack reverse limit remains separate.", "Unpowered amplifiers cannot prove zero.")
    div(537,V,"BR_REV_REF","11K","10K")
    div(539,V,"MAIN_REV_REF","10K2","10K")
    trips=["BR_PEAK","MAIN_PEAK","BR_REVERSE","MAIN_REVERSE"]
    cmp4(530,V,G,["BR_PK_REF","BR_I","MAIN_PK_REF","POST_I",
                  "BR_I","BR_REV_REF","POST_I","MAIN_REV_REF"],trips)
    for i,t in enumerate(trips):
        res(5510+i,"3K3",V,t)
        tp([1218,1217,1219,1225][i],t)
    block("03    Direct veto","All six fault assertions pull STOP_N low.",
          "U1857 accepts the 5 V LEG_OK signal.", "Independent C1 leg trips remain active.")
    for n,(x,y,z) in enumerate([trips[:3],["MAIN_REVERSE","FAST_TRIP","INPUT_LOSS"]],1855):
        chip(n,"SN74LVC3G06DCUR",DCU,"A1 Y3 A2 GND Y2 A3 Y1 VCC",
             [x,"STOP_N",y,G,"STOP_N",z,"STOP_N",V],inputs=(1,3,6),drain=(7,5,2),
             supplies=(4,8),left=(1,3,6,4))
    res(1855,"3K3",V,"STOP_N")
    power(684)
    res(1856,"22K","LEG_OK",G)
    chip(1857,"SN74LVC1G17DCKR",DCK5,"NC A GND Y VCC",[X,"LEG_OK",G,"LEG_VALID",V],
         inputs=(2,),out=(4,),supplies=(3,5))
    for i,net in [(1210,S),(1208,V),(1209,G),(1226,"STOP_N"),(1227,"LEG_VALID")]:
        tp(i,net)


    sheet("Voltage","Four rail measurements and thermal reference",
          "Each C1 buffer scales by 32.6    •    PC1 battery    •    PA0 converter input    •    PA1 local output and COMP1    •    PA2 shared bus")
    block("01    ADC voltage channels","100 ohm source isolation belongs to C1.",
          "Check tracking and pickup mismatch.", "No inferred contact position at equal voltage.")
    for n,name in [(7522,"VRAW_A_IN"),(7524,"VLV_A"),(7525,"VHV_A"),(7526,"VBUS_A")]:
        power(n)
        res(n+1000,"1M",name,G)
        cap(n,"1n",name)
        tp(n,name)
    block("02    Ambient and reference","Independent duct velocity check on Challenge.",
          "PC5 reads the local thermistor.", "Calibrate against the complete air path.")
    reference(532,S,G,"BR_REF")
    res(532,"1R1","BR_REF","BR_ESR")
    cap(533,"4u7","BR_ESR")
    tp(1215,"BR_REF")
    external(7527,"T_AMB","Air.NTC","in","Local insulated air thermistor","open invalid")
    external(7528,G,"Air.Return","return","Insulated thermistor only","open invalid")
    res(8608,"10K",V,"T_AMB",precision=True)
    cap(8608,"1n","T_AMB")
