"""Physical pin order. C2 owns the electrical reservations, C5 owns future behavior."""
from circuit import *
import io

mcu = list(csv.DictReader(io.StringIO("""device,pin,pad,net,allocation,passive,review,firmware_writes
U701,1,VBAT,V3V3_LOCAL,power,-,supply,0
U701,2,PC13,MON_FAULT_N,monitor,-,reset mux,0
U701,3,PC14,MON_PORT_LOCKED,monitor,-,reset mux,0
U701,4,PC15,MON_PILOT_OK,monitor,-,reset mux,0
U701,5,PF0,OSC_IN,HSE bypass,16MHz HSE bypass X701,reset mux,0
U701,6,PF1,NC,NC,-,reset mux,0
U701,7,NRST,NRST,NRST,10k up R702,hardware NRST,0
U701,8,PC0,LV_MATCH,input voltage match,10k down R1926,reset mux,0
U701,9,PC1,VRAW_A_IN,ADC1_IN7,-,reset mux,0
U701,10,PC2,POST_ADC,"ADC12_IN8, R9670",-,reset mux,0
U701,11,PC3,OUT_MATCH,output voltage match,10k down R1927,reset mux,0
U701,12,PA0,VLV_A,ADC12_IN1,-,reset mux,0
U701,13,PA1,VHV_A,ADC12_IN2 + COMP1_INP,-,reset mux,0
U701,14,PA2,VBUS_A,ADC1_IN3 pilot,-,reset mux,0
U701,15,VSS,PGND,power,-,supply,0
U701,16,VDD,V3V3_LOCAL,power,-,supply,0
U701,17,PA3,SET_ADC,ADC1_IN4,-,reset mux,0
U701,18,PA4,PACK_DAC,DAC1_OUT1 buffered,22k down R8403,off at reset / verify PA3 before arm,0
U701,19,PA5,SCLK_P,AF5 SPI1 SCK,-,reset mux,0
U701,20,PA6,STATUS_P,AF5 SPI1 MISO,-,reset mux,0
U701,21,PA7,DIN_P,AF5 SPI1 MOSI,-,reset mux,0
U701,22,PC4,BR_ADC,ADC2_IN5,-,reset mux,0
U701,23,PC5,T_AMB,ADC2_IN11,-,reset mux,0
U701,24,PB0,CS_N_P,SPI1 station select,10k up R782,reset mux,0
U701,25,PB1,MAIN_VERIFIED,conditional after pickup,10k down R1928,reset mux,0
U701,26,PB2,OUT_VERIFIED,conditional after pickup,10k down R1929,reset mux,0
U701,27,VSSA,PGND,power,-,supply,0
U701,28,VREF+,VDDA,power,-,supply,0
U701,29,VDDA,VDDA,power,-,supply,0
U701,30,PB10,ADC_PROGRESS,measured progress toggle,47k down R7520,reset mux,0
U701,31,VSS,PGND,power,-,supply,0
U701,32,VDD,V3V3_LOCAL,power,-,supply,0
U701,33,PB11,RECOVERED,pulse recovery verdict,47k down R7521,reset mux,0
U701,34,PB12,SLOT0,phase slot bit zero,47k down R7522,reset mux,0
U701,35,PB13,SLOT1,phase slot bit one,47k down R7523,reset mux,0
U701,36,PB14,NC,NC,-,reset mux,0
U701,37,PB15,NC,NC,-,reset mux,0
U701,38,PC6,CLIP_P_OK,positive clip temperature,-,reset mux,0
U701,39,PC7,CLIP_N_OK,negative clip temperature,-,reset mux,0
U701,40,PC8,NC,NC,-,reset mux,0
U701,41,PC9,NC,NC,-,reset mux,0
U701,42,PA8,CMD_PWM,AF6 TIM1_CH1 unblanked break,10k down PGND R8220,reset mux / zero duty before AF6,0
U701,43,PA9,WD_KICK,CPU progress edge,10k down R772,reset mux / disable UCPD1 dead battery,0
U701,44,PA10,CMD_FRESH,advance after validated CAN commit only,10k down R775,reset mux / disable UCPD1 dead battery,0
U701,45,PA11,FDCAN_RX,AF9 FDCAN1 RX,-,reset mux,0
U701,46,PA12,FDCAN_TX,AF9 FDCAN1 TX,10k up R725,reset mux,0
U701,47,VSS,PGND,power,-,supply,0
U701,48,VDD,V3V3_LOCAL,power,-,supply,0
U701,49,PA13,SWDIO,AF0 SWDIO,-,SWD only,0
U701,50,PA14,SWCLK,AF0 SWCLK,-,SWD only,0
U701,51,PA15,NC,NC,-,reset mux,0
U701,52,PC10,AUX_ARM,fresh cold sample request,10k down R8307,reset mux,0
U701,53,PC11,CLOCK_ARM,request new receiver lock,10k down R8308,reset mux,0
U701,54,PC12,PWM_REQ,request with authorized nonzero CCR,10k down R704,reset mux,0
U701,55,PD2,ENROLLED,roster and assigned slot,10k down R706,reset mux,0
U701,56,PB3,NC,NC,-,reset mux,0
U701,57,PB4,NC,NC,-,reset mux,0
U701,58,PB5,NC,NC,-,reset mux,0
U701,59,PB6,NC,NC,-,reset mux,0
U701,60,PB7,NC,NC,-,reset mux,0
U701,61,PB8_BOOT0,COMP_OK,AF8 COMP1_OUT inverted,"10k down R701, Flash option proof required","boot from flash independent of pin, low inhibits",0
U701,62,PB9,AUX_HOLD,hold the 12 V converter,10k down R703,reset mux,0
U701,63,VSS,PGND,power,-,supply,0
U701,64,VDD,V3V3_LOCAL,power,-,supply,0
""")))

fpga = list(csv.DictReader(io.StringIO("""pin,name,bank,dual,net,direction
1,PL2C,3,L_GPLLT_IN,PRE_CMD,output
2,PL2D,3,L_GPLLC_IN,MAIN_CMD,output
3,PL3A,3,PCLKT3_2,XO_100M,input
4,PL3B,3,PCLKC3_2,K_OUT_CMD,output
5,VCCIO3,3,-,V3V3_LOCAL,power_in
6,GND,-,-,PGND,power_in
7,PL3C,3,-,CLK_RX,input
8,PL3D,3,-,CLK_FB,input
9,PL4A,3,-,CLK_RST_N,input
10,PL4B,3,-,CK_WD_OK,input
11,VCCIO3,3,-,V3V3_LOCAL,power_in
12,PL5A,3,PCLKT3_1,INTERLOCK_OK,input
13,PL5B,3,PCLKC3_1,MAIN_VERIFIED,input
14,PL5C,3,-,DRIVE_OK,input
15,PL5D,3,-,FAST_TRIP,input
16,PL8A,3,-,EXT_OK,input
17,PL8B,3,-,SUPPLY_OK,input
18,PL8C,3,-,INPUT_LOSS,input
19,PL8D,3,-,BR_CLEAR,input
20,PL9A,3,PCLKT3_0,LOAD_REQUEST,output
21,PL9B,3,PCLKC3_0,OUT_VERIFIED,input
22,GND,-,-,PGND,power_in
23,VCCIO3,3,-,V3V3_LOCAL,power_in
24,PL10C,3,-,PWM_REQ,input
25,PL10D,3,-,ENROLLED,input
26,VCCIO2,2,-,V3V3_LOCAL,power_in
27,PB4C,2,CSSPIN,NC,no_connect
28,PB4D,2,-,RAILS_OK,input
29,PB6A,2,-,WD_KICK,input
30,PB6B,2,-,CMD_FRESH,input
31,PB6C,2,MCLK/CCLK,NC,no_connect
32,PB6D,2,SO/SPISO,NC,no_connect
33,GND,-,-,PGND,power_in
34,PB9A,2,PCLKT2_0,LEADER_CMD,output
35,PB9B,2,PCLKC2_0,RECOVERED,input
36,PB11C,2,-,BIAS_OK,input
37,PB11D,2,-,AUX_ARM,input
38,PB11A,2,PCLKT2_1,ADC_PROGRESS,input
39,PB11B,2,PCLKC2_1,FPGA_SAFE_KICK,output
40,PB15A,2,-,CLOCK_ARM,input
41,PB15B,2,-,MAIN_PEAK,input
42,PB18A,2,-,BR_PEAK,input
43,PB18B,2,-,BR_REVERSE,input
44,GND,-,-,PGND,power_in
45,PB18C,2,-,AUX_HOLD,input
46,VCCIO2,2,-,V3V3_LOCAL,power_in
47,PB18D,2,-,LIVE,input
48,PB20C,2,SN,CK_SN_N,input
49,PB20D,2,SI/SISPI,NC,no_connect
50,VCC,-,-,V3V3_LOCAL,power_in
51,PR10D,1,-,CLK_TX_S,output
52,PR10C,1,-,UVLO_CMD,output
53,PR9D,1,-,PWM_GATE,output
54,PR9C,1,-,SEQUENCE_OK,output
55,VCCIO1,1,-,V3V3_LOCAL,power_in
56,GND,-,-,PGND,power_in
57,PR9B,1,-,NC,no_connect
58,PR9A,1,-,CMD_OK,output
59,PR8D,1,-,LV_MATCH,input
60,PR8C,1,-,EN_PWM,input
61,PR8A,1,-,SLOT0,input
62,PR5D,1,PCLKC1_0,JOIN_CMD,output
63,PR5C,1,PCLKT1_0,MEMBER_OK,input
64,PR5B,1,-,OUT_MATCH,input
65,PR5A,1,-,SLOT1,input
66,PR4D,1,-,PILOT_OK,input
67,PR4C,1,-,CMD_DIG,input
68,PR4B,1,-,DE_REQ,output
69,PR4A,1,-,CLK_D,output
70,PR3B,1,-,K1_NC,input
71,PR3A,1,-,K1_NO,input
72,GND,-,-,PGND,power_in
73,VCCIO1,1,-,V3V3_LOCAL,power_in
74,PR2B,1,-,K2_NC,input
75,PR2A,1,-,K2_NO,input
76,PT17D,0,DONE,CK_DONE,output
77,PT17C,0,INITN,CK_INIT_N,output
78,PT16C,0,-,TEST_MODE,output
79,GND,-,-,PGND,power_in
80,VCCIO0,0,-,V3V3_LOCAL,power_in
81,PT15D,0,PROGRAMN,CK_PROGRAM_N,input
82,PT15C,0,JTAGENB,CK_JTAGEN,input
83,PT15B,0,-,TEST_FIRE,output
84,PT15A,0,-,LINK_OK,input
85,PT12D,0,SDA/PCLKC0_0,NC,no_connect
86,PT12C,0,SCL/PCLKT0_0,NC,no_connect
87,PT12B,0,PCLKC0_1,CMD_PWM,input
88,PT12A,0,PCLKT0_1,TEST_REQ,input
89,NC,-,-,NC,no_connect
90,PT11D,0,TMS,CK_TMS,input
91,PT11C,0,TCK,CK_TCK,input
92,GND,-,-,PGND,power_in
93,VCCIO0,0,-,V3V3_LOCAL,power_in
94,PT10D,0,TDI,CK_TDI,input
95,PT10C,0,TDO,CK_TDO,output
96,PT10B,0,-,CS_N_P,input
97,PT10A,0,-,SCLK_P,input
98,PT9B,0,-,DIN_P,input
99,PT9A,0,-,STATUS_P,output
100,VCC,-,-,V3V3_LOCAL,power_in
""")))

def osc(n, frequency, pin):
    mpn = f"ASE-{frequency}.000MHZ-LC-T"
    add("X"+str(n), mpn, mpn, "Oscillator:Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm",
        "ASE", "OE GND OUT VDD", [V,G,pin,V], out=(3,), inputs=(1,), supplies=(2,4))


def processors():
    sheet("Processor", "Station controller", "U701  /  16 MHz HSE bypass    •    PA8 TIM1 at 20 kHz    •    PB8 is a hard veto, never a boot selector")
    block("01    STM32G474RET6", "PA0 / PA1 / PA2 are separate analog channels.",
          "PC2 is total current, PC4 is export current.", "PC0 and PC3 are match authorizations.")
    chip(701, "STM32G474RET6", "Package_QFP:LQFP-64_10x10mm_P0.5mm",
         [x["pad"] for x in mcu], [x["net"] for x in mcu], bypass=False,
         inputs=(2,3,4,5,9,10,12,13,14,17,20,22,23,38,39,45,50),
         out=(8,11,18,19,21,24,25,26,30,33,34,35,42,43,44,46,52,53,54,55,61,62),
         io=(7,49), supplies=(1,15,16,27,28,29,31,32,47,48,63,64))
    osc(701,16,"OSC_IN")
    dec(717,V,G,"X701")
    res(702,"10K",V,"NRST")
    cap(701,"100n","NRST")
    block("02    CPU and analog supply", "Use distinct return departures for VSSA and VREF.",
          "Decouple every supply pin locally.", "Check ADC kickback and simultaneous COMP1.")
    for k in range(702,706):
        dec(k,V,G,"U701")
    cap(706,"4u7",V)
    add("FB701","600R @ 100MHz","BLM18AG601SN1D","Inductor_SMD:L_0603_1608Metric",
        "Ferrite","1 2","V3V3_LOCAL VDDA")
    for n,value in enumerate(["100n","1u","100n","1u"],707):
        cap(n,value,"VDDA",link="U701")
    dec(713,V,G,"U701")  # VBAT
    for n,wire in [(772,"WD_KICK"),(775,"CMD_FRESH"),(8307,"AUX_ARM"),(8308,"CLOCK_ARM"),
                   (704,"PWM_REQ"),(706,"ENROLLED"),(703,"AUX_HOLD")]:
        res(n,"10K",wire,G)
    block("03    Physical status and SPI1", "U711 buffers three external contacts.",
          "SPI1 now goes only to the FPGA.", "CS is active low. PA10 marks a fresh grant.")
    chip(711,"SN74LVC244APWR",SO+"TSSOP-20_4.4x6.5mm_P0.65mm",
         "OE1_N A1 B4Y A2 B3Y A3 B2Y A4 B1Y GND B1 A4Y B2 A3Y B3 A2Y B4 A1Y OE2_N VCC",
         [G,"FAULT_N",X,"PORT_LOCKED",X,"PILOT_OK",X,G,X,G,G,X,G,"MON_PILOT_OK",
          G,"MON_PORT_LOCKED",G,"MON_FAULT_N",G,V],
         left=(1,2,4,6,8,19,11,13,15,17),inputs=(1,2,4,6,8,19,11,13,15,17),
         out=(18,16,14,12,9,7,5,3),supplies=(10,20))
    res(782,"10K",V,"CS_N_P")
    for i,net in enumerate(("SCLK_P","DIN_P","STATUS_P"),742):
        res(i,"47K",net,G)
    for i,net in enumerate(("SCLK_P","CS_N_P","STATUS_P","DIN_P"),7541):
        tp(i,net)
    for i,wire in enumerate("SWDIO SWCLK NRST V3V3_LOCAL PGND PWM_REQ WD_KICK COMP_OK".split(),7301):
        tp(i,wire)
    for n,sig in [(8314,"ENROLLED"),(8315,"AUX_ARM"),(8316,"CLOCK_ARM"),(1351,"PWM_REQ")]:
        tp(n,sig)
    sheet("Sequencer", "MachXO2 sequencing and supervision",
          "U1802  /  100 MHz oscillator    •    100 kHz phase assignment    •    Configuration is never permission")
    block("01    Controller banks 3, 2, 1 and 0", "Check pin order and dual functions in FPGA.csv.",
          "All banks at 3V3. Retain JTAG.", "No use of the dual SPI or I2C pins.")
    directions = {d:[int(a["pin"]) for a in fpga if a["direction"]==d] for d in
                  ("input","output","power_in","open_drain")}
    # DONE and INITN are configured as open drain. Dual-purpose SPI startup pads are unused.
    chip(1802,"LCMXO2-1200HC-6TG100I","Package_QFP:TQFP-100_14x14mm_P0.5mm",
         [x["name"] for x in fpga],[x["net"] for x in fpga],bypass=False,
         inputs=directions["input"], out=[n for n in directions["output"] if n not in (76,77)],
         supplies=directions["power_in"],drain=directions["open_drain"]+[76,77])
    block("02    Clock and banks", "100 nF per VCC and VCCIO pin.",
          "Wait for supervisor and startup completion.", "Use both DONE and INITN for the hard release.")
    osc(1801,100,"XO_100M")
    dec(1804,V,G,"X1801")
    for n in range(8301,8313):
        dec(n,V,G,"U1802")
    cap(1805,"4u7",V)
    chip(1806,"TLV809EA29DCKR",SOT+"SOT-323_SC-70","GND RESET_N VDD","PGND CLK_RST_N V3V3_LOCAL",
         out=(2,),supplies=(1,3))
    for n,sig in [(8301,"CK_JTAGEN"),(8302,"CK_PROGRAM_N"),(8303,"CK_DONE"),
                  (8304,"CK_SN_N"),(8326,"CK_INIT_N"),(8327,"CK_TMS"),(8328,"CK_TDI")]:
        res(n,"1K" if n==8301 else "4K7",sig,V)
    res(8300,"4K7","CK_TCK",G)
    block("03    Configuration and sequence observation", "Mask all commands on either configuration fault.",
          "Confirm relay and test outputs start low.", "PC0 and PC3 consent must expire on any loss.")
    power(7635)
    for n,sig in [(8310,"CK_TMS"),(8311,"CK_TCK"),(8312,"CK_TDI"),(8313,"CK_TDO"),
                  (8317,"CK_PROGRAM_N"),(8318,"CK_DONE"),(8319,"CK_INIT_N"),(1316,"CLK_RST_N"),
                  (1317,G),(1207,"SLOT0"),(1304,"SLOT1"),(1305,"RECOVERED"),
                  (1313,"ADC_PROGRESS"),(1314,"OUT_VERIFIED"),(1315,"MAIN_VERIFIED"),(1222,"AUX_HOLD")]:
        tp(n,sig)
    for n,sig in enumerate("SEQUENCE_OK LEADER_CMD CMD_OK".split(),1805):
        res(n,"4K7",sig,G)
    tp(1204,"SEQUENCE_OK")
    for n,sig in enumerate(("ADC_PROGRESS","RECOVERED","SLOT0","SLOT1"),7520):
        res(n,"47K",sig,G)
