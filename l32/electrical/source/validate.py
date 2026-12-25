"""Cross-check exported L3.2 pin identities. Additional logic models do not operate hardware."""
import csv,os
from pathlib import Path
import xml.etree.ElementTree as ET
from itertools import product
os.chdir(Path(__file__).resolve().parents[1])
def table(name,fields,vals):
    with open('verification/'+name+'.csv','w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(fields.split('|'));w.writerows(vals)
def rows(name):
    with open(name+'.csv') as f:return list(csv.DictReader(f))
positions=rows('fixtures/connector_schedule')
assert len([p for p in positions if p['Sheet']=='S04'])==33
assert len([p for p in positions if p['Reference']=='J406'])==8
design=rows('population')
report=[]
for root,n in [('Battery_L32',6),('Upgrade_L32',20),('Instrument_L32',0)]:
    tree=ET.parse('verification/net_'+root+'.xml')
    parts={c.get('ref'):c for c in tree.findall('components/comp')}
    nets={(q.get('ref'),q.get('pin')):a.get('name').split('/')[-1] for a in tree.findall('nets/net') for q in a.findall('node')}
    omitted={r for r,c in parts.items() if c.find("property[@name='dnp']") is not None}
    def pin(ref,number,want):
        val=nets[ref,str(number)]
        assert val==want,(root,ref,number,val,want)
    def seq(ref,names):
        for j,t in enumerate(names.split(),1):pin(ref,j,t)
    assert {'JP3401','S3401','K8104','F8101','U8105','U8106','U2106','U2204','JP401','JP601','JP602'}<=omitted
    assert all(r['Ref'] in omitted for r in design if r['Sheet']=='S03')
    assert parts['U3201'].findtext('value')==('NTS-1700-148' if n==20 else 'NTS-450-148')
    assert sum(v.findtext('value')=='6800u / 80 V' and k not in omitted for k,v in parts.items())==n
    seq('S2601','TEST_A STOP_A TEST_B STOP_B')
    seq('U2607','HEAD_SAFE HEAD_RET HARD_A RACK_TRIP RUN_A_P RUN_A_N')
    seq('U2608','HEAD_SAFE HEAD_RET HARD_B RACK_TRIP RUN_B_P RUN_B_N')
    for i,k in enumerate('AB'):
        seq('U'+str(3101+i),f'TEST_{k} STOP_{k} RESET_REQ EDM_{k} LATCH_{k}')
        seq('U'+str(3103+i),f'RUN_PERMIT LATCH_{k} HEAD_SAFE HEAD_RET HARD_{k} POD_TRIP_OK KEY_RETURN')
        seq('U'+str(3109+i),f'HARD_{k} AC_GATE_{k} AC_SAFE_{k} HEAD_SAFE HEAD_RET AC_PERMIT_{k}_P AC_PERMIT_{k}_R')
        seq('U'+str(3204+i),f'AC_PERMIT_{k}_P AC_PERMIT_{k}_R MON_PLUS MON_RET')
        pin('U'+str(3204+i),11,'COIL_'+k)
        pin('K'+str(3211+i),5,'COIL_'+k)
    seq('U3105','LOAD_PERMIT HARD_A HEAD_SAFE HEAD_RET LOAD_CUT_A')
    seq('U3106','INV_CUT_OK HARD_B HEAD_SAFE HEAD_RET INV_CUT_B')
    pin('K2101',5,'LOAD_CUT_A');pin('K2401',3,'INV_CUT_B')
    seq('F8102','AUX12 TAP_F');seq('F8103','TAP_F CAN_F')
    seq('U8110','CAN_F AUX_R CAN_TAP');pin('U708',1,'CAN_TAP')
    seq('F2502','AUX12 HEAD_F');seq('F2503','HEAD_F CAN_HF')
    seq('U2507','CAN_HF AUX_R CAN_HEAD');pin('U2201',4,'CAN_HEAD')
    seq('F2504','HEAD_F MON_F');seq('U2506','MON_F AUX_R AUX_OK MON_PLUS MON_RET')
    seq('J405','MON_PLUS MON_RET');seq('J406','POD_DOCK_P POD_DOCK_N')
    seq('F3501','BUS48 POD_PLUS');seq('K3501','POD_PLUS POD_DOCK_P BUS_RET POD_DOCK_N POD_ARM')
    seq('F3601','POD_DOCK_P POD_BANK');pin('U3502',13,'BANK_VALID');pin('U2605',19,'BANK_VALID')
    seq('U603','FRESH_P FRESH_N ALT_P ALT_N PHASE_BAD')
    seq('U3401','K_P J_P V_P PORT_S_P');seq('U3402','K_N J_N V_N PORT_S_N')
    seq('JP3401','CLEAR_SINK FX_BLOCK');pin('U614',1,'FX_BLOCK')
    pin('U617',5,'FX_BLOCK');pin('U618',5,'FX_BLOCK');pin('U618',8,'AGND')
    for j,net in [(18,'PGND'),(46,'AGND'),(49,'PGND'),(45,'CMD_A'),(39,'EN_PWM'),(43,'AGND'),(44,'AGND'),(35,'CSB_PROT'),(36,'CSA_PROT')]:
        pin('U501',j,net)
    pin('U8106',3,'KEY_GRIP');pin('U8106',4,'KEY_DOCK')
    pin('U615',11,'BLEED_VALID');pin('U407',6,'BLEED_VALID');pin('U3303',5,'BLEED_VALID')
    pin('U1104',6,'HOT_SEAM');pin('U2605',16,'HEAD_HOT')
    # Independent review follow-up. Require useful endpoints after omission.
    def real(ref,no,net):
        assert ref not in omitted,(root,ref,net)
        pin(ref,no,net)
    seq('J406','POD_DOCK_P POD_DOCK_N POD_AUX POD_RET POD_A_P POD_A_R POD_B_P POD_B_R')
    assert len({nets['J406',str(i)] for i in range(1,9)})==8
    for j in range(5):
        assert [parts['R'+str(312+j*3+k)].findtext('value') for k in range(3)]==['950k','950k','100k']
    if n:
        for ref,no,net in [('U1104',14,'BLEED_VALID'),('U1104',15,'START_PROOF'),('U8112',9,'START_PROOF'),('U615',18,'START_PROOF'),('U8109',12,'START_PROOF'),('U3501',11,'DOCK_DEAD'),('U3502',17,'HEAD_DEAD'),('U3502',18,'DOCK_DEAD'),('U3502',19,'SEAT_OK'),('U3502',20,'MON_PGOOD'),('U3502',21,'POD_STATE_OK'),('U3502',22,'POD_TRIP_OK'),('U3502',23,'KEY_RETURN'),('U3502',24,'FEED_OPEN'),('U3502',25,'FEED_VALID'),('U2103',13,'POD_STATE_OK'),('U2103',14,'POD_TRIP_OK'),('U2108',9,'POD_DEAD'),('U2108',11,'ALL_HEAD_DEAD'),('U2108',12,'FEED_OPEN'),('Y3302',1,'KEY_TOKEN'),('S3303',2,'KEY_RETURN'),('U2605',22,'KEY_RETURN'),('U2605',23,'POD_TRIP_OK'),('U2605',24,'FEED_VALID'),('U2509',9,'FEED_OPEN'),('U2511',8,'FEED_EN'),('U2511',9,'FEED_VALID'),('U3503',13,'POD_DEAD'),('U3504',10,'POD_TRIP_OK')]:
            real(ref,no,net)
        seq('K2501','RUN_F RUN_CUT FEED_EN FEED_FB')
        seq('F2505','AUX12 POD_F')
        seq('U2510','POD_F AUX_R AUX_OK POD_OK UPGRADE_ID POD_AUX POD_RET POD_PWR')
        for j in range(1,7):
            for ref,no in [('U2109',j),('TP2104',j),('C'+str(2100+j),1),('R'+str(2110+j),1)]:
                real(ref,no,'BANK_'+str(j))
        for j in range(2):
            real('U'+str(3206+j),4,'AC_K_FB'+str(j+1)+'_P')
        if n==20:
            for j in range(1,15):
                for ref,no in [('U3605',j+6),('TP3602',j+1),('C'+str(3600+j),1),('R'+str(3610+j),1)]:
                    real(ref,no,'POD_C_'+str(j))
                for ref,no in [('U3602',j+11),('U3604',j+12),('U'+str(3610+j),4)]:real(ref,no,'POD_FB_'+str(j))
            for rx,tx,suffix in [('U3503','U3603','A'),('U3504','U3604','B')]:
                for part in (rx,tx):seq(part,'POD_'+suffix+'_P POD_'+suffix+'_R')
                real(tx,3,'POD_AUX');real(tx,4,'POD_RET')
            real('U3605',6,'POD_ZERO');real('U3603',7,'POD_ZERO')
            assert not any(r['Sheet']=='S11' and r['Net'] in ('MON_PLUS','MON_RET') for r in rows('intended_nets'))
    else:
        seq('R8927','ALT_P PGND');seq('R8928','ALT_N PGND');seq('R8929','PHASE_BAD V3V3')
        assert not omitted.intersection({'R8927','R8928','R8929'})
    report.append([root,len(parts),len(omitted),len(nets),n,n*6.8,parts['U3201'].findtext('value') if n else 'absent','PASS'])
table('interfaces','KiCad project|References|DNP|Pins|Bank elements|Nominal mF|Inverter candidate|Topology checks',report)
checks=[]
for a,b,request,bias,bad_a,bad_b in product((0,1),repeat=6):
    # Allow a single stuck final channel. Common STOP_N is assumed permissive.
    if bad_a and bad_b:continue
    ha=bool(bias and (bad_a or (a and request)))
    hb=bool(bias and (bad_b or (b and request)))
    if not a and not b:assert not (ha and hb)
    checks.append([a,b,request,bias,bad_a,bad_b,int(ha),int(hb),int(ha and hb)])
table('stop_logic','A contact closed|B contact closed|Shared permissive|Bias valid|A stuck high|B stuck high|Lane A|Lane B|Both asserted',checks)
# Small-signal differential resistances referred to a single equipotential post.
# V measurement includes a 480k approximate input load to a stiff reference.
def par(x,y):return x*y/(x+y)
studies=[]
for bridge in [float('inf'),14610,20000,25320]:
    shunt=par(bridge,2e6) if bridge<1e9 else 2e6
    v=par(20000,480000)
    for fault in ('healthy','K open','J open'):
        k=par(9980,shunt+9980) if fault=='healthy' else 9980+(shunt if fault=='K open' else 0)
        j=par(9980,shunt+9980) if fault=='healthy' else 9980+(shunt if fault=='J open' else 0)
        b=(par(19960,shunt) if fault=='healthy' else shunt)*.01
        old=145<=b<=250
        alt=26000<k+v<33000 and 8000<j<12000
        assert not (fault!='healthy' and old and alt)
        studies.append([bridge,fault,round(b,3),int(old),round(k+v,2),round(j,2),int(alt)])
table('continuity_screen','K-J bridge ohm|Condition|Linearized B mV|B in band|K-V ohm|J-force ohm|Both trial windows',studies)
# One application owner and hold reason for every unqualified or omitted part.
def owner(s):
    if s in ('H01','H02','H03','H04'):return 'Interconnect','Terminal, clearance, contact ratings and drawing','A04 A05 A12'
    if s in ('M02P','M02N','M03','M10','FX01'):return 'Metrology','Pin and layout review, proof and fixture exclusion','A10'
    if s in ('M04','M05','M11'):return 'Power electronics','Stress, dynamic response, pin and loop verification','A09 A10'
    if s in ('S01','S09','S10','S11'):return 'Distribution','Fault path, leakage, isolation, energy and fit','A08 A09'
    if s in ('S04','S08'):return 'AC integration','Capacity, trip timing, wiring and isolation','A06'
    if s in ('S03',):return 'Systems','Accessory deferred','A01'
    return 'Safety and controls','Fail-safe implementation, thresholds, power and timing','A07 A08 A10'
table('assignment','Sheet|Ref|Value|Lead|Open review|Actions|Orderable',([r['Sheet'],r['Ref'],r['Value'],*owner(r['Sheet']),'NO'] for r in design))
print(report)
print('Topology cross-check complete.',len(checks),'abstract stop cases and',len(studies),'ideal K/J screens.')

# Constant-R floor only. Housekeeping, unspecified bias, actual capacitor
# currents, diodes, tolerance and current-source loading need independent bounds.
from math import log
loads=[]
for count in (1,3,14,16):
    for profile,cans,headers in [('Compact',6,1),('Upgrade',20,2)]:
        for stuck in (0,1,2):
            div=(2*count+2)/2e6
            backup=headers/1e6+cans/1e7
            total=div+backup+stuck/22000
            v=32/(1+22.22*total)
            mA=v*total*1000
            residual=(32-v)*1000
            loads.append([profile,count,stuck,round(v*div*1000,6),round(v*backup*1000,6),round(mA,6),round(1-mA,6),round(residual,4),'DENY' if stuck or mA>1 or residual>78.01 else 'PARTIAL ONLY'])
            assert not stuck or mA>1
table('divider_budget','Variant|Stations|Stuck 22k branches|Divider mA|Permanent bleed mA|Known mA|Remaining to 1 mA|Residual mV|Screen',loads)
settling=[]
for parasitic_pf in (10,20,50,100,1000):
    for bias_na in (.1,1,10):
        tau=95000*parasitic_pf*1e-6
        settling.append([parasitic_pf,bias_na,round(tau,4),round(tau*log(1000),3),round(95000*bias_na*1e-6*20,4)])
table('divider_settling','Total input pF|Bias nA|Tau us|0.1% step us|Rail error mV',settling)
# Requirement model for keyed cold arming. Occupied latch must preserve service
# separation until independent release. No clock or physical actuation modeled.
def cold(q,upgrade):
    okay=all(q[k] for k in ('key','seat','id','monitor','feed_open','head_zero','dock_zero','start_absent','bleed_open','leakage','capacitance'))
    if upgrade:
        return okay and not q['blank'] and all(q[k] for k in ('pod','diagnostic','state','trip','pod_zero'))
    return okay and q['blank'] and not any(q[k] for k in ('pod','diagnostic','state','trip'))
tests=[]
for upgrade in (False,True):
    q=dict.fromkeys(('key','seat','id','monitor','feed_open','head_zero','dock_zero','start_absent','bleed_open','leakage','capacitance'),True)
    q.update(blank=not upgrade,pod=upgrade,diagnostic=upgrade,state=upgrade,trip=upgrade)
    if upgrade:q['pod_zero']=True
    assert cold(q,upgrade)
    for k in q:
        fault=q.copy();fault[k]=not q[k]
        assert not cold(fault,upgrade)
        tests.append(['Upgrade' if upgrade else 'Compact',k,int(fault[k]),'DENY'])
table('cold_logic','Study|Flipped condition|Fault level|Expected cold entry',tests)
print(len(tests),'single input challenges and',len(loads),'divider budget cases.')
