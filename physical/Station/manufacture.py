"""Measured sheet developments and machining schedules.

Each CUT file corresponds to one part, no bend or drill annotations. All
plotted coordinates use the same lower-left bounding corner (U, V). XYZ
at a finished bore is measured at its entry surface, along the drilling
axis D. The end cover uses the cap frame, all others the Station frame.
"""
import hashlib
import sys
from math import pi,hypot
from datums import HERE
from ledgers import checkfile
from solid import *
from contour import publish,lower,plain
from sheet import Channel
import role


FOLDER=HERE/'Profiles'
NAMES=('Tray','Lid','Front','Rear','Spreader','StopPan','FEC_Plate','Door_Panel',
       'Cover','C502Band')
IDS={k:'ST-%02d'%(i+1) for i,k in enumerate(NAMES)}


def decimal(v):
    return round(v,5) or 0.


def axis_in_world(sheet,p,d):
    o,u,v,w=sheet.basis
    def project(a):
        return u*a.x+v*a.y+w*a.z
    return o+project(p),project(d)


def drill_axis(sheet,h):
    if h.location=='wall':
        options=[]
        for y0,y1,x0,x1,left,right,*_ in sheet.segments:
            if not y0<=h.b<=y1:
                continue
            for g,x,height in ((-1,x0,left),(1,x1,right)):
                v=g*(h.a-x)+sheet.m.deduction
                if height and sheet.m.outside<v<height:
                    options.append((x,sheet.z0+sheet.up*v,-g))
        assert len(set(options))==1,(h,options)
        a,z,g=options[0]
        p,d=V(a,h.b,z),g*X
    else:
        assert h.location=='web'
        p,d=V(h.a,h.b,getattr(sheet,'z0',0.)),getattr(sheet,'up',1)*Z
    if h.countersink<0:
        p+=sheet.t*d
        d=-d
    return axis_in_world(sheet,p,d)


def clearance(sheet,flat,h,r):
    """Developed edge distance remaining after debiting the larger seat."""
    p=Part.Vertex(h.a,h.b,0.)
    boundary=[]
    for wire in flat.Wires:
        gap=wire.distToShape(p)[0]
        # Exclude exactly the self-pierced circle.
        if h.stage=='laser' and abs(gap-h.diameter/2)<.00001:
            continue
        boundary.append(gap-r)
    for b in sheet.holes:
        if h is not b:
            radius=finish(b)[0]
            boundary.append(hypot(h.a-b.a,h.b-b.b)-r-radius)
    bends=[]
    for b in sheet.bends():
        dist=Part.makeLine(V(b.x,b.y0,0.),V(b.x,b.y1,0.)).distToShape(p)[0]
        bends.append(dist-r-sheet.m.allowance/2)
    return min(boundary),min(bends) if bends else None


def finish(h):
    seat=abs(h.countersink)-.004 if h.countersink else 0.
    depth=max(0.,(seat-h.diameter)/2)
    if h.function.endswith(' cam'):
        return role.SHOULDER/2,'Rear Ø4.74 x 0.89',0.,.89
    if h.function=='Seat M3':
        return 1.5,'Tap M3 x 0.5 through backer',0.,0.
    if h.function=='M3 insert':
        return h.diameter/2,'Ream and bond',0.,0.
    if h.function=='M1.6 ear rivet':
        return h.diameter/2,'Match drill',0.,0.
    return max(seat,h.diameter)/2,('90°' if seat else 'Through'),seat,depth


def fixture(ref,item,rows):
    sheet=item.native
    flat=lower(sheet.blank)
    a,b,*_=bounds(flat)
    # A registration check against the formed solid, including reversed
    # CSK approaches. A short drill should find a clear pilot all the way.
    for i,h in enumerate(sheet.holes,1):
        p,d=drill_axis(sheet,h)
        r,finish_op,cs_d,depth=finish(h)
        edge,axis=clearance(sheet,flat,h,r)
        pilot=cyl(h.diameter-.015,p-.01*d,(sheet.t+.02)*d)
        assert item.shape.common(pilot).Volume<.00001,(ref,h,p,d)
        if cs_d:
            cone_tip=cone(cs_d-.02,h.diameter-.02,p,depth*d)
            assert item.shape.common(cone_tip).Volume<.00001,(ref,h)
        assert sheet.t-depth>.20,(ref,h)
        rows.append([IDS[ref],ref,'H%02d'%i,h.function,h.stage,decimal(h.a-a),decimal(h.b-b),
                     *[decimal(n) for n in (*p,*d)],h.diameter,finish_op,decimal(cs_d),
                     decimal(depth),decimal(sheet.t-depth),decimal(edge),
                     decimal(axis) if axis is not None else '',HOLD])


def forming(ref,item,folds,spans):
    s=item.native
    if not isinstance(s,Channel):
        return 0.
    m=s.m
    flat=lower(s.blank)
    x0,y0,*_=bounds(flat)
    for j,(ya,yb,a,b,h,g,l,r) in enumerate(s.segments,1):
        spans.append([IDS[ref],ref,j,decimal(ya-y0),decimal(yb-y0),a,b,h,g,l,r,s.z0,s.up,HOLD])
    volume=union(*s.flat).Volume
    # The formed 3-D body uses the geometric mid-radius. The neutral
    # axis in the development uses K. Check this differential explicitly.
    delta=0.
    previous=None
    count=0
    for i,f in enumerate(s.bends(),1):
        delta+=(.5-m.k)*s.t**2*pi*.5*(f.y1-f.y0)
        support=[]
        for q in (-.5,.5):
            u=f.x+q*m.die
            e=Part.makeLine(V(u,f.y0,0.),V(u,f.y1,0.))
            land=e.common(flat).Length
            assert abs(land-e.Length)<.00001,(ref,land,e.Length)
            support.append(decimal(land))
        if previous!=f.sequence:
            count+=1
            previous=f.sequence
        folds.append([IDS[ref],ref,count,'B%02d'%i,f.description,f.direction,90.,
                      decimal(f.x-x0),decimal(f.y0-y0),decimal(f.y1-y0),decimal(f.y1-f.y0),
                      f.gauge,s.t,m.inside,m.k,decimal(m.allowance),decimal(m.deduction),
                      m.die,*support,HOLD])
    assert abs(s.base.Volume-volume-delta)<.00001,(ref,s.base.Volume,volume,delta)
    return decimal(delta)


def index():
    return [[['ID','Component','Assembly','Stock','t_mm','WidthU_mm','HeightV_mm',
              'Area_mm2','Cut_mm','Loops','Curves','Folds','HolesPost','HolesLaser','QtyKit',
              'RawToFormed_mm3','ReplayDelta_mm2','Path','SHA256','State']],
            [['ID','Component','Setup','Bend','Edge','Sense','Deg','U_mm','V0_mm','V1_mm',
              'Run_mm','Outside_mm','t_mm','Ri_mm','K','BA_mm','BD_mm','ToolV_mm',
              'LeftDie_mm','RightDie_mm','State']],
            [['ID','Component','Section','V0_mm','V1_mm','LocalX0','LocalX1','LeftH','RightH',
              'LeftLip','RightLip','LocalZ','Sign','State']],
            [['ID','Component','Hole','Use','Operation','U','V','X','Y','Z','DX','DY','DZ',
              'D_mm','Finish','SinkD_mm','Depth_mm','Land_mm','Edge_mm','ToBend_mm','State']]]


def profile(rows,code,ref,group,stock,t,face,qty,write,*,folds=0,post=0,pierced=0,delta=0.):
    f=plain(face)
    a,b,c,width,height,z=bounds(f)
    out=FOLDER/(code+'_'+ref+'.dxf')
    difference=publish(out,f,write)
    rows.append([code,ref,group,stock,t,decimal(width),decimal(height),decimal(f.Area),
                 decimal(f.Length),len(f.Wires),len(f.Edges),folds,post,pierced,qty,
                 delta,decimal(difference),out.relative_to(HERE).as_posix(),
                 hashlib.sha256(out.read_bytes()).hexdigest(),HOLD])


def develop(parts,write=False):
    main={p.ref:p for m in parts.values() for p in m.items.values() if p.native is not None}
    assert set(main)==set(NAMES)
    laser,folds,spans,bores=index()
    for ref in NAMES:
        print('Checking',ref,flush=True)
        obj=main[ref]
        s=obj.native
        delta=forming(ref,obj,folds,spans)
        fixture(ref,obj,bores)
        pierced=sum(h.stage=='laser' for h in s.holes)
        post=len(s.holes)-pierced
        profile(laser,IDS[ref],ref,'Cap' if ref=='Cover' else 'Station',s.m.stock,
                s.t,lower(s.blank),1 if ref=='Cover' else 3,write,
                folds=len(s.bends()),post=post,pierced=pierced,delta=delta)
    profile(laser,'ST-11','Doubler','Station',CASE,1.60,
            lower(block(0.,0.,0.,7.20,25.,1.60)),3,write)
    for name,table in zip(('Sheets','Folds','Sections','Features'),(laser,folds,spans,bores)):
        checkfile(name+'.csv',table,write)
    print(len(laser)-1,'blanks',len(folds)-1,'bends',len(bores)-1,'bore locations')


if __name__=='__main__':
    from station import inventory
    develop(inventory(),'--write' in sys.argv)
