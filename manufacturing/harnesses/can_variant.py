"""C01 optional J105A CAN breakout. Standalone alternative. Never auto-insert into K01."""
import sys, math
from stock import R,D,K,out,rows
sys.path[:0]=[str(K),str(R/'studies/source-wiring')]
from model import core,bounds
import loom as w
from loom import V,Part,App
def gap(a,b):
    return math.hypot(*(max(a[i]-b[i+3],b[i]-a[i+3],0) for i in range(3)))
def design():
    # Unbroken floating CAN pair. A custom insert replaces part of the original
    # A termination envelope. Incoming fingers require a supplier re-design.
    c=w.Loom()
    c.add('CT','isolated dual tee',w.box(6.55,122.6,22,5.45,4.75,3.65),
          'J105A S2 / S1','inside A reserve')
    pads={p['ref']:p for p in rows(K/'Lands.csv') if p['board']=='Control'}
    paths=[]
    for tag,key,through,dy,end,alias in [('L','J7402',123.70,124.25,124.25,'S2'),
                                      ('H','J7403',126.20,125.65,126.37,'S1')]:
        net='CAN'+tag
        # Reserve a pair of independent through conductors. Twist, impedance,
        # rear terminals and internal die stamp remain RFQ.
        c.sweep('T'+tag,net,'CT','MECH_Trunk022',[(12,through,24),(20,through,24),
                    (20,through-8,54),(28,through-8,54)],7.2,1.8)
        c.sweep('S'+tag,net,'CT','F'+tag,[(7,dy,22),(7,dy,12.25),(9.42,end,12.25)],1.8,.6)
        base=V(9.42,end,12.25)
        neck=w.box(9.42,end-.30,11.95,.9,.60,.6)
        phi=math.atan2(end-dy,2.42)
        neck.rotate(base,V(0,0,1),math.degrees(phi))
        center=124.25 if tag=='L' else 126.50
        foot=w.box(9.25,center-.30,12.55,1.20,.60,1.4)
        foot=neck.fuse(foot)
        c.add('F'+tag,net,foot,'S'+tag,key+'.1')
        pad=pads[key];b=(9.25,center-.30,12.55,10.45,center+.30,13.95)
        assert pad['net']==net and pad['face']=='F.Cu'
        x,y=8+float(pad['u']),25+float(pad['v'])
        margin=min(float(pad['width'])/2-max(x-b[0],b[3]-x),float(pad['depth'])/2-max(y-b[1],b[4]-y))
        # A Manhattan takeoff allowance includes the 2 mm drop inside CT,
        # followed by lateral movement to the exit. The foot goes to its land.
        L=c.routes['S'+tag][0]
        neck=2+abs(through-dy)
        joint=1.70+.45
        branch=L+neck+joint
        assert branch<30 and margin>0
        paths.append([net,key,alias,7,dy,22,round(L,5),round(neck,3),joint,round(branch,5),round(30-branch,5),
                      round(margin,5),round(math.degrees(phi),4),round(c.routes['T'+tag][0],5)])
    out('Tap','Net PCB J105A X Y Z Jacket_mm Takeoff_mm Foot_mm Branch_mm Left_to_30_mm Pad_inset_mm Neck_rotation_deg Through_mm',paths)
    out('TapVertices','Part Index X Y Z Axis_R_mm',c.vertices)
    return c
def run():
    c=design()
    base={q.key:q.shape for q in core() if q.unit=='Source'}
    base.update(w.station().parts)
    assert len(base)==786
    region=(5,112,9,30,130,56)
    def objects(k,s):
        if gap(bounds(s),region)>1:return []
        return [(bounds(q),q) for q in (s.Solids if k.endswith('_Lands') else [s]) if gap(bounds(q),region)<=1]
    near={k:objects(k,q) for k,q in base.items()}
    def measure(s,items,limit):
        box=bounds(s)
        for k,legs in items.items():
            mv=0;d=100
            for b,q in legs:
                if gap(box,b)>limit:continue
                m=s.distToShape(q)[0]
                d=min(d,m)
                if m<1e-6:mv+=s.common(q).Volume
            if d<=limit:yield k,d,mv
    counts=[];contacts=[]
    for k,s in c.parts.items():
        for q,d,v in measure(s,near,1):
            kind='reservation' if q=='MECH_Trunk' else 'touch' if d<1e-6 else 'gap'
            if kind=='reservation' and k.startswith(('T','C')):assert abs(v-s.Volume)<.001
            elif v>1e-5:kind='reject'
            counts.append([k,q,round(d,6),round(v,6),kind])
            if kind=='touch':contacts.append((k,q))
        near[k]=objects(k,s)
    out('TapFit','Part Neighbor Distance_mm Overlap_mm3 Disposition',counts)
    # Test bare pad, post with wire before and after installing M06 and
    # assembled floor. Ø0.48 stem descends from foot to Z9.5.
    probes=[]
    for i,y in enumerate((124.25,126.5)):
        for stage,z,blocked in [('bare pad',13.95,['M06',*c.parts]),('before M06',11.95,['M06']),
                    ('after M06',11.95,[]),('after floor',11.95,[])]:
            bot=7.5 if stage=='after floor' else 9.5
            tool=Part.makeCylinder(.24,z-bot,V(9.85,y,bot))
            hits=[(q,v) for q,d,v in measure(tool,{k:r for k,r in near.items() if k not in blocked},.001) if v>1e-5]
            probes.append([f'J740{i+2}',stage,bot,z,len(hits),' '.join(h[0] for h in hits)])
    out('TapAccess','Pin Stage Start_Z End_Z Hits Names',probes)
    assert not any(p[-1]=='reject' for p in counts),counts
    for tag in 'HL':
        assert all(pair in contacts for pair in [('S'+tag,'CT'),('T'+tag,'CT'),('F'+tag,'S'+tag),('F'+tag,'R1_Control_Lands')]),contacts
    assert all(row[4]==0 for row in probes if row[1] in ('bare pad','before M06'))
    doc=App.newDocument('CAN_Alt')
    for k,s in c.parts.items():
        obj=doc.addObject('Part::Feature','C01_'+k)
        obj.Label=k+' / '+c.links[k][0]
        obj.Shape=s
    doc.recompute();file=D/'CAN-Alt.FCStd'
    doc.saveAs(str(file))
    step=D/'CAN-Alt.step'
    Part.makeCompound(list(c.parts.values())).exportStep(str(step))
    App.closeDocument(doc.Name)
    doc=App.openDocument(str(file));shapes=Part.read(str(step))
    for (k,s),q in zip(c.parts.items(),shapes.Solids,strict=True):
        for a in [q,doc.getObject('C01_'+k).Shape]:
            assert a.isValid() and abs(s.Volume-a.Volume)<.001 and gap(bounds(s),bounds(a))<.001
            assert max(abs(u-v) for u,v in zip(bounds(s),bounds(a)))<.001
    App.closeDocument(doc.Name)
if __name__=='__main__':run()
