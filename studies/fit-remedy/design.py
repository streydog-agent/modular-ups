"""FM01 keyed blank, case relief, adverse studies and installed comparisons."""
from data import *
confirm()
if '--verify' in sys.argv:
    import FreeCAD as App, Part
    from FreeCAD import Vector as V
    def box(x,y,z,w,d,h):return Part.makeBox(w,d,h,V(x,y,z))
    def limits(s):
        b=s.optimalBoundingBox(False,False)
        return (b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax)
    INK=TEAL=GREY=ORANGE=''
else:
    from native import *
from itertools import combinations
import itertools
AX=V(1,0,0)
def bore(x,y,z,r,h):
    return Part.makeCylinder(r,h,V(x,y,z),AX)
def printdims(s):
    return [round(z,5) for z in limits(s)]
def assemble():
    # H10 remains closed. Datum X-77 is the back outside face.
    liner=box(-78,217,33,1,44,30)
    plate=box(-82.4,217,33,4.4,44,30)
    key=box(-84,220,36,1.6,40,24)
    parts=[]
    for i,(y,z) in enumerate([(229,42),(250,54)]):
        # Each press pad finishes at the seated switch plane. The uncompressed tappet
        # projection and its return must be contained by the switch RFQ.
        plate=plate.cut(box(-82.6,y-5.8,z-4.3,4.8,11.6,8.6))
        key=key.fuse(bore(-82.4,y,z,1.6,1.4))
        parts.append(('S9001'+str(1+i)+' / seated switch RFQ',box(-81,y-5.5,z-4,2.5,11,8),ORANGE))
    for y,z,d,h in [(224,50,4,3),(248,41,6,2)]:
        key=key.fuse(box(-82.4,y,z,3,d,h))
        plate=plate.cut(box(-82.5,y-.2,z-.2,3.7,d+.4,h+.4))
    for side,y in [('A',223),('B',257)]:
        # Blind retainer with pilot boss on a bonded frame. Nominal unthreaded envelope.
        key=key.cut(bore(-84.1,y,48,1.4,2)).cut(bore(-84.1,y,48,2.2,.8))
        plate=plate.cut(bore(-82.5,y,48,1.25,4.1))
        screw=bore(-83.3,y,48,1.25,4.6).fuse(bore(-84,y,48,2,.7))
        parts.append(('B03'+side+' / captive insulating retainer RFQ',screw,TEAL))
    return [('B01 / closed back',liner,GREY),('B02 / keyed guide',plate,INK),
            ('M3501 / two different ribs and two bosses',key.removeSplitter(),TEAL)]+parts

def packed(s):
    t=s.copy()
    t.rotate(V(),V(0,0,1),90)
    t.translate(V(299,262,6))
    return t

def case():
    # Same internal aperture and vertical seating. Retain all interior geometry.
    out=[]
    for q in read('compact-kit/Packed.csv'):
        item=q['item']
        if item not in ('C01','C02','C08','C09','C10','C11','L01','L02','L03'):continue
        x,y,z,X,Y,Z=bounds(q)
        if item in ('C01','C02','L01','L02','L03'):
            if item=='C01':z=1.4
            o=box(.5,1,z,313,280,Z-z)
            o=o.makeFillet(10.5,[e for e in o.Edges if e.BoundBox.ZLength>0])
            if item in ('C02','L01','L02'):
                hole=box(3,3,z-1,308,276,Z-z+2)
                hole=hole.makeFillet(8,[e for e in hole.Edges if e.BoundBox.ZLength>0])
                o=o.cut(hole)
        else:
            low=281 if item=='C10' else .5
            o=box(x,low,z,X-x,.5,Z-z)
            o=o.makeFillet(.15,o.Edges)
        out.append((q['key']+' / '+item+' / '+q['title'],o,TEAL if item.startswith('C0') and item not in ('C01','C02') else GREY))
    return out

def motion(items):
    key=items[2][1]
    receiver=Part.makeCompound([items[i][1] for i in [0,1,3,4]])
    checks=[]
    for kind in ('normal','reversed','wrong shift'):
        for gap in (5,3.5,3,2.5,2,1,.5,.2,.1,0):
            k=key.translated(V(-gap,0,0))
            if kind=='reversed':k.rotate(V(0,240,48),AX,180)
            if kind=='wrong shift':k.translate(V(0,.55,0))
            v=k.common(receiver).Volume
            dist=k.distToShape(receiver)[0]
            checks.append([kind,gap,round(v,7),round(dist,7),'stop before contact' if v>1e-5 else 'no volume overlap','HOLD'])
        if (kind=='normal') != (v<1e-5):raise ValueError((kind,v))
    save('Entry','pose gap_mm overlap_mm3 clearance_mm mechanical_screen status',checks)

def reopen(pose):
    # Read native BReps without creating a GUI context for the baseline.
    import zipfile,xml.etree.ElementTree as ET
    shapes={}
    with zipfile.ZipFile(ROOT/('compact-kit/'+pose+'.FCStd')) as z:
        for o in ET.fromstring(z.read('Document.xml')).findall('./ObjectData/Object'):
            path=o.find("./Properties/Property[@name='Shape']/Part")
            if path is None:continue
            def field(k):return o.find("./Properties/Property[@name='"+k+"']/String").get('value')
            unit=field('Label').split('  /  ')[0];keys=field('Members').split()
            compound=Part.Shape()
            compound.importBrepFromString(z.read(path.get('file')).decode('ascii'))
            children=compound.childShapes()
            if len(children)!=len(keys):raise ValueError((field('Label'),len(children),len(keys)))
            for k,s in zip(keys,children):
                shapes[unit+'/'+k]=s
    return shapes

def challenge(items,repl):
    # K01 positive-volume screen and nearest unmodified non-host within 4 mm.
    report=[]
    for pose in ('Packed','Deployed'):
        f=packed if pose=='Packed' else (lambda t:t)
        bodies={a.split()[0]:f(b) for a,b,_ in items}
        measured=Part.makeCompound(list(bodies.values()))
        K=reopen(pose)
        original={q['unit']+'/'+q['key']:q for q in read('compact-kit/'+pose+'.csv')}
        if set(original)!=set(K):raise ValueError('K01 occurrence mismatch')
        omitted={'Head/MECH_Shutter','Head/MECH_Shutter001'}
        replacement={a.split()[0]:s for a,s,_ in repl} if pose=='Packed' else {}
        for k,q in original.items():
            if q['key'] in replacement:K[k]=replacement[q['key']]
        for probe,geom,exclude in [('M3501',measured,omitted)] + ([(k,v,set()) for k,v in replacement.items()] if replacement else []):
            bb=limits(geom)
            near=tuple(a+(-4 if i<3 else 4) for i,a in enumerate(bb))
            tested=0;clash=0
            clear=[]
            for uid,row in original.items():
                if row['key']==probe or uid in omitted or uid in exclude:continue
                if not intersects(near,bounds(row)):continue
                if probe in ('K028','K139','K140'):
                    x,y,z,X,Y,Z=bounds(row)
                    if (x>=11 and X<=303 and y>=3 and Y<=279) or (x>=3 and X<=311 and y>=11 and Y<=271):continue
                if not intersects(near,limits(K[uid])):continue
                tested+=1
                if intersects(bb,limits(K[uid])):
                    v=geom.common(K[uid]).Volume
                    if v>1e-5:raise ValueError((pose,probe,uid,v))
                if probe=='M3501' and row['unit']!='Head':
                    clear.append((geom.distToShape(K[uid])[0],uid))
            gap,item=min(clear) if clear else (None,'')
            report.append([pose,probe,*printdims(geom),tested,clash,item,'' if gap is None else round(gap,5),'HOLD'])
        if replacement:
            affected=[limits(s) for s in replacement.values()]
            unaffected=[bounds(q) for u,q in original.items() if q['key'] not in replacement and u not in omitted]
            spans=[max(a[k+3] for a in affected+unaffected)-min(a[k] for a in affected+unaffected) for k in range(3)]
            if any(abs(a-b)>1e-6 for a,b in zip(spans,[313,281,222.6])):raise ValueError(spans)

    save('Geometry','pose key x0 y0 z0 x1 y1 z1 nearby_occurrences clashes nearest_other_unit_within_4_box gap_mm status',report)

def main():
    items=assemble()
    repl=case()
    reopen_rows=[]
    for name,parts in [('CompactKey',items),('KeyPacked',[(a,packed(s),c) for a,s,c in items]),('Relief',repl)]:
        reopen_rows+=create(HERE,name,parts)
    save('KeyReopen','name format solids volume_mm3 difference_mm3 max_axis_delta_mm status',reopen_rows)
    save('Profiles','feature x0 y0 z0 x1 y1 z1 volume_mm3 status',[[name,*printdims(s),round(s.Volume,6),'HOLD'] for name,s,c in items+repl])
    motion(items)
if __name__=='__main__':
    if '--verify' in sys.argv:challenge(assemble(),case())
    else:main()
