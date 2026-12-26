#!/usr/bin/python3
"""Re-capture and re-route the control PCB from the four reviewed source card projects."""
from collections import defaultdict
from pathlib import Path
import csv,json,os,subprocess,tempfile,uuid
import pcbnew as k
import math, extension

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
                if ref in ("TP1305","TP1308","TP1309"):kind="passive"  # now locally driven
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
    extension.append(spec,byref)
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
    import library
    library.generate(local)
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
def build(spec,cards,byref,*,revision=None):
    k.KIID.SeedGenerator(1901)
    tmp=tempfile.TemporaryDirectory();stage=Path(tmp.name)
    (stage/'Control.kicad_pro').write_bytes(Path('Control.kicad_pro').read_bytes())
    b=k.NewBoard(str(stage/'Control.kicad_pcb'))
    b.SetCopperLayerCount(4)
    title=b.GetTitleBlock()
    title.SetTitle('Control    /    M05 input, M12 guard, M13 interlock, M18 isolated receiver')
    title.SetRevision('C / CURRENT' if revision else 'B / 10 A');title.SetComment(0,'Unpowered review only')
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
    extra=revision.rear if revision else extension.components()
    coords={}
    def obstacle(n,pin,u,v,sx,sy,r,mask,hole):
        jobs.append(f'pad {n} {pin} {u:.6f} {v:.6f} {sx:.6f} {sy:.6f} {r:.6f} {mask} {hole}')
    for ref,(value,fp,pins,x,y,angle,key) in spec.items():
        lib,name=fp.split(':')
        f=k.FootprintLoad(str((HERE if lib=='WireHands' else LIB)/(lib+'.pretty')),name)
        assert f is not None,(ref,fp)
        f.SetFPIDAsString(fp);f.SetReference(ref);f.SetValue(value)
        f.SetPosition(pt(x,y))
        if ref=='JP602' or (revision and ref in revision.dnp):f.SetDNP(True)
        b.Add(f)
        if ref in extra:f.Flip(f.GetPosition(),k.FLIP_DIRECTION_LEFT_RIGHT)
        f.SetOrientationDegrees(angle if ref not in extra else 180+angle)
        f.SetPath(k.KIID_PATH('/'+uid('sheet')+'/'+uid(ref)))
        f.Reference().SetVisible(False);f.Value().SetVisible(False)
        if ref.startswith("U") and ref not in extra:
            offset={'U532':3.65,'U535':2.9,'U505':-2.3,'U533':2.45,'U537':3.55,'U538':3.55,'U534':3.55,
                    'U631':3.55,'U632':3.55,'U634':3.55,'U1801':-6.45}.get(ref,2.55)
            f.Reference().SetVisible(True);f.Reference().SetTextSize(size(.74,.8))
            f.Reference().SetTextThickness(mm(.13));f.Reference().SetPosition(pt(x,y-offset))
        assert {p.GetNumber() for p in f.Pads() if p.GetNumber()}==set(pins),(ref,fp,set(pins),[p.GetNumber() for p in f.Pads()])
        for p in f.Pads():
            num=p.GetNumber()
            if not num:continue
            fn,n,kind=pins[num];ident=ref+'.'+num
            p.SetPinFunction(fn)
            p.SetPinType(kind+('+no_connect' if n=='NC' and kind!='no_connect' else ''))
            terminal=n if n!='NC' else f'unconnected-({ref}-{fn}-Pad{num})'
            p.SetNet(net(terminal))
            pos=at(p.GetPosition());u,v=pos[0]-100,pos[1]-50
            if key in ('guard','Interlock') or ref in extra:
                if n!='NC':groups[n].append(ident)
                bx=p.GetBoundingBox()
                obstacle(n,ident,u,v,k.ToMM(bx.GetWidth())/2,k.ToMM(bx.GetHeight())/2,0,2 if ref in extra else 1,1)
                coords[ident]=(u,v)
            pads.append([ref,num,n,round(u,5),round(v,5),k.ToMM(p.GetDrillSize().x),key,byref[ref]])

        bounds=f.GetBoundingBox(False,False)
        height=0 if ref.startswith(('TP','J')) else 2.7 if ref in ('U1801','D501') else 2.
        if ref in extra:height=extra[ref]['height']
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
    def fixed(n,points,layer=k.F_Cu,w=.20):
        for a,z in zip(points,points[1:]):
            trace(n,a,z,layer,w)
            steps=math.ceil(math.dist(a,z)/.06)
            for i in range(steps+1):
                x,y=[v+(t-v)*i/steps for v,t in zip(a,z)]
                obstacle(n,'-',x,y,0,0,w/2,1 if layer==k.F_Cu else 2,0)
    def access(n,pts):
        if not groups.get(n):return
        fixed(n,pts)
        x,y=pts[-1]
        coords[n]=(x,y)
        obstacle(n,n,x,y,0,0,.1,1,0)
        groups[n].insert(0,n)
    # Keep the existing four-wire R502 routes and take separate R501 force-side
    # taps for the hard cutoff. No use of the controller Kelvin pair here.
    for n,pts in [('OUT_KN',[(6.5,26.2),(6.5,28.2),(6.6,28.3)]),
                  ('OUT_KP',[(9.1,26.2),(9.1,28.2),(9.,28.3)]),
                  ('BR_IN_N',[(6.6,30),(6.6,31.5),(6.9,31.8),(6.5,32.2),(6.5,33.9)]),
                  ('BR_IN_P',[(9,30),(9,31.6),(8.8,31.8),(9.1,32.1),(9.1,33.9)])]:
        fixed(n,pts);del groups[n]
    if revision:revision.kelvin(fixed,groups,k.B_Cu)
    access('CLK_RX',[(5.5,8),(5.5,24.1)])
    access('LV_FAST',[(55.635,76.015),(55.635,74),(47.5,74)])
    access('L_IN',[(54.365,81.985),(54.365,84),(47.5,84)])
    access('BOOST_IN',[(53,36),(47.5,36)])
    # Keep the switching loop, V5 feed and clock local to B.Cu.
    fixed('AUX_SW',[(19.625,28.8),(19.625,33.05)],k.B_Cu,.48)
    fixed('AUX_SW',[(19.625,32),(22.125,32)],k.B_Cu,.5)
    del groups['AUX_SW']
    fixed('V5',[(16.575,28.8),(16.575,32.25),(17.3625,33.0375)],k.B_Cu,.48)
    fixed('V5',[(15.1,32.25),(16.575,32.25)],k.B_Cu,.48)
    groups['V5'].remove('U8103.5')
    groups['V5'].remove('L8200.1')
    fixed('V10_AUX',[(24.5,32),(24.5,34.225)],k.B_Cu,.5)
    groups['V10_AUX'].remove('D8200.1')
    fixed('XO_100M',[(39.1875,34),(42.1,34),(42.925,33.175),(43.85,33.175)],k.B_Cu)
    del groups['XO_100M']
    for n,y,dy in [('TRIP_P',58.95,.525),('TRIP_N',61.55,-.525)]:
        fixed(n,[(41.775,y),(45.375,y)],k.B_Cu)
        fixed(n,[(43.6,y),(43.6,y+dy)],k.B_Cu)
        del groups[n]
    direct.update({'1802.2':1804,'1802.6':8301,'1802.7':8302,'1802.15':8303,
                   '1802.18':8304,'1802.19':8305,'1802.24':8306,'1802.31':8307,
                   '1806.3':8309,'1807.5':1806,'1803.8':1808,'1805.5':1809,
                   '507.14':8310,'612.14':8311,'617.14':8312,
                   '8200.5':8203,'8210.6':8210,'8211.8':8212,'8220.3':8220,
                   '8221.5':8222,'618.5':8224,'619.5':8225})
    if revision:direct.update(revision.bypass)
    jobs.append('D V3V3 X1801.4 C8308.1')
    groups['V3V3'].remove('X1801.4')
    groups['V3V3'].remove('C8308.1')
    if 'U1802' in extra:
        groups['PGND'].remove('U1802.33')
        x,y=coords['U1802.33']
        for dx in (-.6,.6):
            for dy in (-.6,.6):
                via('PGND',(x+dx,y+dy))
                obstacle('PGND','-',x+dx,y+dy,0,0,.3,3,1)
    # Connect each guard bypass to its IC before terminating at the plane.
    for a,cap in direct.items():
        n=spec['C'+str(cap)][2]['1'][1]
        jobs.append(f'D {n} U{a} C{cap}.1')
        groups[n].remove('U'+a)
        groups[n].remove('C'+str(cap)+'.1')
    def signal(n):
        todo=groups.pop(n,[])
        if not todo:return
        used=[todo.pop(0)]
        while todo:
            near=min(todo,key=lambda t:min(math.dist(coords[t],coords[x]) for x in used))
            used.append(near);todo.remove(near)
        for pin in used:jobs.append(f'T {n} {pin} -')
    for n in 'LV_FAST L_IN CLK_RX V10_AUX CMD_A AGND SYNCIN SYNCOUT BR_FAST_IN BR_I BR_TAP_MID OUT_K'.split():signal(n)
    for n in ['PGND','V5','V3V3']:
        for pin in groups.pop(n):jobs.append(f'P {n} {pin} -')
    for n in list(groups):signal(n)
    exe=stage/'route'
    subprocess.run(['g++','-O3','-std=c++17',Path(__file__).resolve().parent/'route.cpp','-o',exe],check=True)
    r=subprocess.run([exe],input='\n'.join(jobs),text=True,stdout=subprocess.PIPE)
    for row in r.stdout.splitlines():
        n,l,x,y,q,a,c=row.split()
        start=int(x)/10,int(y)/10
        if l!=q:via(n,start)
        else:trace(n,start,(int(a)/10,int(c)/10),k.F_Cu if l=='0' else k.B_Cu,.20)
    silk(59.5,8,'CONTROL',1.65)
    silk(59.5,11,'REV C   /   HOLD' if revision else 'REV B    /    10 A',1.0)
    silk(59.5,15,'UNPOWERED',.87)
    silk(7.8,3.35,'M18   RX',.95)
    silk(5.5,10.1,'CLK_RX')
    silk(38,4,'IN >');silk(38,12,'> OUT')
    for j,t in enumerate(['+5','A','B','0']):silk(44.25,14-4*j,t)
    silk(21.5,8,'ISO',.92,False,90)
    silk(21,26,'M12   /   GUARD',.96)
    silk(38.5,43,'M13',1.45)
    silk(38.5,46,'INTERLOCK',.96)
    for x,y,s in ([] if revision else [(4,24.5,'V')])+[(6.54,24.5,'-'),(9.08,24.5,'+'),(11.96,92.7,'T'),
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
    if revision:revision.legends(silk)
    else:silk(24,88,'CONTROL B    /    HOLD',1,True)
    if not revision:silk(24,92,'BIAS     •     PROOF     •     PHASE',.92,True)
    import components3d
    components3d.install(b)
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
