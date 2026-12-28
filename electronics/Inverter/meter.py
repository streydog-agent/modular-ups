"""Local endpoint control, distinct ADC and hardware windows. No shared launch controller."""
from circuit import *

cpu_pads="""VBAT PC13 PC14 PC15 PF0 PF1 NRST PC0 PC1 PC2 PC3 PA0 PA1 PA2 VSS VDD
PA3 PA4 PA5 PA6 PA7 PC4 PC5 PB0 PB1 PB2 VSSA VREF+ VDDA PB10 VSS VDD
PB11 PB12 PB13 PB14 PB15 PC6 PC7 PC8 PC9 PA8 PA9 PA10 PA11 PA12 VSS VDD
PA13 PA14 PA15 PC10 PC11 PC12 PD2 PB3 PB4 PB5 PB6 PB7 PB8_BOOT0 PB9 VSS VDD""".split()
cpu_nets="""V3V3 AC_CONSENT LINE_OK INV_D HSE8 NC NRST WATCH_A WATCH_B RESET_REQ START_REQ PULSE_A PULSE_B HEALTH_OK P2 V3V3
DOCK_OK CS_N SCLK ADC_DO ADC_DI V_OK OUT_V_ADC COLD_OK OUT_I_ADC FEED_OK P2 AVDD AVDD LOAD_REQ P2 V3V3
INV_REQ END_REQ LIMIT_CMD LIMIT_ECHO INV_OK GAPS_VALID PAIR_PROOF TRANSFER_D DC_READY AC_REQ_A AC_REQ_B AC_VALID H_RX H_TX P2 V3V3
SWDIO SWCLK FAN_TACH FEED_REQ MAIN_REQ PRE_REQ LOAD_FIELD ARMED_A ARMED_B RUN_FB_A AC_D A_PROVED BOOT0 RUN_FB_B P2 V3V3""".split()
outputs={8,9,18,19,21,30,33,34,35,42,43,46,52,53,54}
supplies={1,15,16,27,28,29,31,32,47,48,63,64}
inputs=set(range(1,65))-outputs-supplies-{6,7,49}


def endpoint():
    sheet("Processor","Local appointment endpoint",
          "One STM32G474 at the DC star    •    8 MHz bypass reference    •    Direct SPI1 to U2103    •    No programmable safety enable or common return through a debugger")
    block("01    Control pins","PB12 is the new S7 transition request only.",
          "PB6 / PB7 receive AC_D and A_PROVED.",
          "Independent hardware vetoes remain active.")
    chip(2202,"STM32G474RET6","Package_QFP:LQFP-64_10x10mm_P0.5mm",cpu_pads,cpu_nets,
         inputs=inputs,out=outputs,io=(7,49),supplies=supplies,bypass=False)
    add("X2202","8 MHz","ASE-8.000MHZ-LC-T","Oscillator:Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm",
        "ASE","OE GND OUT VDD",[V,G,"HSE8",V],inputs=(1,),out=(3,),supplies=(2,4))
    dec(2202,V,G,"X2202")
    block("02    Local bypass and reset","One per supply, including VBAT.",
          "Do not let debug equipment bridge P2.",
          "NRST also clears both external arms.")
    for n in range(2203,2208):
        dec(n,V,G,"U2202")
    cap(2208,"4u7",V)
    add("FB2202","600R @ 100MHz","BLM18AG601SN1D","Inductor_SMD:L_0603_1608Metric",
        "Ferrite","1 2",[V,"AVDD"])
    for i,val in enumerate(["100n","1u","100n","1u"]):
        cap(2209+i,val,"AVDD",link="U2202")
    pull(2201,"NRST")
    cap(2213,"100n","NRST")
    down(2202,"BOOT0")
    for i,net in enumerate(["SWDIO","SWCLK","NRST",V,G,"HSE8"]):
        tp(2201+i,net)
    block("03    Commands default low","The logic cannot issue autonomous strobes.",
          "Use renewed progress with independent tests.",
          "AC actions need an attended physical edge.")
    for i in sorted(outputs):
        net=cpu_nets[i-1]
        if net not in ["H_TX","ADC_DI","SCLK","CS_N"]:
            down(22000+i,net)
    for i,k in enumerate(["WATCH_A","WATCH_B","END_REQ","LIMIT_CMD"]):
        tp(2230+i,k)

    sheet("Telemetry","CAN FD and direct sequential ADC",
          "Only C4 and ISO5 at the CAN side    •    No C4 to P2 connection    •    U2101 removed at this common local ADC and CPU return")
    block("01    Isolated CAN FD","1 / 5 Mbit/s conditional on hold timing.",
          "TX defaults recessive. Never power via CAN.",
          "Termination appears only on Front.")
    chip(2201,"ISO1042DWR",DW,"VCC1 GND1 TXD NC RXD NC NC GND1 GND2 GND2 VCC2 CANL CANH NC GND2 VCC2",
         [V,G,"H_TX",X,"H_RX",X,X,G,F,F,I,"CANL","CANH",X,F,I],
         supplies=(1,2,8,9,10,11,15,16),inputs=(3,),out=(5,),io=(12,13))
    dec(2214,I,F,"U2201")
    dec(2215,I,F,"U2201")
    cap(2216,"1u",I,F,link="U2201")
    pull(2203,"H_TX")
    pull(2204,"H_RX")
    tp(2211,"H_TX")
    tp(2212,"H_RX")
    block("02    SPI1 from 120 MHz","SPI1 /128. CS high, SCK low.",
          "CH1 SUM then CH3 AUX then CH0 bank",
          "then CH2 LOAD before each epoch.")
    chip(2103,"MCP3204-BI/SL",SO+"SOIC-14_3.9x8.7mm_P1.27mm",
         "CH0 CH1 CH2 CH3 NC NC DGND CS_N DIN DOUT CLK AGND VREF VDD",
         ["V_BUS","I_SRC","I_LOAD","I_AUX",X,X,G,"CS_N","ADC_DI","ADC_DO","SCLK",G,"REF3",V],
         inputs=(1,2,3,4,8,9,11,13),out=(10,),supplies=(7,12,14))
    cap(2104,"1u",V,link="U2103")
    cap(2105,"100n","REF3",link="U2103")
    pull(2103,"CS_N")
    down(2104,"SCLK","47K")
    down(2105,"ADC_DI","47K")
    down(2106,"ADC_DO","47K")
    for n,net in enumerate(["CS_N","ADC_DI","ADC_DO","SCLK"],2220):
        tp(n,net)
    block("03    References","REF3 also centers each signed shunt.",
          "Independent 2.5 V compares the 3 V rail.",
          "Open pull-down proof on a missing rail.")
    ref(2106,"REF3")
    ref(2107,"REF25",voltage=2.5)
    div(2107,"REF3","REF_LO","1K82","10K")
    div(2109,"REF3","REF_HI","2K21","10K")
    cmp2(2108,S,G,"REF25","REF_LO","REF_HI","REF25","REF_OK","REF_OK")
    pull(2117,"REF_OK",val="3K3")
    tp(2224,"REF3")
    tp(2225,"REF25")


def metering():
    sheet("Kelvin","Separate protected current pickups",
          "Fit at the actual inner shunt pads    •    These six guards cannot contain energy upstream of themselves    •    Verify matched drops and open-lead response")
    for i,(refnum,name) in enumerate([(2101,"SUM"),(2102,"LOAD"),(2501,"AUX")]):
        block(f"0{i+1}    "+name+" inputs","Two 1 A axial links at R"+str(refnum)+".",
              "Bipolar clamp behind the links.",
              "Require continuity and independent trip tests.")
        for k in range(2):
            suffix="_K"+"PN"[k]
            fuse(2150+2*i+k,1,name+suffix,name+suffix+"_F")
        add("D"+str(2150+i),"BAV199","BAV199,215",SOT+"SOT-23","BAV199","A1 K2 K1_A2",
            [name+"_KN_F",name+"_KN_F",name+"_KP_F"],"Differential clamp under a single open sense lead")
        tp(2150+2*i,name+"_KP_F")
        tp(2151+2*i,name+"_KN_F")
    sheet("Acquisition","Signed shunts and independent bus veto",
          "Use dedicated Kelvin pairs at R2101 / R2102 / R2501    •    No shared amplifier for U2130 hardware high trip    •    Prove opening each sense lead")
    block("01    Signed current","INA241A3 / A5, outputs centered at 1.5 V.",
          "Sum 10 mV/A. Load 40 mV/A.",
          "Bias branch 100 mV/A after F2501.")
    for i,(n,kind,base) in enumerate([(2120,"3","SUM"),(98611,"5","LOAD"),(2122,"3","AUX")]):
        chip(n,"INA241A"+kind+"IDDFR",DDF,"IN- GND REF2 GND_R OUT VS REF1 IN+",
             [base+"_KN_F",G,G,G,base+"_RAW",V,"REF3",base+"_KP_F"],
             inputs=(1,3,7,8),out=(5,),supplies=(2,4,6),left=(8,1,3,7))
        tp(2120+i,base+"_RAW")
    block("02    Direct current windows","Fast limits only, independent thermal proof needed.",
          "Use both directions. Verify REF3 and gains.",
          "Low dominates on all three windows.")
    for i,(base,neg,pos) in enumerate([("SUM","10K5","7K32"),("LOAD","10K5","1K91"),("AUX","10K5","7K87")]):
        div(21300+4*i,"REF3",base+"_TH_LO",neg,"10K")
        div(21302+4*i,"REF3",base+"_TH_HI",pos,"10K")
        cmp2(2123+i,S,G,base+"_TH_LO",base+"_RAW",base+"_RAW",base+"_TH_HI","I_OK","I_OK")
    pull(2123,"I_OK",val="3K3")
    tp(2123,"I_OK")
    block("03    Bank voltage and high veto","Separate direct pair from BUS48. V_OK drives",
          "both hard clears and the physical S7 gate.",
          "Check bias injection at V5 absent.")
    for j,(top,net) in enumerate([("95K3","BUS_DIV"),("84K5","VETO_DIV")]):
        res(2124+3*j,top,"BUS48",net+"_MID",precision=True,size="0805")
        div(2125+3*j,net+"_MID",net,top,"10K")
        cap(2126+j,"22p",net)
    buffer(2128,"BUS_DIV","BANK_RAW")
    chip(2130,"TLV9020DBVR",DBV,"IN+ V- IN- OUT V+",
         ["REF3",G,"VETO_DIV","V_OK",S],supply=S,inputs=(1,3),drain=(4,),supplies=(2,5))
    pull(2130,"V_OK",val="3K3")
    tp(2128,"BUS_DIV")
    tp(2129,"VETO_DIV")
    tp(2130,"V_OK")
    sheet("Filters","Four unity-gain Sallen–Key paths",
          "Nominal 2.04 kHz, Q 0.732    •    Filter delay is separate from the aperture time    •    Hardware veto uses the unfiltered inputs")
    for i,(base,output) in enumerate([("BANK","V_BUS"),("SUM","I_SRC"),("LOAD","I_LOAD"),("AUX","I_AUX")]):
        n=2170+i
        block(f"0{i+1}    {base} to CH{i}","Cf 10.068 nF, Cg 4.7 nF.",
              "11.3402 kΩ per arm. C0G.",
              "47 Ω to the ADC reservoir.")
        for j,(start,end) in enumerate([(base+"_RAW",base+"_T1"),(base+"_T1",base+"_T2")]):
            res(n*10+2*j,"11K3",start,start+"_R",precision=True)
            res(n*10+2*j+1,"40R2",start+"_R",end,precision=True)
        cap(n*10,"10n",base+"_T1",base+"_BUF")
        cap(n*10+1,"68p",base+"_T1",base+"_BUF")
        cap(n*10+2,"4n7",base+"_T2")
        buffer(n,base+"_T2",base+"_BUF",V)
        res(n*10+4,"47R",base+"_BUF",output)
        cap(n*10+3,"1n",output)
        tp(n,output)
