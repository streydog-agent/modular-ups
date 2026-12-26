"""Cold pre-assembly wire gauges. The fan alternative modifies only test copies."""
from math import pi
from itertools import combinations
from model import V,Part,bounds
from loom import fillets

def routes(src,head,report,separation):
    points=[]
    spans=[]

    def check(tag,points3,radius,od,assembly,ends):
        p=[V(*q) for q in points3]
        path=fillets(p,[radius]*(len(p)-2))
        profile=Part.Wire(Part.makeCircle(od/2,p[0],p[1]-p[0]))
        s=path.makePipeShell([profile],True,False)
        assert s.isValid() and len(s.Solids)==1
        assert abs(s.Volume-path.Length*pi*(od/2)**2)<1.e-4
        for i,pos in enumerate(points3):
            points.append([tag,i,*pos,radius if i not in (0,len(p)-1) else 0])
        # AABB lower bounds speed up the exact OCCT search. Both coincident
        # endpoints must seat without penetration. Neither is a released lug.
        b=bounds(s)
        for k in ends:
            t=assembly[k]
            assert s.distToShape(t)[0]<1.e-6 and s.common(t).Volume<1.e-5,(tag,k)
        gap=float('inf')
        for lower,k in sorted((separation(b,bounds(t)),k) for k,t in assembly.items() if k not in ends):
            if lower>=gap-1.e-6:break
            if lower<1.e-6:
                assert s.common(assembly[k]).Volume<1.e-5,(tag,k)
            d=s.distToShape(assembly[k])[0]
            if d<gap:
                near,gap=k,d
        assert gap>.45,(tag,near,gap)
        spans.append([tag,*ends,od,round(path.Length,5),near,round(gap,5),.45,round(gap-.45,5)])
        return s

    def pair(name,a,b,delta):
        gap=a.distToShape(b)[0]
        assert gap>delta
        spans.append([name,'','','','','each other',round(gap,5),delta,round(gap-delta,5)])

    # The board edge sits at X-70, the left wall at X-73. Stagger
    # the two upper runs in Z and terminate on the existing jacket ends.
    m=[]
    for feed,y,z,target,jack in [('BUS_5V',120,96,138.1,'337'),('BUS_RET',133,97.8,139.9,'339')]:
        m.append(check(feed,[(-59.55,y,84.3),(-71.5,y,84.3),(-71.5,y,z),
                             (-67.5,target,z),(-67.5,target,93.35)],2.4,.8,head,
                       ['AX_HeadWeb','MECH_Supervisor'+jack]))
    pair('head pair',*m,.45)

    # A possible sealed sleeve in a modified pocket. No cut to the
    # installed S05 or bond. Keep the remaining roof and all posts in play.
    x,y=46.8,47.8
    tool=Part.makeCylinder(2.25,10,V(x,y,80.5))
    trial=src.copy()
    for k,h in [('MECH_Cooler',2),('AX_FanBond',.25)]:
        cut=src[k].cut(tool)
        assert cut.isValid() and abs(src[k].Volume-cut.Volume-pi*2.25**2*h)<1.e-5
        trial[k]=cut
    sleeve=Part.makeCylinder(2,2.25,V(x,y,80.75))
    for k in ('MECH_Cooler','AX_FanBond'):
        pair('OD4 feedthrough to '+k,sleeve,trial[k],.10)
    # Four separate Ø1 jacket witnesses in a solid molded seal. Check
    # the jacket pairs and the radial material left to the sleeve OD.
    out={}
    for i,j,tag in [(-1,-1,'COIL12'),(1,-1,'PGND'),(-1,1,'FAN_RPM'),(1,1,'FAN_PWM')]:
        a,b=x+i*.75,y+j*.75
        wire=check(tag,[(a,b,80.75),(a,b,90.2)],0,1,trial,['AX_FanWeb','MECH_Fan'])
        assert abs(wire.translated(V(0,0,.05)).common(src['MECH_Fan']).Volume/.05-pi*.25)<1.e-5
        out[tag]=wire
        sleeve=sleeve.cut(wire)
    assert sleeve.isValid() and abs(sleeve.Volume-pi*3*2.25)<1.e-5
    wall=2-(.75**2*2)**.5-.5
    assert wall>.2
    spans.append(['sleeve outer web','','','','','OD',round(wall,5),.20,round(wall-.20,5)])
    for a,b in combinations(out,2):
        pair(a+' to '+b,out[a],out[b],.20)
    report('AuxRoutes','net vertex X Y Z radius_mm',points)
    report('AuxRuns','gauge from to jacket_mm length_mm nearest gap_mm approach_mm residual_mm',spans)
