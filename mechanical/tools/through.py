"""Terminal-level fit trials for J104.2 and the passive cap. No current credit."""
from math import pi
from assemble import D, Piece, V, Part, bounds, rows, positive
from loom import Loom, X, Y, Z
from hardware import join
from jointparts import block,yzrect,pinx,BRASS,STEEL,GOLD,TEAL,BLUE,GRAPHITE,ARCTIC
from fitcheck import report

T19=[(60.5,100,95.5),(60.5,75.5,95.5),(60.5,75.5,61),(60.5,82,61),
     (44,82,61),(44,94,61),(44,94,37),(44,110,37),(44,110,31.7)]


def return_set():
    """Match the actual J554 face exactly. No stacked wire or extra crimp."""
    loom=Loom()
    for name,w,t in (('T19',3.2,.30),('T19_Jacket',3.6,.6)):
        loom.sweep(name,'PGND','J554','J104.2',T19,3,w,t,X)
    assert round(loom.routes['T19'][0],5)==130.28672
    core=loom.parts['T19']
    sleeve=loom.parts['T19_Jacket'].cut(core)
    core=join(core,block(42.4,109.85,26.5,45.6,110.15,31.7))
    parts=[]
    def add(k,title,q,c,s):
        assert q.isValid() and len(q.Solids)==1,k
        parts.append(Piece('Source1','Return',k,title,c,q,s))
    add('T19','J554 to J104.2 • C11000',core,BRASS,'3.2 × .30 • R3')
    add('T19_Jacket','T19 dielectric',sleeve,TEAL,'0.15 faces / 0.20 edges')
    # Double-beam envelope and separate moulded throat in a former RFQ body.
    # 0.65 mm initial clearance to the bottoming surface at full entry.
    jaw=join(block(42.2,109.45,25.55,45.8,110.55,25.85),
             block(42.2,109.45,25.85,45.8,109.85,30.85),
             block(42.2,110.15,25.85,45.8,110.55,30.85),
             block(42.2,109.8,24.3,45.8,110.2,25.55))
    opening=block(41.25,107.9,24.3,46.75,112.1,31.7)
    dielectric=opening.cut(block(42,109.25,25.35,46,110.75,32)).cut(jaw)
    add('T19_Jaw','J104.2 • T21 departure',jaw,GOLD,'Tinned spring receiver • RFQ')
    add('T19_Throat','J104.2 • insulating receiver',dielectric,GRAPHITE,'Captive channel')
    # Split saddles capture the jacket, never a bare conductor. Strain goes
    # to the B insert and J104 body, independently of the Kelvin terminations.
    upper=block(57.9,74.15,69,80,76.85,73).cut(loom.parts['T19_Jacket'])
    lower=join(block(40.85,92.75,31.7,46.7,101,33.25),
               block(40.85,92.75,33.25,41.95,95.25,47.5),
               block(41.95,92.75,44,46.7,95.25,47.5)).cut(loom.parts['T19_Jacket'])
    add('T19_Upper','Strain relief • B insert',upper,TEAL,'Slip saddle • fit after insertion')
    add('T19_Lower','Strain relief • J104 body',lower,TEAL,'Split clip • fit after insertion')
    return parts,opening,loom


def cap():
    """No pigtails at S3…6 or S11…12. A and B reach the clock load only."""
    loom=Loom()
    d={}
    def append(key,ref,color,s,stock):
        assert s.isValid() and len(s.Solids)==1,key
        d[key]=Piece('Tail','End networks',key,ref,color,s,stock)
    holes=[]
    # J1301 to J1303 are the right-angle entries of the existing tail board.
    # Give the second row its own channel to avoid crossing the first.
    for i in (1,2,7,8,9,10):
        index={1:1,2:1,7:2,8:2,9:3,10:3}[i]
        pin=2-(i%2)
        y0=115.5+3*((i-1)//6)
        z0=46.5+3*((i-1)%6)
        z1=40.5+(index-1)*11+4*(pin-1)
        ref='J130'+str(index)+'.'+str(pin)
        k='Tail_S'+str(i)
        x=18.7 if i<=2 else 22.3
        path=[(15,y0,z0),(x,y0,z0),(x,108,z0),(x,84,z1),
              (x,69.5,z1),(13.2,69.5,z1)]
        loom.sweep(k,'S'+str(i),'J9107.S'+str(i),ref,path,3.2,1.35)
        append(k,'J9107.S'+str(i)+' to '+ref,BLUE if pin==1 else TEAL,
               loom.parts[k],'Ø1.35 insulated signal gauge')
    for i,z in enumerate((38.5,42.5),1):
        name='J1803.'+str(i+1)
        k='Tail_C'+str(i)
        loom.sweep(k,'CLK_A' if i==1 else 'CLK_B',name,'J1806.'+str(i),
                   [(4,24.5,z),(7.4,24.5,z)],[],.95)
        append(k,name+' to J1806.'+str(i),GOLD,loom.parts[k],'Insulated clock stud')
        insert=pinx(4,(24.5,z),.91,2)
        holes.append(insert)
        append('Tail_G'+str(i),'Clock stud seal',ARCTIC,
               insert.cut(loom.parts[k]),'Potted feed')
    return d,holes,loom


def through_reports(parts,scene,record):
    _,_,a=return_set()
    _,_,b=cap()
    data=[]
    for loom in (a,b):
        for k,(net,src,dst) in loom.links.items():
            length,r,w,t=loom.routes[k]
            p,q=loom.ends[k]
            if k=='T19':
                length+=5.2
                q=q-Z*5.2
            data.append([k,net,src,dst,*p,*q,round(length,5),r,w,t])
    report(D/'DockCuts.csv','part net start end x0 y0 z0 x1 y1 z1 centreline_mm '
           'radius_mm dia_or_width_mm thickness_mm',data,record)
    wire=parts['Source1/T19'].shape
    terminal=parts['Source1/MECH_Power095'].shape
    united=join(terminal,wire)
    assert len(united.Solids)==1 and united.isValid()
    assert abs(terminal.common(wire).Volume)<1e-5
    assert abs(wire.Volume-.96*(130.28672+5.2))<.001
    # Terminal blade ends in a fitted double contact without passing through it.
    bus=parts['Source1/T19_Jaw'].shape
    assert wire.distToShape(bus)[0]<1e-5
    assert wire.common(bus).Volume<1e-5
    get=lambda k:parts['Source1/'+k].shape
    jacket=get('T19_Jacket')
    assert abs(jacket.Volume-1.2*130.28672)<.001
    trial=Part.makeCompound([wire,jacket])
    check=[]
    for label,subject in [('Power J554',terminal),('Jaw',bus),('Roof',get('MECH_Cooler')),
                          ('P2 collet',get('JB_Collet')),('P2 branch',get('MECH_Trunk010')),
                          ('Control',get('DP2_Control')),('Power',get('DP2_Power')),
                          ('K501',get('MECH_Interfaces008')),('Lock',get('JB_Shoe2')),
                          ('Fuse F1101',get('FS_FH1101_Socket'))]:
        check.append((label,round(trial.distToShape(subject)[0],5)))
    report(D/'DockReturn.csv','neighbour clearance_mm',check,record)
    hot=[]
    for temp,L,w,t in ((20,135.48672,3.2,.3),(125,136.48672,3.15,.28)):
        r=.017241*L/(w*t)*(1+.00393*(temp-20))
        for i in (5,10,15,20):
            hot.append([temp,L,w,t,round(r,6),i,round(i*r,6),round(i*i*r/1000,6)])
    report(D/'DockReturnLoss.csv','C developed_mm width_mm thickness_mm Cu_mohm '
           'trial_A drop_mV Cu_W',hot,record)


def terminal_access(parts,record):
    """Check the *last* insertion of the formed terminal, before fitting K501.

    Test with cover and relay in place first. Report those contacts, then
    remove exactly those two obstacles and two post-insertion clips. These
    are fixture access checks, never permission to remove a live conductor.
    """
    from fitcheck import Scene
    data={p.key:p for p in parts.values() if p.unit=='Source1'}
    scene=Scene(data)
    trial=Part.makeCompound([data[k].shape for k in ('T19','T19_Jacket')])
    skip={'T19','T19_Jacket','T19_Upper','T19_Lower'}
    defer={'MECH_Cooler','MECH_Interfaces008'}
    results=[]
    for dz in (5.45,5.20,4,3,2.3,2,1,.25,0):
        q=trial.translated(Z*dz)
        bb=bounds(q)
        count=scene.booleans
        failed=[]
        for k,v in scene.bb.items():
            if k not in skip and positive(v,bb):
                overlap=scene.overlap(k,q)
                if overlap>1e-5:
                    failed.append((k,overlap))
        assert all(k in defer for k,v in failed),(dz,failed)
        throat=q.distToShape(scene.shapes['T19_Throat'])[0]
        results.append([dz,' '.join(sorted(k for k,v in failed)),
                        round(sum(v for k,v in failed),5),round(throat,6),scene.booleans-count,0])
    assert results[0][1] and not results[-1][1]
    report(D/'DockReturnAccess.csv','lift_mm with_roof_and_relay intersection_mm3 '
           'throat_gap_mm common_tests overlaps_before_roof_relay_and_clips',results,record)


def regressions(stock,record):
    """Actively reproduce the inherited direct and formed collisions."""
    a,b=V(*T19[0]),V(*T19[-1])
    _,_,loom=return_set()
    shapes={'Formed':loom.parts['T19_Jacket'],
            'Direct':Part.makeCylinder(2,(b-a).Length,a,b-a)}
    data=[]
    for r in rows(D/'SharedReturn.csv'):
        if r['result']!='intersection':
            continue
        name,k=r['probe'],r['member'].split('/')[1]
        vol=shapes[name].common(stock[k].shape).Volume
        assert abs(vol-float(r['volume_mm3']))<.0001 and vol>0,(name,k,vol)
        data.append([name,k,round(vol,5),'prior obstruction reproduced'])
    assert len(data)==5
    report(D/'DockReturnTrials.csv','route member volume_mm3 result',data,record)
