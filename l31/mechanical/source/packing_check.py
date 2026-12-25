"""FreeCAD/OCC L3.1 intrinsic cable and restraint checks. Run in mechanical.
The assembly-to-assembly clash gate is separate in make.py. This supplements
it with nonlocal *same cable* distances and conditional placement margins.
"""
from pathlib import Path
import csv, math
from base import Assembly, Part, V
import layout, harness
OUT=Path(__file__).resolve().parents[1]/'packing'
OUT.mkdir(exist_ok=True)
def write(name,header,rows):
    with open(OUT/(name+'.csv'),'w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(header.split('|'))
        for row in rows:w.writerow([round(x,7) if isinstance(x,float) else x for x in row])

def subedge(e,i,n):
    a=e.FirstParameter
    dt=(e.LastParameter-a)/n
    return e.Curve.toShape(a+dt*i,a+dt*(i+1))
def route(d):
    e,coil,run,b=harness._stored(d,0)
    spans=[e]+[subedge(coil,i,12) for i in range(12)]+[run,b]
    pairs=[(x.distToShape(y)[0],i,j) for j,y in enumerate(spans) for i,x in enumerate(spans[:max(j-1,0)])]
    return min(pairs),len(pairs),[e,coil,run,b]
def swept():
    checks=[];paths=[]
    for d,pole in ((-1,'P'),(1,'N')):
        (distance,i,j),n,path=route(d)
        grip=24 if d<0 else 7
        length=sum(e.Length for e in path)+grip
        radius=harness._min_r(path)
        for turns,role in [(0,'H01-1'),(1,'H01-2'),(2,'H01-3')]:
            start=harness._stored(d,harness.PITCH*turns)
            assert all(abs(a.Length-b.Length)<.00001 for a,b in zip(start,path))
            assert all((x.valueAt(x.FirstParameter)-y.valueAt(y.FirstParameter)-V(0,0,turns*harness.PITCH)).Length<1e-6 for x,y in zip(start,path))
            checks.append([role,pole,n,i,j,distance,distance-2*harness.RAD,distance-6.65-.30,radius,length])
        paths.append(path)
    # Non-symmetric curves can cross in plan. Calculate opposing loom
    # distances on all span pairs in 3D, including their transitions.
    (distance,i,j)=min((x.distToShape(y)[0],i,j) for i,x in enumerate(paths[0]) for j,y in enumerate(paths[1]))
    checks.append(['Each pair','P-N',16,i,j,distance,distance-2*harness.RAD,distance-6.65-.30,'',''])
    write('Cable','Harness|Pole|Pairs|Span A|Span B|Centers mm|Nominal gap mm|Conditional gap mm|Sampled min radius mm|Length with boot mm',checks)
    print('Cables',checks[0],checks[3],checks[-1],flush=True)
    assert all(row[7]>0 for row in checks)
def clearance():
    a,k,items=layout.build('Packed')
    def geom(g,n):
        return [s for group,name,_,s in items if (g==group or g is None) and n in name]
    def first(g,n):
        ss=geom(g,n)
        assert len(ss)==1,(g,n,len(ss))
        return ss[0]
    def clearance_to(s,objects):
        return min(s.distToShape(t)[0] for t in objects)
    tests=[]
    def gate(what,val,debit,basis):
        tests.append([what,val,debit,val-debit,basis])
    # Tolerances below are proposed rejection limits for a fitted kit.
    # No supplier capability, customer approval or measured compliance.
    shell=first('Chest','Transport tub')
    rim=first('Tray','Impact rim')
    for i in range(1,4):
        name='Source'+str(i)
        face=first(name,'Guarded force and sense interface')
        stops=geom('Chest','sill buffer')
        gate(name+' port to tub or sill',clearance_to(face,stops+[shell]),.85,'0.30 foot play, 0.25 registration, 0.30 residual travel')
        feet=first(name,'Four independent case feet')
        gate(name+' to foot pockets',clearance_to(feet,geom('Chest','Source foot pocket')),.20,'Nominal positioning allowance consumed by combined foot and pocket error')
    for group,part in [('Tail','outer lid'),('CoverA','Cold transit guard'),('CoverB','Cold transit guard'),('Head','Stop mushroom')]:
        gate(group+' '+part,clearance_to(first(group,part),[shell]+geom('Chest','sill buffer')),.85,'0.30 foot play, 0.25 registration, 0.30 residual travel')
    for name in ('Seat proof target','Interlock target','48 V shroud'):
        gate('Inverter '+name+' to rim',min(s.distToShape(rim)[0] for s in geom('Inverter',name)),.80,'0.25 register, 0.20 location, 0.20 transient flex, 0.15 angular effect at face')
    gate('Inverter socket radial allowance',min(clearance_to(f,geom('Tray','AC foot register')) for f in geom('Inverter','Independent elastomer foot')),.15,'Sized to matched-set foot and pocket drawing')
    # Tray mouth 302 x 116. Limit wear and placement at the five seating
    # columns with the sheet pushed to both orthogonal travel extremes.
    for j in (1,2):
        leaf='Leaf'+str(j)
        layer='Harness'+str(j)
        shelf=first(leaf,'Drop-in harness shelf')
        posts=geom(leaf,'Self-stacking spacer')
        lower=first('Leaf1','Drop-in harness shelf') if j==2 else min(geom('Tray','Tray liner'),key=lambda s:s.BoundBox.YMin)
        assert len(posts)==5
        gate(leaf+' shelf play per edge',clearance_to(shelf,[rim,first('Tray','Interbay wall')]),.25,'Combined size, flatness and rim errors')
        margins=[]
        for col in posts:
            u=col.BoundBox;v=lower.BoundBox
            assert abs(u.ZMin-v.ZMax)<.0001
            margins += [u.XMin-v.XMin,v.XMax-u.XMax,u.YMin-v.YMin,v.YMax-u.YMax]
        gate(leaf+' spacer to support edge',min(margins),1.8,'Two sheets each move 0.75 from center plus 0.30 column registration')
    for j in range(1,4):
        g='Harness'+str(j)
        rear='Lid' if j==3 else 'Leaf'+str(j)
        lower=first('Leaf'+str(j-1),'Drop-in harness shelf') if j>1 else min(geom('Tray','Tray liner'),key=lambda s:s.BoundBox.YMin)
        upper=first(rear,'Drop-in harness shelf' if j<3 else 'Transport lid')
        bounds=[s.optimalBoundingBox(False,False) for s in geom(g,'')]
        gate(g+' above floor',min(r.ZMin for r in bounds)-lower.BoundBox.ZMax,.70,'0.075 jacket radius, 0.15 routing, 0.475 remaining vertical stack')
        gate(g+' below cap',upper.BoundBox.ZMin-max(r.ZMax for r in bounds),.70,'0.075 jacket radius, 0.15 routing, 0.475 remaining vertical stack')
    assert len(geom(None,'Grip keeper'))+len(geom(None,'parked wedge'))==6
    assert len(geom(None,'Captive axial jaw brake'))==6
    assert len(geom(None,'over-pivot flex'))==6
    write('Fit','Feature|Nominal mm|Allowance mm|Remaining mm|Assumptions',tests)
    print('Fit',len(tests),'minimum conditional gap',min(r[3] for r in tests),flush=True)
    assert all(t[3]>1e-6 for t in tests),[t for t in tests if t[3]<=1e-6]
    bb=[s.optimalBoundingBox(False,False) for g,n,c,s in items if g in ('Lid','Chest')]
    dims=[max(getattr(b,q+'Max') for b in bb)-min(getattr(b,q+'Min') for b in bb) for q in 'XYZ']
    cases=[]
    for name,delta in [('Nominal',0),('Proposed loaded outer gauge',.60),('Illustrative failure',.8)]:
        dd=[t+delta for t in dims];v=math.prod(dd)*1e-6
        cases.append([name,*dd,v,20-v,v<20])
    assert cases[1][-1] and not cases[2][-1],cases
    write('Envelope','Case|Width mm|Depth mm|Height mm|Litres|Headroom L|Under 20 L',cases)
    print('Case',cases,flush=True)
def travel():
    # Rotation with storage wedge removed. Boot and fuse move with the force
    # jaw. Track the sense bundle anchors separately from the free cable.
    data=[]
    for side in (-1,1):
        a=Assembly()
        harness._clip(a,'Probe',side,V(),0)
        centre=V(48,0,0)
        sample=Part.makeCylinder(12.5,34,V(8,0,-17))
        for angle in range(20):
            arms=[]
            for j in (0,1):
                d=2*j-1
                ids=list(range(4*j,4*j+4))
                if d==side:ids += [14]+list(range(20,len(a.items)))
                s=Part.Compound([a.items[i][3].copy() for i in ids])
                s.rotate(centre,harness.Z,-d*angle)
                arms.append(s)
            gap=arms[0].distToShape(arms[1])[0]
            post=Part.Compound(arms).distToShape(sample)[0] if angle>=17 else None
            def rotate(x,y,d):
                return centre+layout.App.Rotation(harness.Z,-d*angle).multVec(V(x,y,12.65)-centre)
            # Polyline around the lock from sense shoe to boot-return shoe.
            points=[rotate(28,-side*9,-side),V(53,-side*9,12.65),rotate(69,side*11,side),rotate(76,side*13.5,side)]
            length=sum((b-a).Length for a,b in zip(points,points[1:]))
            if angle==0:nom=length
            data.append(['P' if side<0 else 'N',angle,gap,post,length,nom-length])
            assert gap>0 and (angle!=19 or post>0)
    write('Jaw','Pole|Half angle deg|Arm gap mm|25 mm round gauge gap mm|Flex polygon mm|Length change to absorb mm',data)
    print('Opening',data[19],data[-1])
if __name__=='__main__':
    travel()
    swept()
    clearance()
