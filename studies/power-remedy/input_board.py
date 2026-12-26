"""R2 upstream 470 uF input array on Control R1. The Q01 study remains separate."""
from variant import k, OUT, ROOT, uid, verify, re, shutil, sys, xy, mm, URL
R=ROOT/'consolidation/source-integration/Control'
B=OUT/'Control'
MPN='GYF1H470MCQ1GS'
LIB='Capacitor_SMD:CP_Elec_6.3x7.7'
positions={'C'+str(7951+i+5*j):(x,y) for j,x in enumerate((54.4,64.25))
           for i,y in enumerate((27,34.5,42.7 if j==0 else 43.3,56.0,65.0))}
def schematic():
    s=(R/'Control.kicad_sch').read_text()
    root=re.search(r'\(uuid "(.*?)"\)',s)[1]
    s=s.replace('(rev "R1")','(rev "R2 / HOLD")').replace('R1     /     HOLD','R2     /     HOLD')
    # Source the actual polarized symbol from the same installed Power schematic.
    p=(OUT/'Power/Power.kicad_sch').read_text()
    sym=p[p.index('(symbol "Device:C_Polarized"'):]
    sym=sym[:sym.index('\n(symbol "Device:',1)]
    sym=sym[:sym.find('\n(symbol "',15)] if '\n(symbol "' in sym[15:] else sym
    element=next(row for row in p.splitlines() if '(property "Reference" "C7901"' in row)
    syms=[]
    for i,r in enumerate(positions):
        x=952.5+(i%5)*40.64;y=1130.3+60.96*(i//5)
        a=element.replace('C7901',r).replace('GYF1J121MCQ1GS',MPN).replace('Capacitor_SMD:CP_Elec_10x10.5',LIB)
        a=a.replace('(project "Power"','(project "Control"').replace(re.search(r'\(uuid "(.*?)"\)',p)[1],root)
        a=re.sub(r'\(uuid "(.*?)"\)',lambda m:'(uuid "'+uid(r if m[1]==uid('C7901') else r+m[1])+'")',a)
        syms.append(re.sub(r'\(at ([0-9.]+) ([0-9.]+) ',lambda m:f'(at {x+float(m[1])-255.27:.4f} {y+float(m[2])-101.60:.4f} ',a))
        for sign,n in [(-1,'BOOST_IN'),(1,'PGND')]:
            syms.append(f'(global_label "{n}" (shape bidirectional) (at {x:.4f} {y+sign*3.81:.4f} 180) (effects (font (size 1.11 1.11)) (justify right)) (uuid "{uid(r+n)}"))')
    syms.append(f'(text "43   /   Input array    •    10 x 47 uF, 50 V    •    BOOST_IN only    /    JP401 OPEN upstream" (exclude_from_sim no) (at 939 1090 0) (effects (font (size 1.85 1.85)) (justify left)) (uuid "{uid("source-note")}"))')
    s=s.replace('(lib_symbols\n','(lib_symbols\n'+sym+'\n').replace('(sheet_instances ','\n'.join(syms)+'\n(sheet_instances ')
    (B/'Control.kicad_sch').write_text(s)
    return root

def route(root):
    dest=B/'Control.kicad_pcb'
    s=(R/dest.name).read_text().replace('R1 / HOLD','R2 / HOLD').replace('CONTROL R1   /','CONTROL R2   /')
    s=s.replace('${KIPRJMOD}/Shapes/','${KIPRJMOD}/../../../consolidation/source-integration/Control/Shapes/')
    dest.write_text(s)
    k.KIID.SeedGenerator(27951)
    b=k.LoadBoard(str(dest))
    def pt(x,y):return xy(100+x,50+y)
    def trace(n,w,*pts):
        for a,c in zip(pts,pts[1:]):
            t=k.PCB_TRACK(b);t.SetLayer(k.B_Cu);t.SetWidth(mm(w))
            t.SetNet(b.FindNet(n));t.SetStart(pt(*a));t.SetEnd(pt(*c));b.Add(t)
    def via(n,p):
        t=k.PCB_VIA(b);t.SetLayerPair(k.F_Cu,k.B_Cu)
        t.SetWidth(k.F_Cu,mm(.6));t.SetDrill(mm(.30))
        t.SetPosition(pt(*p));t.SetNet(b.FindNet(n));b.Add(t)
    for r,(x,y) in positions.items():
        f=k.FootprintLoad('/usr/share/kicad/footprints/Capacitor_SMD.pretty',LIB.split(':')[1])
        f.SetReference(r);f.SetFPIDAsString(LIB);f.SetValue(MPN);f.SetPosition(pt(x,y))
        b.Add(f);f.Flip(pt(x,y),k.FLIP_DIRECTION_TOP_BOTTOM)
        if x>60:f.SetOrientationDegrees(180)
        f.Models().clear()
        model=k.FP_3DMODEL();model.m_Filename='${KIPRJMOD}/'+MPN+'.step';f.Models().push_back(model)
        f.Reference().SetVisible(False);f.Value().SetVisible(False)
        f.SetSheetname('Root');f.SetSheetfile('Control.kicad_sch')
        f.SetPath(k.KIID_PATH('/'+root+'/'+uid(r)))
        for pad in f.Pads():
            pad.SetPinType('passive');pad.SetNet(b.FindNet('BOOST_IN' if pad.GetNumber()=='1' else 'PGND'))
    n='BOOST_IN';g='PGND'
    # A paired internal plane feeds the lower branches without a back-layer detour.
    z=k.ZONE(b);z.SetLayer(k.In3_Cu);z.Outline().NewOutline()
    for x,y in [(48.6,24.8),(69.1,24.8),(69.1,67.5),(48.6,67.5)]:
        z.Outline().Append(pt(x,y))
    z.SetNet(b.FindNet(n));z.SetLocalClearance(mm(.25));z.SetMinThickness(mm(.25))
    z.SetPadConnection(k.ZONE_CONNECTION_FULL);z.SetIslandRemovalMode(k.ISLAND_REMOVAL_MODE_ALWAYS);b.Add(z)
    trace(n,1.8,(51.7,27),(51.7,37.9),(51.7,42.7))
    trace(n,1.3,(51.7,37.9),(50.9,37.9))
    trace(n,1.3,(51.7,37.9),(52.7,37.9))
    trace(n,.7,(51.7,42.7),(50,42.7),(50,44.2))
    for v in [27,34.5]:
        via(n,(50.15,v+1.65));trace(n,.85,(50.15,v),(50.15,v+1.65))
    for v in [27,34.5,43.3,56,65]:
        for x in (67.2,68.1):
            via(n,(x,v+1.55));trace(n,.8,(x,v),(x,v+1.55))
    for v in [56,65]:
        for dy in [-.55,.55]:
            via(n,(49.2,v+dy));trace(n,.6,(49.2,v+dy),(51.7,v+dy))
    trace(g,1.2,(57.1,27),(57.1,34.5),(58.4,35.8),(58.4,41.4),(57.1,42.7))
    trace(g,1.3,(61.55,27),(61.55,43.3))
    for y in [27,34.5,42.7,56,65]:
        trace(g,1.15,(57.1,y),(61.55,y))
    trace(g,1.2,(61.55,56),(61.55,65))
    trace(g,.8,(61.55,56),(63.9,56),(63.9,57.55))
    via(g,(63.9,57.55))
    trace(g,.8,(61.55,27),(60.4,27),(60.4,28.55))
    via(g,(60.4,28.55))
    k.SaveBoard(str(dest),b)
    b=k.LoadBoard(str(dest));b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones())
    k.SaveBoard(str(dest),b);shutil.copy(R/'Control.kicad_pro',B)
def build():
    B.mkdir(parents=True,exist_ok=True)
    shutil.copy(R/'Control.kicad_pro',B)
    for tab in ['fp-lib-table','sym-lib-table']:
        s=(R/tab).read_text().replace('${KIPRJMOD}/','${KIPRJMOD}/../../../consolidation/source-integration/Control/')
        if tab=='sym-lib-table':s=s.rstrip()[:-1]+'\n  (lib (name "Device")(type "KiCad")(uri "${KICAD9_SYMBOL_DIR}/Device.kicad_sym")(options "")(descr "Generic symbols"))\n)\n'
        (B/tab).write_text(s)
    route(schematic())
if __name__=='__main__':
    if '--build' in sys.argv:build()
    verify(B,'Control')
