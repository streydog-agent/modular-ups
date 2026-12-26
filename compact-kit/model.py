"""K01 integration master. Geometry in mm. +X from controller to last station."""
from pathlib import Path
from collections import defaultdict,Counter
from dataclasses import dataclass,replace
import sys,csv,zipfile,xml.etree.ElementTree as ET,json,itertools,math,os
D=Path(__file__).resolve().parent
R=D.parent
T=R/'studies/kit-tolerances'
M=R/'manufacturing/kit-hardware'
S=R/'consolidation/source-integration'
I=R/'consolidation/interfaces'
F=R/'studies/source-floorplan'
L=R/'l32/mechanical/source'
sys.path[:0]=[str(F),str(L),str(M)]
from base import App,Part,V,palette,Assembly
import case,dock,inverter,harness,layout,models,spec
def rows(p):
    with open(p) as f:return list(csv.DictReader(f))
def write(p,columns,data):
    with open(p,'w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(columns.split());w.writerows(data)
def rgb(c):return tuple(int(c[i:i+2],16)/255 for i in (0,2,4))
def bounds(s):
    b=s.optimalBoundingBox(False,False)
    return tuple(round(i,6) for i in (b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax))
def positive(a,b):
    return all(min(a[i+3],b[i+3])-max(a[i],b[i])>1e-6 for i in (0,1,2))
def apply(s,pl):
    # Share immutable geometry between occurrences, preserving STEP instancing.
    q=s.translated(V(0,0,0))
    q.Placement=pl.multiply(s.Placement)
    return q
def paint(p):
    with zipfile.ZipFile(p) as z:
        root=ET.fromstring(z.read('GuiDocument.xml'))
        colors={}
        for v in root.iter('ViewProvider'):
            e=v.find(".//Property[@name='ShapeAppearance']/MaterialList")
            if e is not None:
                colors[v.get('name')]=z.read(e.get('file'))[9:12][::-1].hex().upper()
        return colors
@dataclass
class Piece:
    unit:str
    family:str
    key:str
    title:str
    color:str
    shape:object
    part:str=''
    def placed(self,unit,pose):
        return replace(self,unit=unit,shape=apply(self.shape,pose))
    @property
    def uid(self):return self.unit+'/'+self.key

def copper():
    """R1 numbered copper only. Keep through pads on both faces. Merge shared paddles."""
    groups=defaultdict(list)
    cache={}
    for p in rows(D/'Lands.csv'):
        card,ref,pin,face=[p[k] for k in ('board','ref','pin','face')]
        u,v,w,d,r,h=(float(p[k]) for k in ('u','v','width','depth','corner','drill'))
        if card=='Control':x,y,z=8+u,25+v,13.95 if face=='F.Cu' else 15.6
        else:x,y,z=77-u,107+v,90.5 if face=='F.Cu' else 88.85
        k=(w,d,r,h)
        if k not in cache:
            if abs(r-w/2)<1e-6 and w==d:a=Part.makeCylinder(r,.05)
            else:
                a=Part.makeBox(w,d,.05,V(-w/2,-d/2,0))
                if r:a=a.makeFillet(min(r,.499999*min(w,d)),[e for e in a.Edges if e.BoundBox.ZLength>.049])
            if h:a=a.cut(Part.makeCylinder(h/2,.2,V(0,0,-.05)))
            cache[k]=a
        a=cache[k].translated(V(x,y,z))
        if p['type']=='6':
            # Custom LFPAK drain extension per Control.kicad_pcb. Internal paste
            # segments sit within the continuous copper and must not count twice.
            assert (ref,pin) in [('Q561','5'),('Q562','5')]
            ext=Part.makeBox(8.6,1.76,.05,V(x-4.3,y-(3.63 if ref=='Q561' else -1.87),z))
            a=a.fuse(ext).removeSplitter()
        groups[card,ref,pin,face].append(a)
    lands=defaultdict(list)
    for (card,ref,pin,face),parts in groups.items():
        if len(parts)>1:parts=[parts[0].multiFuse(parts[1:]).removeSplitter()]
        lands[card]+=parts
    return {card:Part.makeCompound(pads) for card,pads in lands.items()}

def core():
    parts=[];lands=copper()
    for name,unit in [('source','Source'),('controller','Head')]:
        path=R/'housings'/name
        drawing=path/'Assembly.FCStd'
        colors=paint(drawing)
        counts={p['item'] for p in rows(path/'Parts.csv')}
        doc=App.openDocument(str(drawing));doc.recompute()
        inventory=rows(path/'Inventory.csv')
        assert set(p['object'] for p in inventory)=={p.Name for p in doc.Objects if p.Name.startswith('MECH_')}
        for p in inventory:
            key,family,n=p['object'],p['group'],p['label']
            o=doc.getObject(key);s=o.Shape
            assert len(s.Solids)==int(p['solids']),(key,n,o.Label)
            c=colors[key]
            code=n.split('  /  ')[0] if n.split('  /  ')[0] in counts else ''
            if name=='controller' and key=='MECH_Reserved003':
                assert '75 W AUX' in n
                continue
            if name=='source':
                if key=="MECH_Boards003":
                    assert code=="S21"
                    s=s.translated(V(0,-7,0))
                if n.startswith('Terminal lands'):
                    key,n,s='R1_'+family+'_Lands','R1 numbered lands',lands[family]
                if n.startswith('R501 '):
                    row=models.idx['R501']
                    assert row['package']=='WSK2512_T119_R1'
                    key,n,s='R1_R501','R501 / WSK25125L000DEA',models.install(models.package(row),row)
            parts.append(Piece(unit,family,key,n,c,s,code))
        App.closeDocument(doc.Name)
    doc=App.openDocument(str(F/'Additions.FCStd'))
    additions=rows(F/'Added.csv')
    assert len(additions)==120
    for p in additions:
        ref=p['ref'];o=doc.getObject('R1_'+ref)
        assert len(o.Shape.Solids)==int(p['solids']) and models.idx[ref]['dnp']=='0'
        c='ink' if ref[0] in 'UQX' else 'gold' if ref[0]=='C' else 'signal'
        parts.append(Piece('Source',p['board'],o.Name,o.Label,palette[c],o.Shape))
    App.closeDocument(doc.Name)
    solids=Part.read(str(I/'Carrier/Installed.step')).Solids
    assert len(solids)==8
    for p in rows(I/'Carrier/Installed.csv'):
        k=p['Feature'];count=int(p['Solids']);chunk,solids=solids[:count],solids[count:]
        s=Part.makeCompound(chunk)
        assert max(abs(a-float(p[x])) for a,x in zip([getattr(s.BoundBox,k+d) for d in ('Min','Max') for k in 'XYZ'],'Xmin Ymin Zmin Xmax Ymax Zmax'.split()))<.001
        c={'Carrier':'pcb','Film':'seal','Bridge':'trim'}.get(k,'red')
        parts.append(Piece('Head','I1','I1_'+k,'S05 / '+k,palette[c],s))
    assert not solids
    return parts

def joint(a,common,unit,role):
    """Match the M01 drawing for every removable face. No old latch approximations."""
    for p in common:
        if p.unit!='Source' or not p.part.startswith('D'):continue
        B=p.shape.BoundBox.XMax>40
        if B!=(role=='B'):continue
        s=p.shape.translated(V(-86 if B else 0,0,0))
        a.append(replace(p,unit=unit,shape=s))

def hardware(common):
    # Both transit guards are dry. Only the coded tail carries a laminate.
    parts=[]
    path=R/'consolidation/tail/Tail.FCStd'
    colors=paint(path)
    doc=App.openDocument(str(path))
    for o in doc.Objects:
        if o.TypeId!='Part::Feature':continue
        i=int(o.Name[4:] or 0)
        if 4<=i<=9: continue
        family='Board' if 20<=i<=60 else ('Housing' if i>=15 else 'Connector')
        parts.append(Piece('Tail',family,o.Name,o.Label,colors[o.Name],o.Shape))
    App.closeDocument(doc.Name)
    for unit,role in [('Tail','A'),('CoverA','B'),('CoverB','A')]:joint(parts,common,unit,role)
    a=Assembly();dock.cover_a(a);dock.cover_b(a);case.storage(a);inverter.build(a)
    for i,(g,n,c,s) in enumerate(a.items):
        if g.startswith('Cover'):
            if not n.startswith(('Plain nonconducting','Transport cover','Cold transit guard','Storage stripe','J18','J38','Clock','Isolated','Plain clock')):continue
        if g=='Chest' and n=='Head foot pocket' and s.BoundBox.XMin<100:s.translate(V(6,0,0))
        if n in ['Source foot pocket','Front sill buffer','Rear sill buffer','Source roof edge snubber']:s.translate(V(3,0,0))
        # A rigid latch anchored to the lower tub cannot trap the lift-off lid.
        # The latch bodies are removable before opening.
        if 'latch' in n.lower():g='Clips'
        if n.startswith('Edge nut'):
            # K01-07 major thread envelope, in place of the L32 clearance bore.
            x,y,z,X,Y,Z=bounds(s)
            s=inverter._rounded(x,y,z,X-x,Y-y,Z-z,.3).cut(Part.makeCylinder(2,6,V((x+X)/2,(y+Y)/2,z-1)))
        parts.append(Piece(g,'Structure','K%03d'%i,n,palette[c],s))
    # Four structural ledges support the tray even after both load groups come out.
    for i,(x,y) in enumerate(((3,42),(3,195),(304,176),(304,229))):
        parts.append(Piece('Chest','Structure','Ledge'+str(i),'Tray seat',palette['trim'],
                           Part.makeBox(7,40,6,V(x,y,114))))
    # Thin removable shipping shields on the force ports and shuttered inverter faces.
    for j in range(3):
        parts.append(Piece('Blank'+str(j+1),'Protection','J101','J101 dead guard',palette['blue'],
                           Part.makeBox(42,1,40,V(22,-1,30))))
    parts.append(Piece('BlankHead','Protection','H405','Head DC guard',palette['blue'],dock._rounded(-80.75,31,11,.75,98,74,3)))
    parts.append(Piece('BlankAC','Protection','A405','Inverter DC guard',palette['blue'],dock._rounded(0,31,11,.5,98,74,3)))
    for p in parts:p.part=spec.item(p)
    assert set(spec.catalog)=={p.part for p in parts if p.part in spec.catalog}
    return parts

def pose(g,packed):
    if packed:
        if g.startswith('Blank'):
            g={'BlankHead':'Head','BlankAC':'Inverter'}.get(g,'Source'+g[-1])
        pl=layout.pose(g,True,3)
        if g.startswith('Source') or g in ['CoverA','Tail']:pl.Base=pl.Base+V(3,0,0)
        return pl
    if g.startswith('Source') or g.startswith('Harness') or g in ['Inverter','Tail','Head']:return layout.pose(g,False,3)
    # Keep every transport part in a separate, empty chest to the left.
    drop={'CoverA':(24,6,-4),'CoverB':(275,6,-4),'BlankHead':(29,120,44),'BlankAC':(108,120,124.5),
          'Blank1':(185,216,125),'Blank2':(185,258,125),'Blank3':(185,300,125)}
    rot=App.Rotation()
    if g.startswith('Blank'):rot=App.Rotation(V(0,1,0) if g in ('BlankHead','BlankAC') else V(1,0,0),90)
    return App.Placement(V(-740,0,0)+V(*drop.get(g,(0,0,0))),rot)

def assemble(common,accessories,packed):
    parts=[]
    for p in common+accessories:
        for g in (('Source1','Source2','Source3') if p.unit=='Source' else [p.unit]):
            parts.append(p.placed(g,pose(g,packed)))
    a=Assembly();harness.build(a,packed)
    for i,(g,n,c,s) in enumerate(a.items):
        parts.append(Piece(g,'Cable' if 'OD 6.5' in n else 'Clamp','H%03d'%i,n,palette[c],s).placed(g,pose(g,packed)))
    sys.path.insert(0,str(R/'studies/source-wiring'))
    import loom
    for unit,n,c,s in loom.extra(packed):
        parts.append(Piece(unit,'W01','W01_'+n.split()[0],n,c,s))
    assert len(set(p.uid for p in parts))==len(parts)
    return parts
