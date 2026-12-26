"""Produce a separate R501 fit study from Control R1. KiCad 9.0.2. Run in a clean writable checkout."""
from pathlib import Path
from uuid import NAMESPACE_DNS,uuid5
import re,shutil,sys,os,tempfile,subprocess as sp
import pcbnew as p

D=Path(__file__).resolve().parent
R=D.parents[1]/'consolidation/source-integration/Control'
B=D/'Control'
MPN='CSS4J-4026K-5L00F'
OLD='WSK2512_T119_R1'
NEW='CSS4J_4026_K_Q01'
def uid(k):return str(uuid5(NAMESPACE_DNS,'modular-ups/shunt-selection/Q01/'+str(k)))
def feature(l,lib):
    a=0 if lib else 270
    out=[]
    for lay,w,h in [('F.Fab',5.03,3.3),('F.CrtYd',5.65,4.)]:
        out.append(f'(fp_rect (start {-w} {-h}) (end {w} {h}) (stroke (width 0.05) (type solid)) (fill none) (layer "{lay}") (uuid "{uid(lay)}"))')
    out.append(f'(fp_circle (center -5.93 0.85) (end -5.76 0.85) (stroke (width 0.12) (type solid)) (fill yes) (layer "F.SilkS") (uuid "{uid("dot")}"))')
    for k,y,h in [(1,.85,5.6),(2,-3.20,.9),(3,-3.20,.9),(4,.85,5.6)]:
        x=-4.025 if k<=2 else 4.025
        extra='' if lib else re.search(r'\(net .*?\(pintype "passive"\)',l.split(f'(pad "{k}"')[1],flags=re.S)[0]
        out.append(f'(pad "{k}" smd rect (at {x} {y} {a}) (size 2.55 {h}) (layers "F.Cu" "F.Mask" "F.Paste") {extra} (uuid "{uid(k)}"))')
    out.append('(model "${KIPRJMOD}/Shapes/CSS4J.step" (offset (xyz 0 0 0.1))(scale (xyz 1 1 1))(rotate (xyz 0 0 0)))')
    return '\n'.join(out)+'\n)'
def route():
    path=B/'Control.kicad_pcb'
    board=p.LoadBoard(str(path)); tracks=list(board.GetTracks())
    def loc(x,y):return p.VECTOR2I(p.FromMM(x+100),p.FromMM(y+50))
    ids={}
    board.FindFootprintByReference("R501").SetPosition(loc(55,77.5))
    shifted=0
    for via in tracks:
        if isinstance(via,p.PCB_VIA) and via.GetNetname()=='LV_FAST' and via.GetStart().y==p.FromMM(122.7):
            via.SetPosition(p.VECTOR2I(via.GetStart().x,p.FromMM(121.2)));shifted+=1
    assert shifted==4
    gone=0
    for t in tracks:
        if isinstance(t,p.PCB_VIA) or t.GetLayer()!=p.F_Cu:continue
        name=t.GetNetname()
        if name in ('CSB1','CSA1') or (name in ('L_IN','LV_FAST') and t.GetStart().y>p.FromMM(123.5) and t.GetStart().x>p.FromMM(148)):
            board.Remove(t);gone+=1
    assert gone==12,gone
    for net,width,points in (
        ('LV_FAST',.20,[(54.15,73.475),(51.9,73.475),(51.375,74),(47.5,74)]),
        ('L_IN',.20,[(54.15,81.525),(51.9,81.525),(49.425,84),(47.5,84)]),
        ('CSB1',.35,[(58.20,73.475),(58.20,76.5),(59.90,78.2),(66.8,78.2)]),
        ('CSA1',.35,[(58.20,81.525),(58.20,79.55),(58.75,79.0),(63.25,79.0),(64.65,80.4),(66.8,80.4)])):
        for k,(a,b) in enumerate(zip(points,points[1:])):
            t=p.PCB_TRACK(board);t.SetLayer(p.F_Cu);t.SetNet(board.FindNet(net))
            t.SetStart(loc(*a));t.SetEnd(loc(*b));t.SetWidth(p.FromMM(.90 if k==0 and net in ("CSA1","CSB1") else width))
            ids[t.m_Uuid.AsString()]=uid((net,k));board.Add(t)
    p.ZONE_FILLER(board).Fill(board.Zones())
    board.BuildConnectivity()
    p.SaveBoard(str(path),board)
    text=path.read_text()
    for a,b in ids.items():text=text.replace(a,b)
    path.write_text(text)

def build():
    B.mkdir(exist_ok=True)
    shutil.copytree(R/'WireHands.pretty',B/'WireHands.pretty',dirs_exist_ok=True,ignore=shutil.ignore_patterns(OLD+'.kicad_mod'))
    for n in ['Control.kicad_pro','sym-lib-table','fp-lib-table']:
        shutil.copyfile(R/n,B/n)
    for s in ['sym','sch']:
        n='Control.kicad_'+s
        content=(R/n).read_text().replace(OLD,NEW).replace('WSK25125L000DEA 1W HOLD', MPN+' 4W HOLD').replace('(rev "R1")','(rev "Q01 / HOLD")')
        (B/n).write_text(content)
    board=(R/'Control.kicad_pcb').read_text().replace('(rev "R1 / HOLD")','(rev "Q01 / HOLD")')
    board=board.replace('${KIPRJMOD}/Shapes/','${KIPRJMOD}/../../../consolidation/source-integration/Control/Shapes/')
    st=board.index('(footprint "WireHands:'+OLD)
    en=board.index('\n\t(footprint ',st+1)
    for lib in [True,False]:
        region=board[st:en] if not lib else (R/'WireHands.pretty'/(OLD+'.kicad_mod')).read_text()
        head=region[:region.index('(attr smd)')].replace(OLD,NEW)
        head=re.sub(r'\(descr ".*?"\)', '(descr "Bourns CSS4J-4026 page 2 solder lands. Q01 trace geometry under review")',head)
        head=head.replace('WSK2512','CSS4J').replace('-2.65','-4.8').replace('0 2.65','0 4.8')
        head=re.sub(r'\(property "Value" ".*?"',f'(property "Value" "{MPN} 4W HOLD"',head)
        fp=head+'(attr smd)\n'+feature(region,lib)
        if lib:(B/'WireHands.pretty'/(NEW+'.kicad_mod')).write_text(fp+'\n')
        else:board=board[:st]+fp+board[en:]
    board=board.replace('(gr_text "R501"\n\t\t(at 151 129 90)','(gr_text "R501"\n\t\t(at 150 127.5 90)')
    # Reshape F.Cu only. Maintain the existing through via groups and In4 polygons.
    for net,new in [('LV_FAST',[(49.7,55.85),(59,55.85),(58.6,73.2),(57.1,73.2),(57.1,74.85),(51.2,74.85),(51.2,74.1),(49.7,74.1)]),
                    ('L_IN',[(51.2,80.15),(57.1,80.15),(57.1,84.1),(58.6,84.1),(58.6,104.3),(49.7,104.3),(49.7,84.1),(51.2,84.1)])]:
        i=board.index('(polygon',board.index(f'(net_name "{net}")\n\t\t(layer "F.Cu")'))
        j=board.index('(filled_polygon',i)
        board=board[:i]+'(polygon (pts '+' '.join(f'(xy {100+x:g} {50+y:g})' for x,y in new)+'))\n'+board[j:]
    (B/'Control.kicad_pcb').write_text(board)
    route()
    shutil.copyfile(R/"Control.kicad_pro",B/"Control.kicad_pro")
def audit():
    with tempfile.TemporaryDirectory() as td:
        for a,b,c in [('sch','erc',[]),('pcb','drc',['--schematic-parity'])]:
            report=Path(td)/b
            call=sp.run(['kicad-cli',a,b,'--exit-code-violations',*c,'-o',str(report),str(B/('Control.kicad_'+a))])
            print(report.read_text()[:3000]);call.check_returncode()
if __name__=='__main__':
    if '--build' in sys.argv:build()
    audit()
