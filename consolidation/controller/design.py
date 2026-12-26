"""Supervisor R0 electrical source. Millimetres, F.Cu side. No actuation links fitted."""
from pathlib import Path
import csv
from dataclasses import dataclass

ROOT=Path(__file__).resolve().parent
ARCH=ROOT.parents[1]/'studies/controller-architecture'
P='HEAD_3V3'; G='HEAD_RET'; H='BUS_3V3'; B='BUS_RET'; NC='-'
DOM={P:G,H:B,'RUN5_A':'RUN_R_A','CAN_HEAD':'AUX_R','RUN5_B':'RUN_R_B'}
def write(path,header,rows):
    with open(ROOT/path,'w') as f:
        w=csv.writer(f,lineterminator='\n'); w.writerow(header.split()); w.writerows(rows)
@dataclass
class Part:
    ref:str; value:str; mpn:str; footprint:str; x:float; y:float; rot:int
    pins:list; role:str; url:str; price:float; height:float; dnp:bool; group:str
    @property
    def land(self):return '' if not self.footprint else 'Supervisor:'+self.footprint.split(':')[-1]
parts={}
group='01  CPU and service'
def add(ref,value,mpn,fp,xy,pins,role,url='',cost=0,height=1.0,dnp=False):
    assert ref not in parts,ref
    if isinstance(pins,str): pins=pins.split()
    kinds={'i':'input','o':'output','b':'bidirectional','s':'power_in','d':'power_out','p':'passive','c':'open_collector','t':'tri_state'}
    converted=[]
    for idx,pin in enumerate(pins,1):
        bits=pin.split(':')
        f,n,k=(bits+['p'])[:3] if len(bits)>1 else (str(idx),pin,'p')
        converted.append((f,n,kinds[k]))
    parts[ref]=Part(ref,value,mpn,fp,*xy[:2],xy[2] if len(xy)>2 else 0,converted,role,url,cost,height,dnp,group)
def ti(n):return 'https://www.ti.com/lit/ds/symlink/'+n+'.pdf'
def ic(ref,mpn,fp,xy,pins,role,doc,cost,height=1.75):
    add(ref,mpn,mpn,fp,xy,pins,role,ti(doc) if not doc.startswith('https:') else doc,cost,height)
SO='Package_SO:'; SOT='Package_TO_SOT_SMD:SOT-23-'
DW=SO+'SOIC-16W_7.5x10.3mm_P1.27mm'; DWV=SO+'SOIC-8_7.5x5.85mm_P1.27mm'
DCU=SO+'VSSOP-8_2.3x2mm_P0.5mm'; DGK=SO+'VSSOP-8_3x3mm_P0.65mm'
def port(n,xy,nets,role,feeds=(),probe=False):
    a=nets.split()
    add('J'+str(n),'Pogo' if probe else 'Wire land','PCB feature',
        f'local:{"Pogo" if probe else "Lead"}_{len(a)}',xy,
        [f'{i}:{net}:{"d" if net in feeds else "p"}' for i,net in enumerate(a,1)],
        role,height=.05 if probe else 1.75)
def cap(n,x,y,net=P,ret=G,v='100n',rot=0):
    mpn={'100n':'GRM188R71C104KA01D','1u':'GRM188R61C105KA12D','4u7':'GRM21BR61C475KA73L',
         '10n':'GRM188R71H103KA01D','1n':'GRM1885C1H102JA01D'}[v]
    size='0805_2012Metric' if v=='4u7' else '0603_1608Metric'
    add('C'+str(n),v,mpn,'Capacitor_SMD:C_'+size,(x,y,rot),[net,ret],
        'MLCC / check retained C after bias and aging','https://www.murata.com/en-us/products/productdetail?partno='+mpn,
        .15 if v=='4u7' else .05,1.4 if v=='4u7' else 1.0)
def res(n,x,y,a,b,v='10k',rot=0,dnp=False,role='Bias / termination'):
    code={'0':'0RL','10k':'10KL','100k':'100KL','4k7':'4K7L','100':'100RL','1k':'1KL',
          '33':'33RL','120':'120RL','47k':'47KL','22k':'22KL','2k2':'2K2L'}[v]
    size='1206_3216Metric' if v=='120' else '0603_1608Metric'
    mpn=('RC1206' if v=='120' else 'RC0603')+('JR-07' if v=='0' else 'FR-07')+code
    add('R'+str(n),v,mpn,'Resistor_SMD:R_'+size,(x,y,rot),[a,b],role,
        'https://www.yageogroup.com/en/product/resistor/chip-resistor',.05 if v=='120' else .02,1,dnp)
def precision(n,x,y,a,b,v,rot=0):
    code={'95k3':'9532','10k':'1002','29k4':'2942','100k':'1003','48k7':'4872','1k':'1001','31k6':'3162','42k2':'4222','4k99':'4991'}[v]
    add('R'+str(n),v+' 0.1%','TNPW0805'+code+'BEEA','Resistor_SMD:R_0805_2012Metric',
        (x,y,rot),[a,b],'Thin film ratio, 25 ppm/K family','https://www.vishay.com/docs/28758/tnpwe3.pdf',.45,1)
def gate(n,x,y,a,b,c,q,role):
    ic('U'+str(n),'SN74LVC1G11DBVR',SOT+'6',(x,y),
       f'A:{a}:i GND:{G}:s B:{b}:i Y:{q}:o VCC:{P}:s C:{c}:i',role,'sn74lvc1g11',.24)
    cap(n,x,y-2.95)
def latch(n,x,y,clk,data,clr,q,role):
    ic('U'+str(n),'SN74LVC2G74DCUR',DCU,(x,y),
       f'CLK:{clk}:i CLR_D:{data}:i Q_N:-:o GND:{G}:s Q:{q}:o CLR_N:{clr}:i PRE_N:{P}:i VCC:{P}:s'.replace('CLR_D:','D:'),
       role,'sn74lvc2g74',.55)
    cap(n,x,y-2.5)
def reg(n,x,y,vin,vout,gnd):
    ic('U'+str(n),'TPS7A2033PDBVR',SOT+'5',(x,y),
       f'IN:{vin}:s GND:{gnd}:s EN:{vin}:i NC:-:p OUT:{vout}:d','300 mA LDO, 3.3 V','tps7a20',.65)
    cap(n,x-3.7,y,vin,gnd,'4u7',90); cap(n+1,x+3.7,y,vout,gnd,'4u7',90)

# pin names from ST DS12288 LQFP64. NRST function retained on PG10.
functions='''VBAT PC13 PC14 PC15 PF0 PF1 PG10 PC0 PC1 PC2 PC3 PA0 PA1 PA2 VSS VDD
PA3 PA4 PA5 PA6 PA7 PC4 PC5 PB0 PB1 PB2 VSSA VREF+ VDDA PB10 VSS VDD
PB11 PB12 PB13 PB14 PB15 PC6 PC7 PC8 PC9 PA8 PA9 PA10 PA11 PA12 VSS VDD
PA13 PA14 PA15 PC10 PC11 PC12 PD2 PB3 PB4 PB5 PB6 PB7 PB8 PB9 VSS VDD'''.split()
assign='''HEAD_3V3 KEY_SEL KEY_NEXT - HSE8 - NRST WATCH_A WATCH_B RESET_REQ START_REQ PULSE_A PULSE_B HEALTH_OK HEAD_RET HEAD_3V3
DOCK_OK CS_N SCLK ADC_DO ADC_DI V_OK I_OK BANK_OK PROFILE_OK FEED_OK HEAD_RET AVDD AVDD LOAD_REQ HEAD_RET HEAD_3V3
INV_REQ DUMP_REQ LIMIT_CMD LIMIT_ECHO INV_OK SEAT_OK HOT_OK KEY_OK LOCK_OK LED_A LED_B LED_C H_RX H_TX HEAD_RET HEAD_3V3
SWDIO SWCLK - FEED_REQ MAIN_REQ PRE_REQ INV_PROOF ARMED_A ARMED_B RUN_FB_A UI_SCL UI_SDA BOOT0 RUN_FB_B HEAD_RET HEAD_3V3'''.split()
assert len(assign)==len(functions)==64
def mode(sig):
    if sig in [P,G,'AVDD']:return 's'
    if sig in ['HSE8','ADC_DO','H_RX','SWCLK']:return 'i'
    if sig in ['ADC_DI','H_TX','SCLK']:return 'o'
    return 'b'
ic('U2202','STM32G474RET6','Package_QFP:LQFP-64_10x10mm_P0.5mm',(30,44),
   [f'{f}:{n}:{mode(n)}' for f,n in zip(functions,assign)],'Supervisor, cold roster and dispatch',
   'https://www.st.com/resource/en/datasheet/stm32g474re.pdf',10.5)
write(ARCH/'MCU.csv','ref pin function net mode',(('U2202',i,*p) for i,p in enumerate(parts['U2202'].pins,1)))
port(2201,(30,30),f'{P} SWDIO {G} SWCLK NRST {G}','Top SWD pogo. Sense only, isolated adapter',probe=True)
reg(2203,24,24,'HEAD_5V',P,G)
port(2204,(2,24,-90),'HEAD_5V HEAD_RET','S05 retained isolated 5 V',('HEAD_5V',G))
port(2205,(58,25,-90),f'{P} {G} CLK_RST','ClockHead front ECO J3804.1-3 1:1')
ic('U2206','TPS3808G33DBVR',SOT+'6',(32,24),
   f'RESET_N:NRST:c GND:{G}:s MR_N:{P}:i CT:-:p SENSE:{P}:s VDD:{P}:s','3.3 V undervoltage reset','tps3808',.95)
cap(2206,32,21); res(2206,32,27,'NRST',P); cap(2207,36,27,'NRST',G)
ic('U2207','SN74LVC1G04DBVR',SOT+'5',(39,24),
   f'NC:-:p A:NRST:i GND:{G}:s Y:CLK_RST:o VCC:{P}:s','Active high ClockHead reset','sn74lvc1g04',.20)
cap(2208,39,21)
ic('X2201','ASE-8.000MHZ-LC-T','Oscillator:Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm',(21.5,35),
   f'OE:{P}:i GND:{G}:s OUT:XO8:o VDD:{P}:s','HSE bypass, 8 MHz CMOS','https://abracon.com/Oscillators/ASE.pdf',1.55,1.35)
cap(2209,21.5,32); res(2209,21.5,38,'XO8','HSE8','33')
for i,(x,y) in enumerate([(21.4,40),(21.4,48),(34.5,52.5),(38.5,40),(26,35.5)]):
    cap(2210+i,x,y)
cap(2215,30,35.5,P,G,'4u7')
res(2215,30,53,'IN:HEAD_3V3:s','OUT:AVDD:d','0',role='VDDA VREF common star')
cap(2216,30,55,'AVDD',G); cap(2217,34.5,55,'AVDD',G,'1u')
res(2216,26,33.5,'BOOT0',G)
res(2217,39,37,'H_TX',P); res(2218,26,52.5,'CS_N',P)
port(2208,(30,63),f'{P} {G} UI_SCL UI_SDA LED_A_PAD LED_B_PAD LED_C_PAD KEY_SEL KEY_NEXT','Lid interface / 3V3 I2C and isolated lens light')
for j,a in enumerate(['UI_SCL','UI_SDA']):res(2220+j,22.5+4*j,60,a,P,'4k7')
for j,a in enumerate(['LED_A','LED_B','LED_C']):res(2222+j,30+4*j,60,a,a+'_PAD','1k',role='Panel LED series')
for j,a in enumerate(['KEY_SEL','KEY_NEXT']):res(2225+j,32+4*j,66,a,G)
group='02  Isolated carriers and CAN FD'
for j,a in enumerate('AB'):
    x=(12,48)[j]; v='RUN5_'+a; g='RUN_R_'+a
    port(2607+j,(x,2.3),f'{v} RUN_{a}_N RUN_{a}_P {g}','J106 S3/S4' if j==0 else 'J106 S5/S6',(v,g))
    ic('U'+str(2607+j),'ISO1410DWR',DW,(x,13.5,90),
       f'VCC1:{P}:s GND1:{G}:s R:-:o RE_N:{P}:i DE:RUN_EN_{a}:i D:PULSE_{a}:i NC:-:p GND1:{G}:s GND2:{g}:s NC:-:p NC:-:p A:RUN_{a}_P:b B:RUN_{a}_N:b NC:-:p GND2:{g}:s VCC2:{v}:s',
       'Isolated heartbeat '+a+' / high-Z inhibit','iso1410',6.35,2.7)
    cap(2607+j,x-3,21);cap(2617+j,x-3,5.25,v,g); cap(2627+j,x+3,5.25,v,g,'1u')
    res(2607+j,x+2.5,21,'RUN_EN_'+a,G)
    res(2617+j,x+(2.5 if not j else -2.5),23,'PULSE_'+a,G)
    res(2627+j,x+(2.5 if not j else -2.5),25,'HARD_'+a,'RUN_EN_'+a,'0',dnp=True,role='Carrier inhibit / must stay open')
port(2209,(30,2.3),'CAN_HEAD CANH CANL AUX_R','Protected S05 CAN bias / J106 S1 S2',('CAN_HEAD','AUX_R'))
ic('U2201','ISO1042DWR',DW,(30,13.5,90),
   f'VCC1:{P}:s GND1:{G}:s TXD:H_TX:i NC:-:p RXD:H_RX:o NC:-:p NC:-:p GND1:{G}:s GND2:AUX_R:s GND2:AUX_R:s VCC2:CAN_HEAD:s CANL:CANL:b CANH:CANH:b NC:-:p GND2:AUX_R:s VCC2:CAN_HEAD:s',
   'Isolated CAN FD / AUX_R field return','iso1042',5.7,2.7)
res(1201,30,5,'CANH','CANL','120',role='Single head termination')
cap(1201,24,5,'CAN_HEAD','AUX_R'); cap(1202,36,5,'CAN_HEAD','AUX_R','1u')
cap(1203,28,21)
group='03  Inhibit and guarded reset'
port(2601,(30,70),f'{P} RESET_REQ {P} START_REQ {G} HOT_OK LOCK_OK KEY_OK SEAT_OK','Two NO keys, head proof contacts and service return')
for j,n in enumerate('RESET_REQ START_REQ HOT_OK LOCK_OK KEY_OK SEAT_OK'.split()):
    res(2630+j,21.5+3.4*j,73,n,G)
cap(2630,24.5,66,'RESET_REQ',G,'10n'); cap(2631,28,66,'START_REQ',G,'10n')
for j,s in enumerate('AB'):
    group='04  Stop channel A' if not j else '05  Stop channel B'
    x=8 if not j else 52; y=15 if not j else 45
    m=3100+100*j
    port(3101+j,(2 if not j else 58,39,-90),f'TEST_{s} STOP_{s} {G} FIELD_{s} EDM_{s} {"DOCK_OK" if not j else "HEALTH_OK"} {P} {"BANK_OK" if not j else "PROFILE_OK"}',
         'NC E-stop, safety chain, open proof, keyed bank or inverter '+s)
    port(3111+j,(2 if not j else 58,59,-90),f'{G} CUT_{s} PERMIT_{s} RUN_FB_{s} '+('DUMP_OFF FEED_EN FEED_OK' if not j else 'INV_PRE INV_MAIN INV_OK'),
         'Cut, AC permit, driver return and application interface '+s)
    res(m+1,x,23,P,'TEST_'+s,'100',role='Independent NC test feed')
    for i,n in enumerate(['WATCH_'+s,'STOP_'+s,'FIELD_'+s,'EDM_'+s,
                           'DOCK_OK' if not j else 'HEALTH_OK','BANK_OK' if not j else 'PROFILE_OK',
                           'RUN_FB_'+s,'FEED_OK' if not j else 'INV_OK']):
        res(m+10+i,4.8 if not j else 55.2,30+3.5*i,n,G,rot=90)
    ic('U'+str(m+1),'SN74LVC1G123DCUR',DCU,(x,30),
       f'A:{G}:i B:WATCH_{s}:i CLR_N:NRST:i GND:{G}:s Q:WD_{s}:o CEXT:CT_{s}:p RC:RC_{s}:p VCC:{P}:s',
       'External missing-edge detector '+s,'sn74lvc1g123',.66)
    cap(m+1,x,27);cap(m+12,x,32.5,'CT_'+s,'RC_'+s,'10n')
    res(m+2,x,25,'RC_'+s,P,'47k',role='Watchdog timing')
    u=20 if not j else 40
    gate(m+15,u,29.5,'FIELD_'+s,'HOT_OK' if not j else 'LOCK_OK','KEY_OK' if not j else 'SEAT_OK','MECH_'+s,'Open mechanical inputs force a fresh reset')
    # C=0 selects B, C=1 selects A (TI SN74LVC1G97, Table 7-1).
    ready='FEED_OK' if not j else 'INV_OK'
    ic('U'+str(m+16),'SN74LVC1G97DBVR',SOT+'6',(u,45),
       f'B:IDLE_{s}:i GND:{G}:s A:{ready}:i Y:HOLD_{s}:o VCC:{P}:s C:LOAD_REQ:i',
       'Proof loss or falling request after pickup clears arm latch','sn74lvc1g97',.40)
    cap(m+16,u,42.05)
    gate(m+17,u,54,'MECH_'+s,'HOLD_A','HOLD_B','SAFE_'+s,'Static proof and both loaded loss paths')
    t=19.5 if not j else 40.5
    ic('U'+str(m+18),'SN74LVC2G74DCUR',DCU,(t,65.3),
       f'CLK:LOAD_REQ:i D:HARD_{s}:i Q_N:IDLE_{s}:o GND:{G}:s Q:PICKED_{s}:o CLR_N:ARMED_{s}:i PRE_N:{P}:i VCC:{P}:s',
       'Fresh post-start request, clear on any arm loss','sn74lvc2g74',.55)
    cap(m+18,t,62.8)
    gate(m+2,y,30,'STOP_'+s,'WD_'+s,'SAFE_'+s,'LOCAL_'+s,'Local stop and external proof')
    gate(m+3,x,37,'DOCK_OK','HEALTH_OK','LOCAL_'+s,'LOOPS_'+s,'Health plus dock proof')
    gate(m+4,y,37,'PROFILE_OK','BANK_OK','LOOPS_'+s,'MATCH_'+s,'Bank and inverter mismatch clears latch')
    gate(m+5,x,44,'V_OK','I_OK','MATCH_'+s,'CLR_'+s,'Direct comparator inhibits')
    latch(m+6,y,44,'RESET_REQ','EDM_'+s,'CLR_'+s,'ARMED_'+s,'Fresh reset while disconnected')
    latch(m+7,x,51,'START_REQ',P,'ARMED_'+s,'ACTIVE_'+s,'Distinct start edge, asynchronous kill')
    gate(m+8,y,51,'ACTIVE_A','ACTIVE_B','CLR_'+s,'HARD_'+s,'Cross inhibit')
    gate(m+9,x,58,'HARD_'+s,'PICKED_A','PICKED_B','LOAD_'+s,'Cut request and transfer proof')
    gate(m+10,y,58,'LOAD_'+s,'INV_REQ','INV_OK','AC_'+s,'Inverter and limiter permit')
    for k,(a,c) in enumerate([('DUMP_REQ','KEY_OK'),('FEED_REQ','LOCK_OK')] if not j else [('PRE_REQ','SEAT_OK'),('MAIN_REQ','INV_OK')]):
        gate(m+13+k,x if not k else (y if not j else 46),75 if not k else 74.2,('HARD_' if not j else 'LOAD_')+s,a,c,'GATED_'+a,'Asynchronous application inhibit')
    for k,(a,b) in enumerate([('LOAD_'+s,'CUT_'+s),('AC_'+s,'PERMIT_'+s),
                               ('DUMP_REQ','DUMP_OFF') if not j else ('PRE_REQ','INV_PRE'),
                               ('FEED_REQ','FEED_EN') if not j else ('MAIN_REQ','INV_MAIN')]):
        res(m+20+k,x,61+3*k,a if k<2 else "GATED_"+a,b,'100',dnp=True,role='Inhibit / output series link open')
        res(m+30+k,4.8 if not j else 55.2,61+3*k,b,G,rot=90)
    for k,n in enumerate(['LOAD_REQ','DUMP_REQ','FEED_REQ'] if not j else ['INV_REQ','PRE_REQ','MAIN_REQ']):
        res(m+40+k,y,61+3*k,n,G)
port(2401,(39.5,75.3),f'LIMIT_CMD LIMIT_ECHO INV_PROOF {G}','Isolated command codec boundary to S04')
group='06  Isolated bus metering and overlimit'
# ISO7741 defaults high, so an unpowered master leaves CS_N deasserted.
ic('U2101','ISO7741DWR',DW,(29,83,-90),
   f'VCC1:{P}:s GND1:{G}:s INA:CS_N:i INB:SCLK:i INC:ADC_DI:i OUTD:ADC_DO:o EN1:{P}:i GND1:{G}:s GND2:{B}:s EN2:{H}:i IND:DOUT:i OUTC:DIN:o OUTB:CLK:o OUTA:SEL_N:o GND2:{B}:s VCC2:{H}:s',
   'Isolated SPI / ADC read','iso7741',5.2,2.7)
cap(2101,36,78);cap(2102,36,88,H,B)
ic('U2102','ISO7720FDWVR',DWV,(13,83,90),
   f'VCC1:{H}:s INA:BUS_OK:i INB:SUM_OK:i GND1:{B}:s GND2:{G}:s OUTB:I_OK:o OUTA:V_OK:o VCC2:{P}:s',
   'Fail-low isolated asynchronous stop','iso7720',4.95,2.7)
cap(2103,7.5,88,H,B);cap(2104,7.5,78);res(2105,19,77,'V_OK',G);res(2106,19,79,'I_OK',G)
reg(2110,49,89,'BUS_5V',H,B)
port(2101,(57.5,94,-90),'BUS_5V BUS_RET','S05 isolated metering 5 V',('BUS_5V',B))
ic('U2103','MCP3204-BI/SL',SO+'SOIC-14_3.9x8.7mm_P1.27mm',(30,97,90),
   f'CH0:V_BUS:i CH1:I_SRC:i CH2:I_LOAD:i CH3:I_AUX:i NC:-:p NC:-:p DGND:{B}:s CS_N:SEL_N:i DIN:DIN:i DOUT:DOUT:t CLK:CLK:i AGND:{B}:s VREF:{H}:s VDD:{H}:s',
   '12-bit readback, sequential channels','https://ww1.microchip.com/downloads/en/DeviceDoc/21298e.pdf',4.55)
cap(2112,26,91.5,H,B);cap(2113,30,91.5,H,B,'1u');res(2113,34,91.5,'DOUT',B,'100k')
for k,(x,name,label) in enumerate([(19,'SUM','I_SRC'),(36,'LOAD','I_LOAD'),(47,'AUX','I_AUX')]):
    n=2120+k
    ic('U'+str(n),'INA241A3DGKR',DGK,(x,103.5,90),
       f'IN-:{name}_KN:i GND:{B}:s REF2:{B}:i NC:{B}:p OUT:{label}:o VS:{H}:s REF1:{H}:i IN+:{name}_KP:i',
       'Kelvin gain 50 '+name,'ina241a',3.4)
    cap(n,x+1.5,99,H,B) if not k else cap(n,x+4,103.5,H,B,rot=90)
    port(n,(x,109.7),name+'_KN '+name+'_KP','Adjacent Kelvin pair for '+name)
# Two physically distinct BUS48 taps. Keep brake outside the MCU and independent of SPI.
port(2104,(9,109.7),'BUS_S BUS_T','Independent fused telemetry and comparator taps')
for j,net in enumerate(['V_BUS','V_CMP']):
    x=10.9-j*4.2
    precision(2150+j*3,x,106,'BUS_S' if not j else 'BUS_T','DIV_'+str(j),'95k3')
    precision(2151+j*3,x,103,'DIV_'+str(j),net,'95k3')
    precision(2152+j*3,x,100,net,B,'10k')
cap(2150,14.7,99.5,'V_BUS',B,'1n')
ic('U2104','TLV3202AIDGKR',DGK,(13,94),
   f'OUT1:BUS_OK:o IN1-:V_CMP:i IN1+:V_CEIL:i GND:{B}:s IN2+:I_CEIL:i IN2-:I_SRC:i OUT2:SUM_OK:o VCC:{H}:s',
   'Head hardware limits, direct asynchronous clear','tlv3202',1.8)
cap(2151,13,90.5,H,B)
for i,(x,net,v) in enumerate([(6,'V_CEIL','29k4'),(20,'I_CEIL','48k7')]):
    precision(2160+2*i,x,92,H,net,v);precision(2161+2*i,x,95,net,B,'100k')
port(2105,(2,95,-90),'BUS_OK SUM_OK BUS_RET','Parallel fast inhibits to dedicated S01 brake hardware')
for i,(x,y) in enumerate([(3,3),(57,3),(3,109),(57,109)]):
    add('H'+str(2201+i),'M2 clearance','PCB feature','local:Hole_2p4',(x,y),[],'2.6 mm mounting exclusion',height=0)
def dump():
    write('Parts.csv','Reference MPN Value Footprint Role X_mm Y_mm Deg Max_height_mm Qty Instrument Compact Expansion USD_each Basis Datasheet Status KiCad_u KiCad_v KiCad_deg',
          ((p.ref,p.mpn,p.value,p.land,p.role,round(60-p.x,4),p.y,(p.rot+180)%360,p.height,0 if p.dnp or p.mpn=='PCB feature' else 1,
            *(['DNP' if p.dnp else 'PCB' if p.mpn=='PCB feature' else 'FIT']*3),
            p.price,'engineering estimate / no quote',p.url,'HOLD',p.x,p.y,p.rot) for p in parts.values()))
    write('Pins.csv','reference pin function net electrical_type',((p.ref,i,*q) for p in parts.values() for i,q in enumerate(p.pins,1)))
    write(ARCH/'Ports.csv','reference pin signal X_mm Y_mm exit domain purpose status',
          ((p.ref,i,q[1],round(60-p.x-(1.8 if p.rot==0 else 0)*(i-(len(p.pins)+1)/2),3),
            round(p.y+(1.8 if p.rot else 0)*(i-(len(p.pins)+1)/2),3),
            '+Z' if p.ref=='J2201' else '+X' if p.x<3 else '-X' if p.x>57 else '-Y' if p.y<10 else '+Y' if p.y>100 else 'internal to roof',
            (p.pins[-1][1] if p.y<10 else B if p.y>85 else G),p.role,'R0 HOLD')
            for p in parts.values() if p.ref[0]=='J' for i,q in enumerate(p.pins,1)))
if __name__=='__main__':
    dump()
    from collections import Counter
    print(len(parts), [(n,v) for n,v in Counter(n for p in parts.values() for f,n,t in p.pins).items() if v==1])
