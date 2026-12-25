#!/usr/bin/python3
"""Generate only the controller-side ClockHead front-entry alternative."""
import csv,json,math,os,sys,subprocess,tempfile
from pathlib import Path

D=Path(__file__).resolve().parent
os.chdir(D)
sys.path.insert(0,str(D.parents[1]/'boards/clock'))
import capture, board, pcbnew as k
from design import head

# Keep package origin, center pitch and pin order from the prior wire holes.
def footprint(n):
    name='FrontLead_1x0%d_P4mm_NoPaste'%n
    path=D/'HeadWire.pretty'
    path.mkdir(exist_ok=True)
    rows=[f'(footprint "{name}" (version 20241229) (generator "pcbnew") (layer "F.Cu")',
          '(descr "Hand solder only, front wire lands. Mechanical restraint required.") (attr smd)',
          '(property "Reference" "REF**" (at 0 -2.5) (layer "F.SilkS") (effects(font(size 0.8 0.8)(thickness 0.13))))',
          '(property "Value" "'+name+'" (at 0 2.5) (layer "F.Fab") (effects(font(size 1 1)(thickness 0.15))))',
          f'(fp_rect(start -1.1 -1.8)(end {4*(n-1)+1.1} 1.8)(stroke(width 0.05)(type default))(fill none)(layer "F.CrtYd"))',
          f'(fp_rect(start -0.8 -1.5)(end {4*(n-1)+.8} 1.5)(stroke(width 0.1)(type default))(fill none)(layer "F.Fab"))']
    for i in range(n):
        shape='rect' if not i else 'roundrect'
        rad='' if not i else '(roundrect_rratio 0.15)'
        rows.append(f'(pad "{i+1}" smd {shape}(at {4*i} 0)(size 1.6 3)(layers "F.Cu" "F.Mask"){rad})')
    (path/(name+'.kicad_mod')).write_text('\n'.join(rows)+')\n')
    return 'HeadWire:'+name

class Front(board.Board):
    def silk(self,x,y,*args,**kw):
        return super().silk(69.3 if x==68 and y in (10,6) else x, y, *args, **kw)

    def wire(self,signal,*points,**opts):
        if points[0]=='J3804.3' and opts.get('layer')==board.B:
            assert points[1]==(7,20)
            breakout=self.via(signal,(7.4,20))
            super().wire(signal,points[0],breakout)
            # New reset via converts to the existing rear routing.
            points=(breakout,(8.3125,20.9125),*points[3:])
        return super().wire(signal,*points,**opts)

    def save(self):
        for ref,pin,dx in [('J3801',1,-2.4),('J3801',4,-2.4),('J3805',1,-2.4),
                           ('J3805',2,-2.4),('J3804',1,2.4),('J3804',2,2.4)]:
            key=ref+'.'+str(pin)
            (u,v),net=self.pads[key]
            self.wire(net[1:],key,self.via(net[1:],(u+dx,v)),width=.45)
        title=self.b.GetTitleBlock()
        title.SetRevision('S18 / front ECO')
        self.b.SetTitleBlock(title)
        return super().save()

def generate():
    head.title='S18   /   100 kHz reference transmitter   /   front ECO'
    head.notes=(*head.notes,'J3801, J3804 and J3805 use front hand-solder lands. Hold for pocket, clamp and isolation checks.')
    for p in head.parts:
        if p.ref=='J3805':
            p.mm=(66.3,10,90,66.3,3.5)
        if p.ref.startswith('J'):
            p.footprint=footprint(len(p.types))
            p.role += ' / front lead'
    capture.articles=[head]
    capture.capture()
    lib=Path('fp-lib-table')
    lib.write_text(lib.read_text().replace('${KICAD9_FOOTPRINT_DIR}/HeadWire.pretty','${KIPRJMOD}/HeadWire.pretty'))
    # The original generator loads only stock KiCad libraries. Redirect just our
    # three wire footprints while reusing all baseline timing and plane geometry.
    load=k.FootprintLoad
    def local(path,*args):
        return load(str(D/'HeadWire.pretty') if path.endswith('/HeadWire.pretty') else path,*args)
    k.FootprintLoad=local
    board.Board=Front
    board.route_head()

def audit():
    pcb=k.LoadBoard(str(D/'ClockHead.kicad_pcb'))
    def tracks(pcb):
        return sorted((t.GetNetname(),t.GetLayerName(),board.position(t.GetStart()),board.position(t.GetEnd()),k.ToMM(t.GetWidth()))
            for t in pcb.GetTracks() if t.GetNetname() in ('/CLK_A','/CLK_B'))
    old=k.LoadBoard(str(D.parents[1]/'boards/clock/ClockHead.kicad_pcb'))
    assert tracks(old)==tracks(pcb) and len(tracks(pcb))>0
    def pinmap(b):
        return {(f.GetReference(),p.GetNumber()):(p.GetNetname(),*board.position(p.GetPosition())) for f in b.GetFootprints() for p in f.Pads()}
    a=pinmap(pcb)
    prior=pinmap(old)
    assert {k:v[0] for k,v in prior.items()}=={k:v[0] for k,v in a.items()}
    assert {k for k in a if a[k]!=prior[k]}=={('J3805','1'),('J3805','2')}
    pads=[]
    for f in pcb.GetFootprints():
        if not f.GetReference().startswith('J'): continue
        for p in f.Pads():
            assert p.GetDrillSize().x==0 and p.GetAttribute()==k.PAD_ATTRIB_SMD
            assert set(p.GetLayerSet().Seq())=={k.F_Cu,k.F_Mask}
            key=(f.GetReference(),p.GetNumber())
            assert tuple(k.ToMM(p.GetSize()))==(1.6,3)
            assert abs(p.GetOrientationDegrees())%180==90
            pads.append([*key,*a[key],*k.ToMM(p.GetSize()),'F.Cu F.Mask'])
    assert len(pads)==9
    with open('FrontPads.csv','w') as f:
        out=csv.writer(f,lineterminator='\n')
        out.writerow('ref pin net u v across along layers'.split())
        out.writerows(sorted(pads))
    results=[]
    for kind,ext,args in [('sch','sch',[]),('pcb','pcb',['--schematic-parity','--all-track-errors'])]:
        with tempfile.TemporaryDirectory() as tmp:
            report=Path(tmp)/'checks.json'
            subprocess.run(['kicad-cli',kind,'erc' if kind=='sch' else 'drc','--format','json','--output',str(report),*args,'ClockHead.kicad_'+ext],check=True)
            data=json.loads(report.read_text())
            issues=data['violations']+data.get('unconnected_items',[])+data.get('schematic_parity',[]) if kind=='pcb' else sum((p['violations'] for p in data['sheets']),[])
            for row in issues[:5]:print(row)
            results.append(f"{kind} reported {len(issues)} issues")
            assert not issues
    Path('Checks.txt').write_text(f"KiCad {k.GetBuildVersion()}\n{len(a)} unchanged numbered pad net names, only J3805 supply pair moved +1.3 mm in u\n{len(tracks(pcb))} unchanged A/B trace segments\n9 front leads, no solder paste, 0 wire holes\n"+'\n'.join(results)+'\n')

if __name__=='__main__':
    generate()
    audit()
