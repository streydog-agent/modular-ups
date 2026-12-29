"""1:1 CUT profiles and bend setup for the case manufacturing review.

Blind details, forming lines, text and weld geometry stay out of the cut
stream. Tool compensation and bend factors require a physical trial.
"""
from tempfile import TemporaryDirectory
from collections import Counter
from datum import *
from pan import bowl,lid,shelf,corner
from nests import cradles,RIBS
import contour,locks,tapes,handwell,spines

K=.38
RX=Frame(O,Z,X,Y)
RY=Frame(O,X,-Z,Y)


def ba(inside,t):
    return .5*pi*(inside+K*t)


def pan_blank():
    # Equal inside radii. Front / rear walls extend over the two side
    # ends. Step back the side ears 0.12 at their vertical weld joints.
    t=METAL
    ri=t
    r=ri+t
    straight=H-t-r
    bend=ba(ri,t)
    a=straight+bend
    b=a+L-2.*r
    c=a+D-2.*r
    w,h=a+b,a+c
    stock=[block(a,a,0.,b,c,t)]
    drills=[]
    marks=[]
    for i in (0,1):
        # Side tangents and side wall.
        at=(a,b)[i]
        sign=i*2.-1.
        start=at+sign*bend
        edge=at+sign*a
        line=at+sign*bend*.5
        stock.append(block(at,a,0.,start,c,t))
        stock.append(block(start,a-ri+.12,0.,edge,c+ri-.12,t))
        for y in locks.LOCK_Y:
            p=V(edge-sign*(H-t-locks.SEAT_Z),a+y-r,-1.)
            drills.append(cyl(7.50,p,(t+2.)*Z))
        marks.append(('Left','Right')[i]+',X,'+str(line)+','+str(a)+','+str(c))
        # Full-width front and rear run up to the outer corner.
        at=(a,c)[i]
        start=at+sign*bend
        edge=at+sign*a
        line=at+sign*bend*.5
        stock.append(block(a,at,0.,b,start,t))
        stock.append(block(a-r,start,0.,b+r,edge,t))
        marks.append(('Front','Rear')[i]+',Y,'+str(line)+','+str(a)+','+str(b))
    for x in (a,b):
        for y in (a,c):
            drills.append(cyl(1.6,(x,y,-1.),(t+2.)*Z))
    flat=bore(union(*stock),*drills)
    assert len(flat.Solids)==1 and len(contour.lower(flat).Wires)==9
    steps=[]
    for mark in marks:
        label,across,line,lo,hi=mark.split(',')
        steps.append((label,across,float(line),float(lo),float(hi),ri,t,bend))
    return flat,steps


def rim_blank():
    ri=t=2.
    a=14.-ri-t
    bend=ba(ri,t)
    length=L-2.*locks.POST_INSIDE-2.*(ri+t)+2.*(a+bend)
    flat=xy(0.,0.,0.,length,31.,t)
    marks=[(tag,'X',x,0.,31.,ri,t,bend)
           for tag,x in (('Left',a+.5*bend),('Right',length-a-.5*bend))]
    return flat,marks


def pilots():
    s=corner(H-METAL,METAL)
    for j in handwell.CENTRES:
        s=bore(s,handwell.axis(j).apply(handwell.hole()))
    for key,f,end in locks.stations():
        if end:
            s=bore(s,f.apply(cyl(2.90,locks.lid_axis()+.1*Z,-2.*Z)))
    return s


def raw(models):
    yield 'CK-Pan',*pan_blank(),'8 x D7.50 pilot. Final D8.50 matched after forming and collar weld. R0.80 root relief.'
    yield 'CK-Rim',*rim_blank(),'Both returns 14 outside. R4.00 outer.'
    yield 'CK-Roof',pilots(),[],'4 x D2.90 pilot. 90 degree countersink to D5.76 finished outside.'
    yield 'CK-Boss',ring(13.,7.50,O,METAL*Z),[],'D7.50 pilot. Match finish D8.50 in pan fixture.'
    for tag,label,s,width,length in tapes.articles():
        r='CK-Web-%g-%.2f'%(width,length)
        yield r,xy(0.,0.,0.,length,width,tapes.T),[],'Flat textile. Neutral length includes bend arcs and lap.'
    for m in models:
        for p in m.items.values():
            key=p.part
            if key in ('CK-Boss','CK-Roof') or (p.process not in (LASER,'die cut') and key!='CK-Bond'):
                continue
            note='Flat stock'
            a=p.shape
            if key.startswith('CK-Rib'):
                a=RX.apply(a)
            elif key in ('CK-Split','CK-Rail'):
                a=RY.apply(a)
            elif key=='CK-Keeper-bed':
                a=block(*dim(a))
                note='Blind groove on underside. Use SeatJobs.csv to finish each variant.'
            elif key=='CK-Bed-0':
                note='Face recesses 0.15 deep per Parking.csv before flush print.'
            elif key.startswith('CK-Cushion-'):
                note='Thickness shown compressed. Set free build individually per BearingFit.csv.'
            elif key=='CK-Bond':
                note='Cured thickness at assembly pressure.'
            elif key.startswith('CK-Stop-'):
                # FRONT/BACK reaction seats are struck normal to Y.
                a=RY.apply(a)
            yield key,a,[],note


def record(root,write):
    flat=root/'Flats'
    models=(bowl(),shelf(),lid(),tapes.slings(),cradles())
    counts=Counter()
    specs={}
    for m in models:
        for p in m.items.values():
            key=p.part
            counts[key]+=3 if m.name=='Seats' else 1
            specs[key]=p.material,p.process
    # A common purchased or cut blank can have several secondary
    # slot locations. Reference all datums to the lower edges of one lane.
    with (root/'SeatJobs.csv').open('w',newline='') as f:
        out=csv.writer(f,lineterminator='\n')
        out.writerow(['Instance','Blank','Qty','X0','Y0','Z0','X1','Y1','Z1','TrimFromLowX','Width','Depth','Status'])
        for key,p in models[-1].items.items():
            x,y,z,a,b,c=dim(p.shape)
            trims=[]
            if key.startswith('Snap') or key=='FuseSeat' or key.endswith(('Seat','Anchor','Rest','Pad','Side0','Side1')):
                for cent,h in RIBS:
                    start=max(x,cent-5.)
                    width=min(a,cent-3.)-start
                    if width>1.e-5 and z<h:
                        trims.append((start-x,width,h-z))
            assert len(trims)<=1
            vals=[round(v,5) for v in trims[0]] if trims else ['']*3
            out.writerow([key,p.part,3,x,y,z,a,b,c,*vals,HOLD])
    sheets={}
    bends=[]
    for key,s,marks,note in raw(models):
        a=contour.plain(s)
        profile=contour.lower(a)
        _,_,_,w,h,t=dim(a)
        assert profile.isValid() and len(a.Solids)==1 and a.isValid(),key
        if key!='CK-Bed-0':
            assert abs(profile.Area*t-a.Volume)<.001,(key,profile.Area*t,a.Volume)
        if key in sheets:
            area=sheets[key][1]
            assert abs(profile.Area-area)<.0001,(key,profile.Area,area)
            assert sorted([w,h])==sorted(sheets[key][0][:2]) and t==sheets[key][0][2],key
            continue
        sheets[key]=((w,h,t),profile.Area,note,len(profile.Wires))
        for n,(label,axis,x,lo,hi,ri,thickness,bend) in enumerate(marks,1):
            bends.append([key,n,label,axis,*[round(k,6) for k in (x,lo,hi)],90.,'Up',thickness,
                          ri,K,round(bend,6),HOLD])
        contour.publish(flat/(key+'.dxf'),profile,write)
    need={k for k,(mat,proc) in specs.items() if proc in (FORM,LASER,'die cut') or k.startswith('CK-Web-')}
    assert need<=sheets.keys(),need-sheets.keys()
    assert {p.stem for p in flat.glob('*.dxf')}==sheets.keys()
    target=root/'Flats.csv'
    with target.open('w',newline='') as f:
        out=csv.writer(f,lineterminator='\n')
        out.writerow(['Part','Qty','Material','Process','Width_mm','Height_mm','Gauge_mm','Area_mm2',
                      'Contours','Path','Note','State'])
        for key,(b,area,note,n) in sorted(sheets.items()):
            out.writerow([key,counts[key],*specs[key],*b,round(area,5),n,'Flats/'+key+'.dxf',note,HOLD])
    with (root/'Bends.csv').open('w',newline='') as f:
        out=csv.writer(f,lineterminator='\n')
        out.writerow(['Part','Mark','Edge','ConstantAxis','Centre_mm','From_mm','To_mm','Degrees',
                      'Motion','Gauge_mm','InsideR_mm','KTrial','Allowance_mm','State'])
        out.writerows(bends)
    print('CUT profiles',len(sheets),'pieces',sum(counts[k] for k in sheets),
          'bend settings',len(bends),flush=True)


if __name__=='__main__':
    if '--write' in sys.argv:
        record(HERE,True)
    else:
        with TemporaryDirectory() as d:
            root=Path(d)
            (root/'Flats').symlink_to(HERE/'Flats',target_is_directory=True)
            record(root,False)
            for p in ('Flats.csv','Bends.csv','SeatJobs.csv'):
                assert (root/p).read_bytes()==(HERE/p).read_bytes()
