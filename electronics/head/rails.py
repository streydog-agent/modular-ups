"""Space and heat allocation of H1 launches, branch guards and AC1 head links.

All RFQ cells include their local passives. They are space requirements,
not claims of commercial assemblies or PCB realizability.
"""
from itertools import combinations
from capture import read
from fit import HERE,REPORTS,packed,intersects,coordinates
from over import P
from budget import VERIFY

PAIRS=(92005,92007,93003,94001,94003,94005)
SINGLES=(92001,92003,92009,93001,93005,93007,93009,94007)
AUX='MECH_Reserved004'
COIL='MECH_Reserved'
WITNESS='MECH_Reserved002'


def layouts():
    sites={}
    parts={r['Ref']:r['Candidate_MPN'] for r in read(P/'Parts.csv') if r['Sheet'].startswith('Rail')}
    def add(ref,host,which,part,role,box):
        assert ref not in sites
        sites[ref]=(host,which,part,role,coordinates(box))
    for card,base in [('R1',20.4),('R2',34.3)]:
        add(card,AUX,card,'RFQ','58 × 27 mm laminate',(-69.5,base,12.5,-11.5,base+1.2,39.5))
        def site(code,kind,x,z,w,h,t,back=False):
            ref=code if isinstance(code,str) else 'U'+str(code)
            y=base-t if back else base+1.2
            assert .45<=x<=58.-w-.45 and .45<=z<=27.-h-.45,(ref,x,z)
            assert y>=17. and y+t<=38.5,(ref,y,t)
            add(ref,AUX,card,parts.get(ref,'RFQ'),kind,(-69.5+x,y,12.5+z,-69.5+x+w,y+t,12.5+z+h))
        if card=='R1':
            for k in (0,1):
                idx=91500+100*k
                x=1+28.5*k
                # Place input, divider, output and launch around each buck.
                site(91002+k,'buck',x,7.8,10,10,4.65)
                for j in range(6):
                    site('C'+str(idx+1+j),'input X7R',x+j%3*5.45,.6+j//3*3.5,5.05,3.2,3.1)
                for j in range(8):
                    site('C'+str(idx+12+j),'47 µF output',x+11+j%4*3.9,7.5+j//4*5.6,3.55,5.1,3.1)
                site(idx+90,'output cut RFQ',x,18.4,16.5,8,3.65)
                for j in range(5):
                    site('C'+str(idx+7+j),'local bypass',x+17+.1+j%2*4.4,.65+j//2*1.82,3.3,1.62,1.55)
                for j in range(7):
                    site('R'+str(idx+1+j),'DNP' if not j else 'divider or control',
                         x+17+j%2*4.3,18.45+j//2*2.,3.25,1.7,1.25)
            # Keep the two A/B chains on opposite ends with clear command boundary.
            for k,name in enumerate(PAIRS):
                site(name,'two nonconverting guards',1+k%3*18.7,.85+k//3*8.25,17.5,7.8,2.85,True)
            for k,name in enumerate((95001,95002)):
                site(name,'branch permit RFQ',1+36.8*k,17.55,19,8.75,2.85,True)
        else:
            site(91004,'four switch',.8,.9,8,8,2.65,True)
            site('L91701','4.7 µH',9.3,.85,9.15,9.15,7.5,True)
            site(91790,'output cut RFQ',19.45,.85,16.5,8,3.65,True)
            site(91000,'12 V launch RFQ',36.65,.85,20.2,13,4.4,True)
            for j,n in enumerate((1,6,7,8,10,11,12,13)):
                site('C'+str(91700+n),'input or output',1+j%4*5.8,11+j//4*4,5.05,3.55,3.1,True)
            for j,n in enumerate((2,3,4,5,9,14)):
                site('C'+str(91700+n),'local bypass',24+j%3*3.75,10.5+j//3*2.25,3.35,1.8,1.35,True)
            for j in range(7):
                site('R'+str(91701+j),'DNP' if not j else 'divider or control',1+j*3.8,20.,3.25,1.7,1.25,True)
            for k,name in enumerate(SINGLES):
                site(name,'one nonconverting guard',1+k%4*14,.8+k//4*8.,13,7.45,2.65)
            for k,name in enumerate((95003,95004)):
                site(name,'manual arm or AC veto RFQ',1+36*k,17.15,19,9,2.65)
            # Independent access witnesses on an edge for #60 routing.
            site('WIT-A','witness driver RFQ',21.2,17.1,7.2,9.2,2.65)
            site('WIT-B','witness driver RFQ',29.5,17.1,7.2,9.2,2.65)
    assert set(parts)<=set(sites)
    # AC1 turned the prior dedicated monitor supply into a 3.3 V switched
    # feed. Reuse that cavity for the fusing, coil switches and clock sidecar.
    ac={r['Ref']:r['MPN'] for r in read(HERE.parent/'dock/Hardware.csv')
        if r['Location']=='Head' and r['Package']!='TOLL' and int(r['Ref'][1:])<98744
        and r['Ref'] not in ('C98720','C98721')}
    hap={r['Ref']:int(r['Compact_new']) for r in read(P.parent/'Assembly/Population.csv')
         if r['Project']=='HeadBias'}
    ac.update({r['Ref']:r['MPN'] for r in read(HERE.parent/'interfaces/Envelopes.csv')
        if r['Assembly']=='HeadBias' and hap.get(r['Ref'],int(r['Compact_qty'])) and float(r['Unit_box_cm3'])})
    add('U90068',WITNESS,'Meter',ac['U90068'],'LV only. Full S4 tail. No additional room',
        (-52.6,97,66.8,-30.4,115.45,70.9))
    add('J4',COIL,'J4','RFQ','15 × 61 mm laminate',(-72,48,12.1,-57,109,13.3))
    def place(k,role,x,y,w,h,t):
        ref=k if isinstance(k,str) else 'U'+str(k)
        assert x>=0.4 and x+w<=14.6 and y>=.4 and y+h<=60.6,(k,x,y)
        add(ref,COIL,'J4',ac[ref],role,(-72+x,48+y,13.3,-72+x+w,48+y+h,13.3+t))
    place('F90007','3V3 RFQ fuse',.5,.5,10,5,4)
    place(98701,'3V3 isolation',.5,6.25,4.5,4.1,1.65)
    place(98702,'grant',6,6.25,4.5,4.1,1.65)
    for i,k in enumerate(('R98712','C98701','C98714','R98722','R98723','R98724')):
        place(k,'3V3 network',.5+i%3*4.55,11+i//3*2.65,4,2.1,1.65)
    for i in range(2):
        y=17+i*10
        place('F9870'+str(i+1),'fused source',.5,y,3.5,2,1.65)
        for j in range(2):
            place('Q'+str(98701+2*i+j),'coil drive',.5+j*5,y+3,4.5,4,1.9)
            place('R'+str(98701+2*i+j),'coil bias',5+j*4.5,y,3.25,1.7,1.3)
    place(90009,'clock fault',.75,38,11.8,5.8,5.25)
    place(3803,'clock limiter',.75,45,5,5,2)
    for i,k in enumerate(('R3802','C90027','C90028','C90029','R90031','R90032','R90033')):
        place(k,'clock network',.65+i%3*4.55,51+i//3*2.8,4,2.15,1.7)
    assert set(ac)<=set(sites),set(ac)-set(sites)
    return sites


def check():
    sites=layouts()
    for (a,(*_,box)),(b,(*_,target)) in combinations(sites.items(),2):
        assert not intersects(box,target),(a,b)
    for mode,convert in [('Deployed',lambda x:x),('Packed',packed)]:
        old={r['key']:tuple(float(r[f]) for f in 'x0 y0 z0 x1 y1 z1'.split())
             for r in read(REPORTS/(mode+'.csv')) if r['unit']=='Head'}
        t4={r['member']:tuple(float(r[f]) for f in 'X0 Y0 Z0 X1 Y1 Z1'.split())
            for r in read(REPORTS/'SelectionFit.csv')}
        for k,(host,_,_,_,box) in sites.items():
            b=convert(box)
            assert all(old[host][i]<=b[i] and old[host][i+3]>=b[i+3] for i in range(3))
            for h,target in old.items():
                if h==host:continue
                # Curved S18 harness bounding boxes cross this rectangle.
                # Require the native swept-solid test in volumes.py.
                if host==AUX and h in ('MECH_S052','MECH_S053','MECH_S054'):continue
                assert not intersects(b,target),(k,h)
            for h,target in t4.items():
                if h=='Meter' and k=='U90068':
                    assert target==box
                    continue
                if host==AUX and h in ('FeedP2','FeedRUN_IN','Flex'):continue
                assert not intersects(box,target),(k,h)
    for site,(host,card,sku,role,b) in sorted(sites.items()):
        yield site,host,card,sku,role,*b,*packed(b)


def heat():
    for r in read(VERIFY/'shared/Feeders.csv'):
        if r['case']!='run':continue
        rail=r['rail']
        if rail=='SYS12':continue
        old=float(r['direct_W'])
        plus={'SYS3V3':.38,'SYS5':.10,'SYS10V5':0.}[rail]
        low={'SYS3V3':3.3,'SYS5':5.,'SYS10V5':10.5}[rail]
        for eff in (.8,.9):
            w=old+plus
            dissip=w*(1/eff-1)
            yield rail,old,plus,w,w/low,eff,dissip,30./dissip


def tables():
    yield 'Launch','ID Reserve Card MPN Role X0 Y0 Z0 X1 Y1 Z1 PackX0 PackY0 PackZ0 PackX1 PackY1 PackZ1',check()
    yield 'LaunchHeat','Rail Before_W PlusOVandMeter_W After_W Nominal_A Eta Heat_W Limit30K_K_W',heat()
