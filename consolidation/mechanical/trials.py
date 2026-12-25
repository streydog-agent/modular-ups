"""Additional geometric trials. These shapes are excluded from the installed solids."""
from pathlib import Path
from base import Part, V
from screen import rows

def ramp(x,shift):
    # Stepped-height packaging envelope, not a formed conductor specification.
    # Includes a small stand-off from F.Cu outside the solder land.
    def section(x,y,z):
        w,h=2.1,1.4
        a=[V(X,y,Z) for X,Z in [(x-w,z),(x+w,z),(x+w,z+h),(x-w,z+h)]]
        return Part.makePolygon(a+a[:1])
    return Part.makeLoft([section(x,115,90.55),section(x,111,90.55),
                          section(x+shift,105.4,94.8),section(x+shift,100,94.8)],True,True)

def tests(pieces,exits,bb,overlap):
    table=[];single=[]
    bounds=[bb(obj[3]) for obj in pieces]
    def trial(key,label,geom,one=False,prior=()):
        assert geom.isValid()
        bounds_trial=bb(geom)
        hits=[]
        for (g,n,c,s,kind),bound in zip(pieces,bounds):
            if one and g in ('Control','Power','Supports'):continue
            if not overlap(bound,bounds_trial):continue
            if kind=='lands':
                vol=sum(q.common(geom).Volume for q in s.Solids if overlap(bb(q),bounds_trial))
            else:vol=geom.common(s).Volume
            if vol>.00001:hits.append((n,vol))
        for r,s in prior:
            if not overlap(bb(s),bounds_trial):continue
            vol=s.common(geom).Volume
            if vol>.00001:hits.append((r,vol))
        out=single if one else table
        out.append([key,label,*[round(t,4) for t in bounds_trial],len(hits),
                    round(sum(v for n,v in hits),5),' / '.join(n for n,v in hits),'HOLD'])
    trial('Upper shared plane','70 x 138 at power height',Part.makeBox(70,138,1.6,V(8,25,88.9)),True)
    trial('Middle plane','70 x 138 at middle of housing',Part.makeBox(70,138,1.6,V(8,25,52)),True)
    trial('Vertical plane','138 x 84, long axis',Part.makeBox(1.6,138,84,V(42.2,25,11)),True)
    # A bare lower sheet can clear. Check instead where the *horizontal* cans
    # would be with the present rear mounting moved onto the floor card.
    for y in (140,155):
        trial('Lower shared plane','13 mm can above floor card at y='+str(y),
              Part.makeCylinder(6.5,42,V(12.5,y,22.5),V(1,0,0)),True)
    straps=[];control=[]
    for name,ref,pin,net,x,y,z,*_ in exits:
        if ref not in ('J551','J552','J553','J554','J560','J561','J562','J563'):continue
        if name=='Control':
            end=22 if ref in ('J560','J561') else 139
            cyl=Part.makeCylinder(1.8,abs(y-end),V(x,min(y,end),z-1.85),V(0,1,0))
            trial(ref,'3.6 mm wire to local edge',cyl,prior=control)
            control.append((ref,cyl))
        if name=='Power':
            cyl=Part.makeCylinder(1.8,y-100,V(x,100,z+1.85),V(0,1,0))
            trial(ref,'3.6 mm straight wire',cyl)
            strap=ramp(x,{'J551':-3.5,'J554':3.5}.get(ref,0))
            trial(ref,'4.2 x 1.4 transition envelope',strap,prior=straps)
            straps.append((ref,strap))
    keys='case,trial,x0,y0,z0,x1,y1,z1,overlaps,total_overlap_mm3,obstacles,release'
    rows('TerminalTrials.csv',keys,table)
    rows('SinglePlaneTrials.csv',keys,single)
    assert len(table)==12 and all(r[8]>0 for r in single)
    assert all((r[8]>0)==('straight wire' in r[1]) for r in table)
    # Separate overlay. These are neither approved conductors nor part of the nominal STEP.
    Part.Compound([s for _,s in straps+control]).exportStep(str((Path(__file__).resolve().parent/'ExitStudy.step')))
    return table
