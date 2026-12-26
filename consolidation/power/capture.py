#!/usr/bin/env python3
"""Draw the native KiCad 9 Power schematic and local device symbols."""
from pathlib import Path
from uuid import uuid5, NAMESPACE_DNS
from functools import lru_cache
import json, os, re

HERE=Path(__file__).resolve().parent
DATA=Path(os.environ.get('KICAD_DATA','/usr/share/kicad'))
project='Power'
def ident(tag):
    return str(uuid5(NAMESPACE_DNS,'modular-ups/consolidation/power/'+project+'/'+str(tag)))
root=ident('root')
APL='https://content.kemet.com/datasheets/KEM_A4121_APL90.pdf'
TI='https://www.ti.com/lit/ds/symlink/lm5170-q1.pdf'
# Read independently from SNVSAQ6D table 6-1 and fig. 6-1, top view.
# Pin 10 is UVLO in the drawing and the functional description.
NAMES='''CSA2 CSB2 NC VINX NC VIN NC RAMP2 OVPA UVLO COMP2 SS
SW2 HB2 HO2 NC LO2 PGND VCC LO1 NC HO1 HB1 SW1
OVPB COMP1 nFAULT RAMP1 OPT IPK VCCA NC BRKS BRKG CSB1 CSA1
IOUT1 IOUT2 EN1 SYNCIN SYNCOUT ISETD EN2 DIR ISETA AGND OSC DT EP'''.split()
def pinmap(part):
    """Pin choice shared with the PCB generator. Numbering is 1-based."""
    n=len(part['pins'])
    types=['passive']*n
    names=['~']*n
    ref=part['ref']
    if ref=='U501':
        assert n==49
        names=NAMES
        # Grounded IOUT2 is the unused 25 µA current source of fig. 8-26.
        # Model this termination as passive, and verify it in audit_capture.py.
        # A voltage-output type would report a fight against the AGND supply.
        types=['input']*n
        for kind,numbers in [('no_connect',(3,5,7,16,21,32)),('output',(4,11,26,33,34,37,41)),
             ('power_in',(14,18,19,23,31,46)),('bidirectional',(15,17,20,22,27,45)),('passive',(38,49))]:
            for k in numbers:types[k-1]=kind
    elif ref=='Q570':
        types=['input','passive','passive']
    elif ref.startswith('D'):
        names=['K','A']
    elif ref.startswith(('J','TP')):
        names=['Pin_'+str(i) for i in range(1,n+1)]
    if ref[:1] not in ('R','C','J'):names=part.get('names') or names
    types=part.get('types') or types
    assert len(names)==len(types)==n,ref
    return {str(i):(k,a) for i,(k,a) in enumerate(zip(types,names),1)}

@lru_cache(maxsize=None)
def source_library(lib):
    return (DATA/"symbols"/(lib+".kicad_sym")).read_text()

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

def q(value):
    return json.dumps(value,ensure_ascii=False)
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
    bom="(in_bom no)" if ref[0] in 'JH#' or ref.startswith('TP') else "(in_bom yes)"
    s=f'(symbol (lib_id {q(lib_id)}) (at {x*1.27:.4f} {y*1.27:.4f} {angle})(unit 1)(exclude_from_sim no){bom}(on_board yes)(dnp no)(uuid "{uid}")'
    for i,(k,v) in enumerate([('Reference',ref),('Value',value),('Footprint',fp_id),('Datasheet',TI if ref=='U501' else APL if ref=='C502' else '')]):
        hidden='(hide yes)' if i>=2 or (i==0 and ref[0]=='#') else ''
        s+=f'(property "{k}" {q(v)} (at {(x+dx)*1.27:.4f} {(y+dy+2*i)*1.27:.4f} {angle%180}) (effects (font (size 1.14 1.14)) (justify {align}) {hidden}))'
    for no in pins:
        s+=f'(pin "{no}" (uuid "{ident("pin/"+ref+"/"+no)}"))'
    s+=f'(instances (project "{project}" (path "/{root}" (reference "{ref}")(unit 1)))))'
    sch.append(s.replace("(justify center)",""))

def connector(ref,x,y,*names):
    place(ref,x,y,dx=3)
    for i,n in enumerate(names):
        wire((x-8,y+2*i),(x-4,y+2*i))
        label(n,x-8,y+2*i,True)

def line(x,y,x2,y2,width=.24):
    entry('(polyline (pts (xy %.4f %.4f)(xy %.4f %.4f))(stroke(width %.2f)(type default))(fill(type none))'%(
        x*1.27,y*1.27,x2*1.27,y2*1.27,width))

def frame(x,y,x2,y2,title,subtitle=None):
    line(x,y,x2,y,.48);line(x,y,x,y2);line(x,y2,x2,y2);line(x2,y,x2,y2)
    note(title,x+4,y+5,1.85,True)
    if subtitle:note(subtitle,x+4,y+10,1.25)
    line(x+3,y+(14 if subtitle else 9),x2-3,y+(14 if subtitle else 9))

def stock(ref,value,lib,fp):
    parts[ref]=(value,lib,fp,symbol(lib),ident('sym/'+ref))

def leg():
    for r in ['Q502','Q503','D503','D504']:
        fet=r[0]=='Q'
        stock(r,'CSD19536KCS' if fet else 'STPS30100ST',
              'Transistor_FET:Q_NMOS_GDS' if fet else 'Device:D_Schottky_AKA',
              'PowerCard:TO-220-3_Horizontal_TabUp_D140')
    stock('C502','APL90A821LH080','Device:C_Polarized','PowerCard:CP_APL90_LH_Formed_P10')
    stock('D502','100 V clamp / HOLD','Device:D_Schottky','Diode_SMD:D_SMB')
    for i in range(504,510):
        stock(f'C{i}','2u2 100V','Device:C','Capacitor_SMD:C_1210_3225Metric')
    for i in range(512,516):
        stock(f'R{i}','2R2' if i<514 else '10k','Device:R','Resistor_SMD:R_0805_2012Metric')
    for i,n in enumerate(['SW1','PGND','OUT_AN','PGND'],551):
        stock(f'J{i}',n,'Connector_Generic:Conn_01x01','PowerCard:Power_5x8')
    for r in ['H551','H552']:
        stock(r,'M2.5 insulated','Mechanical:MountingHole','MountingHole:MountingHole_2.7mm_M2.5')
    frame(12,26,233,153,'01   /   Boost leg and rectifier bank','Q503 and Q502 share SW1. The two dual diodes steer current to the local reservoir and then to R502.')
    for k,y in enumerate((55,87)):
        line,g,rtn=('HO1','GH','SW1') if not k else ('LO1','GL','PGND')
        place('Q'+str(503-k),85,y,dx=5,dy=-5)
        place('R'+str(513-k),55,y,90,0,-5,'center')
        place('R'+str(515-k),67,y+6)
        wire((42,y),(52,y))
        label(line,42,y,True)
        wire((58,y),(67,y),(81,y))
        dot(67,y)
        label(g,72,y)
        wire((67,y),(67,y+3))
        wire((67,y+9),(67,y+12),(87,y+12))
        dot(87,y+12)
        wire((87,y+4),(87,y+12))
    note('U501.22',18,55)
    note('High side',18,59,1.18)
    note('U501.20',18,87)
    note('Low side',18,91,1.18)
    wire((87,51),(87,49),(114,49),(117,49))
    label('LEG_H',93,49)
    for i,x in enumerate((121,175)):
        place('D'+str(503+i),x,49,180,0,-6,'center')
        wire((x-4,51),(x-7,51),(x-7,49))
        dot(x-7,49)
    wire((124,49),(129,49),(168,49),(171,49))
    label('HV_LOCAL',148,49)
    wire((178,49),(187,49))
    label('OUT_AN',187,49)
    wire((87,67),(87,83))
    wire((87,67),(110,67),(110,84))
    label('SW1',96,67)
    place('D502',110,87,270,4,-1)
    wire((110,90),(110,99))
    dot(110,99)
    wire((87,99),(110,99),(129,99))
    label('PGND',93,99)
    wire((129,49),(129,66))
    dot(129,49)
    xs=[129,140,151,162,173,184,201]
    for i,x in enumerate(xs):
        place('C'+str([504,505,506,507,508,509,502][i]),x,80,dx=1.8)
        wire((x,66),(x,77))
        wire((x,83),(x,99))
        if i+1<len(xs):
            for y in [66,99]:
                wire((x,y),(xs[i+1],y))
                if i>0 or y==99:
                    dot(x,y)
    note('C504–C509    /    13.2 µF nominal, 4.7 µF effective unverified',134,59)
    note('TERMINATIONS    /    Keep the pulse current off the signal return',17,109,1.45,True)
    for j,(x,ns) in enumerate([(26,['SW1']),(70,['PGND']),(110,['OUT_AN']),(153,['PGND'])]):
        connector('J'+str(551+j),x,116,*ns)
    note('L501.2   /   switch end',17,123)
    note('Input return',59,123)
    note('R502.1   /   shunt',93,123)
    note('Load return',142,123)
    note('C502     /     820 µF, 80 V polymer',163,117)
    note('HV_LOCAL remains charged. Verify discharge.',163,123)
    note('MOUNTING',17,135,1.3,True)
    for k,x in enumerate((17,48)):
        place('H'+str(551+k),x,141)
    note('Use insulated clamps and supports. Keep tab screws out of the rear capacitor volume.',90,136,1.28)
    note('Isolation, retention and tab-to-roof pressure require vendor drawings and a tolerance review.',90,141,1.28)
    note('Measure drive waveforms at each gate relative to that device’s source.',90,146,1.28)

def controller():
    frame(238,26,357,153,'02   /   LM5170-Q1','Boost operation on channel 1. DIR, EN2 and ISETD return to AGND.')
    p=spec['U501']
    assert p['names']==NAMES
    assert p['pins'][2:7:2]==[None,None,None] and all(p['pins'][i-1] is None for i in (16,21,32))
    cx,cy=297,97
    key='LM5170-Q1_PHP'
    pins=pinmap(p)
    sides=[[[19,31,18,46,49],[10,27,39,43,44,42,45,12],[40,41,29,47,48],[6,4,9,25,30,28,26]],
           [[23,22,24,20],[36,35,37,34,33],[14,15,13,17,1,2,38,8,11],[3,5,7,16,21,32]]]
    assert sorted(k for groups in sides for group in groups for k in group)==list(range(1,50))
    block='(pin_names (offset 1.27))(exclude_from_sim no)(in_bom yes)(on_board yes)\n'
    for i,(name,value,y) in enumerate([('Reference','U',60.96),('Value',key,58.42),('Footprint',p['fp'],0),('Datasheet',TI,0),
                     ('Description','Bidirectional average current controller. TI SNVSAQ6D. Exposed pad is pad 49.',0)]):
        hidden='(hide yes)' if i>=2 else ''
        block+=f'(property "{name}" {q(value)} (at 0 {y} 0)(effects(font(size 1.27 1.27)){hidden}))\n'
    block+=f'(symbol "{key}_0_1" (rectangle(start -25.4 55.88)(end 25.4 -55.88)(stroke(width .254)(type default))(fill(type background))))\n'
    block+=f'(symbol "{key}_1_1"\n'
    for side,groups in zip((-1,1),sides):
        y=-42
        for group in groups:
            for k in group:
                kind,name=pins[str(k)]
                ang=0 if side<0 else 180
                block+=f'(pin {kind} line (at {30.48*side} {-y*1.27:.4f} {ang})(length 5.08)(name "{name}" (effects(font(size 1.27 1.27))))(number "{k}" (effects(font(size 1.14 1.14)))))\n'
                sx,sy=cx+side*24,cy+y
                net=p['pins'][k-1]
                if net is None:
                    entry(f'(no_connect (at {sx*1.27:.4f} {sy*1.27:.4f})')
                else:
                    wire((sx,sy),(sx+side*6,sy))
                    label(net,sx+side*6,sy,side<0)
                y+=3
            y+=3
    block+=')'
    Path('Power.kicad_sym').write_text(f'(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor")\n(symbol "{key}"\n{block}))\n')
    lib_id='BoostIC:'+key
    libraries[lib_id]=f'(symbol "{lib_id}"\n{block})'
    parts['U501']=(p['value'],lib_id,p['fp'],pins,ident('sym/U501'))
    place('U501',cx,cy,0,0,-48,'center')
    note('TI SNVSAQ6D    /    PHP 48 + exposed pad 49. Pins 15 and 17 are unused outputs.',242,148,1.20)

def support():
    for ref,d in spec.items():
        if ref=='U501':continue
        device={'J':'Connector_Generic:Conn_01x01','R':'Device:R','C':'Device:C','D':'Device:D_Schottky','Q':'Transistor_FET:Q_NMOS_GSD'}[ref[0]]
        stock(ref,d['value'],device,d['fp'])
        assert parts[ref][3]==pinmap(d),ref
    frame(362,26,455,153,'03   /   Harness boundary','Signal pads and returns. Keep CSA1 and CSB1 paired.')
    for i,role in enumerate(['Driver supply   /   10.5 V nominal','Driver return','Master enable and reset','Qualified switching request',
             'Latched fault   /   open drain','Assigned phase reference','Analog current request','Reference for signal lines',
             'Current monitor','Control J567   /   R501.3','Control J566   /   R501.2','Sync output monitor','Immediate shutdown']):
        ref='J'+str(570+i)
        if ref not in spec:continue
        y=47+7*i
        connector(ref,391,y,*spec[ref]['pins'])
        note(role,407,y,1.22)
    note('PWR_FLAG denotes a supply entry or local bias node.',366,143,1.15)
    note('Verify bias, inhibit and ground paths before design release.',366,148,1.15)

def flag(x,y):
    global count
    count+=1
    ref='#FLG%03d'%count
    stock(ref,'PWR_FLAG','power:PWR_FLAG','')
    place(ref,x,y,0,0,-6,'center')

def horizontal(ref,x,y):
    place(ref,x,y,90 if ref[0] in 'RC' else 180,0,-6,'center')

def shunt(ref,x,y,delta=7):
    a,b=spec[ref]['pins']
    place(ref,x,y)
    wire((x,y-delta),(x,y-3))
    wire((x,y+3),(x,y+delta))
    label(a,x,y-delta)
    label(b,x,y+delta)

def supply():
    frame(12,158,157,218,'04   /   Driver and analog bias','Separate the pulsed driver return from the analog reference at R529.')
    wire((26,182),(40,182),(57,182),(84,182))
    label('V10_AUX',26,182,True)
    flag(40,182);dot(40,182);dot(57,182)
    for x,ref in [(40,'C510'),(57,'C518')]:
        place(ref,x,192)
        wire((x,182),(x,189));wire((x,195),(x,202))
    wire((26,202),(40,202),(57,202),(84,202))
    label('PGND',26,202,True)
    flag(26,202);dot(40,202);dot(57,202)
    horizontal('R510',87,182)
    wire((90,182),(110,182),(134,182))
    dot(110,182);flag(134,182);label('VCCA_D',114,182)
    place('C511',110,192)
    wire((110,182),(110,189));wire((110,195),(110,202))
    place('R529',87,202,270,0,-6,'center')
    wire((90,202),(110,202),(134,202));label('AGND',114,202)
    dot(110,202);flag(134,202)
    note('C518 at pin 19. C511 at pin 31. Tie exposed pad 49 to PGND.',16,212,1.28)
    frame(162,158,307,218,'05   /   Bootstrap and disabled channel','D511 cathode goes to HB1. Channel 2 has no switching devices.')
    wire((179,185),(187,185));label('V10_AUX',179,185,True)
    horizontal('R511',190,185);horizontal('D511',212,185)
    wire((193,185),(209,185));label('BOOT_R',198,185)
    wire((215,185),(226,185));label('HB1',218,185);flag(226,185)
    place('C512',226,194)
    wire((226,185),(226,191));wire((226,197),(226,203))
    label('SW1',226,203)
    horizontal('R570',257,183);wire((249,183),(254,183));label('VINX',249,183,True)
    wire((260,183),(265,183));label('RAMP2_H',265,183)
    wire((265,183),(265,190));place('C519',265,193)
    wire((265,196),(265,203));label('AGND',265,203)
    shunt('C520',279,193,10)
    shunt('C527',293,193,10)
    note('HB2 is biased from V10_AUX. SW2, CSA2 and CSB2 are grounded. EN2 stays low.',166,212,1.28)

def analog():
    frame(312,158,455,218,'06   /   Current control loop','R525 and C513 generate the feedforward ramp. C514 programs soft start.')
    horizontal('R525',335,186)
    wire((326,186),(332,186));label('VINX',326,186,True)
    wire((338,186),(350,186),(350,192))
    label('RAMP1',350,186)
    place('C513',350,195)
    wire((350,198),(350,204));label('AGND',350,204)
    shunt('C514',370,195,9)
    wire((394,182),(404,182),(432,182),(432,190));label('COMP1',394,182,True)
    dot(404,182);wire((404,182),(404,185))
    place('R528',404,188);wire((404,191),(404,196))
    label('COMP_X',404,194)
    place('C516',404,199);place('C517',432,193)
    wire((404,202),(404,205),(432,205),(432,196));label('AGND',414,205)
    note('Measure small-signal gain and phase with the final magnetic, shunt leads and load.',316,212,1.28)

    frame(12,223,157,279,'07   /   Current feedback','R501 is on Control. Check D512 and D513 against the 300 mV pin limit.')
    for ref,y,raw,sig in [('R571',246,'CSA1','CSA_PROT'),('R572',265,'CSB1','CSB_PROT')]:
        horizontal(ref,37,y);wire((27,y),(34,y));label(raw,27,y,True)
        wire((40,y),(53,y),(71,y),(88,y),(96,y))
        label(sig,96,y)
        for x in [53,71,88]:dot(x,y)
    for x,ref,a in [(53,'C521',0),(71,'D512',270),(88,'D513',90)]:
        place(ref,x,256,a,3,-1,'right' if a==90 else 'left')
        wire((x,246),(x,253));wire((x,259),(x,265))
    for x,ref in [(115,'C522'),(136,'C523')]:
        shunt(ref,x,256,10)
    note('J579 goes to the inductor side of R501. J580 goes to its input side.',16,274,1.23)

    frame(162,223,307,279,'08   /   Limits and timing','Program current, frequency and dead time independently. Check OVPA over temperature.')
    for j,ref in enumerate(['R516','R517','R518','R519','C525','R520','C526']):
        x=[172,192,212,235,249,271,285][j]
        shunt(ref,x,256,10)
    note('OVPB monitors the low-voltage port in buck mode. It provides no boost-mode cutoff.',166,274,1.23)

    frame(312,223,455,279,'09   /   Inhibit and commands','Keep enable and command low until both independent protection and clock proof are valid.')
    for j,ref in enumerate(['R526','R607','R610','C601','R1802']):
        shunt(ref,321+j*14,255,9)
    horizontal('R573',402,251)
    wire((395,251),(399,251));label('FAST_TRIP',395,251,True)
    wire((405,251),(415,251),(428,251));dot(415,251);label('TRIP_G',418,251)
    place('R574',415,258)
    wire((415,251),(415,255));wire((415,261),(415,265),(434,265),(434,255));label('AGND',422,265)
    place('Q570',432,251,0,5,-2)
    wire((434,247),(434,242));label('NFAULT_D',434,242)
    note('FAST_TRIP pulls nFAULT low through Q570. Reset requires a verified shutdown.',316,274,1.23)
    frame(12,284,157,317,'10   /   External disconnect retained')
    shunt('R521',21,305,7)
    horizontal('R524',53,300)
    wire((44,300),(50,300));label('BRKG',44,300,True)
    wire((56,300),(67,300),(67,303));label('BRKS',67,300)
    place('R522',67,306);wire((67,309),(67,312));label('AGND',67,312)
    note('R521 disables the IC’s startup MOSFET check.',88,301,1.20)
    note('Independent cutoff, diagnostics and proof',88,306,1.20)
    note('of open contacts are required upstream.',88,311,1.20)
    frame(162,284,302,317,'11   /   Current monitor and VIN bypass')
    shunt('R527',172,305,7);shunt('C515',191,305,7);shunt('C524',215,305,7)
    note('IOUT1 represents inductor current.',238,301,1.20)
    note('Account for offset and loading at J578.',238,306,1.20)
    note('C524 decouples the HV_LOCAL input.',238,311,1.20)

def main():
    global libraries,parts,count,items,sch,spec
    os.chdir(HERE)
    libraries={};parts={};count=items=0;sch=[]
    raw=json.loads(Path('../boost/circuit.json').read_text())['parts']
    spec={p['ref']:p for p in raw}
    assert len(raw)==len(spec)
    note('MODULAR UPS     /     BATTERY MODULE     •     M05  +  M11     /     BOOST CONVERTER',13,15,2.95,True)
    note('Input and branch ratings await board and battery qualification. Confirm C502 ripple, voltage and thermal limits on each assembly.',13,21,1.55)
    note('ENGINEERING REVIEW ONLY     /     NO FABRICATION OR POWER',320,15,2.05,True)
    note('External timing, bias, protection and magnetic components remain required.',320,21,1.55)
    leg()
    controller()
    support()
    supply()
    analog()
    assert not parts,list(parts)
    Path('Power.kicad_sch').write_text(f"""(kicad_sch (version 20250114) (generator "eeschema")
(uuid "{root}") (paper "A2")
(title_block (title "Power   /   LM5170-Q1 boost channel") (rev "C / review")
(company "Modular UPS    /    L3.2") (comment 1 "Engineering hold    |    820 uF, 80 V local polymer"))
(lib_symbols
{chr(10).join(libraries.values())})
{chr(10).join(sch)}
(sheet_instances (path "/" (page "1")))
(embedded_fonts no))
""")

if __name__=='__main__':main()
