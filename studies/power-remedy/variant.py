"""Power R2 comparison PCB only. Rebuild from read-only R1 in KiCad 9.0.2."""
import csv, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
from uuid import uuid5, NAMESPACE_URL
import pcbnew as k

D=Path(__file__).resolve().parent
ROOT=D.parents[1]
R=ROOT/'consolidation/source-integration/Power'
OUT=Path(os.environ.get('REMEDY_DIR',D)).resolve()
B=OUT/'Power'
MPN='GYF1J121MCQ1GS'
LIB='Capacitor_SMD:CP_Elec_10x10.5'
URL='https://www.nichicon.co.jp/english/series_items/catalog_pdf/e-gyf.pdf'
locations={'C'+str(7901+j):(round(7.32+13.34*i,3),y) for j,(i,y) in enumerate(
           [(i,31.55) for i in range(1,4)]+[(i,42.65) for i in range(5)])}
def uid(key):
    return str(uuid5(NAMESPACE_URL,'streydog-agent/modular-ups/power-remedy/R2/'+key))

TAB='TO-220-3_Horizontal_TabUp_D140'
NEW=TAB+'_NoBolt'
def retab(s):
    return re.sub(r'\(pad "" np_thru_hole circle\s+\(at 2.54 16.66\).*?\n\s*\)', '',s,flags=re.S).replace('PowerCard:'+TAB,'TabR2:'+NEW)
def guard(s):
    # Move pickup inside the conditional interval. Require calibrated matching.
    for before,after in [('4M080 matched','324k matched'),('3M548 matched','267k matched'),
                         ('400k matched','30k9 matched'),('1907p eff C0G','1913p eff C0G')]:
        assert s.count(before)==2,before
        s=s.replace(before,after)
    return s
def schematic():
    s=(R/'Power.kicad_sch').read_text()
    root=re.search(r'\(uuid "(.*?)"\)',s)[1]
    sym=next(x for x in s.splitlines() if '(property "Reference" "C502"' in x)
    # Remove the split branch and its four-terminal series element, including all NC flags.
    s=s[:s.index('(wire (pts (xy 48.26 468.63)')]+s[s.index('(wire (pts (xy 59.69 490.22)'):]
    s=s[:s.index('(symbol (lib_id "R1:Unit_R580"')]+s[s.index('(symbol (lib_id "R1:Unit_J7825"'):]
    s=s[:s.index('(symbol "R1:Unit_R580"')]+s[s.index('(symbol "R1:Unit_J7825"'):]
    s=s.replace('Positive spur only','Distributed reservoir and direct proof   /   8 x 120 uF, 63 V')
    s=s.replace('CAP_P','HV_LOCAL').replace('R1 / HOLD','R2 / HOLD')
    s=s.replace('820 uF, 80 V local polymer','960 uF, 63 V GYF array')
    s=s.replace('C502     /     820 µF, 80 V polymer','C7901–08     /     120 µF each, 63 V')
    s=s.replace('Confirm C502 ripple','Confirm GYF array ripple')
    def cap(r,x,y):
        a=sym.replace('C502',r).replace('APL90A821LH080',MPN).replace('PowerCard:CP_APL90_LH_Formed_P10',LIB)
        a=a.replace('https://content.kemet.com/datasheets/KEM_A4121_APL90.pdf',URL)
        a=re.sub(r'\(uuid "(.*?)"\)',lambda m:'(uuid "'+uid(r if '35f0a80e-' in m[1] else r+m[1])+'")',a)
        return re.sub(r'\(at ([0-9.]+) ([0-9.]+) ',lambda m:f'(at {x+float(m[1])-255.27:.4f} {y+float(m[2])-101.6:.4f} ',a)
    parts=[]
    for i,r in enumerate(list(locations)[1:]):
        x=101.60+i%3*33.02
        y=482.60+i//3*40.64
        parts.append(cap(r,x,y))
        for side,n in [(-1,'HV_LOCAL'),(1,'PGND')]:
            parts.append(f'(label "{n}" (at {x:.4f} {y+side*3.81:.4f} 0) (effects (font (size 1.14 1.14)) (justify left bottom)) (uuid "{uid(r+n)}"))')
    s=s.replace(sym,cap('C7901',255.27,101.6))
    s=s[:s.index('(wire (pts (xy 59.69 490.22)')]+'\n'.join(parts)+'\n'+s[s.index('(wire (pts (xy 59.69 490.22)'):]
    (B/'Power.kicad_sch').write_text(guard(retab(s)))
    return root

def mm(x):
    return k.FromMM(x)
def xy(x,y):
    return k.VECTOR2I(mm(x),mm(y))

def board(root):
    # Relative references survive a clean checkout with both comparison projects.
    dest=B/'Power.kicad_pcb'
    s=(R/dest.name).read_text().replace('R1 / HOLD','R2 / HOLD')
    s=s.replace('${KIPRJMOD}/Shapes/','${KIPRJMOD}/../../../consolidation/source-integration/Power/Shapes/')
    for name in ['C502','R580']:
        anchor=s.index('(property "Reference" "'+name+'"')
        s=s[:s.rindex('\n\t(footprint ',0,anchor)]+s[s.index('\n\t)',anchor)+3:]
    s=re.sub(r'\(gr_text "(?:C502\+|POWER    /    820 uF    80 V|U501    /    M11)".*?\n\t\)', '',s,flags=re.S)
    s=s.replace('APL90    /    REVIEW','R2    /    DESIGN')
    dest.write_text(guard(retab(s)))
    k.KIID.SeedGenerator(27901)
    b=k.LoadBoard(str(dest))
    HV='/HV_LOCAL'
    refs=list(b.GetFootprints());zs=list(b.Zones());ts=list(b.GetTracks())
    def trace(net,layer,w,*pts):
        for p,q in zip(pts,pts[1:]):
            t=k.PCB_TRACK(b);t.SetLayer(layer);t.SetWidth(mm(w))
            t.SetNet(b.FindNet(net));t.SetStart(xy(*p));t.SetEnd(xy(*q));b.Add(t)
    def via(net,x,y):
        t=k.PCB_VIA(b);t.SetLayerPair(k.F_Cu,k.B_Cu)
        t.SetWidth(k.F_Cu,mm(.65));t.SetDrill(mm(.30))
        t.SetPosition(xy(x,y));t.SetNet(b.FindNet(net));b.Add(t)
    for r in ['J7825','J7827']:
        f=next(f for f in refs if f.GetReference()==r)
        f.SetValue('HV_LOCAL')
        f.FindPadByNumber('1').SetNet(b.FindNet(HV))
    for t in ts:
        n=t.GetNetname()
        if n=='/CAP_P':
            b.Remove(t)
        elif n==HV and isinstance(t,k.PCB_VIA) and t.GetStart().y==mm(23.85) and t.GetStart().x<mm(5):
            b.Remove(t)
        elif n=='/OVP_B' and t.GetLayer()==k.B_Cu and t.GetStart().y>=mm(19.65) and t.GetStart().y<mm(44.5):
            b.Remove(t)
    for z in zs:
        n=z.GetNetname()
        if n=='/CAP_P' or n==HV and z.GetLayer()==k.F_Cu and z.Outline().Outline(0).CPoints()[0].x<mm(3):
            b.Remove(z)
        elif n==HV and z.GetLayer()==k.In2_Cu:
            pts=[(.8,20.5),(7.9,20.5),(7.9,18.4),(35.8,18.4),(35.8,22.35),
                 (22.5,22.35),(22.5,29.2),(67.2,29.2),(67.2,44),(.8,44)]
            z.Outline().RemoveAllContours();z.Outline().NewOutline()
            for p in pts:z.Outline().Append(xy(*p))
        elif n=='/PGND' and z.GetLayer()==k.In1_Cu:
            pts=[(7,.65),(61,.65),(61,7),(67.35,7),(67.35,55.3),(.7,55.3),(.7,7)]
            z.Outline().RemoveAllContours();z.Outline().NewOutline()
            for p in pts:z.Outline().Append(xy(*p))
    # Two distinct out-and-back pairs from the uninterrupted local bus.
    trace(HV,k.F_Cu,.45,(1.85,39),(1.85,50.15))
    trace(HV,k.F_Cu,.24,(3.32,39),(3.32,52.33),(1.85,53.8))
    via(HV,1.85,39);via(HV,3.32,39)
    trace('/OVP_B',k.B_Cu,.22,(7.42,19.65),(7.42,34.5),(9.92,37),(45.9,37),(47.8,38.9),(47.8,43.75),(48.55,44.5))
    for r,(x,y) in locations.items():
        f=k.FootprintLoad('/usr/share/kicad/footprints/Capacitor_SMD.pretty',LIB.split(':')[1])
        f.SetReference(r);f.SetFPIDAsString(LIB);f.SetValue(MPN);f.SetPosition(xy(x,y))
        b.Add(f);f.Flip(xy(x,y),k.FLIP_DIRECTION_TOP_BOTTOM)
        f.Models().clear()
        model=k.FP_3DMODEL();model.m_Filename='${KIPRJMOD}/'+MPN+'.step';f.Models().push_back(model)
        f.Reference().SetVisible(False);f.Value().SetVisible(False)
        f.SetSheetname('Root');f.SetSheetfile('Power.kicad_sch')
        f.SetPath(k.KIID_PATH('/'+root+'/'+uid(r)))
        for pad in f.Pads():
            n=HV if pad.GetNumber()=='1' else '/PGND'
            pad.SetPinType('passive');pad.SetNet(b.FindNet(n))
            u,v=k.ToMM(pad.GetPosition())
            for a in [-1,1]:
                ty=v+(2 if y<35 else -2)
                via(n,u+a,ty)
                trace(n,k.B_Cu,.65,(u+a,v),(u+a,ty))
    k.SaveBoard(str(dest),b)
    b=k.LoadBoard(str(dest))
    b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones())
    k.SaveBoard(str(dest),b)
    shutil.copy(R/'Power.kicad_pro',B)
def build():
    B.mkdir(parents=True,exist_ok=True)
    for n in ['Power.kicad_pro','sym-lib-table','Power.kicad_sym','R1.kicad_sym']:
        shutil.copy(R/n,B)
    tab=(R/'fp-lib-table').read_text().replace('${KIPRJMOD}/','${KIPRJMOD}/../../../consolidation/source-integration/Power/')
    (B/'TabR2.pretty').mkdir(exist_ok=True)
    old=(R/'PowerCard.pretty'/(TAB+'.kicad_mod')).read_text().replace('Modified pins','R2 removed nonplated mounting hole. Modified pins')
    (B/'TabR2.pretty'/(NEW+'.kicad_mod')).write_text(retab(old).replace(TAB,NEW).replace('\n\t\n','\n\n'))
    tab=tab.rstrip()[:-1]+'  (lib (name TabR2)(type KiCad)(uri "${KIPRJMOD}/TabR2.pretty")(options "")(descr "No through stud"))\n)\n'
    (B/'fp-lib-table').write_text(tab)
    board(schematic())
def verify(B=B,base="Power"):
    for kind,action,opts in [('sch','erc',[]),('pcb','drc',['--schematic-parity'])]:
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'result.txt'
            rc=subprocess.run(['kicad-cli',kind,action,'--exit-code-violations',*opts,'-o',str(f),str(B/(base+'.kicad_'+kind))])
            print(f.read_text()[:3500],flush=True)
            rc.check_returncode()
if __name__=='__main__':
    if '--build' in sys.argv:build()
    verify()
