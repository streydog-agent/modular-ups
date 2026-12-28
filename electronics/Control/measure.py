"""Signed shunts, pack DAC and separate voltage pickups. All threshold links stay open."""
from circuit import *


def reference(n, vin, ground, output):
    chip(n,"REF5025EID",S8,"EN VIN TEMP GND NR VOUT NC DNC",
         [vin,vin,X,ground,X,output,X,X],inputs=(1,),supplies=(2,4),out=(6,),bypass=False)
    cap(n,"1u",vin,ground,link=f"U{n}")


def ina(n, model, rail, negative, positive, output):
    chip(n,"INA241A"+model+"IDDFR",DDF,"IN- GND REF2 GND_R OUT VS REF1 IN+",
         [negative,G,"BR_BIAS",G,output,rail,"BR_BIAS",positive],supply=rail,
         inputs=(1,3,7,8),out=(5,),supplies=(2,4,6),left=(8,1,3,7))


def unity(n, plus, output, supply=V, part="TLV9061IDBVR"):
    chip(n,part,DBV,"OUT GND IN+ IN- VS",[output,G,plus,output,supply],supply=supply,
         inputs=(3,4),out=(1,),supplies=(2,5),left=(3,4))


def measure():
    sheet("Shunts","Main and export current",
          "R401  /  100 mV per A    •    R502  /  250 mV per A    •    Both referenced to +250 mV, signed only above clipping")
    block("01    Main Kelvin pair", "Dedicated R401 pickup, separate from U401.",
          "Monitor PC2 / ADC12_IN8. Raw total uses R9670.", "1 ms filtering cannot intercept a crest.")
    power(8401,8402)
    res(8401,"1R","SNS_HI","MAIN_P")
    res(8402,"1R","SNS_LO","MAIN_N")
    cap(8400,"1n","MAIN_P","MAIN_N")
    ina(8401,"4",V,"MAIN_N","MAIN_P","POST_I")
    res(8404,"10K","POST_I","POST_AVG",precision=True)
    cap(8404,"100n","POST_AVG")
    res(721,"10K","POST_AVG","POST_ADC",precision=True)
    cap(721,"1n","POST_ADC")
    tp(8404,"POST_AVG")
    tp(8407,"POST_I")
    tp(8408,"POST_ADC")
    block("02    Independent lower user limit", "PA4 DAC1_OUT1  →  PA3 ADC1_IN4.",
          "Require both polarities at U531 and readback.", "High FAST_TRIP cuts locally and at Q570.")
    res(8403,"22K","PACK_DAC",G)
    res(541,"10K","PACK_DAC","PACK_SET",precision=True)
    cap(537,"100n","PACK_SET")
    res(722,"10K","PACK_SET","SET_ADC",precision=True)
    cap(722,"1n","SET_ADC")
    chip(531,"TLV3201AIDBVR",DBV,"OUT GND IN+ IN- VCC",["FAST_TRIP",G,"POST_AVG","PACK_SET",V],
         inputs=(3,4),out=(1,),supplies=(2,5),left=(3,4))
    power(682)
    for i,y in [(8403,"PACK_DAC"),(8405,"PACK_SET"),(8406,"SET_ADC"),(1216,"FAST_TRIP"),(1309,"FAST_TRIP")]:
        tp(i,y)
    block("03    Branch Kelvin pair", "OUT_AN is positive for export.",
          "R502 uses 5 mΩ. Preserve force pads 1 and 3.", "No RMS or ADC credit when the amplifier clips.")
    power(1203,1202)
    res(530,"0R5","OUT_KP","BR_IN_P",mpn="RL1206FR-070R5L",size="1206")
    res(531,"0R5","OUT_KN","BR_IN_N",mpn="RL1206FR-070R5L",size="1206")
    cap(530,"1u","BR_IN_P","BR_IN_N",role="ESL matching trial only")
    ina(505,"3",S,"BR_IN_N","BR_IN_P","BR_I")
    div(723,"BR_I","BR_ADC","22K","22K")
    cap(723,"1n","BR_ADC")
    res(550,"1K","BR_I","BR_FAST_IN")
    tp(1211,"BR_I")
    tp(1214,G)
    tp(1224,"BR_ADC")

    sheet("Trip","Branch threshold and asynchronous stop",
          "R535 and R546 absent    •    No current entitlement    •    STOP_N is open drain, distinct from its push-pull consumers")
    block("01    Reference and RMS", "REF5025EI.1 is enable. DNC.8 floats.",
          "16 kΩ / 4 kΩ gives nominal 50 mV per A.", "Verify nonlinear settling and crest response.")
    reference(532,S,G,"BR_REF")
    res(532,"1R1","BR_REF","BR_ESR")
    cap(533,"4u7","BR_ESR")
    div(533,"BR_REF","BR_B_DIV","9K","1K")
    unity(533,"BR_B_DIV","BR_BIAS",S,"OPA333AIDBVR")
    res(544,"16K","BR_I","BR_RMS_IN",precision=True)
    res(545,"4K","BR_RMS_IN","BR_BIAS",precision=True)
    chip(535,"LTC1968IMS8#PBF",SO+"MSOP-8_3x3mm_P0.65mm","GND IN1 IN2 NC VOUT OUT_RTN V+ EN_N",
         [G,"BR_RMS_IN","BR_BIAS",X,"BR_RMS",G,S,G],supply=S,inputs=(2,3,8),out=(5,),supplies=(1,6,7))
    cap(539,"1u","BR_RMS")
    for n,z in [(1212,"BR_REF"),(1213,"BR_BIAS"),(1215,"BR_RMS")]:
        tp(n,z)
    block("02    Four high-active trips", "Do not load either threshold link.",
          "Fault if the reference or signal is missing.", "Main and branch reverse use the same 100 mV tap.")
    for n,upper,wire in [(535,"1K8","BR_PK_REF"),(546,"70K6","BR_RMS_REF")]:
        res(n,upper,"BR_REF",wire,precision=True,omit=True,role="Unqualified trip threshold")
        res(n+1,"10K",wire,G,precision=True)
    div(537,"BR_REF","BR_REV_REF","24K","1K")
    trips=["BR_PEAK","BR_HOT","BR_REVERSE","MAIN_REVERSE"]
    cmp4(530,S,G,["BR_PK_REF","BR_FAST_IN","BR_RMS_REF","BR_RMS",
                  "BR_FAST_IN","BR_REV_REF","POST_I","BR_REV_REF"],trips)
    for i,t in enumerate(trips):
        res(5510+i,"3K3",V,t)
        tp([1218,1217,1219,1225][i],t)
    block("03    Independent wired veto", "Open-drain inverters assert STOP_N low.",
          "LEG_OK has a separate positive wire and veto.", "Any later recovery requires a new cold stroke.")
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

    sheet("Voltage","Local measurement and first-stroke checks",
          "Six buffered inputs from Power    •    Separate K501 gap, L_IN, HV_LOCAL and P1    •    C1 must challenge actual pickups")
    block("01    Independent ADC channels","100 Ω source isolation belongs to C1.",
          "Use 1 MΩ discharge and 1 nF at the receiver.", "Check aperture, powered-off injection and opens.")
    for j,name in enumerate("BANK_GAP_A VRAW_A_IN VPROT_A VLV_A VHV_A VBUS_A".split()):
        n=7521+j
        power(n)
        res(n+1000,"1M",name,G)
        cap(n,"1n",name)
        tp(n,name)
    block("02    K501 independent match", "Second pickup on PC0. C1 also tests the first.",
          "Require actual make and release per pole.", "A differential window cannot prove a gap.")
    for n,value,a,b in [(8600,"16K2","BR_REF","GAP_LO"),(8601,"1K15","GAP_LO",G),
                        (8602,"10K2","BR_REF","GAP_HI"),(8603,"5K11","GAP_HI",G)]:
        r=res(n,value,a,b,precision=True,mpn=f"TNPU0603{value}HWEA00")
        r.value=value+" 0.02%"
    cmp2(8601,V,G,"GAP_LO","BANK_GAP_A","BANK_GAP_A","GAP_HI","GAP_B_OK","GAP_B_OK")
    res(8604,"3K3",V,"GAP_B_OK")
    power(688,7638)
    res(8605,"22K","BANK_PRE_OK",G)
    res(8606,"22K","LOCAL_PRE_OK",G)
    res(8607,"1K","BANK_PRE_OK","BANK_VALID",role="Limit MCLK contention during configuration")
    tp(8601,"GAP_B_OK")
    tp(8602,"BANK_VALID")
    external(7527,"T_AMB","Air.NTC","in","Local insulated air thermistor","open invalid")
    external(7528,G,"Air.Return","return","Insulated thermistor only","open invalid")
    res(8608,"10K",V,"T_AMB",precision=True)
    cap(8608,"1n","T_AMB")
    block("03    Trial demagnetization screen", "No rectifier-drop credit. Require HV above LV.",
          "Only a screen for a possible first switch pulse.", "R8619 remains open pending winding evidence.")
    # Buffers prevent the differential test from loading the B3 pickup.
    unity(8610,"VHV_A","HV_COPY")
    unity(8611,"VLV_A","LV_COPY")
    div(8610,"HV_COPY","HV_SCALED","1K","163K")
    div(8612,"LV_COPY","LV_BUMP","1K","163K","BR_REF")
    div(8614,"BR_REF","LV_LO","30K","10K")
    div(8616,"BR_REF","LV_HI","18K7","10K")
    cmp4(8612,V,G,["LV_LO","LV_COPY","LV_COPY","LV_HI","LV_BUMP","HV_SCALED",
                   "LV_LO","HV_COPY"],["WINDING_OK"]*4)
    res(8618,"3K3",V,"WINDING_OK")
    res(8619,"0R","WINDING_OK","FIRST_OK",omit=True,role="Demagnetization and loaded voltage step unproved")
    res(8620,"10K","FIRST_OK",G)
    tp(8619,"WINDING_OK")
    tp(8620,"FIRST_OK")
