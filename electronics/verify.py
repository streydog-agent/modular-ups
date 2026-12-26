"""Check the DP1 source board pair. Run with KiCad 9's Python and CLI."""
from collections import defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET
import csv, io, json, math, os, shutil, subprocess, sys, tempfile
import pcbnew as k

root = Path(__file__).resolve().parent
assert __debug__ and sys.argv[1:] in ([], ['--write'])


def previous_parts():
    """Read the historical BOM for the change report only, without checking it out."""
    source = '1b243a9223437bb2b394ae6264abda0041835a56:consolidation/source-integration/Index.csv'
    git = shutil.which('git')
    if git:
        result = subprocess.run([git, 'show', source], cwd=root, capture_output=True,
                                env=dict(os.environ, GIT_NO_LAZY_FETCH='1'))
        if result.returncode == 0:
            rows = csv.DictReader(io.StringIO(result.stdout.decode('utf-8')))
            return {(r['board'], r['reference']): r for r in rows}
    message = f'Historical comparison unavailable. A full Git checkout is required for Delta.csv ({source}).'
    if '--write' in sys.argv:
        raise SystemExit(message)
    print(message, file=sys.stderr)
    return None


baseline = previous_parts()
files = {}
def begin(name,header):
    files[name] = [header.split()]
    return files[name]
parts = begin('Parts','board reference value land face u_mm v_mm angle_deg dnp pins release')
pins = begin('Pins','board reference pin function net face u_mm v_mm')
delta = begin('Delta','board reference change R1_value DP1_value R1_package DP1_package R1_pins DP1_pins')
copper = begin('Copper','board net layer length_mm min_trace_mm via_starts zone_area_mm2')
summary = begin('Native','board footprints offboard physical_numbered_pads tracks vias zones dnp ERC DRC unconnected parity refilled_DRC')
gaps = begin('PowerVias','net x_mm y_mm drill_mm nearest_land nominal_bore_to_land_mm disposition')
def point(p): return tuple(round(i,6) for i in k.ToMM(p.GetPosition()))
def check(name,dx,dy):
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)/name
        shutil.copytree(root/name,folder)
        pcb,sch = [folder/(name+'.kicad_'+end) for end in ('pcb','sch')]
        env = dict(os.environ, HOME=tmp)
        def run(args,out,f):
            output = Path(tmp)/out
            result = subprocess.run(['kicad-cli',*args.split(),'-o',output,f],cwd=folder,env=env)
            if result.returncode and output.exists(): print(output.read_text()[:1200])
            result.check_returncode()
            return output
        assert not json.loads((folder/(name+'.kicad_pro')).read_text())['board']['design_settings']['drc_exclusions']
        opts = ' --severity-all --exit-code-violations'
        drc = 'pcb drc --all-track-errors --schematic-parity'+opts
        run('sch erc'+opts,'erc',sch)
        run(drc,'drc',pcb)
        xml = ET.parse(run('sch export netlist --format kicadxml','pins.xml',sch))
        board = k.LoadBoard(str(pcb))
        comps = {p.get('ref'):p for p in xml.findall('components/comp')}
        footprints = {f.GetReference():f for f in board.GetFootprints()}
        off = {'L501','L502'} if name=='Power' else set()
        assert set(comps)==set(footprints)|off, (name,set(comps)^set(footprints))
        assert {r for r,f in footprints.items() if f.IsDNP()} == (set() if off else {'R535','R546','JP602','R8405','R8408'})
        signals = defaultdict(dict)
        for net in xml.findall('nets/net'):
            for node in net.findall('node'):
                signals[node.get('ref')][node.get('pin')] = net.get('name')
        def nets(ref,indices,target):
            got = [signals[ref][str(i)].lstrip('/') for i in indices]
            assert got == target.split(),(ref,got,target)
        if off:
            nets('U501',[1,2,8,11,13,14,15,17,29,35,36,38,39,40,41,42,43,44,45],
                 'CSA2_PROT CSB2_PROT RAMP2 COMP2 SW2 HB2 HO2 LO2 VCCA_D CSB_PROT CSA_PROT IOUT2 EN_PWM SYNCIN SYNCOUT AGND EN_PWM AGND ISETA')
            for i in ['1','2']:
                nets('R59'+i,range(1,5),f'L_IN B{i}_K A{i}_K L{i}_IN')
                nets('L50'+i,[1,2],f'L{i}_IN SW{i}')
                assert comps['L50'+i].find('property[@name="exclude_from_board"]') is not None
            for r,n in zip([589,591,551,592,590,579,580],['L_IN','L1_IN','SW1','L2_IN','SW2','CSA1','CSB1']):
                nets('J'+str(r),[1],n)
            assert not any('/LEG_H' in v.values() for r,v in signals.items() if r.startswith('C'))
        else:
            nets('R501',range(1,5),'LV_FAST CSB1 CSA1 L_IN')
            nets('R8210',[1],'LV_FAST')
            nets('R8211',[1],'L_IN')
        lands=[]
        npads=0
        for ref,c in sorted(comps.items()):
            value=c.findtext('value')
            package=c.findtext('footprint','')
            u=v=angle=''
            face='off board'
            dnp=0
            if ref in footprints:
                f=footprints[ref]
                assert f.GetValue()==value and f.GetFPIDAsString()==package, (ref,value,f.GetValue())
                x,y=point(f)
                u,v=round(x-dx,6),round(y-dy,6)
                angle=round(f.GetOrientationDegrees(),4)
                face=board.GetLayerName(f.GetLayer())
                dnp=int(f.IsDNP())
                for model in f.Models():
                    fn=model.m_Filename
                    if fn.startswith('${KIPRJMOD}'):
                        assert Path(fn.replace('${KIPRJMOD}',str(folder))).is_file(),(ref,fn)
                seen={}
                for pad in f.Pads():
                    idx=pad.GetNumber()
                    i,j=point(pad)
                    if idx:
                        seen[idx]=pad.GetNetname()
                        pins.append([name,ref,idx,pad.GetPinFunction(),seen[idx],face,round(i-dx,6),round(j-dy,6)])
                        npads+=1
                    if off and any(pad.IsOnLayer(l) for l in [k.F_Mask,k.B_Mask]):
                        w,h=k.ToMM(pad.GetSize())
                        if pad.GetOrientationDegrees()%180:w,h=h,w
                        radius=k.ToMM(pad.GetRoundRectCornerRadius()) if pad.GetShape()==k.PAD_SHAPE_ROUNDRECT else 0.
                        if pad.GetShape() in (k.PAD_SHAPE_OVAL,k.PAD_SHAPE_CIRCLE): radius=min(w,h)/2
                        lands.append((ref+'.'+idx,i,j,w,h,radius))
                assert seen==signals[ref],(ref,seen,signals[ref])
            ns=' '.join(i+'='+n for i,n in sorted(signals[ref].items(),key=lambda t:int(t[0]) if t[0].isdigit() else 999))
            parts.append([name,ref,value,package,face,u,v,angle,dnp,ns,'HOLD'])
            if baseline is not None:
                old=baseline.pop((name,ref),{})
                if old:old['pins']=' '.join(dict.fromkeys(old['pins'].split()))
                pkg=package.split(':')[-1]
                change=['added'] if not old else [key for key,want in dict(value=value,package=pkg,side=face,pins=ns,dnp=dnp).items() if old[key]!=str(want)]
                if old and any(abs(float(old[key])-val)>1e-5 for key,val in zip(['anchor_x_mm','anchor_y_mm','angle_deg'],[u,v,angle])):
                    change.append('placement')
                if change:delta.append([name,ref,' '.join(change),old.get('value'),value,old.get('package'),pkg,old.get('pins'),ns])
        stats=defaultdict(lambda:[0.,math.inf,0,0.])
        vias=ep=0
        for t in board.GetTracks():
            via=t.GetClass()=='PCB_VIA'
            layer=board.GetLayerName(t.TopLayer() if via else t.GetLayer())
            data=stats[t.GetNetname(),layer]
            if via:
                vias+=1
                data[2]+=1
                if off:
                    x,y=point(t)
                    drill=k.ToMM(t.GetDrill())
                    d,m=min((math.hypot(max(0,abs(x-i)-w/2+r),max(0,abs(y-j)-h/2+r))-r-drill/2,n) for n,i,j,w,h,r in lands)
                    intentional=m=='U501.' and d<0
                    ep+=intentional
                    assert intentional or d>=.16,(x,y,m,d)
                    gaps.append([t.GetNetname(),x,y,drill,m,round(d,6),'fill + cap' if intentional else 'screen'])
            else:
                data[0]+=k.ToMM(t.GetLength())
                data[1]=min(data[1],k.ToMM(t.GetWidth()))
        if off:assert ep==16,ep
        for z in board.Zones():
            if not z.GetIsRuleArea():
                for l in z.GetLayerSet().Seq():
                    stats[z.GetNetname(),board.GetLayerName(l)][3]+=z.GetFilledPolysList(l).Area()/1e12
        for (net,layer),(length,width,count,area) in sorted(stats.items()):
            copper.append([name,net,layer,round(length,4),width if length else '',count,round(area,4)])
        summary.append([name,len(footprints),len(off),npads,len(board.GetTracks())-vias,vias,len(board.Zones()),sum(f.IsDNP() for f in footprints.values()),0,0,0,0,0])
        board.BuildConnectivity()
        k.ZONE_FILLER(board).Fill(board.Zones())
        k.SaveBoard(str(pcb),board)
        run(drc,'refilled',pcb)
check('Power',0,0)
check('Control',100,50)
if baseline is None:
    del files['Delta']
else:
    assert not baseline,list(baseline)
for name,rows in files.items():
    path=root/(name+'.csv')
    buf=io.StringIO()
    csv.writer(buf,lineterminator='\n').writerows(rows[:1]+sorted(rows[1:]))
    if '--write' in sys.argv:path.write_text(buf.getvalue())
    else:assert path.read_text()==buf.getvalue(),name
print('DP1 review checks passed. HOLD.')
