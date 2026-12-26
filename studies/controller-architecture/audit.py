#!/usr/bin/python3
"""R0 architecture reconciliation and interval probes. Values here grant no operating permission."""
from pathlib import Path
import csv,math,hashlib,itertools
D=Path(__file__).resolve().parent;R=D.parents[1];C=R/'consolidation/controller';L=R/'l32/electrical'
def read(path):
    with path.open() as f:return list(csv.DictReader(f))
def put(name,header,data):
    with (D/name).open('w') as file:
        writer=csv.writer(file,lineterminator='\n');writer.writerow(header.split());writer.writerows(data)
assembly={
'H03':('Dock','J106, both latch groups, seat and isolated P1/P2 temperature cutouts','#10 #23 #63'),
'S01':('Distribution','External copper, interrupting devices, shunts and residual checks','#8 #9 #23'),
'S02':('Supervisor','U2202 with CAN FD, isolated telemetry, authority, roster and scheduling','#17 #50 #52 #72'),
'S03':('OMIT','No accessory feeds, sockets, switches or return network','#19'),
'S04':('Inverter interface','Shrouded DC, precharge, mirror proof, J404 codec and dedicated J405 supply','#13 #23'),
'S05':('Bias','Externally powered cold diagnostic input, regulated run feed, protected retained outputs','#14 #23'),
'S06':('Safety','Coded loop challenges, redundant inhibit and contact proofs','#16 #23'),
'S07':('Safety','Supervisor interlocks plus external de-energize-to-trip channels','#16 #23'),
'S08':('External appliance','Independent 120 V inverter, line monitor, two series AC contactors with mirrors','#13'),
'S09':('Bank','Six protected cans, restraint, monitor and custody interlocks','#9 #23 #63'),
'S10':('Cold link','Compact requires locked insulating blank, profile, code and stopped-state proof','#9 #13 #23'),
'S11':('Pod','Expansion only, guarded two-pole disconnect and 14 separately fused cans','#9 #23 #34'),
'S18':('ClockHead ECO','Front-entry reference transmitter, separate floating sidecar and matching tail','#53 #23')}
specific={
'H03.R1201':'Supervisor.R1201 only','H03.TP1201':'Supervisor.J2209 pads 2,3,4',
'H03.U1201':'External latch challenge -> J2601.7 LOCK_OK','H03.U1202':'Independent pole trips -> J2601.6 HOT_OK',
'S01.U2101':'Supervisor.U2120 and U2104 channel 2 / separate power trip required',
'S01.U2102':'Field.U5010-U5012 and Q5010 / R5016 open / pulse and cutoff proof missing',
'S01.U2104':'Supervisor.U2104 channel 1 + U2103.CH0 / open sense detection external',
'S01.U2105':'Supervisor.U2121 and U2103.CH2 / dedicated independent load trip missing',
'S01.U2107':'Field.F2401 and K2401 / independent interruption and INV_I missing',
'S02.U2201':'Supervisor.U2201 isolated CAN FD','S02.U2202':'Supervisor.U2202 and U3101/U3201',
'S02.U2203':'Supervisor.U2202 voltage loop / ADC U2103 / isolated SPI U2101',
'S02.U2205':'Supervisor.J2401 -> external encoded request and independently measured echo',
'S04.U2401':'Field.J5005 test points / independent differential and precharge proof required',
'S04.U2403':'Field.J5015 -> independent 10-pair codec missing',
'S04.U2404':'Supervisor.J3112 -> independent sequencer and cut driver required',
'S05.U2501':'Field.R2501 and Supervisor.U2122 / limiter and feed interlock required',
'S06.U2601':'Field.U5100-U5103 floating DOCK','S06.U2602':'Field.U5120-U5123 floating HEALTH',
'S06.U2603':'Field.K5100/K5120 contact stimuli / proof sequencer missing',
'S06.U2605':'Supervisor.U3101-U3118 and U3201-U3218 / external field proofs',
'S06.U2606':'Supervisor.U3109 U3209 U3110 U3210 / actuator links open',
'S06.U2607':'Supervisor.U2607 / R2627 open','S06.U2608':'Supervisor.U2608 / R2628 open',
'S07.U3101':'Supervisor.U3106 U3107 U3118','S07.U3102':'Supervisor.U3206 U3207 U3218',
'S07.U3103':'Supervisor.U3108','S07.U3104':'Supervisor.U3208',
'S07.U3105':'Supervisor.U3109 / Field.U5301 / K2101 driver missing',
'S07.U3106':'Supervisor.U3209 / Field.U5311 / K2401 driver missing',
'S07.U3107':'Supervisor.J3101.5 EDM_A / external mirrored pole proof',
'S07.U3108':'Supervisor.J3102.5 EDM_B / external mirrored pole proof',
'S07.U3109':'Field.U5300','S07.U3110':'Field.U5310',
'S09.U2103':'Supervisor.U3113 only requests release / Field.J5006 independent dump monitor needed',
'S18.U3804':'Supervisor.U2203 U2206 U2207 -> J2205','S18.U3803':'Field.J5019 -> external limiter and OC test',
'S18.R3802':'Field.J5019 external limiter pull-up','S18.TP3801':'Field.J5019 protected side and proof'}
def architecture():
    pins=read(L/'intended_nets.csv');pop=read(L/'population.csv');out=[]
    ext={p['Ref'] for p in read(C/'boundaries/Components.csv')}
    clock={p['Reference'] for p in read(R/'consolidation/head/parts.csv')}
    for r in pop:
        sh,ref=r['Sheet'],r['Ref'];key=sh+'.'+ref
        if sh not in assembly:continue
        item,route,owner=assembly[sh]
        if ref in ext:route='Field.'+ref
        if sh=='S18' and ref in clock:route='ClockHead.'+ref
        if sh=='S18' and ref in ('J1803','R1803'):route='Coded tail / independent clock termination'
        if sh=='S09' and ref.startswith('U211'):route='Field.K'+ref[1:]+' / independent voltage and mirror verification missing'
        if sh=='S07' and ref.startswith('R31'):route='Supervisor stop pull-down network / legacy 47k retired'
        if key in specific:route=specific[key]
        if sh=='S03' or key in ['S01.U2106','S02.U2204']:item,route='OMIT','No accessory circuit'
        compact='OMIT' if item=='OMIT' or sh=='S11' or r['Schematic']=='omit' else 'study'
        if key in ['S01.J406','S10.S3501']:compact='insulating blank and proof'
        out.append((key,r['Value'],item,route,compact,'OMIT' if item=='OMIT' else r['Upgrade'],owner,'HOLD'))
    assert len({p[0] for p in out})==len(out)
    assert {p['Sheet']+'.'+p['Ref'] for p in pins if p['Sheet'] in assembly}=={p[0] for p in out}
    put('Allocation.csv','L32_id Legacy_function Partition R0_disposition Compact Expansion Owner Status',out)
    transfer={'CANH':'Supervisor.J2209.2','CANL':'Supervisor.J2209.3','RUN_A_P':'Supervisor.J2607.3','RUN_A_N':'Supervisor.J2607.2',
        'RUN_B_P':'Supervisor.J2608.3','RUN_B_N':'Supervisor.J2608.2','HEALTH_F_A':'S1202.B2 <- S1201.B1 <- Field.J5121.1',
        'HEALTH_R':'Field.J5121.2','DOCK_F_A':'S1202.A2 <- S1201.A1 <- Field.J5101.1','DOCK_R':'Field.J5101.2',
        'SRC_SUM':'Field.J5001.1','BUS_RET':'Field.J5001.2','AUX12':'Field.J5017.1','AUX_R':'Field.J5017.2','NC':'no contact'}
    conns=[]
    for q in pins:
        if q['Ref'] not in ['J106','J401','J402','J403','J404','J405','J406']:continue
        ref,n,net=q['Ref'],q['Pin'],q['Net']
        dest=transfer[net] if ref=='J106' else 'Field.'+ref+'.'+n if ref in ext else 'S04 qualified isolated remote interface pending'
        conns.append([ref,n,q['Function'],net,dest,'expansion only' if ref=='J406' else 'shared','HOLD'])
    assert len([x for x in conns if x[0]=='J106'])==16 and len([x for x in conns if x[0]=='J404'])==24
    put('Mating.csv','Ref Pin Function Net Destination Variant Status',conns)
    leads=read(D/'Ports.csv');board={(r['reference'],r['pin']):r['net'] for r in read(C/'Pins.csv') if r['reference'].startswith('J')}
    assert board=={(r['reference'],r['pin']):r['signal']for r in leads}
    for q in read(C/'boundaries/Nodes.csv'):
        if q['Ref'] in {'J2120','J2121','J2122','J2104','J2105'}:assert board[q['Ref'],q['Pin']]==q['Net']
    src=['engineering/BASELINE.md','engineering/GATES.md','consolidation/System.md','consolidation/Release.md','l32/electrical/intended_nets.csv','l32/electrical/population.csv','l32/electrical/can_v4.csv','l32/mechanical/source/head.py','consolidation/head/FrontPads.csv','consolidation/head/ClockHead.kicad_pcb','references/Battery_Module_Design_RevD.md']
    put('Inputs.csv','Repository_path SHA256 Status',[(name,hashlib.sha256((R/name).read_bytes()).hexdigest(),'read-only inherited study')for name in src])
    print(len(out),'functional allocations,',len(conns),'mating pins,',len(board),'internal wire and probe lands')
def analog():
    def range_ratio(r,sign):return r*(1+sign*.001)/(1-sign*.001)
    rows=[]
    for sign in [-1,0,1]:
        rail=3.3*(1+sign*.015)
        bus=(rail/(1+range_ratio(.294,-sign))+sign*.005)*(1+range_ratio(19.06,sign))
        current=(rail*(1/(1+range_ratio(.487,-sign))-.5)+sign*.007)/(.01*(1-sign*.01)*(1-sign*.005))
        brake=(2.5*(1+sign*.001)+sign*.005)*(1+range_ratio(19.29,sign))
        rows.append([sign,rail,bus,current,52.5*current,brake,52.5**2/.75,52.5**2/220,'HOLD'])
    put('Thresholds.csv','corner Vrail_V Vhard_V Ihard_A Apparent_W_at_52p5 Vbrake_V Brake_W_at_52p5 Dump_W_at_52p5 status',rows)
    cases=[]
    for name,r,code,l,h in [('DOCK',68.1,3320,221,182),('HEALTH',34,2200,143,113)]:
        for situation,Rcode in [('nominal',code),('swap',5520-code),('open',1e12),('short',.01),('challenge',code)]:
            for temp,trim in itertools.product([20,25,30],[-.06,0,.06]):
                stim=1+r/(270 if name=='DOCK' else 137) if situation=='challenge' else 1
                amps=.0677/r*(1+.0033*(temp-25))*(1+trim)*stim
                v=min(6.,amps/(1/Rcode+1/2e6))
                lower=1000/(100+l);upper=1000/(100+h)
                cases.append([name,situation,temp,trim,v,lower,upper,lower<v<upper,'HOLD'])
    put('Codes.csv','Loop Case Temp_C Current_offset Voltage_V Low_V High_V Valid_ideal Release',cases)
    assert not any(row[-2] for row in cases if row[1]!='nominal')
    cost=read(C/'Parts.csv');fitted=[q for q in cost if q['Compact']=='FIT']
    assert len(fitted)==191
    print('Supervisor fitted estimate USD',round(sum(float(q['USD_each']) for q in fitted),2))
    print('Endpoint refusals including stress corners',sum(not row[-2] for row in cases if row[1]=='nominal'))
if __name__=='__main__':architecture();analog()
