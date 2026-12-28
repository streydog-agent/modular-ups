"""Map the fitted S4 and R1 experiments onto one identical source.

The cost walk provided real housing leads. S4 supersedes its earlier starter
rows. An RFQ rectangle is a maximum requirement, never evidence of a device.
This module and its sources can be reviewed without importing FreeCAD.
"""
import csv
from hashlib import sha256
from dataclasses import dataclass
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
MECH=ROOT/'mechanical'
EC=ROOT/'electronics'
DIST=EC/'distribution'
SS=DIST/'SharedStation'
REPORT=MECH/'reports'
TAP=ROOT/'verification/tap'
WALK=ROOT/'verification/cost/redesign'
PLAN=MECH/'parts/source/Allocation.csv'
# Historical S4/R1 occupancy. A later schematic has no matching physical
# placements. Never place a new reference at a retired part's coordinates.
FIXTURE=MECH/'fixtures'/'station'
DIGEST={
    'Parts': '777ca2235e7b786cd035f9dd0eb0bc12c87881ea4958c1dd3aaef56b926e1049',
    'Population': 'cbd8c647dc5d0de5c9d8c1605aedfbf2f11cdd80017fac69d2e775759e8ff9ff',
    'Pins': '83867ac868a2e5ab7dca5ca1cbaf8bb51663afd1a9c008457853f1fb47508d23',
    'Envelopes': 'bc6eacf243d9081aa28ed897c7f9ed8d93e396f0557de10faf0e859276230467',
}


def historical(name):
    path=FIXTURE/(name+'.csv')
    assert sha256(path.read_bytes()).hexdigest()==DIGEST[name],path
    return records(path)


def records(path):
    with open(path,encoding='utf-8') as f:
        return list(csv.DictReader(f))


@dataclass(frozen=True)
class Site:
    ref:str
    origin:str
    purpose:str
    style:str
    host:str
    whd:tuple
    maker:str
    basis:str

    @property
    def area(self):
        return self.whd[0]*self.whd[1]


# Pitch, land and body allowances including assembly height. S4 XY follows
# verification/tap/Area.csv verbatim. Heights include the solder stack.
HEIGHT={'0603':1.05,'0805':1.55,'1206':1.8,'1210':2.85,'2512':1.8,
        '2512-4T':1.3,'SMB':2.80,'SMC':2.90,'SOIC-16-WB':3.0,
        'SON-8':1.25,'SOT-23-3':1.6,'SOT-23-6':1.6,'SOT-23-8':1.6,
        'SSOP-8':1.5,'TDSON-8':1.35,'TSOT-23-6':1.45,'TSSOP-14':1.45,
        'VQFN-24+EP':1.25,'VSON-8+EP':1.25,'WSON-12+EP':1.25}
FAMILIES=('Front','Tee','Station','Raw','Cooling','Disconnect','JawP','JawN',
          'SourceZero','Control','Power')
AX=('R90201','R90202','C90221','C90197','U90170','D90012','C90229')+tuple(
    'R'+str(i) for i in range(90331,90339))
EXTERNAL={
    'K8101':'K8101','K90008':'K90008','K402':'K402','R401':'R401',
    'Q401':'Q401','Q402':'Q402','K401':'K401','R414':'R414',
    'K501':'MECH_Interfaces008 MECH_Interfaces009',
    'F501':'FS_F501_Link','FC501':'FS_FH501_Carrier','FH501':'FS_FH501_Socket',
    'F1101':'FS_F1101_Link','FC1101':'FS_FH1101_Carrier','FH1101':'FS_FH1101_Socket',
    'U90142':'U90142','K90007':'CR_K90007','R90169':'CR_Bleed','Fan':'MECH_Fan',
    'Q90007':'Q90007','Q90008':'Q90008','Q90009':'Q90009','Q90010':'Q90010',
    'D90008':'D90008','D90009':'D90009','R8400':'MECH_Boards','R502':'MECH_Boards001',
    'W9601':'W9601','J9671':'JA_Start1 JA_Start2','J9680':'J9680',
    'J9672':'JA_PX1 JA_PX2 JA_PX3 JA_PX4','U90146':'MECH_Fan004 MECH_Fan005',
}
for n in range(1,7):
    EXTERNAL['X960'+str(n)]='X960'+str(n)
for r in AX:
    EXTERNAL[r]='AX_'+r
for r in ('F9671','F9673','K301','K302','K90009','K90010','K90013','K90014','K90015',
          'RT1401','RT1402','RT1403','RT1404','RT1405','RD7801','RD7802','S90015'):
    EXTERNAL[r]=r
for i in range(1,6):
    EXTERNAL['S967'+str(i)]='JA_S967'+str(i)+'Body'
# Separate physical fuse landings on the trunk takeoffs.
for r in ('F90009','F90010','F90011','F1401','F9601','F9602','F9603'):
    EXTERNAL[r]=r

BODY={
    'U90142':(15,10,5),'Q401':(11,5.5,22),'Q402':(11,5.5,22),'R401':(20,12,6),
    'K401':(20,10,12),'K402':(17.5,30.7,25.7),'K8101':(35,28,30),
    'K90008':(35,28,30),'K501':(35,28,30),'R414':(26,16.5,5.7),
    'X9601':(7,6,2),'X9602':(7,6,2),'X9603':(7,6,2),
    'X9604':(7,6,2),'X9605':(7,6,2),'X9606':(7,6,2),
    'K301':(20,10,12),'K302':(20,10,12),'K90015':(20,10,12),
    'S90015':(14,7,16),'K90009':(20,10,12),'K90010':(20,10,12),
    'K90013':(17,9,13),'K90014':(17,9,13),
    'RD7801':(16,12,5.25),'RD7802':(16,12,5.25)}
for r in EXTERNAL:
    if r.startswith('RT14'):
        BODY[r]=(6,5,4)
    if r.startswith(('F90','F96','F14')):
        BODY[r]=(8.5,4.5,3.5)

# Most candidates need more space than their nominal ceramic, plastic or
# silicon. Screen metal leads and a solder landing as well as the body.
TRIAL={
    '0603':(2.5,1.5,1.05),'0805':(3.2,2,1.55),'1206':(4.5,2.5,1.8),
    '1210':(4.5,3.6,2.85),'2512':(8.5,4.5,1.8),'SOT-23':(4.2,4,1.65),
    'TSSOP14':(7.5,6,1.5),'VSSOP8':(5.5,4.5,1.5),'VQFN24':(6,6,1.3),
    'MSOP16':(7.5,6.5,1.5),'SC-70':(3.5,3,1.35),'DWZ':(13.2,7.5,3.0),
    'AMP':(5.5,4.5,1.55),'LOGIC':(7.5,6,1.7),'ZERO':(11,11,2.5),
    'SEQUENCE':(11,11,2.5),'ISENSE':(13,11.5,3.0),'EXT':(8,7,2),
    'TVS':(9.5,7,3.0),'TVSgate':(5.5,3.5,2.8),'DC_DRV':(7,6,2.8),
    'LED_DRIVE':(5.5,4.5,1.7),'PASS':(7,6,2),'P2_PROOF':(12,8,2.5),
    'JAW_ADC':(8,8,2),'RESERVE':(10,5,1.6)}
# These identifiers include both dimensional checks and RFQ ceilings.
EXACT={
    'U401':'VQFN24','U90134':'MSOP16','U90163':'TSSOP14','U90167':'TSSOP14',
    'U90180':'TSSOP14','U90181':'TSSOP14','U90182':'TSSOP14','U8200':'TSSOP14',
    'U8200R':'SOT-23','U90116':'VSSOP8','U90122':'VSSOP8','U307':'VSSOP8',
    'R581':'2512','C8200R':'0805','R90203':'2512',
    'U90098':'SEQUENCE','U90108':'SEQUENCE','U90117':'SEQUENCE','U90123':'SEQUENCE',
    'U90139':'ISENSE','U90142':'ISENSE','U90140':'ISENSE','U90141':'ISENSE',
    'X9650':'DWZ','X9652':'DWZ','R309':'2512','R310':'2512',
}
DRIVE={'Cb':'0603','Cdiv':'1210','Cin':'0805','Dgs':'TVSgate','Permit':'LOGIC',
       'Rdown':'0603','Rgate':'0603','Rgs':'0603','Rmode':'0603'}


def package(ref,r):
    if ref.endswith('.PU'):
        assert r['mpn'].startswith('CRCW0603')
        return '0603'
    if ref in EXACT:
        return EXACT[ref]
    if ref.startswith(('X9650.','X9652.')):
        return DRIVE[ref.split('.')[1]]
    if r['rate'] in TRIAL:
        return r['rate']
    if ref[0]=='C':
        return ('1210' if r['mpn'].startswith('GRM32') else '0603' if
                r['mpn'].startswith('GRM188') else '0805')
    if ref[0]=='R':
        return '0603'
    return {'Q':'SC-70','U':'SOT-23'}[ref[0]]


def catalog():
    # A location is a seat, including a held-open solder option. Raw S4
    # inputs and the P2-side strip must stay separated on both faces.
    result={}
    def append(key,*properties):
        assert key not in result,key
        result[key]=Site(key,*properties)
    tap={r['Ref']:r for r in historical('Parts')}
    assignments={ref:r['group'] for r in records(TAP/'Placement.csv')
                 if not r['group'].startswith('Head') for ref in r['refs'].split()}
    area={r['package']:(float(r['x_mm']),float(r['y_mm'])) for
          r in records(TAP/'Area.csv') if r['scope']=='Station'}
    assert tap.keys()==assignments.keys()
    live={r['Ref'] for r in records(SS/'Parts.csv')}
    print('Historical S4/R1 d6ce2fb only. Current station unplaced:',len(live-assignments.keys()),
          'retired:',len(assignments.keys()-live),'HOLD. See verification/distributed/fit/',flush=True)
    for ref,r in tap.items():
        style=r['Package']
        host=assignments[ref]
        where=EXTERNAL.get(ref)
        whd=BODY.get(ref,()) if where else (*area[style],HEIGHT[style])
        state='DNP copper only' if r['Units_per_station']=='0' else 'S4 trial'
        append(ref,'SharedStation.'+ref,r['Role'],style,'Mounted' if where else host,
               whd,r['Candidate_MPN'],state)
    sizes=records(MECH/'reports/Components.csv')
    seen={(r['board'],r['ref']) for r in sizes}
    for r in records(WALK/'Kit.csv'):
        a,ref=r['site'].split('.',1)
        if a not in FAMILIES+('Mounted','SharedStation'):
            continue
        if a=='SharedStation' and not ref.startswith(('F960','X96','W960')):
            continue # S4, not the third-iteration starter rows
        if (a,ref) in seen and ref!='U8200':
            continue
        n=int(r['units'])//3
        assert 3*n==float(r['units']) and n>=1,ref
        if ref in EXTERNAL:
            style='Carrier'
            whd=BODY.get(ref,())
            host='Mounted'
        else:
            style=package(ref,r)
            whd=TRIAL[style]
            host=a
        for i in range(n):
            key=ref if n==1 else ref+'.'+str(i+1)
            append(key,r['site'],r['function'],style,host,whd,r['mpn'] or 'OPEN',
                   'Package trial' if r['mpn'] else 'RFQ ceiling')
    # Include physical crossings and associated reserve as well as the two
    # conversion chains. No private electronics hidden in the battery clamp.
    append('X9621.N','SharedStation.X9621','Second jaw conversion chain',
           'JAW_ADC','JawN',TRIAL['JAW_ADC'],'OPEN','RFQ ceiling')
    for i in ('P','N'):
        for label,style in (('Isolation','ISENSE'),('Margin','RESERVE')):
            append('X9621.'+label+i,'SharedStation.X9621',label+' '+i,style,'Jaw'+i,
                   TRIAL[style],'OPEN','RFQ ceiling')
    append('U90146.logic','Cooling.U90146','Independent flow window and trip',
           'LOGIC','Cooling',TRIAL['LOGIC'],'OPEN','RFQ ceiling')
    # Two local passive nets lack a separate cost row. The other four
    # map to Rdown and Rgs at the two external floating driver channels.
    for ref in ('R96511','R96521'):
        append(ref,'SharedStation.'+ref,'Local positive cutoff bias',
               '0603','Disconnect',TRIAL['0603'],'OPEN','RFQ ceiling')
    for ref in ('R96510','R96520','R96512','R96522'):
        assert ref not in result
    assert len(tap)==169 and sum(not (ref in EXTERNAL) for ref in tap)==159
    assert abs(sum(result[r].area for r in tap if r not in EXTERNAL)-1976.15)<1e-6
    return result
