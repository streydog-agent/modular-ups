"""H01-H08 review cuts and extended quantities. No order authorization."""
import math,csv
from pathlib import Path
D=Path(__file__).resolve().parent
R=D.parents[1]
W=R/'studies/source-wiring'
I=R/'consolidation/interfaces'
K=R/'compact-kit'
M=R/'consolidation/mechanical'
def rows(path):
    with open(path) as f:return list(csv.DictReader(f))
def out(name,fields,data):
    with open(D/(name+'.csv'),'w') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(fields.split()+['Status'])
        for row in data:
            assert len(row)==len(fields.split()),(name,row)
            writer.writerow(list(row)+['HOLD'])
def cut_data():
    # Actual station routes, with repeats handled only in the stock calculation.
    result=[]
    def cut(ref,net,wire,L,end1,end2,rad,void,proof,stock,unit='source',tol=.5):
        # Dimensional targets. The wire forming allowance is applied once.
        qty=round(L+end1+end2+void,3)
        result.append([ref,unit,net,wire,round(L,6),end1,end2,round(void,6),qty,tol,rad,stock,proof])
    for p in rows(M/'SignalPaths.csv'):
        L=float(p['swept_length_mm']);k=p['power_land']
        cut(k,p['net'],'30S',L,1.3,1.15 if k in ('J579','J580') else 1.3,1.8,(L+1.3+(1.15 if k in ('J579','J580') else 1.3))*.01,'M01 jacket and joint box','H05-30')
    for p in rows(M/'Links.csv'):
        cut('L'+p['reference'][1:],dict(J551='SW1',J552='PGND',J553='OUT_AN',J554='PGND')[p['reference']],
            'B32',float(p['centerline_mm']),0,0,1.35,0,'formed exit to Y100 incl land','H05-L'+p['reference'][1:],tol=.15)
    for p in rows(W/'Lengths.csv'):
        k=p['part'];L=float(p['axis_mm']);r=float(p['radius_mm'])
        if k.startswith('M'):
            cut(k,p['net'],'B50' if int(float(p['Cu_mm2']))==3 else 'B32',L,0,0,r,0,'finished neutral axis. blank development open','H05-'+k,tol=.15)
        elif k.startswith('W'):
            # SH-LF-02 must supply the full pigtail. First 4 mm inside existing M01 model.
            cut(k,p['net'],'30K',L,0,1.2,r,4+L*.01,'4 mm M01 + 1% dress. strip at tower only','SH-LF-02')
        else:
            cut(k,p['net'],'30S',L,1.2,0,1.8,0,'to RFQ boundary. second end and continuation open','H05-30')
    for p in rows(R/'consolidation/head/Leads.csv'):
        if not p['lead'].startswith('J3801'):continue
        cut(p['lead'],p['net'],'26C',float(p['jacket_mm']),2.4,0,4.5,0,
            'to stamped contact. insert-end allowance open','H03-26','head')
    for p in rows(R/'l32/mechanical/review/Packed_routing.csv')[:2]:
        sign=p['Pole'];L=float(p['Loom length including boot mm'])-(24 if sign=='P' else 7)
        # A single custom six-conductor article per pole. Longest breakout on each end.
        cut('LOOM-'+sign,'6 cores','HY6',L,0,0,25,0,'finished jacket between CAD shoulders only','H01-'+sign+'6',tol=1.5)
    return result

def stock():
    cuts=cut_data()
    out('Cuts','ID Repeat Net Section Axis_mm EndA_mm EndB_mm Extra_mm Target_mm Tolerance_mm R_axis_mm Stock_ID Basis',cuts)
    parts=[]
    amp='https://amphenol-industrial.com/wp-content/uploads/amphenol/floating-mate-connector-series-ic-27.pdf'
    clip='https://www.muellerelectric.com/product_files/1046/DS-BU-111-%40.pdf'
    def add(k,what,n=1,mpn='',kind='RFQ',src='W01 design',unit='ea',pop='source',url='',material='RFQ',owner='Harness'):
        qty={'source':[3,14,0,1],'head':[1,1,0,0],'compact':[1,0,0,0],
            'expansion':[0,1,0,0],'ref':[0,0,0,0],'fixture':[0,0,0,0]}[pop]
        parts.append([k,k.split('-')[0],mpn or 'OPEN',what,*[round(n*i,5) for i in qty],'',url,kind,unit,owner,src,material,0])
    for sign,col,code in [('P','red','2'),('N','black','0')]:
        add('H01-'+sign,'Mueller '+col+' isolated jaws',1,'BU-111-'+code,'BUY','Rev D §04',url=clip,material='brass / nylon')
        add('H01-'+sign+'6',col+' hybrid cable with fan-outs. jacket target per Cuts.csv',src='K01 and H01 drawing',material='4 mm2 + 5 x 0.09 mm2 Cu / FEP / TPU')
    add('H01-T','Sense jaw 10k 1% NTC with integral leads',2,'NTCLE413E2103F106A','BUY','Rev D §04',url='https://www.vishay.com/docs/29078/ntcle413.pdf')
    add('H01-KJ','K and J protected taps. 4.99k each, two in series per pickup',8,src='Rev D §05',material='1% >=0.5 W flame resistant pulse rated')
    add('H01-V','V protected taps. 10k each, two in series per pickup',4,src='Rev D §05',material='1% >=0.5 W flame resistant pulse rated')
    add('H01-RT','4.99k in each TH and TL lead inside jaw pod',4,src='Rev D §07',material='0.1% >=0.5 W flame resistant pulse rated')
    add('H01-F','Red upstream DC fuse cartridge and touch-safe holder',src='Rev D §04')
    add('H01-M','Jaw pods, over-pivot flexible loom, boots, keeper, brake and independent proof set per clip',2,src='K01 H01')
    add('H01-J','Keyed J101 + J102/103 guarded mating set, two force and ten signal ways including both ends, strain backs and lock',src='K01 H01')
    add('H01-JT','Source-side isolated fanout to U90096/97 + K90009/10, dedicated conductors and tails',src='I1 Front + JawP/N')
    add('H02-104','J104 mated 2-pole set with contacts, BUS_TAP and TEE_N only',src='I1 T15/16/20/21')
    # A/B station both sides. J106 takes B, J107 takes only six A signals.
    for side,rep,prefix in [('A','source','H02'),('B','source','H02'),('B','head','H03'),('T','head','H04')]:
        isA=side in 'AT'
        def dock(tag,title,n,part):
            add(prefix+'-'+side+tag,title,n,part,'BUY','Rev D §47 / DM-02',pop=rep,url=amp)
        if side!='T':
            dock('H','4+12 black '+('fixed plug' if isA else 'floating socket'),1,'C10-78165'+('0' if isA else '1')+'-1000')
            dock('P','P1..4 25 mm2',4,'C10-781685-021' if isA else 'C10-781690-021')
            add(prefix+'-'+side+'C','Four-way isolated clock cassette with insert, terminals and gasket',src='DM-02',pop=rep)
            add(prefix+'-'+side+'Z','S11/12 cavity seals',2,src='DM-02',pop=rep)
            if not isA:add(prefix+'-'+side+'F','Floating support hardware set. M4 count pending',1,'C10-781688-000',src='DM-02',pop=rep,url=amp)
        dock('S','16 AWG signal contacts',6 if side=='T' else 10,'ZH-795850-161' if isA else 'C10-780107-161')
    add('H02-PT','P1..4 straight tee with 25 mm2 tails and protected branch hardware, excluding I1 switches and fuses',4,src='I1 T05..T08 / DM-02')
    add('H02-ST','S1..10 straight insulated 16 AWG loom with protected spurs and breaks for T01..04. Includes adapters to R1 and I1',src='I1 N3 + T01..08 + T22..25')
    add('H02-TH','RT1101..4 insulated crimp sensor and dedicated pair. Interface missing',4,src='M01 Trunk')
    add('H02-CK','4-wire isolated sidecar loom from cassette to Control, separate each side',2,src='R1 J1801/2')
    add('H03-J','J106 protected breakouts, 4 force tails and 10 signal tails to head collector, loops and supervisor',pop='head',src='I1 J106')
    add('H03-C','S18 front restraints, J3804 and J3805 feeds with isolated strain transfer',pop='head',src='S18 Leads.csv')
    add('H04-X','16 AWG to 0.15 mm2 insulated conversion and flexible tail for each signal',6,pop='head',src='Tail Leads.csv')
    add('H04-C','J1803 to J1806 A/B termination pair',pop='head',src='Tail Leads.csv')
    for key,sec,pop in [('H05-30','30S','source'),('H03-26','26C','head')]:
        add(key,'Sized wire subset. Includes only named cuts, no scrap allowance',sum(c[8] for c in cuts if c[11]==key),
            src='Cuts.csv',unit='mm',pop=pop,material=sec+' Cu / FEP')
    for c in cuts:
        if c[3].startswith('B'):
            add(c[11],c[0]+' '+c[2]+' formed strap including dielectric and joint ends',kind='MAKE',
                mpn='W01-'+c[0],src='Cuts.csv and Vertices.csv' if c[0][0]=='M' else 'consolidation/mechanical/Links.csv',
                material=c[3]+' annealed Cu / film')
    for k,title,qty in [('J','Seven insulated terminal towers J1202/3 and J8401..5',1),
                         ('F','Force feet F560..563 and F562A',1),('G','G01..06 restraints plus SR1..7 stake set',1)]:
        add('H05-'+k,title,qty,src='Overlay.step and M01')
    add('H05-X','Station wiring RFQ remainder, including open branches and extensions. Excludes named H01-H05 items',src='Breakout + PortMap')
    add('H03-X','Head wiring RFQ remainder incl bank bars, panel, Kelvin and S05 feeds. Excludes M2503 and named items',src='PortMap',pop='head')
    for ref,count,title in [('401',2,'protected 48 V'),('404',24,'12 isolated pairs'),('405',2,'monitor-only pair')]:
        add('H06-'+ref,'J'+ref+' mated '+str(count)+'-way '+title+' set with both contact sets and pigtails, excluding outer shutters',src='I1 and Common.csv',pop='head')
    add('H06-J','Compact J402 two-way local housing. Confirm header family',1,'XHP-2',src='NTS-450 family',pop='compact')
    add('H06-T','Compact J402 contacts',2,'SXH-001T-P0.6',src='NTS-450 family',pop='compact')
    add('H06-X','Dry local monitor, cut, remote and outlet wires, boots and lugs. Local frame bond subject to site review',src='I1 Inverter and Meter',pop='compact')
    add('H07-P','Expansion only J406 mating set, both ends and pod leads, larger DC/AC loom and remote',src='I1 expansion',pop='expansion')
    for k,n,src in [('H08-T','Protected test leads and isolated fixtures','Tests.csv'),('H08-S','J2501 locked fixture and separate pair','I1 HeadBias')]:
        add(k,n,pop='fixture',src=src,owner='Fixture only',kind='TOOL')
    for k,owner in [('SH-LF-02','housings/source/Parts.csv'),('T08','manufacturing/kit-hardware/Parts.csv'),('T09','manufacturing/kit-hardware/Parts.csv'),('M2503','consolidation/interfaces/Parts.csv')]:
        add(k,'Count through owner only',0,k,'REFERENCE',owner,pop='ref',owner=owner)
    assert len(set(r[0] for r in parts))==len(parts)
    out('Parts','Ref Assembly MPN Description Compact_qty Expansion_qty Instrument_qty Single_qty Estimate_USD URL Kind Unit Owner Source Material Released_qty',parts)
if __name__=='__main__':stock()
