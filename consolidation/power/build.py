#!/usr/bin/python3
"""Rebuild the consolidated M05 + M11 power board from the controller capture."""
import json,math,subprocess,tempfile
import capture
import models
import reservoir
import os
import re
from functools import lru_cache
from pathlib import Path
from uuid import uuid5, NAMESPACE_DNS
import pcbnew as p

os.chdir(Path(__file__).resolve().parent)
base = Path(os.environ.get("KICAD_DATA", "/usr/share/kicad"))
mm = p.FromMM
F, B, G, I = p.F_Cu, p.B_Cu, p.In1_Cu, p.In2_Cu
def q(value):
    return json.dumps(value,ensure_ascii=False)
def at(x,y):
    return p.VECTOR2I(mm(x),mm(y))

def ident(tag):
    return str(uuid5(NAMESPACE_DNS,"modular-ups/consolidation/power/"+project+"/"+str(tag)))

remap={}
def stable(item,key):
    remap[item.m_Uuid.AsString()] = ident(key)
    return item

def begin(name,title,w,h,layers):
    global project,board,nets,parts,libraries,sch,root,job,items,schematic_title
    project = name
    schematic_title = title
    root = ident("root")
    parts, libraries, nets, sch = {}, {}, {}, []
    items = 0
    board = p.BOARD()
    board.SetCopperLayerCount(layers)
    board.GetDesignSettings().SetBoardThickness(mm(1.6))
    # Explicit project rules. All DRC and ERC checks use default severity.
    job = json.loads((base/'template/kicad.kicad_pro').read_text())
    job['meta']['filename']=project+'.kicad_pro'
    job['sheets']=[[root,'Root']]
    settings=job['board']['design_settings']
    settings['rules']={'min_clearance':0.2,'min_copper_edge_clearance':0.45,
                       'min_track_width':0.2,'min_through_hole_diameter':0.3,
                       'min_via_annular_width':0.15,'min_hole_clearance':0.3}
    job['net_settings']={'meta':{'version':4},'classes':[
        {'name':'Default','clearance':0.2,'track_width':0.45,'via_diameter':0.8,'via_drill':0.4,
        'diff_pair_gap':0.3,'diff_pair_width':0.3,'diff_pair_via_gap':0.3,'microvia_diameter':0.3,
        'microvia_drill':0.1,'bus_width':12,'wire_width':6,'line_style':0,
        'pcb_color':'rgba(0, 0, 0, 0.000)','schematic_color':'rgba(0, 0, 0, 0.000)'}]}
    Path(project+'.kicad_pro').write_text(json.dumps(job,indent=2)+'\n')
    outline=[(0,0),(w,0),(w,h),(0,h),(0,0)]
    for i,(a,b) in enumerate(zip(outline,outline[1:])):
        edge=stable(p.PCB_SHAPE(board),'outline'+str(i))
        edge.SetShape(p.SHAPE_T_SEGMENT)
        edge.SetStart(at(*a))
        edge.SetEnd(at(*b))
        edge.SetWidth(mm(0.05))
        edge.SetLayer(p.Edge_Cuts)
        board.Add(edge)

@lru_cache(maxsize=None)
def source_library(lib):
    return (base/"symbols"/(lib+".kicad_sym")).read_text()

def symbol(lib_id):
    # Cache the exact native symbols, including all manufacturer pin numbers.
    lib,part=lib_id.split(':')
    src=source_library(lib)
    definition=src.split('\n\t(symbol "'+part+'"',1)[1].split('\n\t)',1)[0]
    assert "(extends " not in definition
    libraries[lib_id]='(symbol '+q(lib_id)+definition+')'
    pins = {}
    for kind,xy,name,no in re.findall(r'\(pin (\w+) \w+\s+\(at(.*?)\).*?\(name "(.*?)".*?\(number "(.*?)"',definition,re.S):
        pins[no]=(kind,name)
    return pins

def component(ref,value,lib_id,fp_id,netnames,x,y,angle=0,legend=None,rear=False):
    lib,name=fp_id.split(':')
    directory=Path.cwd() if lib=='PowerCard' else base/'footprints'
    fp=p.FootprintLoad(str(directory/(lib+'.pretty')),name)
    assert fp, fp_id
    uid=ident('sym/'+ref)
    stable(fp,'fp/'+ref)
    fp.SetFPID(p.LIB_ID(lib,name))
    fp.SetReference(ref)
    fp.SetValue(value)
    fp.SetPath(p.KIID_PATH('/'+root+'/'+uid))
    fp.SetSheetfile(project+'.kicad_sch')
    fp.SetSheetname('Root')
    fp.SetOrientationDegrees(angle)
    fp.SetPosition(at(x,y))
    board.Add(fp)
    if rear:
        fp.Flip(fp.GetPosition(),p.FLIP_DIRECTION_TOP_BOTTOM)
    fp.Value().SetVisible(False)
    text=fp.Reference()
    text.SetVisible(bool(legend))
    if legend:
        text.SetPosition(at(*legend[:2]))
        text.SetTextSize(at(0.83,0.83))
        text.SetTextThickness(mm(.14))
        text.SetTextAngleDegrees((legend[2] if len(legend)>2 else 0)-fp.GetOrientationDegrees())
    pins=symbol(lib_id)
    assert len(netnames)==len(pins)
    for i,obj in enumerate([*fp.Pads(),*fp.GraphicalItems(),*fp.GetFields()]):
        stable(obj,ref+'/obj/'+str(i))
    for pad in fp.Pads():
        n=pad.GetNumber()
        if not n:
            continue
        net=netnames[int(n)-1]
        if net not in nets:
            nets[net]=p.NETINFO_ITEM(board,'/'+net)
            board.Add(nets[net])
        pad.SetNet(nets[net])
        pad.SetPinType(pins[n][0])
        if pins[n][1]!='~':
            pad.SetPinFunction(pins[n][1])
    parts[ref]=(value,lib_id,fp_id,pins,uid)

def trace(net,layer,width,*coords):
    for a,b in zip(coords,coords[1:]):
        if a==b:continue
        t=stable(p.PCB_TRACK(board),('track',net,layer,a,b))
        t.SetLayer(layer)
        t.SetNet(nets[net])
        t.SetStart(at(*a))
        t.SetEnd(at(*b))
        t.SetWidth(mm(width))
        board.Add(t)

def via(net,x,y,width=.8,hole=.4):
    t=stable(p.PCB_VIA(board),('via',net,x,y))
    t.SetPosition(at(x,y))
    t.SetWidth(F,mm(width))
    t.SetDrill(mm(hole))
    t.SetLayerPair(F,B)
    t.SetNet(nets[net])
    board.Add(t)

def plane(net,layer,xy):
    z=stable(p.ZONE(board),('zone',net,layer,xy))
    z.SetLayer(layer)
    z.SetNet(nets[net])
    z.SetPadConnection(p.ZONE_CONNECTION_FULL)
    z.SetMinThickness(mm(.4))
    z.SetLocalClearance(mm(.4))
    z.SetIslandRemovalMode(p.ISLAND_REMOVAL_MODE_ALWAYS)
    z.Outline().NewOutline()
    for x,y in xy:
        z.Outline().Append(mm(x),mm(y))
    board.Add(z)

def area(net,layer,x,y,w,h):
    plane(net,layer,[(x,y),(w,y),(w,h),(x,h)])

def silk(s,x,y,size=.95,rear=False,rot=0):
    t=stable(p.PCB_TEXT(board),('silk',s,x,y))
    t.SetText(s)
    t.SetLayer(p.B_SilkS if rear else p.F_SilkS)
    t.SetMirrored(rear)
    t.SetPosition(at(x,y))
    t.SetTextSize(at(size,size))
    t.SetTextThickness(mm(size*.17))
    t.SetTextAngleDegrees(rot)
    board.Add(t)

def finish():
    board.BuildListOfNets()
    p.SaveBoard(project+".kicad_pcb",board)
    out=Path(project+".kicad_pcb")
    out.write_text(re.sub("[0-9a-f-]{36}",lambda m: remap.get(m[0],m[0]),out.read_text()))
    if project=='Power':
        # Trial 70 µm copper on all four faces, 1.6 mm including mask.
        stackup='''(stackup
        (layer "F.SilkS" (type "Top Silk Screen"))
        (layer "F.Paste" (type "Top Solder Paste"))
        (layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))
        (layer "F.Cu" (type "copper") (thickness 0.07))
        (layer "dielectric 1" (type "prepreg") (thickness 0.2) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
        (layer "In1.Cu" (type "copper") (thickness 0.07))
        (layer "dielectric 2" (type "core") (thickness 0.9) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
        (layer "In2.Cu" (type "copper") (thickness 0.07))
        (layer "dielectric 3" (type "prepreg") (thickness 0.2) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
        (layer "B.Cu" (type "copper") (thickness 0.07))
        (layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))
        (layer "B.Paste" (type "Bottom Solder Paste"))
        (layer "B.SilkS" (type "Bottom Silk Screen"))
        (copper_finish "None") (dielectric_constraints no))'''
        out.write_text(out.read_text().replace('(setup\n','(setup\n'+stackup+'\n',1))
    pro=Path(project+".kicad_pro")
    result=json.loads(pro.read_text())
    result["board"]["design_settings"]["rules"].update(job["board"]["design_settings"]["rules"])
    result["net_settings"]=job["net_settings"]
    result["sheets"]=job["sheets"]
    pro.write_text(json.dumps(result,indent=2)+"\n")
    loaded=p.LoadBoard(str(Path(project+".kicad_pcb").resolve()))
    loaded.BuildConnectivity()
    p.ZONE_FILLER(loaded).Fill(loaded.Zones())
    p.SaveBoard(project+'.kicad_pcb',loaded)
    # SWIG saves the application defaults alongside a board. Reapply our rules.
    pro.write_text(json.dumps(result,indent=2)+"\n")

single='Connector_Generic:Conn_01x01'
to220='PowerCard:TO-220-3_Horizontal_TabUp_D140'

def local_parts():
    """Project library. A rear-mounted part flips along the local Y axis."""
    directory=Path('PowerCard.pretty')
    directory.mkdir(exist_ok=True)
    def footprint(name,desc,outline,graphics,pads,kind):
        x,y,r,b=outline
        body = f'''(footprint "{name}" (version 20241229)(generator "pcbnew")(layer "F.Cu")
        (descr "{desc}")
        (property "Reference" "REF**" (at 0 0)(layer "F.SilkS")(effects (font (size .8 .8)(thickness .14))))
        (property "Value" "{name}" (at 0 0)(layer "F.Fab")(hide yes)(effects (font (size .8 .8)(thickness .14))))
        (attr {kind})
        (fp_rect (start {x} {y})(end {r} {b})(stroke (width .05)(type default))(fill none)(layer "F.CrtYd"))
        {graphics}
        {pads})
'''
        (directory/(name+'.kicad_mod')).write_text(re.sub(r'(?m)[ \t]+$', '', body))
    # Local x grows from the lead bend towards the vent. KiCad flips the
    # y coordinates when mounted on B.Cu. Use the largest datasheet body
    # dimensions and reserve L2 at the projecting vent.
    footprint('CP_APL90_LH_Formed_P10','KEMET APL90A821LH080, Type A 1 mm wires preformed for horizontal mounting, 7.5 mm offset, verify tooling',
              (-1.9,-7.5,64.65,17.5),'''
              (fp_rect (start 7.5 -7.25)(end 61.8 17.25)(stroke (width .1)(type default))(fill none)(layer "F.Fab"))
              (fp_rect (start 61.8 0)(end 64.4 10)(stroke (width .1)(type default))(fill none)(layer "F.Fab"))
              (fp_line (start 0 10)(end 7.5 10)(stroke (width .55)(type default))(layer "F.Fab"))
              (fp_line (start 0 0)(end 7.5 0)(stroke (width .55)(type default))(layer "F.Fab"))
              (fp_line (start 7.35 -7.35)(end 7.35 2.5)(stroke (width .15)(type default))(layer "F.SilkS"))
              (fp_line (start 7.35 7)(end 7.35 17.35)(stroke (width .15)(type default))(layer "F.SilkS"))
              (fp_line (start 61.95 -7.35)(end 61.95 17.35)(stroke (width .15)(type default))(layer "F.SilkS"))
              (fp_line (start 2.75 -.7)(end 2.75 .7)(stroke (width .2)(type default))(layer "F.SilkS"))
              (fp_line (start 2.05 0)(end 3.45 0)(stroke (width .2)(type default))(layer "F.SilkS"))
              (fp_line (start 2.05 10)(end 3.45 10)(stroke (width .2)(type default))(layer "F.SilkS"))''','''
              (pad "1" thru_hole rect (at 0 0)(size 2.8 2.8)(drill 1.4)(layers "*.Cu" "*.Mask"))
              (pad "2" thru_hole circle (at 0 10)(size 2.8 2.8)(drill 1.4)(layers "*.Cu" "*.Mask"))
              ''','through_hole')
    for name,X,w,h in [('Power_5x8',[0],5,8)]:
        pads='\n'.join(f'(pad "{i}" smd roundrect (at {x} 0)(size {w} {h})(layers "F.Cu" "F.Mask")(roundrect_rratio .10))' for i,x in enumerate(X,1))
        footprint(name,'Direct hand solder, no paste. Provide external strain relief.',
                  (-.25-w/2,-.25-h/2,X[-1]+.25+w/2,.25+h/2),'',pads,'smd exclude_from_bom exclude_from_pos_files')

def power():
    begin('Power','Source   /   M05 + M11 boost control',68,56,4)
    local_parts()
    for ref,x,n in [('Q502',59.5,['GL','SW1','PGND']),('Q503',43.5,['GH','LEG_H','SW1']),
                    ('D503',27.5,['LEG_H','HV_LOCAL','LEG_H']),('D504',11.5,['HV_LOCAL','OUT_AN','HV_LOCAL'])]:
        fet=ref.startswith('Q')
        component(ref,'CSD19536KCS' if fet else 'STPS30100ST',
                  'Transistor_FET:Q_NMOS_GDS' if fet else 'Device:D_Schottky_AKA',to220,n,x-2.54,24.35,0,(x,45.6))
    component('C502','APL90A821LH080','Device:C_Polarized',
              'PowerCard:CP_APL90_LH_Formed_P10',['HV_LOCAL','PGND'],4,45.5,0,(4,40.5),True)
    component('D502','100 V clamp / HOLD','Device:D_Schottky','Diode_SMD:D_SMB',['SW1','PGND'],51,16.2,0,(51,12.85))
    for i in range(6):
        x=18.1+3.26*i
        component('C'+str(504+i),'2u2 100V','Device:C','Capacitor_SMD:C_1210_3225Metric',['HV_LOCAL','PGND'],x,18,90)
    for i,x in enumerate((56.96,40.96)):
        line,g,source=('LO1','GL','PGND') if i==0 else ('HO1','GH','SW1')
        component('R'+str(512+i),'2R2','Device:R','Resistor_SMD:R_0805_2012Metric',[line,g],x,20.8,-90)
        component('R'+str(514+i),'10k','Device:R','Resistor_SMD:R_0805_2012Metric',[g,source],x+2.65,20.8,0)
        trace(g,F,.46,(x,24.35),(x,21.7125),(x+.825,21.7125),(x+1.7375,20.8))
        trace(source,F,.55,(x+5.08,24.35),(x+5.08,22.3175),(x+3.5625,20.8))
    for ref,net,x in [('J551','SW1',48),('J552','PGND',56.5),('J553','OUT_AN',11.5),('J554','PGND',19.5)]:
        component(ref,net,single,'PowerCard:Power_5x8',[net],x,5.5,0,(x,10.7))
        silk(net,x,12.25,.8)
    for i,(x,y) in enumerate([(4.5,4.5),(63.5,4.5)]):
        component('H'+str(551+i),'M2.5 insulated','Mechanical:MountingHole','MountingHole:MountingHole_2.7mm_M2.5',[],x,y)
    for x,y in [(11.5,10.5),(19.5,10.5),(56.5,10.5)]:
        name={11.5:'OUT_AN',48:'SW1'}.get(x,'PGND')
        for dx in (-2.4,-1.2,0,1.2,2.4):
            via(name,x+dx,y)
    # Short F.Cu straps with In2.Cu reinforcement for the two high-current switching nets.
    trace('LEG_H',F,2,(24.96,24.35),(24.96,26.95),(30.04,26.95),(43.5,26.95),(43.5,24.35))
    trace('LEG_H',F,2,(30.04,26.95),(30.04,24.35))
    trace('SW1',F,2,(46.04,24.35),(46.04,26.95),(59.5,26.95),(59.5,24.35))
    trace('HV_LOCAL',F,2,(8.96,24.35),(8.96,26.95),(14.04,26.95),(14.04,24.35))
    for x in (8.96,14.04,27.5):
        trace('HV_LOCAL',F,1.9,(x,24.35),(x,21))
    trace('OUT_AN',B,2,(11.5,24.35),(11.5,19))
    area('OUT_AN',B,8.3,8.8,14.7,21)
    for net,x in [('OUT_AN',11.5),('PGND',19.5),('SW1',48),('PGND',56.5)]:
        area(net,F,x-3,1,x+3,11.2)
    area('HV_LOCAL',F,7.9,18.6,36,22.5)
    area('LEG_H',I,23,22.8,44.75,28.6)
    area('SW1',I,45.25,22.8,60.65,28.6)
    # Overlap the In2/B current paths to C502. Keep the return off In1 near the capacitor.
    plane('HV_LOCAL',I,reservoir.supply())
    for x in (21,22.5,24,25.5,27,28.5,30,31.5):
        via('HV_LOCAL',x,21.75)
    plane('PGND',G,reservoir.quiet_plane())
    plane('PGND',B,reservoir.return_path())
    for x,y in reservoir.stitches():
        via('PGND',x,y)
    # The controller takes the old B.Cu switch corridor. Keep force current on
    # the component face, with the In1 shield intact between it and the driver.
    plane('SW1',F,[(45,9.5),(51,9.5),(51,20.2),(47.55,23.65),(47.55,25.5),
                   (45.8,25.5),(45.8,20.8),(47.35,19.25),(47.35,11.4),(45,11.2)])
    area('PGND',F,16,14.3,36,17.5)
    for i in range(6):
        for x in (17.5+3.26*i,18.7+3.26*i):
            if x<27:via('PGND',x,14.6)
    for x in (29.2,30.4,31.6):via('PGND',x,14.5)
    for x,y in [(53.15,14.3),(53.15,18.1)]:
        via('PGND',x,y)
        trace('PGND',F,1.15,(x,16.2),(x,y))
    silk('U501    /    M11',34.5,34,1,True)
    silk('POWER    /    820 uF    80 V',34.5,46,.95,True)
    silk('C502+',3.65,48.6,.8)
    silk('POWER   /   APL90    /    REVIEW HOLD',39,51.5,1.1)
    drive()
    models.install(board)
    finish()

def aux(item,x,y,angle=0,front=False):
    ref=item['ref']
    lib,part=item['fp'].split(':')
    directory={'Boost':Path('../boost'),'WireHands':Path('../control')}.get(lib,base/'footprints')
    fp=p.FootprintLoad(str((directory/(lib+'.pretty')).resolve()),part)
    assert fp, item['fp']
    uid=ident('sym/'+ref)
    stable(fp,'fp/'+ref)
    fp.SetFPID(p.LIB_ID(lib,part))
    fp.SetReference(ref);fp.SetValue(item['value'])
    fp.SetPath(p.KIID_PATH('/'+root+'/'+uid))
    fp.SetSheetfile(project+'.kicad_sch');fp.SetSheetname('Root')
    fp.SetPosition(at(x,y));board.Add(fp)
    if not front:fp.Flip(fp.GetPosition(),p.FLIP_DIRECTION_LEFT_RIGHT)
    fp.SetOrientationDegrees(angle if front else 180+angle)
    fp.Reference().SetVisible(False);fp.Value().SetVisible(False)
    pins=capture.pinmap(item)
    for i,obj in enumerate([*fp.Pads(),*fp.GraphicalItems(),*fp.GetFields()]):
        stable(obj,ref+'/obj/'+str(i))
    for pad in fp.Pads():
        n=pad.GetNumber()
        if not n:continue
        net=item['pins'][int(n)-1]
        typ,name=pins[n]
        if net is None:net=f'unconnected-({ref}-{name}-Pad{n})'
        if net not in nets:
            nets[net]=p.NETINFO_ITEM(board,net if net.startswith('unconnected-') else '/'+net)
            board.Add(nets[net])
        pad.SetNet(nets[net]);pad.SetPinType(typ)
        if name!='~':pad.SetPinFunction(name)

def drive():
    circuit=json.loads(Path('../boost/circuit.json').read_text())['parts']
    # B.Cu as seen through the board. Zero rotation mirrors X. Pad 1 of
    # an unrotated rear passive is to the right. +90 puts it above pad 2.
    pos={
        'U501': (43, 12),
        'C518': (43.8, 18.45, 180),
        'C510': (44.65, 20.55, 180),
        'R529': (47.05, 18.45),
        'R511': (34.85, 20.65, 180),
        'D511': (39.35, 20.95),
        'C512': (39.4, 18.55),
        'R510': (34.55, 12, 0, True),
        'C511': (33.35, 12.4),
        'C521': (35.35, 9.5, 90),
        'R571': (28.9, 8.45, 180),
        'R572': (28.9, 10.55, 180),
        'C522': (32.4, 6.6),
        'C523': (30.05, 12.4),
        'D512': (31.45, 9.5, 90),
        'D513': (33.45, 9.5, -90),
        'R518': (31.7, 15.9),
        'R520': (34.85, 18.9),
        'C526': (28.55, 18.15),
        'R528': (28.4, 16.15),
        'C516': (25.55, 9.95, 180, True),
        'C517': (34.85, 17.25),
        'C513': (31.75, 17.85),
        'R525': (27.1, 12.6, 0, True),
        'R522': (29, 4.65, 0, True),
        'R524': (29, 6.3, 0, True),
        'R516': (47.8, 3.8),
        'R517': (47.8, 5.45),
        'R521': (39.5, 1.5, 0, True),
        'C601': (43.1, 3.2, 0, True),
        'R610': (43.1, 1.5, 0, True),
        'R607': (32, 4.6, 0, True),
        'R1802': (35.3, 3, 0, True),
        'R527': (32.4, 4.6),
        'C515': (35.7, 4.55),
        'C524': (51.25, 12, 180),
        'R570': (53.9, 7.65, 180),
        'C519': (56.05, 13.85, 180),
        'R519': (55.6, 12.2, 180),
        'C525': (55.65, 15.45, 180),
        'C520': (50.75, 16.45, 180),
        'R526': (59.55, 13.25, 180),
        'C514': (50.8, 18.55, 180),
        'C527': (55.8, 17.15, 180),
        'R573': (25.2, 6.5, 180),
        'R574': (25.2, 8.1, 180),
        'Q570': (24.95, 11.0),
    }
    for i,n in enumerate([582,574,580,579,578,573,575,581,577,576,572,570,571]):
        pos['J'+str(n)]=(22.75+i*1.75,2)
    assert set(pos)=={r['ref'] for r in circuit}, set(pos) ^ {r['ref'] for r in circuit}
    for item in circuit:aux(item,*pos[item['ref']])
    pin={}
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNumber():
                pin[fp.GetReference()+'.'+pad.GetNumber()]=tuple(round(v,6) for v in p.ToMM(pad.GetPosition()))
    wires(pin,circuit)

def wires(pin,circuit):
    # 1.1 mm pitch filled thermal array. Tie the EP to PGND, keep the
    # AGND polygon off the plate and connect AGND at R529 only.
    for dx in (-1.65,-.55,.55,1.65):
        for dy in (-1.65,-.55,.55,1.65):
            via('PGND',43+dx,12+dy,.6,.3)
    trace('PGND',B,.28,(43.25,16.25),(43.25,14.95))
    trace('PGND',B,.28,(47.25,9.25),(46.05,9.25))
    trace('PGND',B,.28,(47.25,9.75),(46.05,9.75))
    trace('PGND',B,.28,(45.75,16.25),(45.75,14.95))
    trace('PGND',B,.26,(43.25,16.25),(43.25,17.31),(44.39,18.45),pin['C518.2'])
    trace('PGND',B,.55,pin['C518.2'],pin['R529.2'])
    trace('V10_AUX',B,.26,(42.75,16.25),(42.75,17.65),(43.025,17.925))
    trace('V10_AUX',B,.52,(43.025,17.925),(43.025,18.025),pin['C518.1'],
            (43.025,20.4),pin['C510.1'])
    trace('PGND',B,.6,pin['R529.2'],(46.025,20.45),pin['C510.2'])
    trace('HO1',B,.26,(41.25,16.25),(41.25,17.95),(41.45,18.15))
    trace('HO1',B,.42,(41.45,18.15),(41.45,18.55))
    via('HO1',41.45,18.55,.7,.3)
    trace('HO1',F,.5,(41.45,18.55),(40.96,19.09),pin['R513.1'])
    trace('HB1',B,.26,(40.75,16.25),(40.75,17.6),(40.35,18))
    trace('HB1',B,.42,(40.35,18),pin['C512.1'],(40.35,20.8),pin['D511.1'])
    trace('SW1',B,.26,(40.25,16.25),(40.25,17.1),(39.75,17.6),(39.4,17.6),pin['C512.2'])
    # Pass through the 0.65 mm channel between the diode pads with
    # 0.225 mm each side. Return to the Q503 source, not its gate.
    trace('SW1',B,.42,pin['C512.2'],(38.45,19.325),(38.675,19.55))
    trace('SW1',B,.2,(38.675,19.55),(38.675,22.1))
    trace('SW1',B,.42,(38.675,22.1),(39.025,22.45),(44.14,22.45),pin['Q503.3'])
    # LO1 on In2 above the return plane. Neither gate leaves this PCB.
    trace('LO1',B,.26,(42.25,16.25),(42.25,17.25),(42.0,17.65))
    via('LO1',42.0,17.65,.6,.3)
    trace('LO1',I,.5,(42.0,17.65),(43.9,19.6),(56.01,19.6),(56.96,18.65))
    via('LO1',56.96,18.65,.7,.3)
    trace('LO1',F,.52,(56.96,18.65),pin['R512.1'])
    # Preserve paired sense polarity to the differential filter.
    trace('CSA1',B,.22,pin['J579.1'],(28,8.375),pin['R571.1'])
    trace('CSB1',B,.22,pin['J580.1'],(26.25,3.4),(27,4.15),(27,9.475),pin['R572.1'])
    plane('AGND',I,[(22.95,.65),(56.6,.65),(56.6,18.15),(38.2,18.15),
                    (38.2,21.95),(22.95,21.95)])
    plane('PGND',I,[(38.7,18.75),(63.25,18.75),(63.25,28.4),(61.15,28.4),
                    (61.15,22.3),(38.7,22.3)])
    route_aux(pin,circuit)

def route_aux(pin,circuit):
    from collections import defaultdict
    jobs=[]
    def shape(x,y,sx,sy,r,mask,n='-',hole=1,ref='-'):
        jobs.append(f'pad {n} {ref} {x:.6f} {y:.6f} {sx:.6f} {sy:.6f} {r:.6f} {mask} {hole}')
    for fp in sorted(board.GetFootprints(),key=lambda f:f.GetReference()):
        for pad in fp.Pads():
            num=pad.GetNumber()
            if not num:continue
            x,y=p.ToMM(pad.GetPosition())
            box=pad.GetBoundingBox()
            n=pad.GetNetname().lstrip('/')
            layers=int(pad.IsOnLayer(B))+2*int(pad.IsOnLayer(F))
            shape(x,y,p.ToMM(box.GetWidth())/2,p.ToMM(box.GetHeight())/2,0,layers,n,1,fp.GetReference()+'.'+num)
    for s in board.GetTracks():
        n=s.GetNetname().lstrip('/')
        if s.GetClass()=='PCB_VIA':
            shape(*p.ToMM(s.GetPosition()),0,0,p.ToMM(s.GetWidth(F))/2,3,n)
        else:
            layer={B:1,F:2}.get(s.GetLayer(),0)
            x,y=p.ToMM(s.GetStart());u,v=p.ToMM(s.GetEnd())
            steps=max(1,math.ceil(math.hypot(u-x,v-y)*15))
            for k in range(steps+1):
                shape(x+(u-x)*k/steps,y+(v-y)*k/steps,0,0,p.ToMM(s.GetWidth())/2,layer,n,0)
    # No auxiliary traces across the power pours.
    for x0,y0,x1,y1,mask in [(45,.7,52,11.7,2),(46.7,11.7,51.3,21,2),
           (15,14.1,36,18.4,2),(16.5,.65,22.5,11.7,2),
           (52.2,.65,60,11.7,2),(15,18.4,36,22.7,2),
           (15,22.75,63,24,3),(45.6,21,50,23,2)]:
        shape((x0+x1)/2,(y0+y1)/2,(x1-x0)/2,(y1-y0)/2,0,mask)
    for x,y,u,v in [(25.1,3,25.1,12.6),(25.1,12.6,26.4,12.6),(26.5,1.6,50.4,1.6),
                    (16.75,.8,50.85,.8),(51.2,2.4,51.2,7.9),(52.55,2.5,52.55,10.25)]:
        shape((x+u)/2,(y+v)/2,abs(u-x)/2,abs(v-y)/2,.14,2 if y==v==12.6 else 0)
    shape(25.1,12.6,0,0,.30,3,'VINX')
    done={'U501.'+str(i) for i in [1,2,13,18,19,20,22,23,24,49]}
    done.update('C512.1 C512.2 D511.1 C510.1 C518.2 R529.2 J579.1 J580.1 R571.1 R572.1'.split())
    groups=defaultdict(list)
    for t in circuit:
        for i,n in enumerate(t['pins'],1):
            k=t['ref']+'.'+str(i)
            if n and k not in done:groups[n].append(k)
    groups['HV_LOCAL'].append('VINFEED')
    pin['VINFEED']=(52.55,10.25)
    shape(52.55,10.25,0,0,.35,3,'HV_LOCAL',1,'VINFEED')
    via('HV_LOCAL',52.55,10.25,.7,.3)
    trace('HV_LOCAL',I,.28,(21,21.75),(21,20.8),(18.75,20.8),(15.05,17.1),(15.05,2.5),(16.75,.8),(50.85,.8),(52.55,2.5),(52.55,10.25))
    shape(51.8,8.35,0,0,.3,3,'VINX',1,'VINXFEED')
    pin['VINXFEED']=(51.8,8.35)
    via('VINX',51.8,8.35,.6,.3)
    via('VINX',25.1,12.6,.6,.3)
    trace('VINX',I,.22,(51.8,8.35),(51.2,7.9),(51.2,2.4),(50.4,1.6),(26.5,1.6),(25.1,3),(25.1,12.6))
    trace('VINX',F,.22,(25.1,12.6),pin['R525.1'])
    groups['VINX'].remove('R525.1')
    groups['VINX'].append('VINXFEED')
    order=['CSA_PROT','CSB_PROT','VCCA_D','COMP1','RAMP1','OVPB','IPK','HB1','IOUT1','OSC_D','DT_D',
           'V10_AUX','BOOT_R','HV_LOCAL','RAMP2_H','OVPA','COMP2_H','SS_D','BRKS','BRKG','CMD_A',
           'SYNCIN','EN_PWM','TRIP_G','NFAULT_D','VINX','SYNCOUT','UVLO_D','FAST_TRIP']
    plan=[]
    for name in list(dict.fromkeys(order+list(groups))):
        if name in ('PGND','AGND'):continue
        options=groups[name][:]
        if not options:continue
        if name=='V10_AUX':options.insert(0,options.pop(options.index('C518.1')))
        used=[options.pop(0)]
        while options:
            pick=min(options,key=lambda k:min(math.dist(pin[k],pin[z]) for z in used))
            used.append(pick);options.remove(pick)
        for k in used:plan.append(f'T {name} {k} -')
    for name in ('PGND','AGND'):
        for k in groups[name]:plan.append(f'P {name} {k} -')
    with tempfile.TemporaryDirectory() as tmp:
        runner=Path(tmp)/'route'
        subprocess.run(['g++','-O3','-std=c++17','drive_route.cpp','-o',runner],check=True)
        result=subprocess.run([runner],input='\n'.join(jobs+plan)+'\n',text=True,
                              stdout=subprocess.PIPE,check=True)
    for row in result.stdout.splitlines():
        net,*pts=row.split()
        a,x,y,b,u,v=map(int,pts)
        if a!=b:via(net,x/20,y/20,.60,.30)
        else:trace(net,[B,F][a],.20,(x/20,y/20),(u/20,v/20))
if __name__=='__main__':power()
