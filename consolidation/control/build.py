#!/usr/bin/python3
"""Re-capture and re-route the control PCB from the four reviewed source card projects."""
from collections import defaultdict
from pathlib import Path
import csv,json,os,subprocess,tempfile,uuid
import pcbnew as k

HERE=Path(__file__).resolve().parent
os.chdir(HERE)
BASE=HERE.parents[1]/'boards'
LIB=Path(os.getenv('KICAD9_FOOTPRINT_DIR','/usr/share/kicad/footprints'))
WIDTH,DEPTH=70,106
SOURCES={
  'guard':('guard',0,24), 'Interlock':('guard',29.5,54),
  'ClockTap':('clock',-21.5,0), 'InputCutoff':('power',49,23)}
REMOVED={'TP1302':'TP1205','TP1303':'TP1207','TP1310':'TP1204',
         'TP1306':'TP1208','TP1307':'TP1206'}
def uid(name):return str(uuid.uuid5(uuid.NAMESPACE_URL,'modular-ups/Control/A/'+name))
def mm(x):return round(x*1000000)
def pt(x,y):return k.VECTOR2I(mm(x+100),mm(y+50))
def size(x,y):return k.VECTOR2I(mm(x),mm(y))
def at(v):return tuple(round(x,5) for x in k.ToMM(v))
def export(fn,header,rows):
    with open(fn,'w') as fp:
        w=csv.writer(fp,lineterminator='\n');w.writerow(header.split());w.writerows(rows)
def extract():
    spec={}
    cards={}
    byref={}
    for key,(folder,ox,oy) in SOURCES.items():
        old=k.LoadBoard(str(BASE/folder/(key+'.kicad_pcb')))
        cards[key]=old
        bbox=old.GetBoardEdgesBoundingBox()
        dx=ox-round(k.ToMM(bbox.GetLeft()))
        dy=oy-round(k.ToMM(bbox.GetTop()))
        for f in sorted(old.GetFootprints(),key=lambda x:x.GetReference()):
            r=f.GetReference()
            if r in REMOVED:continue
            ref={'J1805':'TP1805','TP1301':'TP1351'}.get(r,r)
            lib=f.GetFPIDAsString()
            x,y=at(f.GetPosition()); angle=f.GetOrientationDegrees()
            value=f.GetValue()
            pins={}
            for p in f.Pads():
                num=p.GetNumber()
                n=p.GetNetname().lstrip('/')
                kind=p.GetPinType().split('+')[0]
                func=p.GetPinFunction()
                if n.startswith('unconnected-'):n='NC'
                if r=='J1805':
                    if num!='2':continue
                    num='1';kind='passive';func='1';x,y=at(p.GetPosition());angle=0
                    value='CLK_RX'
                if num in pins:assert pins[num]==(func,n,kind)
                pins[num]=(func,n,kind)
            if ref.startswith('TP') and ('THTPad' in lib or ref=='TP1805'):
                lib='TestPoint:TestPoint_Pad_D1.5mm'
            if r.startswith('J56'):lib=lib.replace('Connector_Wire:', 'WireHands:')
            assert ref not in spec
            spec[ref]=(value,lib,pins,x+dx,y+dy,angle,key)
            byref[ref]=r
    return spec,cards,byref
def project(spec):
    proj=json.loads((BASE/'power/InputCutoff.kicad_pro').read_text())
    proj['meta']['filename']='Control.kicad_pro'
    d=proj['board']['design_settings']
    d['rules'].update(min_clearance=.20,min_track_width=.20,min_via_diameter=.6,min_via_annular_width=.14,
      min_through_hole_diameter=.30,min_copper_edge_clearance=.5,min_hole_clearance=.20,min_hole_to_hole=.25)
    assert not d['drc_exclusions']
    proj['net_settings']['classes']=[dict(name='Default',clearance=.20,track_width=.20,via_diameter=.6,via_drill=.3)]
    Path('Control.kicad_pro').write_text(json.dumps(proj,indent=2)+'\n')
    local=Path('WireHands.pretty')
    local.mkdir(exist_ok=True)
    for name in ('SolderWirePad_1x01_SMD_1x2mm','SolderWirePad_1x01_SMD_5x10mm'):
        fn=name+'.kicad_mod'
        raw=(LIB/'Connector_Wire.pretty'/fn).read_text()
        assert raw.count(' "F.Paste"')==1
        (local/fn).write_text(raw.replace(' "F.Paste"','').replace('Wire Pad,','Hand solder, no paste,'))
    entries=[]
    for lib in sorted({v[1].split(':')[0] for v in spec.values()}):
        root='${KIPRJMOD}' if lib=='WireHands' else '${KICAD9_FOOTPRINT_DIR}'
        entries.append(f'  (lib (name "{lib}")(type "KiCad")(uri "{root}/{lib}.pretty")(options "")(descr ""))')
    Path('fp-lib-table').write_text('(fp_lib_table (version 7)\n'+'\n'.join(entries)+'\n)\n')
    Path('sym-lib-table').write_text('(sym_lib_table (version 7)(lib (name "Control")(type "KiCad")(uri "${KIPRJMOD}/Control.kicad_sym")(options "")(descr "Control pin map")))\n')
def build(spec,cards,byref):
    k.KIID.SeedGenerator(1901)
    tmp=tempfile.TemporaryDirectory();stage=Path(tmp.name)
    (stage/'Control.kicad_pro').write_bytes(Path('Control.kicad_pro').read_bytes())
    b=k.NewBoard(str(stage/'Control.kicad_pcb'))
    b.SetCopperLayerCount(4)
    title=b.GetTitleBlock()
    title.SetTitle('Control    /    M05 input, M12 guard, M13 interlock, M18 isolated receiver')
    title.SetRevision('A / 10 A');title.SetComment(0,'Unpowered review only')
    b.SetTitleBlock(title)
    nets={}
    def net(n):
        if n not in nets:
            nets[n]=k.NETINFO_ITEM(b,n);b.Add(nets[n])
        return nets[n]
    def line(a,z,layer=k.Edge_Cuts,width=.05):
        e=k.PCB_SHAPE(b);e.SetShape(k.SHAPE_T_SEGMENT);e.SetStart(pt(*a));e.SetEnd(pt(*z))
        e.SetWidth(mm(width));e.SetLayer(layer);b.Add(e)
    def silk(x,y,name,h=.8,back=False,angle=0):
        t=k.PCB_TEXT(b);t.SetText(name);t.SetPosition(pt(x,y))
        t.SetLayer(k.B_SilkS if back else k.F_SilkS);t.SetMirrored(back)
        t.SetTextSize(size(.9*h,h));t.SetTextThickness(mm(.13));t.SetTextAngleDegrees(angle);b.Add(t)
    def zone(layer,n,coords,clearance=.25):
        z=k.ZONE(b);z.SetLayer(layer);z.Outline().NewOutline()
        for x,y in coords:z.Outline().Append(pt(x,y))
        if n:
            z.SetZoneName(n);z.SetNet(net(n));z.SetLocalClearance(mm(clearance))
            z.SetMinThickness(mm(.22));z.SetPadConnection(k.ZONE_CONNECTION_FULL)
        else:
            z.SetZoneName('M18 isolation barrier');z.SetIsRuleArea(True)
            z.SetDoNotAllowTracks(True);z.SetDoNotAllowVias(True);z.SetDoNotAllowPads(True)
            z.SetDoNotAllowCopperPour(True);z.SetDoNotAllowFootprints(False)
        b.Add(z)
    def via(n,p,d=.60,h=.30):
        v=k.PCB_VIA(b);v.SetPosition(pt(*p));v.SetWidth(k.F_Cu,mm(d));v.SetDrill(mm(h))
        v.SetLayerPair(k.F_Cu,k.B_Cu);v.SetNet(net(n));b.Add(v)
    def trace(n,p,q,layer,width):
        t=k.PCB_TRACK(b);t.SetStart(pt(*p));t.SetEnd(pt(*q));t.SetLayer(layer)
        t.SetWidth(mm(width));t.SetNet(net(n));b.Add(t)
    corners=[(0,0),(70,0),(70,106),(0,106),(0,0)]
    for a,c in zip(corners,corners[1:]):line(a,c)
    jobs=[];groups=defaultdict(list);rows=[];pads=[]
    for ref,(value,fp,pins,x,y,angle,key) in spec.items():
        lib,name=fp.split(':')
        f=k.FootprintLoad(str((HERE if lib=='WireHands' else LIB)/(lib+'.pretty')),name)
        assert f is not None,(ref,fp)
        f.SetFPIDAsString(fp);f.SetReference(ref);f.SetValue(value)
        f.SetPosition(pt(x,y));f.SetOrientationDegrees(angle)
        f.SetPath(k.KIID_PATH('/'+uid('sheet')+'/'+uid(ref)))
        f.Reference().SetVisible(False);f.Value().SetVisible(False)
        if ref.startswith("U"):
            offset={'U532':3.65,'U535':2.9,'U505':-2.3,'U533':2.45,'U537':3.55,'U538':3.55,'U534':3.55,
                    'U631':3.55,'U632':3.55,'U634':3.55,'U1801':-6.45}.get(ref,2.55)
            f.Reference().SetVisible(True);f.Reference().SetTextSize(size(.74,.8))
            f.Reference().SetTextThickness(mm(.13));f.Reference().SetPosition(pt(x,y-offset))
        assert {p.GetNumber() for p in f.Pads()}==set(pins)
        for p in f.Pads():
            num=p.GetNumber()
            fn,n,kind=pins[num];ident=ref+'.'+num
            p.SetPinFunction(fn)
            p.SetPinType(kind+('+no_connect' if n=='NC' and kind!='no_connect' else ''))
            terminal=n if n!='NC' else f'unconnected-({ref}-{fn}-Pad{num})'
            p.SetNet(net(terminal))
            pos=at(p.GetPosition());u,v=pos[0]-100,pos[1]-50
            if key in ('guard','Interlock'):
                if n!='NC':groups[n].append(ident)
                bx=p.GetBoundingBox()
                jobs.append(f'pad {n} {ident} {u:.5f} {v:.5f} {k.ToMM(bx.GetWidth()):.5f} {k.ToMM(bx.GetHeight()):.5f} 1')
            pads.append([ref,num,n,round(u,5),round(v,5),k.ToMM(p.GetDrillSize().x),key,byref[ref]])
        b.Add(f)
        bounds=f.GetBoundingBox(False,False)
        height=0 if ref.startswith(('TP','J')) else 2.7 if ref in ('U1801','D501') else 2.
        rows.append([ref,value,fp,round(x,4),round(y,4),angle,round(k.ToMM(bounds.GetWidth()),3),round(k.ToMM(bounds.GetHeight()),3),height,key,byref[ref]])
    export('placement.csv','Ref Value Footprint u_mm v_mm rotation_deg width_mm depth_mm allowance_mm origin old_ref',rows)
    export('pads.csv','Ref Pin Net u_mm v_mm drill_mm origin old_ref',pads)
    # The heavy path retains a single PGND neck to the local plane. No return under the clock barrier.
    zone(k.In1_Cu,'PGND',[(.6,.6),(17.5,.6),(17.5,23.5),(47.9,23.5),(47.9,29),
          (49.7,29),(49.7,23.7),(68.3,23.7),(68.3,104.3),(49.7,104.3),(49.7,32),
          (47.9,32),(47.9,105.4),(.6,105.4)])
    zone(k.In2_Cu,'V5',[(.6,25),(29,25),(29,94),(26.55,94),(26.55,45.5),(.6,45.5)])
    zone(k.In2_Cu,'V3V3',[(.6,.6),(17.5,.6),(17.5,23.5),(47.9,23.5),(47.9,105.4),(.6,105.4),
          (.6,46),(26.05,46),(26.05,94.5),(29.5,94.5),(29.5,24.5),(.6,24.5)])
    for layer,n in [(k.In1_Cu,'CLK_R_ISO'),(k.In2_Cu,'CLK5_ISO')]:
        zone(layer,n,[(25.5,.6),(45,.6),(45,15.4),(25.5,15.4)])
    for layer in [k.F_Cu,k.In1_Cu,k.In2_Cu,k.B_Cu]:
        zone(layer,None,[(18,0),(25,0),(25,16),(45.5,16),(45.5,0),(52.5,0),(52.5,23),(18,23)])
    for key in ['ClockTap','InputCutoff']:
        old=cards[key]
        _,ox,oy=SOURCES[key];bb=old.GetBoardEdgesBoundingBox()
        dx=ox-round(k.ToMM(bb.GetLeft()));dy=oy-round(k.ToMM(bb.GetTop()))
        def convert(v):
            x,y=at(v);return x+dx,y+dy
        for t in old.GetTracks():
            n=t.GetNetname().lstrip('/')
            if t.GetClass()=='PCB_VIA':
                via(n,convert(t.GetPosition()),k.ToMM(t.GetWidth(k.F_Cu)),k.ToMM(t.GetDrill()))
            else:
                trace(n,convert(t.GetStart()),convert(t.GetEnd()),t.GetLayer(),k.ToMM(t.GetWidth()))
        if key=='InputCutoff':
            for z in old.Zones():
                if z.GetLayer()==k.In1_Cu:continue
                shape=z.Outline().COutline(0)
                zone(z.GetLayer(),z.GetNetname().lstrip('/'),[convert(shape.CPoint(i)) for i in range(shape.PointCount())],.25)

    direct={'505.6':531,'532.2':532,'533.5':534,'535.7':540,'531.5':538,'536.5':541,
            '530.5':535,'539.5':536,'537.14':542,'538.14':543,'534.14':544,
            '631.14':631,'632.14':632,'633.5':633,'634.14':634}
    def signal(n):
        for pin in groups.pop(n):jobs.append(f'T {n} {pin} -')
    for n in 'OUT_KP OUT_KN BR_IN_P BR_IN_N OUT_K BR_TAP_MID BR_I BR_RAIL_BAD BR_PRE_N BR_SET TRIP_BASE TRIP_PRE'.split():signal(n)
    for a,cap in direct.items():
        n=spec['C'+str(cap)][2]['1'][1]
        jobs.append(f'D {n} U{a} C{cap}.1');groups[n].remove('U'+a)
    for n in ['PGND','V5','V3V3']:
        for pin in groups.pop(n):jobs.append(f'P {n} {pin} -')
    for n in 'BR_B_DIV BR_ESR BR_RMS_IN BR_RMS BR_FAST_IN BR_PK_REF BR_REV_REF BR_PWR_REF BR_RMS_REF BR_VI_LP BR_BIAS BR_REF'.split():
        if n in groups:signal(n)
    for n in 'PWM_REQ CLK_HELD POWER_OK CK_READY HELD_CLR_N CK_LOST BR_CLEAR BRANCH_TRIP'.split():signal(n)
    for n in list(groups):signal(n)
    exe=stage/'route'
    subprocess.run(['g++','-O3','-std=c++17','route.cpp','-o',exe],check=True)
    r=subprocess.run([exe],input='\n'.join(jobs),text=True,capture_output=True)
    if r.returncode:print(r.stderr)
    for row in r.stdout.splitlines():
        n,l,x,y,q,a,c=row.split()
        start=int(x)/10,int(y)/10
        if l!=q:via(n,start)
        else:trace(n,start,(int(a)/10,int(c)/10),k.F_Cu if l=='0' else k.B_Cu,.20)
    silk(59.5,8,'CONTROL',1.65)
    silk(59.5,11,'REV A    /    10 A',1.0)
    silk(59.5,15,'UNPOWERED',.87)
    silk(7.8,3.35,'M18   RX',.95)
    silk(5.5,10.1,'CLK_RX')
    silk(38,4,'IN >');silk(38,12,'> OUT')
    for j,t in enumerate(['+5','A','B','0']):silk(44.25,14-4*j,t)
    silk(21.5,8,'ISO',.92,False,90)
    silk(21,26,'M12   /   GUARD',.96)
    silk(38.5,43,'M13',1.45)
    silk(38.5,46,'INTERLOCK',.96)
    for x,y,s in [(4,24.5,'V'),(6.54,24.5,'-'),(9.08,24.5,'+'),(11.96,92.7,'T'),
                  (14.5,92.7,'C'),(17.04,92.7,'G'),(19.58,92.7,'K'),(22.12,92.7,'3'),
                  (24.66,92.7,'G'),(27.2,92.7,'5'),(32.15,54.5,'R'),(39.77,54.5,'H'),(42.31,54.5,'K'),
                  (34.69,93.55,'B'),(37.23,93.55,'F'),(42.31,93.55,'I'),(44.85,93.55,'+')]:
        silk(x,y,s)
    for x,y,s in [(54,24.3,'BOOST_IN'),(64,24.3,'PGND'),(54,103.9,'L_IN'),(64,103.9,'PGND'),
                  (61,45.5,'Q561'),(61,58.4,'Q562'),(59,71.7,'D501'),(59,87,'M05  INPUT')]:
        silk(x,y,s,.82)
    silk(51,79,'R501',.85,False,90)
    silk(24,99,'MODULAR UPS    /    SOURCE CONTROL',1.18)
    silk(24,102,'REVIEW ONLY     •     NO FABRICATION',.87)
    silk(24,63,'UNPOWERED    /    CONTROL A',1.12,True)
    silk(24,67,'M05   +   M12   +   M13   +   M18',1.05,True)
    b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones())
    k.SaveBoard(str(stage/'Control.kicad_pcb'),b)
    raw=(stage/'Control.kicad_pcb').read_text()
    parent=(BASE/'power/InputCutoff.kicad_pcb').read_text()
    def stack(s):return s[s.index('\t\t(stackup'):s.index('\t\t(pad_to_mask_clearance')]
    parent=parent.replace('(thickness 0.2)','(thickness 0.28)').replace('(thickness 0.9)','(thickness 0.74)')
    if '\t\t(stackup' in raw:raw=raw.replace(stack(raw),stack(parent))
    else:raw=raw.replace('\t\t(pad_to_mask_clearance',stack(parent)+'\t\t(pad_to_mask_clearance')
    Path('Control.kicad_pcb').write_text(raw)
    r.check_returncode()
if __name__=='__main__':
    spec,cards,byref=extract()
    project(spec);build(spec,cards,byref)
    import schematic
    schematic.write(spec,uid)
