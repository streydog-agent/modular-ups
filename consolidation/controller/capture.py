#!/usr/bin/python3
"""Capture a flat, grouped KiCad sheet with typed pins and local libraries."""
from design import *
import uuid,json,os,re,subprocess
os.chdir(ROOT)
name='Supervisor'
def uid(k):return str(uuid.uuid5(uuid.NAMESPACE_URL,'modular-ups/'+name+'/R0/'+k))
def attr(k):return f'(uuid "{uid(k)}")'
def fx(h=1.27,side='',hide=False):
    return f'(effects(font(size {h} {h}))'+(f'(justify {side})' if side else '')+('(hide yes)' if hide else '')+')'
def xy(x,y):return f'{x*1.27:.4f} {y*1.27:.4f}'
def prop(k,v,x,y,hide=False):
    return f'(property "{k}" "{v}" (at {xy(x,y)} 0) {fx(1.27,hide=hide)})'
stroke='(stroke(width 0.25)(type default))'
def symbol(p):
    r=p.ref
    key='Part_'+r
    count=len(p.pins)
    simple=r[0] in 'RC' and count==2
    geo={}
    if simple:
        geo={1:(-4,0),2:(4,0)}
        if r[0]=='C':
            pic=''.join(f'(polyline(pts(xy {x} -1.7)(xy {x} 1.7)){stroke}(fill(type none)))' for x in (-.76,.76))
        else:pic=f'(rectangle(start -2.54 1.02)(end 2.54 -1.02){stroke}(fill(type none)))'
        length=4.32 if r[0]=='C' else 2.54
        h=1
    else:
        h=max(2,2*((count+1)//2))
        for i in range(count):
            j=min(i,count-i-1)
            geo[i+1]=(-14 if i*2<count else 14,h-2-j*4)
        pic=f'(rectangle(start {xy(-11,h)})(end {xy(11,-h)}){stroke}(fill(type background)))'
        length=3.81
    style='(pin_names(hide yes))(pin_numbers(hide yes))' if simple else '(pin_names(offset 0.89))'
    bom='no' if p.mpn=='PCB feature' else 'yes'
    flags=f'(exclude_from_sim no)(in_bom {bom})(on_board yes)'
    if name=='Field':flags=flags.replace('on_board yes','on_board no')
    body=f'(symbol "{name}:{key}" {style}{flags}'
    body+=prop('Reference',r[0],0,h+2)+prop('Value',p.value,0,-h-2)
    body+=prop('Footprint',p.land,0,0,True)+prop('Datasheet',p.url,0,0,True)
    body+=f'(symbol "{key}_0_1" {pic})(symbol "{key}_1_1"'
    for i,(x,y) in geo.items():
        f,n,k=p.pins[i-1]
        body+=f'(pin {k} line (at {xy(x,y)} {180 if x>0 else 0})(length {length})(name "{f}" {fx(1.08)})(number "{i}" {fx(1.02)}))'
    return body+'))',key,geo,h,flags

def sheet():
    lib=[]; items=[]; sheet_id=uid('root')
    def note(x,y,t,h=1.6):
        items.append(f'(text "{t}"(exclude_from_sim no)(at {xy(x,y)} 0){fx(h,"left")}{attr(t+str(x))})')
    def line(x,y,a,b):
        items.append(f'(polyline(pts(xy {xy(x,y)})(xy {xy(a,b)}))(stroke(width .38)(type default)(color 22 112 124 1))(fill(type none)){attr(str((x,y,a,b)))})')
    note(16,18,'MODULAR UPS    /    '+name.upper()+' R0    /    80 mm HEAD',4.5)
    note(600,18,'OFFLINE STUDY     /     HOLD     /     NO POWER OR FABRICATION',3)
    line(16,26,918,26)
    notes=['J2201 SWD target sense only. Keep NRST and HSE bypass.',
           'RUN_EN links open. Separate 5 V islands. One CAN termination.',
           'Proof chains and keys require dry, individually supervised contacts.',
           'Clear dominates both latches. Reset and start require distinct edges.',
           'Inhibit opens independently of carrier content and CAN commands.',
           'BUS_RET island. Only fused Kelvin taps. No trunk current on PCB.']
    if name=='Field':
        notes=['Force poles and separately protected Kelvin paths.',
               'Six independent can fuses and local NC discharge loops.',
               'Dedicated 5 V reference and retained gate drive. Gate link open.',
               'DOCK and HEALTH must each use an independent floating supply.',
               'Signal contacts and field cutouts. No mains on this assembly.',
               'External link and retained-supply boundaries. Compact omits pod.']
    else:
        stages=[
            ('01    Cold state','No positive edges, no run permission. R2627 and R2628 are open.'),
            ('02    External prerequisites','FIELD_A/B include seat and pole tests, brake, supply, key and feedback.'),
            ('03    Manual reset','EDM must prove the commanded-open state before RESET_REQ rises.'),
            ('04    Start','After reset, START_REQ must rise independently to enable both hard paths.'),
            ('05    Load request','Transfer and inverter proofs precede LOAD_REQ. Both pickup flip-flops must set.'),
            ('06    Trip','Proof loss or command withdrawal after pickup clears both paths.'),
            ('07    Test boundary','Never bridge the ten omitted links. Physical OFF is the only review state.')]
        for i,(a,b) in enumerate(stages):
            y=210+i*42
            note(320,y,a,2.1);line(320,y+5,462,y+5);note(320,y+13,b,1.4)
    for j,g in enumerate(dict.fromkeys(p.group for p in parts.values())):
        x0=16+j*151
        note(x0,36,g,2.35);note(x0,43,notes[j],1.35)
        line(x0,48,x0+143,48)
        offsets=[54,54]
        for p in (p for p in parts.values() if p.group==g):
            body,key,geo,h,flags=symbol(p)
            lib.append(body)
            c=offsets.index(min(offsets)); x=x0+34+c*74; y=offsets[c]+h+4
            offsets[c]+=2*h+12
            assert offsets[c]<595,(p.ref,offsets)
            r=p.ref
            st=f'(symbol(lib_id "{name}:{key}")(at {xy(x,y)} 0)(unit 1){flags}(dnp {"yes" if p.dnp else "no"}){attr(r)}'
            st+=prop('Reference',r,x,y-h-2)+prop('Value',p.value,x,y+h+2)+prop('Footprint',p.land,x,y,True)
            st+=prop('Datasheet',p.url,x,y,True)+prop('MPN',p.mpn,x,y,True)+prop('Purpose',p.role,x,y,True)
            for i,(dx,dy) in geo.items():
                tag=r+'.'+str(i); net=p.pins[i-1][1]
                st+=f'(pin "{i}"{attr(tag)})'
                a,b=x+dx,y-dy
                if net=='-':items.append(f'(no_connect(at {xy(a,b)}){attr(tag+"nc")})')
                else:
                    z=a+(3 if dx>0 else -3)
                    items.append(f'(wire(pts(xy {xy(a,b)})(xy {xy(z,b)}))(stroke(width 0)(type default)){attr(tag+"wire")})')
                    items.append(f'(label "{net}"(at {xy(z,b)} {0 if dx>0 else 180}){fx(1.17,"left" if dx>0 else "right")}{attr(tag+"net")})')
            st+=f'(instances(project "{name}"(path "/{sheet_id}"(reference "{r}")(unit 1)))))'
            items.append(st)
    line(16,591,918,591)
    for j,t in enumerate(['ACTUATION OMITTED     /     R2627, R2628, R3120 through R3123 and R3220 through R3223 remain open in all populations.',
                          'External S05 bias, coded loop excitation, guards, isolated limit codec, actuator drives, brake and contact feedback require separate design review.',
                          'See Ports.csv for every terminal and Pins.csv for the canonical pin map. No verification of ratings, service access, stored energy or release is implied.']):
        note(16,603+8*j,t,2)
    header=f'(kicad_sch(version 20250114)(generator "eeschema")(uuid "{sheet_id}")(paper "A0")(title_block(title "{name}    /    HOLD")(rev "R0")(company "Modular UPS"))'
    Path(name+'.kicad_sch').write_text('\n'.join([header,'(lib_symbols',*lib,')',*items,'(sheet_instances(path "/"(page "1")))(embedded_fonts no))','']))
    Path(name+'.kicad_sym').write_text('(kicad_symbol_lib(version 20241209)(generator "kicad_symbol_editor")\n'+'\n'.join(lib).replace(name+':Part_','Part_')+')\n')
    Path('sym-lib-table').write_text(('(sym_lib_table(version 7)(lib(name "Supervisor")(type "KiCad")(uri "${KIPRJMOD}/Supervisor.kicad_sym")(options "")(descr "")))\n').replace('Supervisor',name))
    if name!='Field':Path('fp-lib-table').write_text('(fp_lib_table(version 7)(lib(name "Supervisor")(type "KiCad")(uri "${KIPRJMOD}/Supervisor.pretty")(options "")(descr "")))\n')
    rules={'min_clearance':.125,'min_track_width':.125,'min_via_diameter':.45,'min_through_hole_diameter':.2,
           'min_via_annular_width':.125,'min_copper_edge_clearance':.5,'min_text_height':.8,'min_silk_clearance':.1,'min_text_thickness':.12}
    project={'meta':{'filename':name+'.kicad_pro','version':1},'board':{'design_settings':{'rules':rules}},
             'net_settings':{'classes':[{'name':'Default','clearance':.125,'track_width':.15,'via_diameter':.45,'via_drill':.20}],
                             'meta':{'version':3}}}
    Path(name+'.kicad_pro').write_text(json.dumps(project,indent=2)+'\n')
def footprints():
    out=Path('Supervisor.pretty');out.mkdir(exist_ok=True)
    for p in {p.footprint:p for p in parts.values()}.values():
        lib,key=p.footprint.split(':')
        if lib!='local':
            base=Path(os.environ.get('KICAD9_FOOTPRINT_DIR','/usr/share/kicad/footprints'))
            raw=(base/(lib+'.pretty')/(key+'.kicad_mod')).read_text()
            raw=raw.split('\n\t(model ')[0].rstrip()
            if raw.count('(')==raw.count(')'):raw=raw[:-1]
        else:
            raw=f'(footprint "{key}"(version 20241229)(generator "pcbnew")(layer "F.Cu")(attr smd exclude_from_pos_files exclude_from_bom)'
            raw+='(property "Reference" "REF**" (at 0 -2.6)(layer "F.SilkS")'+fx(1)+')(property "Value" "'+key+'" (at 0 2.6)(layer "F.Fab")'+fx(1)+')'
            if p.ref.startswith('H'):
                raw+='(pad "" np_thru_hole circle(at 0 0)(size 2.4 2.4)(drill 2.4)(layers "*.Cu" "*.Mask"))'
                raw+='(fp_circle(center 0 0)(end 2.6 0)(stroke(width 0.05)(type default))(fill none)(layer "F.CrtYd"))'
            else:
                w=1.8*(len(p.pins)-1)/2; h=.5 if 'Pogo' in key else 1.1
                raw+=f'(fp_rect(start {-w-.8} {-h-.25})(end {w+.8} {h+.25})(stroke(width 0.05)(type default))(fill none)(layer "F.CrtYd"))'
                for i in range(len(p.pins)):
                    raw+=f'(pad "{i+1}" smd {"oval" if i else "rect"}(at {1.8*i-w} 0)(size 1 {2*h})(layers "F.Cu" "F.Mask"))'
        if p.height:raw+='\n  (model "${KIPRJMOD}/Models/'+key+'.step" (offset(xyz 0 0 0))(scale(xyz 1 1 1))(rotate(xyz 0 0 0)))'
        (out/(key+'.kicad_mod')).write_text(raw+')\n')
if __name__=='__main__':
    dump();sheet();footprints()
