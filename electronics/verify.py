"""Check the DP2 source board pair. Run with KiCad 9's Python and CLI."""
from collections import defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET
import re, csv, io, json, math, os, shutil, subprocess, sys, tempfile
import pcbnew as k
import routed

root = Path(__file__).resolve().parent
assert __debug__ and sys.argv[1:] in ([], ['--write'])


def previous_parts():
    """Read the historical BOM for the change report only, without checking it out."""
    source = '998960286ecdc7aae940325cd10ee413f7c4364e:dual-phase/kicad/Parts.csv'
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
delta = begin('Delta','board reference change DP1_value DP2_value DP1_package DP2_package DP1_pins DP2_pins')
copper = begin('Copper','board net layer length_mm min_trace_mm via_starts zone_area_mm2')
summary = begin('Native','board footprints offboard physical_numbered_pads tracks vias zones dnp ERC DRC unconnected parity refilled_DRC')
gaps = begin('PowerVias','net x_mm y_mm drill_mm nearest_land nominal_bore_to_land_mm disposition')
def point(p): return tuple(round(i,6) for i in k.ToMM(p.GetPosition()))
mounts = begin('Mounts','part pin net bore u_mm v_mm aperture_u_mm aperture_v_mm mask_u_mm mask_v_mm edge_to_mask_mm opposing_zone_gap_mm min_lead_radial_mm annulus_mm release')
paths = begin('PhasePaths','phase board net terminals release')

def verify_mounts(board, footprints, run, pcb):
    """Verify the drill export independently of the footprint names."""
    def position(p):
        return tuple(round(i,6) for i in k.ToMM(p))
    edge = [e for e in board.GetDrawings() if e.GetLayer()==k.Edge_Cuts]
    lines=[e for e in edge if e.GetShape()==k.SHAPE_T_SEGMENT]
    arcs=[e for e in edge if e.GetShape()==k.SHAPE_T_ARC]
    assert len(edge)==10 and len(arcs)==2 and len(lines)==8
    assert {position(a.GetCenter()) for a in arcs}=={(17.8,-.8),(50.2,-.8)}
    assert all(k.ToMM(a.GetRadius())==.8 for a in arcs)
    rim={(0,-29),(17,-29),(17,-.8),(17.8,0),(50.2,0),(51,-.8),(51,-29),(68,-29),(68,56),(0,56)}
    assert {position(e.GetStart()) for e in edge}|{position(e.GetEnd()) for e in edge}==rim
    assert board.GetCopperLayerCount()==6 and k.ToMM(board.GetDesignSettings().GetBoardThickness())==1.6
    directory = run('pcb export drill --excellon-separate-th --excellon-oval-format route --excellon-units mm','drills',pcb)
    plated = (directory/'Power-PTH.drl').read_text()
    isolated = (directory/'Power-NPTH.drl').read_text()
    assert 'FileFunction,Plated,1,6,PTH' in plated and 'FileFunction,NonPlated,1,6,NPTH' in isolated
    def tool(text,width):
        key = re.search(r'^T(\d+)C'+re.escape(f'{width:.3f}')+'$',text,re.M).group(1)
        return re.split(r'^T\d+$|^M30$',text.split('\nT'+key+'\n')[1],flags=re.M)[0]
    blades=tool(plated,1.54)
    slots=set()
    for start,finish in re.findall(r'G00(.*)\nM15\nG01(.*)\nM16',blades):
        x,v0=map(float,start[1:].split('Y'))
        u,v1=map(float,finish[1:].split('Y'))
        assert x==u and math.isclose(abs(v1-v0)+1.54,4.83)
        slots.add((x,round(-(v1+v0)/2,6)))
    assert len(slots)==4==plated.count('M15')
    def drills(text):
        return {(float(x),-float(y)) for x,y in re.findall(r'^X([-0-9.]+)Y([-0-9.]+)$',text,re.M)}
    supports=drills(tool(isolated,2.24))
    pth=drills(tool(plated,1.4))
    assert len(supports)==8 and len(pth)==8 and len(drills(isolated))==10
    assert not supports & drills(plated)
    for r in ('D503','D504'):
        assert {point(p) for p in footprints[r].Pads()}<=pth and len(list(footprints[r].Pads()))==3
    for ref,cx in [('L501',39),('L502',58),('C502',17)]:
        f=footprints[ref]
        assert f.GetLayer()==k.B_Cu
        winding=ref.startswith('L')
        assert point(f)==(cx,41.75 if winding else 40.5)
        assert f.GetOrientationDegrees()==(90 if winding else 0)
        assert len(list(f.Pads()))==(6 if winding else 2)
        support={(round(cx+dx,6),round(41.75+dy,6)):'M'+str(i) for i,(dx,dy) in enumerate(
            [(5.69,7.95),(5.69,-7.95),(-5.69,-7.95),(-5.69,7.95)],1)}
        for p in f.Pads():
            x,y=point(p)
            number=p.GetNumber()
            w,h=position(p.GetSize())
            du,dv=position(p.GetDrillSize())
            assert p.GetOrientationDegrees()%180==(90 if winding else 0)
            if winding:w,h,du,dv=h,w,dv,du
            assert all(p.IsOnLayer(l) and p.GetSolderMaskExpansion(l)==0 for l in (k.F_Mask,k.B_Mask))
            assert not any(p.IsOnLayer(l) for l in (k.F_Paste,k.B_Paste))
            edge_gap=min(68-x-w/2,x-w/2,56-y-h/2)
            assert edge_gap>=.5
            if number:
                assert p.GetAttribute()==k.PAD_ATTRIB_PTH
                assert all(p.IsOnLayer(l) for l in (k.F_Cu,k.B_Cu,k.In1_Cu,k.In2_Cu,k.In3_Cu,k.In4_Cu))
                annulus=round(min(w-du,h-dv)/2,3)
                if winding:
                    assert p.GetShape()==k.PAD_SHAPE_OVAL and (du,dv,w,h)==(1.54,4.83,2.74,6.03)
                    sign=1 if number=='1' else -1
                    assert (x,y)==(round(cx+sign*2.615,6),round(41.75+sign*8.255,6))
                    slots.remove((x,y))
                    radial=du/2-math.hypot(.76/2,3.81/2-(dv-du)/2)
                    kind='PTH slot'
                else:
                    assert (x,y)==(17,45.5 if number=='1' else 35.5) and (x,y) in pth
                    assert (du,dv,w,h)==(1.40,1.40,2.8,2.8)
                    radial=(du-1.0)/2
                    kind='PTH'
                gap=''
            else:
                assert p.GetAttribute()==k.PAD_ATTRIB_NPTH and (du,dv,w,h)==(2.24,)*4
                assert not p.GetNetname() and p.GetLocalClearance()==450000
                number=support.pop((x,y))
                supports.remove((x,y))
                kind='NPTH'
                radial=(du-1.22)/2
                annulus=''
                gap=round(min(k.ToMM(z.GetFilledPolysList(z.GetLayer()).Distance(p.GetPosition())) for z in board.Zones() if not z.GetIsRuleArea())-du/2,5)
                assert gap>=.449,(ref,number,gap)
            mounts.append([ref,number,p.GetNetname(),kind,x,y,du,dv,w,h,round(edge_gap,5),gap,round(radial,5),annulus,'HOLD'])
    assert not slots and not supports

def phase_paths(name, signals):
    def record(phase, net, pins):
        actual={r+'.'+i for r,d in signals.items() for i,n in d.items() if n.lstrip('/')==net}
        assert set(pins.split())<=actual,(net,pins,actual)
        paths.append([phase,name,net,' '.join(sorted(actual)),'HOLD'])
    for net in ('SYNCIN','SYNCOUT','EN_PWM','CMD_A','L_IN'):
        record('shared',net,'')
        assert paths[-1][3]
    if name=='Control':return
    for net,expected in [('LEG_H','Q503.5 Q603.5 D503.1 D503.3'),('HV_LOCAL','D503.2 R580.1 D504.1 D504.3'),
                         ('CAP_P','R580.4 C502.1'),('PGND','Q502.1 Q602.1 C502.2 U501.18 U501.49'),
                         ('NFAULT_D','U501.27 Q570.3 J574.1'),('ISETA','U501.45 R611.2 R610.1 C601.1')]:
        record('shared',net,expected)
    for i,base,high,low,sw,ca,cb in [(1,500,22,20,24,36,35),(2,600,15,17,13,1,2)]:
        suff='2' if i==2 else ''
        record(str(i),f'L{i}_IN',f'R59{i}.4 L50{i}.1')
        record(str(i),f'SW{i}',f'L50{i}.2 Q{base+3}.1 Q{base+2}.5 U501.{sw} D{base+2}.1')
        for gate,port,part in [('H',high,3),('L',low,2)]:
            record(str(i),f'{gate}O{i}',f'U501.{port} R{base+10+part}.1')
            record(str(i),f'G{gate}{suff}',f'R{base+10+part}.2 Q{base+part}.4')
        for ab,pin,port,r in [('A',3,ca,71),('B',2,cb,72)]:
            record(str(i),f'{ab}{i}_K',f'R59{i}.{pin} R{base+r}.1')
            record(str(i),f'CS{ab}{suff}_PROT',f'R{base+r}.2 U501.{port}')

def check(name,dx,dy):
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)/name
        shutil.copytree(root/name,folder)
        if name == 'Power':
            routed.power_input(folder)
        pcb,sch = [folder/(name+'.kicad_'+end) for end in ('pcb','sch')]
        env = dict(os.environ, HOME=tmp)
        def run(args,out,f):
            output = Path(tmp)/out
            result = subprocess.run(['kicad-cli',*args.split(),'-o',output,f],cwd=folder,env=env)
            if result.returncode and output.exists(): print(output.read_text()[:1200])
            result.check_returncode()
            return output
        project=folder/(name+'.kicad_pro')
        settings=json.loads(project.read_text())
        rules=settings['board']['design_settings']
        assert not rules['drc_exclusions']
        extra={n for n,v in rules['rule_severities'].items() if v=='ignore'}
        assert extra==({'npth_inside_courtyard','pth_inside_courtyard','missing_courtyard','footprint_type_mismatch','footprint_filters_mismatch'} if name=='Control' else set())

        opts = ' --severity-all --exit-code-violations'
        drc = 'pcb drc --all-track-errors --schematic-parity'+opts
        run('sch erc'+opts,'erc',sch)
        run(drc,'drc',pcb)
        for n in extra:rules['rule_severities'][n]='warning'
        if extra:
            project.write_text(json.dumps(settings))
            run(drc,'extended',pcb)
        xml = ET.parse(run('sch export netlist --format kicadxml','pins.xml',sch))
        board = k.LoadBoard(str(pcb))
        comps = {p.get('ref'):p for p in xml.findall('components/comp')}
        footprints = {f.GetReference():f for f in board.GetFootprints()}
        off = set()
        assert set(comps)==set(footprints)|off, (name,set(comps)^set(footprints))
        assert {r for r,f in footprints.items() if f.IsDNP()} == (set() if name=="Power" else {'R535','R546','JP602','R8405','R8408'})
        signals = defaultdict(dict)
        for net in xml.findall('nets/net'):
            for node in net.findall('node'):
                signals[node.get('ref')][node.get('pin')] = net.get('name')
        def nets(ref,indices,target):
            got = [signals[ref][str(i)].lstrip('/') for i in indices]
            assert got == target.split(),(ref,got,target)
        if name=="Power":
            nets('U501',[1,2,8,11,13,14,15,17,29,35,36,38,39,40,41,42,43,44,45],
                 'CSA2_PROT CSB2_PROT RAMP2 COMP2 SW2 HB2 HO2 LO2 VCCA_D CSB_PROT CSA_PROT IOUT2 EN_PWM SYNCIN SYNCOUT AGND EN_PWM AGND ISETA')
            for i in ['1','2']:
                nets('R59'+i,range(1,5),f'L_IN B{i}_K A{i}_K L{i}_IN')
                nets('L50'+i,[1,2],f'L{i}_IN SW{i}')
                assert comps['L50'+i].find('property[@name="exclude_from_board"]') is None
            for r,n in zip([589,579,580],['L_IN','CSA1','CSB1']):
                nets('J'+str(r),[1],n)
            assert not any('/LEG_H' in v.values() for r,v in signals.items() if r.startswith('C'))
        else:
            nets('R501',range(1,5),'LV_FAST CSB1 CSA1 L_IN')
            nets('R8210',[1],'LV_FAST')
            nets('R8211',[1],'L_IN')
        phase_paths(name,signals)
        if name=='Power':verify_mounts(board,footprints,run,pcb)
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
                    if name=="Power" and any(pad.IsOnLayer(l) for l in [k.F_Mask,k.B_Mask]):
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
                if old:old.update(package=old['land'].split(':')[-1],side=old['face'])
                pkg=package.split(':')[-1]
                change=['added'] if not old else [key for key,want in dict(value=value,package=pkg,side=face,pins=ns,dnp=dnp).items() if old[key]!=str(want)]
                if old and (not old['u_mm'] or any(abs(float(old[key])-val)>1e-5 for key,val in zip(['u_mm','v_mm','angle_deg'],[u,v,angle]))):
                    change.append('placement')
                assert old and not set(change)&{'pins','value','dnp'},(name,ref,change)
                if name=='Control':assert not change,(ref,change)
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
                if name=="Power":
                    x,y=point(t)
                    drill=k.ToMM(t.GetDrill())
                    d,m=min((math.hypot(max(0,abs(x-i)-w/2+r),max(0,abs(y-j)-h/2+r))-r-drill/2,n) for n,i,j,w,h,r in lands)
                    intentional=m in ('U501.','Q502.5','Q602.5') and d<0
                    ep+=intentional
                    assert intentional or d>=.16,(x,y,m,d)
                    mode='screen'
                    if intentional:
                        mode='U501 fill + cap' if m=='U501.' else 'Cu fill + cap + mask'
                    elif t.GetNetname()=='/LEG_H':
                        mode='thermal fill + cap + mask'
                    gaps.append([t.GetNetname(),x,y,drill,m,round(d,6),mode])
            else:
                data[0]+=k.ToMM(t.GetLength())
                data[1]=min(data[1],k.ToMM(t.GetWidth()))
        if name=="Power":
            assert ep==40,ep
            for label,net,count,size in [('U501','/PGND',16,.30),('Q502','/SW1',12,.35),('Q602','/SW2',12,.35),('','/LEG_H',20,.38)]:
                assert sum(1 for r in gaps[1:] if r[0]==net and r[4].startswith(label) and r[3]==size and 'cap' in r[-1])==count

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
    assert set(baseline)=={('Power',r) for r in ('J551','J590','J591','J592')}
    for (name,ref),old in baseline.items():
        delta.append([name,ref,'removed',old['value'],'',old['land'].split(':')[-1],'',old['pins'],''])
for name,rows in files.items():
    path=root/(name+'.csv')
    buf=io.StringIO()
    csv.writer(buf,lineterminator='\n').writerows(rows[:1]+sorted(rows[1:]))
    if '--write' in sys.argv:path.write_text(buf.getvalue())
    else:assert path.read_text()==buf.getvalue(),name
print('DP2 legacy layout checks passed. See Power/check.py for the new schematic. HOLD.')
