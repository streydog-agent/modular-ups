#!/usr/bin/python3
"""KiCad 9 native review boards for the M05 stage, intentionally incomplete."""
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
    return str(uuid5(NAMESPACE_DNS,"modular-ups/power/"+project+"/"+str(tag)))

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
    if name=="BoostLeg":
        outline=[(0,0),(68,0),(68,10),(48,10),(48,32),(20,32),(20,10),(0,10),(0,0)]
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
    if part=="SQJQ112E":
        # Mirror KiCad's flattening of the inherited SQJQ160E pin geometry.
        parent=src.split('\n\t(symbol "SQJQ160E"',1)[1].split('\n\t)',1)[0]
        properties=definition[definition.index('(property '):].split('(embedded_fonts')[0]
        definition=parent[:parent.index('(property ')]+properties+parent[parent.index('(symbol '):].replace("SQJQ160E_",part+"_")
    assert "(extends " not in definition
    libraries[lib_id]='(symbol '+q(lib_id)+definition+')'
    pins = {}
    for kind,xy,name,no in re.findall(r'\(pin (\w+) \w+\s+\(at(.*?)\).*?\(name "(.*?)".*?\(number "(.*?)"',definition,re.S):
        pins[no]=(kind,name)
    return pins

def component(ref,value,lib_id,fp_id,netnames,x,y,angle=0,legend=None,rear=False):
    lib,name=fp_id.split(':')
    fp=p.FootprintLoad(str(base/'footprints'/(lib+'.pretty')),name)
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
    if project=='InputCutoff':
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
to220='Package_TO_SOT_THT:TO-220-3_Vertical'
wire_pad='Connector_Wire:SolderWire-2.5sqmm_1x01_D2.4mm_OD3.6mm'
gate='Connector_Wire:SolderWire-0.25sqmm_1x02_P4.2mm_D0.65mm_OD1.7mm'
bulk='Connector_Wire:SolderWire-1.5sqmm_1x02_P6mm_D1.7mm_OD3mm'

def leg():
    begin('BoostLeg','M05   /   Synchronous boost leg and steering diodes',68,32,4)
    for ref,x,n in [('Q502',59.5,['GL','SW1','PGND']),('Q503',43.5,['GH','LEG_H','SW1']),
                    ('D503',27.5,['LEG_H','HV_LOCAL','LEG_H']),('D504',11.5,['HV_LOCAL','OUT_AN','HV_LOCAL'])]:
        fet=ref.startswith('Q')
        component(ref,'CSD19536KCS' if fet else 'STPS30100ST',
                  'Transistor_FET:Q_NMOS_GDS' if fet else 'Device:D_Schottky_AKA',to220,n,x-2.54,4.05,0,(x+6.6,3,90))
    component('D502','100 V clamp / HOLD','Device:D_Schottky','Diode_SMD:D_SMB',['SW1','PGND'],44,16.2,0,(44,13.15))
    for i in range(6):
        x=22.05+3.26*i
        component('C'+str(504+i),'2u2 100V','Device:C','Capacitor_SMD:C_1210_3225Metric',['HV_LOCAL','PGND'],x,12.9,-90)
    for i,x in enumerate((56.96,40.96)):
        line,g,source=('LO1','GL','PGND') if i==0 else ('HO1','GH','SW1')
        component('R'+str(512+i),'2R2','Device:R','Resistor_SMD:R_0805_2012Metric',[line,g],x,7.38,90)
        component('R'+str(514+i),'10k','Device:R','Resistor_SMD:R_0805_2012Metric',[g,source],x+2.65,7.38,0)
        trace(g,F,.46,(x,4.05),(x,6.4675),(x+.825,6.4675),(x+1.7375,7.38))
        trace(source,F,.55,(x+5.08,4.05),(x+5.08,5.8625),(x+3.5625,7.38))
    component('J556','LO1 / return',pair,gate,['LO1','PGND'],54,7.6,180)
    component('J557','HO1 / return',pair,gate,['HO1','SW1'],42.0,11,0)
    trace('LO1',F,.46,(56.96,8.2925),(54.6925,8.2925),(54,7.6))
    trace('HO1',F,.46,(40.96,8.2925),(40.96,9.96),(42,11))
    trace('SW1',F,.55,(44.5225,7.38),(44.5225,9.3225),(46.2,11))
    for ref,net,x,y in [('J551','SW1',44.4,22.2),('J552','PGND',44.4,28.7),('J553','OUT_AN',23.6,22.2),('J554','PGND',23.6,28.7)]:
        component(ref,net,single,wire_pad,[net],x,y)
        silk(net,x,y-2.85,.8)
    component('J555','Bulk pair',pair,bulk,['HV_LOCAL','PGND'],31,20.7,0)
    silk('J555',34,20.7,.8,True)
    silk('C504   -   C509',30,17.45,.85)
    silk('HV+',31,23.5,.85)
    silk('RTN',37,23.5,.85)
    for i,x in enumerate((30,38)):
        component('H'+str(551+i),'M2.5 insulated','Mechanical:MountingHole','MountingHole:MountingHole_2.7mm_M2.5',[],x,28.4)
    # Top strap traces are reinforced by In2.Cu and/or B.Cu pours.
    trace('LEG_H',F,2,(24.96,4.05),(24.96,1.60),(30.04,1.60),(43.5,1.60),(43.5,4.05))
    trace('LEG_H',F,2,(30.04,1.60),(30.04,4.05))
    trace('SW1',F,2,(46.04,4.05),(46.04,1.60),(59.5,1.60),(59.5,4.05))
    trace('HV_LOCAL',F,2,(8.96,4.05),(8.96,1.60),(14.04,1.60),(14.04,4.05))
    for x in (8.96,14.04,27.5):
        trace('HV_LOCAL',F,1.9,(x,4.05),(x,7.1))
    trace('OUT_AN',B,1.9,(11.5,4.05),(11.5,7.5))
    trace('OUT_AN',B,3.4,(11.5,7.5),(22.5,7.5),(23.6,8.6),(23.6,12.9))
    plane('OUT_AN',B,[(21,6.1),(26.9,6.1),(26.9,24.2),(20.6,24.2),(20.6,9.4),(21,9.4)])
    plane('HV_LOCAL',F,[(7.9,6.1),(40,6.1),(40,12.3),(20.6,12.3),(20.6,9.4),(7.9,9.4)])
    area('LEG_H',I,23,.6,44.75,5.65)
    area('SW1',I,45.25,.6,60.65,5.65)
    plane('HV_LOCAL',I,[(7.9,.6),(22.5,.6),(22.5,6.1),(34,6.1),(34,22.8),(27.5,22.8),
                        (27.5,9.4),(7.9,9.4)])
    for x in (28.6,30,31.4,32.8):
        via('HV_LOCAL',x,8.7)
    plane('PGND',G,[(.6,.6),(67.4,.6),(67.4,9.4),(47.4,9.4),(47.4,31.4),
                    (41.8,31.4),(41.8,24.9),(26.2,24.9),(26.2,31.4),
                    (20.6,31.4),(20.6,9.4),(.6,9.4)])
    plane('SW1',B,[(45.3,.6),(60.55,.6),(60.55,6),(57.15,9.4),(47.4,9.4),
                   (47.4,24.6),(40.6,24.6),(40.6,12.2),(44.6,8.2),(44.6,5.7),(45.3,5)])
    area('PGND',F,20.6,13.5,40.25,16.45)
    # Leave copper windows for OUT_AN on B.Cu and HV_LOCAL on In2.Cu.
    for x in (21.2,22.2,25.1,26.1,27.4,28.4,32.5,33.5,34.8,36,38,39.1):
        via('PGND',x,15.85)
    for net,x in [('SW1',41.85),('PGND',46.15)]:
        for y in (14.3,18.1):
            via(net,x,y)
            trace(net,F,1.15,(x,16.2),(x,y))
    silk('M05   BOOST LEG',11,7.35,1.15)
    silk('UNPOWERED    /    NO FAB',11,9,.85)
    silk('S D G',59.5,7,.84,True)
    silk('S D G',43,7,.84,True)
    for x in (27.5,11.5):
        silk('A K A',x,7,.84,True)
    silk('J556',51.9,5.5,.8,True)
    silk('J557',44,12.95,.8,True)
    silk('J551   SW1',44,19.4,.8,True)
    silk('J552   GND',44,25.4,.8,True)
    silk('J553   OUT',24.2,19.4,.8,True)
    silk('J554   GND',24.2,25.4,.8,True)
    silk('10 A AVG LIMIT',34,22.95,.85,True)
    leg_sheet()
    finish()

def leg_sheet():
    note('01   /   SOURCE MODULE      •      BOOST COMMUTATION CARD',12,14,2.4,True)
    note('M05   +   local M11 gate damping     /     one branch     /     10 A average input limit',12,19)
    note('UNPOWERED     •     NO FAB',166,14,1.9,True)
    note('C502 / C503 on BulkBank via J555',166,19)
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
    wire((124,42),(143,42),(168,42),(171,42))
    label('HV_LOCAL',148,42)
    wire((178,42),(187,42))
    label('OUT_AN',187,42)
    wire((87,67),(87,83))
    wire((87,67),(110,67),(110,84))
    label('SW1',96,67)
    place('D502',110,87,270,4,-1)
    wire((110,90),(110,99))
    dot(110,99)
    wire((87,99),(110,99),(143,99))
    label('PGND',93,99)
    wire((143,42),(143,66))
    dot(143,42)
    for i in range(6):
        x=143+13*i
        place('C'+str(504+i),x,80,dx=2)
        wire((x,66),(x,77))
        wire((x,83),(x,99))
        if i<5:
            for y in [66,99]:
                wire((x,y),(x+13,y))
                if i>0 or y==99:
                    dot(x,y)
    note('13.2 µF nominal   /   4.7 µF effective target unverified',146,59)
    note('CARD BOUNDARIES     /     SGND and chassis are absent from this local loop',12,109,1.45,True)
    for j,(x,ns) in enumerate([(26,['SW1']),(70,['PGND']),(110,['OUT_AN']),(153,['PGND']),(196,['HV_LOCAL','PGND'])]):
        connector('J'+str(551+j),x,116,*ns)
    note('L501.2   /   switch end',12,123)
    note('Input return',59,123)
    note('R502.1   /   shunt',93,123)
    note('Load return',142,123)
    note('Storage pair',181,123)
    note('MOUNTING',13,135,1.3,True)
    for k,x in enumerate((17,48)):
        place('H'+str(551+k),x,141)
    note('LM5170-Q1, L501, sensing, trip, disconnect and branch protection remain external.',13,149,1.15)
    note('No provision for live testing. Verify gate and commutation loops before release.',13,152,1.15)


def bank():
    begin('BulkBank','M05   /   Local DC link reservoir',28,14,2)
    for i,x in enumerate((21.5,6.5)):
        component('C'+str(502+i),'UHW2A471MHD','Device:C_Polarized',
                  'Capacitor_THT:CP_Radial_D12.5mm_P5.00mm',['HV_LOCAL','PGND'],x,4.5,-90,(x+3.65,5.25,90))
    for i,(net,y) in enumerate((('HV_LOCAL',4),('PGND',10))):
        component('J'+str(558+i),net,single,'Connector_Wire:SolderWirePad_1x01_SMD_5x10mm',[net],14,y,90,None,True)
        trace(net,B,3.3,(6.5,y+.5-i),(14,y+.5-i),(21.5,y+.5-i))
        for layer in (F,B):
            area(net,layer,.5,.5+6.9*i,27.5,6.6+6.9*i)
    silk('+',3.5,4.5,1.5,True)
    silk('+',24.5,4.5,1.5,True)
    silk('J558',4.7,1.65,.9,True)
    silk('J559',4.7,12.3,.9,True)
    silk('HV+',23,1.65,.95,True)
    silk('PGND',23,12.3,.95,True)
    silk('NO FAB',4.5,7,.85,True)
    silk('M05',23.5,7,.85,True)
    note('02   /   SOURCE MODULE      •      DC LINK RESERVOIR',12,14,2.4,True)
    note('M05     /     two radial cans     /     paired connection to BoostLeg J555',12,19)
    note('UNPOWERED     •     NO FAB',166,14,1.9,True)
    note('Nominal 940 µF   /   100 V nameplate',166,19)
    note('BULK STORAGE     /     HV_LOCAL is upstream of D504',13,34,1.6,True)
    place('J558',33,49,180,-3,-1,'left')
    place('J559',33,85,180,-3,-1,'left')
    label('HV_LOCAL',50,49)
    label('PGND',50,85)
    for x,y in ((49,49),(49,85)):
        wire((37,y),(66,y),(99,y))
        dot(66,y)
    for n,x in enumerate((66,99)):
        place('C'+str(502+n),x,67)
        wire((x,49),(x,64))
        wire((x,70),(x,85))
    note('CONNECTION TO BOOSTLEG',131,41,1.55,True)
    note('J558   positive   →   J555 pin 1',131,49)
    note('J559   return     →   J555 pin 2',131,54)
    note('Keep both wires together. Provide strain relief.',131,62)
    note('Validate ripple sharing and effective impedance.',131,67)
    note('The six ceramics are local to the switches.',131,72)
    note('STORED ENERGY',131,83,1.55,True)
    note('1.30 J nominal at 52.5 V. No discharge circuit here.',131,91)
    note('No hot plug. Discharge and verification are external.',131,96)
    note('PACKAGE CHECKS     /     both capacitors are 470 µF each',13,112,1.55,True)
    note('5 mm pitch, 12.5 mm nominal cans. Reserve Ø13 × 42 mm plus vent space per sleeve.',13,121)
    note('The library body height is illustrative. Provide independent mechanical retention.',13,126)
    finish()


def cutoff():
    begin('InputCutoff','M05   /   Bidirectional input isolation and Kelvin shunt',20,82,4)
    pad='Connector_Wire:SolderWirePad_1x01_SMD_5x10mm'
    small='Connector_Wire:SolderWirePad_1x01_SMD_1x2mm'
    for j,n,x,y in [(560,'BOOST_IN',5,7.5),(561,'PGND',15,7.5),(562,'L_IN',5,74.5),(563,'PGND',15,74.5)]:
        component('J'+str(j),n,single,pad,[n],x,y,0,(x,1.35 if y<20 else 80.7))
        silk(n,x,13.65 if y<20 else 68.35,.84)
    for j,n,y in [(564,'ISO_GATE',31.28),(565,'ISO_SRC',27.6),(566,'CSB1',55.2),(567,'CSA1',57.4),(568,'LV_FAST',37.5)]:
        component('J'+str(j),n,single,small,[n],17.8,y,90)
        silk(n,15,y-1.1 if j in [565,566,568] else y+1.25,.8)
    component('Q561','SQJQ112E','Transistor_FET:SQJQ112E','Package_TO_SOT_SMD:LFPAK88',
              ['ISO_GATE']+['ISO_SRC']*3+['BOOST_IN'],5.6,22.9,90,(12,22.5))
    component('Q562','SQJQ112E','Transistor_FET:SQJQ112E','Package_TO_SOT_SMD:LFPAK88',
              ['ISO_GATE']+['ISO_SRC']*3+['LV_FAST'],5.6,35.1,-90,(12,35.4))
    component('R561','10k','Device:R','Resistor_SMD:R_0805_2012Metric',
              ['ISO_GATE','ISO_SRC'],11.7,30.3675,90,(14.2,29.45,90))
    component('C551','2u2 100V','Device:C','Capacitor_SMD:C_1210_3225Metric',
              ['BOOST_IN','PGND'],10,16.5,0,(15.5,16.5))
    component('D501','100 V SMC / HOLD','Device:D_Schottky','Diode_SMD:D_SMC',
              ['LV_FAST','PGND'],10,44,0,(10,48.7))
    component('R501','5m WSK2512','Device:R_Shunt','Resistor_SMD:R_Shunt_Vishay_WSK2512_6332Metric_T1.19mm',
              ['LV_FAST','CSB1','CSA1','L_IN'],6,56,-90,(2,56,90))
    # Reinforce the power route on In2. High di/dt flywheel sits beside the shunt.
    for layer in (F,I):
        area('BOOST_IN',layer,.7,.7,10,25.25)
        plane('LV_FAST',layer,[(.7,32.85),(10,32.85),(9.6,50.2),(8.35,51.45),
                             (8.35,54.25),(5.96,54.25),(5.96,51.1),(.7,51.1)])
        plane('L_IN',layer,[(3.75,57.8),(6.08,57.8),(6.08,61.1),(9.6,61.1),
                           (9.6,81.3),(.7,81.3),(.7,61.1),(3.75,61.1)])
    area('PGND',G,.7,.7,19.3,81.3)
    area('PGND',B,10.95,.7,19.3,81.3)
    area('PGND',F,10.4,.7,19.3,19.4)
    area('PGND',F,11.5,40,19.3,48)
    area('PGND',F,10.4,62,19.3,81.3)
    for n,y in [('BOOST_IN',14.9),('BOOST_IN',21.2),('LV_FAST',36.8),('LV_FAST',40.55),('LV_FAST',49.7),
                ('L_IN',62),('L_IN',67.15)]:
        for x in ([1.0,10.15] if y in [21.2,36.8] else [1.9,3.7,5.5,7.3] if y==14.9 else [2.1,4.3,6.5,8.6]):
            via(n,x,y)
    for n,y in [("BOOST_IN",22.6),("LV_FAST",35.4)]:
        for x in (1.0,10.15):
            via(n,x,y)
    for y in (14.9,18.9,40.55,47.45,67.15):
        for x in (12.5,14.1,15.7,17.3):
            via('PGND',x,y)
    plane('ISO_SRC',F,[(3.85,25.95),(9.5,25.95),(9.5,30.05),(7.55,30.05),
                       (7.55,32.1),(1.8,32.1),(1.8,27.95),(3.85,27.95)])
    trace('ISO_GATE',F,.45,(8.6,31.28),(11.7,31.28),(17.8,31.28))
    trace('ISO_SRC',F,.55,(6.6,29.455),(11.7,29.455),(12.75,29.455),(14.605,27.6),(17.8,27.6))
    via('ISO_GATE',1.45,26.72)
    via('ISO_GATE',9.8,31.28)
    trace('ISO_GATE',B,.55,(1.45,26.72),(5.24,26.72),(9.8,31.28))
    trace('ISO_GATE',F,.45,(1.45,26.72),(2.6,26.72))
    trace('LV_FAST',F,.45,(9.7,37.5),(17.8,37.5))
    # Keep both sensing connections isolated from the force lands.
    trace('CSB1',F,.35,(4.73,52.57),(4.73,54.35),(5.58,55.2),(17.8,55.2))
    trace('CSA1',F,.35,(7.27,59.43),(7.27,57.3),(7.87,56.7),(15.7,56.7),(16.4,57.4),(17.8,57.4))
    silk('M05  /  INPUT',10,64,1.05)
    silk('NO FAB',14,52,.85)
    silk('J564 / J565   DRIVE',10,27,1,True)
    silk('J568   MONITOR',10,37.5,1,True)
    silk('J566 / J567   SENSE',10,56,1,True)
    silk('10 A AVG   /   UNPOWERED',10,75,.9,True)
    cutoff_sheet()
    finish()

def cutoff_sheet():
    note('03   /   SOURCE MODULE      •      FAST INPUT DISCONNECT',12,14,2.4,True)
    note('M05     /     Q501 split into a common-source pair     /     10 A average input ceiling',12,19)
    note('UNPOWERED     •     NO FAB',166,14,1.9,True)
    note('C501 and U502 remain external',166,19)
    note('POWER INPUT',13,30,1.5,True)
    note('ISOLATION PAIR',52,30,1.5,True)
    note('FLYWHEEL AND CURRENT MEASUREMENT',96,30,1.5,True)
    place('J560',20,37,180,-3,-1,'left')
    place('J561',20,100,180,-3,-1,'left')
    place('C551',32,64)
    wire((24,37),(32,37),(60,37),(60,43))
    wire((32,37),(32,61))
    wire((32,67),(32,100))
    dot(32,37)
    dot(32,100)
    label('BOOST_IN',41,37)
    place('Q561',58,47,0,6,-1)
    place('Q562',62,67,180,-6,-1,'left')
    wire((60,51),(60,57),(60,63))
    dot(60,57)
    wire((60,57),(97,57))
    label('ISO_SRC',80,57)
    wire((54,47),(47,47))
    label('ISO_GATE',47,47,True)
    wire((66,67),(73,67))
    label('ISO_GATE',73,67)
    place('R561',97,48)
    wire((97,51),(97,57))
    wire((97,45),(97,40),(105,40))
    label('ISO_GATE',105,40)
    wire((60,71),(60,75),(92,75),(128,75),(128,78))
    dot(92,75)
    label('LV_FAST',70,75)
    place('D501',92,88,270,4,-1)
    wire((92,75),(92,85))
    wire((92,91),(92,100))
    wire((24,100),(32,100),(92,100),(181,100))
    dot(92,100)
    label('PGND',45,100)
    place('R501',128,82,0,-5,-1,'right')
    wire((131,80),(142,80))
    label('CSB1',142,80)
    wire((131,84),(142,84))
    label('CSA1',142,84)
    wire((128,86),(128,91),(181,91))
    label('L_IN',141,91)
    place('J562',185,91)
    place('J563',185,100)
    note('SWITCH CONTROL',126,42,1.4,True)
    note('The drive floats with ISO_SRC.',126,48)
    note('A shared gate does not prove isolation.',126,53)
    note('Verify each failed-short case independently.',126,58)
    note('The path must fail off without auxiliary bias.',126,63)
    note('DRIVER AND MONITOR CONNECTIONS    /    controller, bias, fuse and independent trip path external',13,111,1.4,True)
    for i,n in enumerate(['ISO_GATE','ISO_SRC','CSB1','CSA1','LV_FAST']):
        connector('J'+str(564+i),32+41*i,119,n)
    note('C501 belongs across J560 and J561. J562 leads to L501.1, J563 to BoostLeg J552.',13,132)
    note('R501 pins 1 and 4 carry load current. Pins 2 and 3 are Kelvin pickups only.',13,138)
    note('LFPAK88 package and shunt pattern remain engineering candidates.',13,144)
    note('Check max VGS, gate discharge time, SOA, freewheel energy and shunt drift.',13,150)

if __name__ == '__main__':
    leg()
    bank()
    cutoff()
