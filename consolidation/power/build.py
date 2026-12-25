#!/usr/bin/python3
"""Rebuild the consolidated M05 power PCB and its local KiCad 9 schematic."""
import json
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
    settings['rules']={'min_clearance':0.3,'min_copper_edge_clearance':0.45,
                       'min_track_width':0.25,'min_through_hole_diameter':0.3,
                       'min_via_annular_width':0.15,'min_hole_clearance':0.3}
    job['net_settings']={'meta':{'version':4},'classes':[
        {'name':'Default','clearance':0.3,'track_width':0.45,'via_diameter':0.8,'via_drill':0.4,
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
        t=stable(p.PCB_TRACK(board),('track',net,layer,a,b))
        t.SetLayer(layer)
        t.SetNet(nets[net])
        t.SetStart(at(*a))
        t.SetEnd(at(*b))
        t.SetWidth(mm(width))
        board.Add(t)

def via(net,x,y):
    t=stable(p.PCB_VIA(board),('via',net,x,y))
    t.SetPosition(at(x,y))
    t.SetWidth(F,mm(.8))
    t.SetDrill(mm(.4))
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

def entry(body):
    global items
    items+=1
    sch.append(body+' (uuid "'+ident(('item',items))+'"))')

def wire(*points):
    for a,b in zip(points,points[1:]):
        pts=' '.join('(xy %.4f %.4f)'%(x*1.27,y*1.27) for x,y in (a,b))
        entry('(wire (pts '+pts+')(stroke (width 0)(type default))')

def label(s,x,y,left=False):
    entry(f'(label {q(s)} (at {x*1.27:.4f} {y*1.27:.4f} {180 if left else 0}) (effects (font (size 1.14 1.14)) (justify {"right" if left else "left"} bottom))')

def note(s,x,y,size=1.35,bold=False):
    entry(f'(text {q(s)} (exclude_from_sim no)(at {x*1.27:.4f} {y*1.27:.4f} 0) (effects (font (size {size} {size}) (bold {"yes" if bold else "no"})) (justify left))')

def dot(x,y):
    entry(f'(junction (at {x*1.27:.4f} {y*1.27:.4f})(diameter 0)(color 0 0 0 0)')

def place(ref,x,y,angle=0,dx=3,dy=-1,align='left'):
    value,lib_id,fp_id,pins,uid=parts.pop(ref)
    bom="(in_bom no)" if ref[0] in "JH" else "(in_bom yes)"
    s=f'(symbol (lib_id {q(lib_id)}) (at {x*1.27:.4f} {y*1.27:.4f} {angle})(unit 1)(exclude_from_sim no){bom}(on_board yes)(dnp no)(uuid "{uid}")'
    for i,(k,v) in enumerate([('Reference',ref),('Value',value),('Footprint',fp_id),('Datasheet','')]):
        hidden='(hide yes)' if i>=2 else ''
        s+=f'(property "{k}" {q(v)} (at {(x+dx)*1.27:.4f} {(y+dy+2*i)*1.27:.4f} {angle%180}) (effects (font (size 1.14 1.14)) (justify {align}) {hidden}))'
    for no in pins:
        s+=f'(pin "{no}" (uuid "{ident(ref+no)}"))'
    s+=f'(instances (project "{project}" (path "/{root}" (reference "{ref}")(unit 1)))))'
    sch.append(s.replace("(justify center)",""))

def connector(ref,x,y,*names):
    place(ref,x,y,dx=3)
    for i,n in enumerate(names):
        wire((x-8,y+2*i),(x-4,y+2*i))
        label(n,x-8,y+2*i,True)

def finish():
    assert not parts, parts
    s=f'''(kicad_sch (version 20250114) (generator "eeschema")
(uuid "{root}") (paper "A4")
(title_block (title "{schematic_title}") (rev "L3.2 / review")
(comment 1 "10 A average input limit    |    UNPOWERED    |    NO FAB"))
(lib_symbols
{chr(10).join(libraries.values())})
{chr(10).join(sch)}
(sheet_instances (path "/" (page "1")))
(embedded_fonts no))
'''
    Path(project+'.kicad_sch').write_text(s)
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
pair='Connector_Generic:Conn_01x02'
to220='Package_TO_SOT_THT:TO-220-3_Horizontal_TabUp'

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
    footprint('CP_13x42_Formed_P5','Radial 470uF review can laid down with preformed leads and 3.5mm axial space',
              (-1.6,-9.25,45.75,4.25),'''
              (fp_rect (start 3.5 -9)(end 45.5 4)(stroke (width .1)(type default))(fill none)(layer "F.Fab"))
              (fp_line (start 0 -5)(end 3.5 -5)(stroke (width .4)(type default))(layer "F.Fab"))
              (fp_line (start 0 0)(end 3.5 0)(stroke (width .4)(type default))(layer "F.Fab"))
              (fp_line (start 3.35 -9.1)(end 3.35 4.1)(stroke (width .15)(type default))(layer "F.SilkS"))
              (fp_line (start 45.65 -9.1)(end 45.65 4.1)(stroke (width .15)(type default))(layer "F.SilkS"))
              (fp_line (start 2.25 -.5)(end 2.25 .5)(stroke (width .15)(type default))(layer "F.SilkS"))
              (fp_line (start 1.75 0)(end 2.75 0)(stroke (width .15)(type default))(layer "F.SilkS"))''','''
              (pad "1" thru_hole rect (at 0 0)(size 2.5 2.5)(drill 1.2)(layers "*.Cu" "*.Mask"))
              (pad "2" thru_hole circle (at 0 -5)(size 2.5 2.5)(drill 1.2)(layers "*.Cu" "*.Mask"))
              ''','through_hole')
    for name,X,w,h in [('Power_5x8',[0],5,8),('GatePair_P3_5625',[0,3.5625],1.8,3.6)]:
        pads='\n'.join(f'(pad "{i}" smd roundrect (at {x} 0)(size {w} {h})(layers "F.Cu" "F.Mask")(roundrect_rratio .10))' for i,x in enumerate(X,1))
        footprint(name,'Direct hand solder, no paste. Provide external strain relief.',
                  (-.25-w/2,-.25-h/2,X[-1]+.25+w/2,.25+h/2),'',pads,'smd exclude_from_bom exclude_from_pos_files')

def power():
    begin('Power','Source   /   M05 commutation and storage',68,56,4)
    local_parts()
    for ref,x,n in [('Q502',59.5,['GL','SW1','PGND']),('Q503',43.5,['GH','LEG_H','SW1']),
                    ('D503',27.5,['LEG_H','HV_LOCAL','LEG_H']),('D504',11.5,['HV_LOCAL','OUT_AN','HV_LOCAL'])]:
        fet=ref.startswith('Q')
        component(ref,'CSD19536KCS' if fet else 'STPS30100ST',
                  'Transistor_FET:Q_NMOS_GDS' if fet else 'Device:D_Schottky_AKA',to220,n,x-2.54,24.35,0,(x,45.6))
    for i,y in enumerate((30.5,45.5)):
        component('C'+str(502+i),'UHW2A471MHD','Device:C_Polarized',
                  'PowerCard:CP_13x42_Formed_P5',['HV_LOCAL','PGND'],19,y,0,(15,y+2.5),True)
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
        component('J'+str(556+i),line+' / return',pair,'PowerCard:GatePair_P3_5625',[line,source],x,15.35)
        trace(line,F,.55,(x,15.35),(x,19.8875))
        trace(source,F,.55,(x+3.5625,15.35),(x+3.5625,20.8))
        silk('J'+str(556+i),x+4.4,12.4,.85)
        silk(line+'   S',x+1.8,18.2,.8)
    for ref,net,x in [('J551','SW1',48),('J552','PGND',56.5),('J553','OUT_AN',11.5),('J554','PGND',19.5)]:
        component(ref,net,single,'PowerCard:Power_5x8',[net],x,5.5,0,(x,10.7))
        silk(net,x,12.25,.8)
    for i,(x,y) in enumerate([(4.5,4.5),(63.5,4.5)]):
        component('H'+str(551+i),'M2.5 insulated','Mechanical:MountingHole','MountingHole:MountingHole_2.7mm_M2.5',[],x,y)
    for x,y in [(11.5,10.5),(48,10.5),(19.5,10.5),(56.5,10.5)]:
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
    # Bridge both cans directly to D503 K and D504 A. No flying bulk connection.
    plane('HV_LOCAL',I,[(7.9,18.4),(35.8,18.4),(35.8,22.35),(22.5,22.35),(22.5,47.2),
                       (15,47.2),(15,28.8),(7.9,28.8)])
    for x in (21,22.5,24,25.5,27,28.5,30,31.5):
        via('HV_LOCAL',x,21.75)
    plane('PGND',G,[(.65,7),(67.35,7),(67.35,38),(22.5,38),(22.5,53),(15,53),(15,38),(.65,38)])
    # Add a closely spaced return directly opposite the In2 can supply.
    # Stitch this rear pour to In1 near the leg and to C502/C503 ground pads.
    area('PGND',B,15,23,22.5,53)
    for x in (15.9,17.2,18.5,19.8,21.1):
        via('PGND',x,24.0)
    plane('SW1',B,[(44.9,8.8),(52,8.8),(52,22.3),(60.55,22.3),(60.55,27.7),
                   (44.9,27.7)])
    area('PGND',F,16,14.3,36,17.5)
    for i in range(6):
        for x in (17.5+3.26*i,18.7+3.26*i):
            via('PGND',x,14.6)
    for net,x in [('SW1',48.85),('PGND',53.15)]:
        for y in (14.3,18.1):
            via(net,x,y)
            trace(net,F,1.15,(x,16.2),(x,y))
    silk('POWER   /   M05',33.4,4.8,1.3)
    silk('UNPOWERED    •    NO FAB',33.4,7.2,.9)
    silk('C504   -   C509',27,12.8,.84)
    silk('C502+',19.5,28.05,.8)
    silk('C503+',19.5,43.1,.8)
    silk('10 A AVG INPUT LIMIT     /     HOLD',40,51.5,1.1)
    silk('M05   /   CANS   100V',33,9,1,True)
    leg_sheet()
    finish()

def leg_sheet():
    note('01   /   SOURCE MODULE      •      COMMUTATION AND RESERVOIR',12,14,2.4,True)
    note('M05   +   local M11 gate damping     /     one branch     /     10 A average input limit',12,19)
    note('UNPOWERED     •     NO FAB',166,14,1.9,True)
    note('C502 / C503 on rear of Power PCB',166,19)
    note('GATE INTERFACE',13,32,1.45,True)
    note('POWER TRAIN',81,32,1.45,True)
    note('STEERING   /   live cathode tabs',134,32,1.45,True)
    for k,y in enumerate((55,87)):
        line,g,rtn=('HO1','GH','SW1') if not k else ('LO1','GL','PGND')
        place('Q'+str(503-k),85,y,dx=5,dy=-5)
        place('R'+str(513-k),55,y,90,0,-5,'center')
        place('R'+str(515-k),67,y+6)
        connector('J'+str(557-k),25,y,line,rtn)
        wire((42,y),(52,y))
        label(line,42,y,True)
        wire((58,y),(67,y),(81,y))
        dot(67,y)
        label(g,72,y)
        wire((67,y),(67,y+3))
        wire((67,y+9),(67,y+12),(87,y+12))
        dot(87,y+12)
        wire((87,y+4),(87,y+12))
    wire((87,51),(87,42),(114,42),(117,42))
    label('LEG_H',93,42)
    for i,x in enumerate((121,175)):
        place('D'+str(503+i),x,42,180,0,-6,'center')
        wire((x-4,44),(x-7,44),(x-7,42))
        dot(x-7,42)
    wire((124,42),(129,42),(168,42),(171,42))
    label('HV_LOCAL',148,42)
    wire((178,42),(187,42))
    label('OUT_AN',187,42)
    wire((87,67),(87,83))
    wire((87,67),(110,67),(110,84))
    label('SW1',96,67)
    place('D502',110,87,270,4,-1)
    wire((110,90),(110,99))
    dot(110,99)
    wire((87,99),(110,99),(129,99))
    label('PGND',93,99)
    wire((129,42),(129,66))
    dot(129,42)
    xs=[129,140,151,162,173,184,194,209]
    for i,x in enumerate(xs):
        place('C'+str([504,505,506,507,508,509,502,503][i]),x,80,dx=1.8)
        wire((x,66),(x,77))
        wire((x,83),(x,99))
        if i<7:
            for y in [66,99]:
                wire((x,y),(xs[i+1],y))
                if i>0 or y==99:
                    dot(x,y)
    note('C504–C509    /    13.2 µF nominal, 4.7 µF effective unverified',134,59)
    note('CARD BOUNDARIES     /     SGND and chassis are absent from this local loop',12,109,1.45,True)
    for j,(x,ns) in enumerate([(26,['SW1']),(70,['PGND']),(110,['OUT_AN']),(153,['PGND'])]):
        connector('J'+str(551+j),x,116,*ns)
    note('L501.2   /   switch end',12,123)
    note('Input return',59,123)
    note('R502.1   /   shunt',93,123)
    note('Load return',142,123)
    note('C502 + C503     /     940 µF total, 100 V',163,117)
    note('HV_LOCAL remains charged. Verify discharge.',163,123)
    note('MOUNTING',13,135,1.3,True)
    for k,x in enumerate((17,48)):
        place('H'+str(551+k),x,141)
    note('LM5170-Q1, L501, sensing, trip, disconnect and branch protection remain external.',13,149,1.15)
    note('No live testing. Confirm formed leads, tab insulation and an independent discharge path.',13,152,1.15)



if __name__ == '__main__':
    power()
