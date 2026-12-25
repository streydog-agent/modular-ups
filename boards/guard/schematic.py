"""Native KiCad sheet and matching local symbols. Pin data supplied by build.py."""
from pathlib import Path
import json

def write(values,pins,kind,uid,footprint,sheet,interlock=False):
    project='Interlock' if interlock else 'guard'
    lib='Interlock' if interlock else 'Guard'
    art=[]
    instances=[]
    symbols={}
    q=lambda value:json.dumps(value,ensure_ascii=False)
    def fx(size=1.27,j='',hide=False):
        return (f'(effects (font (size {size} {size}))'+(f' (justify {j})' if j else '')+(' (hide yes)' if hide else '')+')')
    def prop(name,val,x,y,hide=False,size=1.27):
        return f'(property "{name}" {q(val)} (at {x:.4f} {y:.4f} 0) {fx(size,hide=hide)})'
    def note(x,y,t,h=1.75):
        art.append(f'(text {q(t)} (exclude_from_sim no) (at {x} {y} 0) {fx(h,"left")} (uuid "{uid(t+str(x)+str(y))}"))')
    def line(x,y,X,Y,weight=.24):
        art.append(f'(polyline (pts (xy {x} {y})(xy {X} {Y})) (stroke (width {weight})(type default)) (fill (type none)) (uuid "{uid(str((x,y,X,Y)))}"))')
    def box(x,y,w,h):
        line(x,y,x+w,y,.48);line(x,y,x,y+h);line(x+w,y,x+w,y+h);line(x,y+h,x+w,y+h)
    def symbol(ref):
        p=ref[0]
        is_chip=p=='U'
        is_tp=p=='T'
        name=values[ref] if is_chip else 'Pad_'+kind(ref,'1') if is_tp else p
        length=3.81 if is_chip or is_tp else 2.54 if p=='R' else 4.32
        height=(len(pins[ref])+1)//2*2.54 if is_chip else 1.27
        xpos=16.51 if is_chip else 5.08
        geo={}
        if is_chip:
            outline=f'(rectangle (start -12.7 {height}) (end 12.7 {-height}) (stroke (width .254)(type default)) (fill (type background)))'
            half=(len(pins[ref])+1)//2
            for i in range(half):
                y=round(height-2.54-5.08*i,2)
                geo[str(i+1)]=(-xpos,y,0)
                if len(pins[ref])-i>half:geo[str(len(pins[ref])-i)]=(xpos,y,180)
        elif is_tp:
            outline='(circle (center 0 0)(radius 1.27)(stroke (width .254)(type default))(fill (type none)))'
            geo['1']=(-5.08,0,0)
        else:
            if p=='R':
                outline='(rectangle (start -2.54 1.016)(end 2.54 -1.016)(stroke (width .254)(type default))(fill (type none)))'
            else:
                outline=''.join(f'(polyline (pts (xy {x} 1.78)(xy {x} -1.78)) (stroke (width .38)(type default))(fill (type none)))' for x in [-.76,.76])
            geo={'1':(-5.08,0,0),'2':(5.08,0,180)}
        attr='(pin_names (offset 1.016))' if is_chip else '(pin_names (offset 0)(hide yes)) (pin_numbers (hide yes))'
        body=attr+' (exclude_from_sim no)(in_bom '+('no' if is_tp else 'yes')+')(on_board yes)\n'
        body+=prop('Reference','TP' if is_tp else p,0,height+2.54)
        body+=prop('Value',name,0,-height-2.54)
        body+=prop('Footprint','',0,0,True)+prop('Datasheet','',0,0,True)
        body+=f'\n(symbol "{name}_0_1" {outline})\n(symbol "{name}_1_1"\n'
        for n,(x,y,angle) in geo.items():
            fn=pins[ref][n][0]
            body+=f'(pin {kind(ref,n)} line (at {x} {y} {angle}) (length {length}) (name {q(fn)} {fx(1.14)}) (number "{n}" {fx(1.02)}))\n'
        body+=')'
        if name in symbols:assert symbols[name]==body
        symbols[name]=body
        return name,height,geo
    used=set()
    def put(ref,x,y):
        assert ref not in used,ref
        used.add(ref)
        x=round(round(x/1.27)*1.27,3);y=round(round(y/1.27)*1.27,3)
        name,h,loc=symbol(ref)
        tp=ref.startswith('TP')
        body=f'(symbol (lib_id "{lib}:{name}")(at {x} {y} 0) (unit 1)(exclude_from_sim no)(in_bom '+('no' if tp else 'yes')+f')(on_board yes)(dnp no)(uuid "{uid(ref)}")\n'
        body+=prop('Reference',ref,x,y-h-1.78,size=1.40)
        body+=prop('Value',values[ref],x,y+h+1.78,hide=tp,size=1.22)
        body+=prop('Footprint',footprint(ref),x,y,True)
        body+=prop('Datasheet','',x,y,True)+'\n'
        for n,(dx,dy,angle) in loc.items():
            net=pins[ref][n][1]
            key=ref+'.'+n
            body+=f'(pin "{n}" (uuid "{uid(key)}"))\n'
            a=round(x+dx,4);b=round(y-dy,4)
            if net=='NC':
                art.append(f'(no_connect (at {a} {b})(uuid "{uid(key+"nc")}"))')
            else:
                side=-1 if dx<0 else 1
                tip=round(a+side*2.54,4)
                art.append(f'(wire (pts (xy {a} {b})(xy {tip} {b})) (stroke (width 0)(type default))(uuid "{uid(key+"wire")}"))')
                art.append(f'(global_label "{net}" (shape bidirectional) (at {tip} {b} {180 if side<0 else 0}) {fx(1.11,"right" if side<0 else "left")} (uuid "{uid(key+"label")}"))')
        body+=f'(instances (project "{project}" (path "/{sheet}" (reference "{ref}")(unit 1)))))'
        instances.append(body)
    if interlock:
        note(21,21,'M13    /    CLOCK AND FAULT INTERLOCK',3.2)
        note(261,21,'LAYOUT REVIEW    /    KEEP UNPOWERED',2.5)
        line(21,27,393,27,.6)
        panels=[
            ('01    /    Request sample and hold','U631 resamples on every rising PWM_REQ. Independent inhibition is required.'),
            ('02    /    Readiness, loss and clear gates','CK_LOST uses CLK_BAD and the held request. Check rail and clock fault timing.'),
            ('03    /    Qualified clear input','Only a proved dead-state pulse from U630 may clear. U630 is external.'),
            ('04    /    Direct trip merge','M06 must capture FAST_PLUS and independently inhibit PWM. Faults can be brief.'),
        ]
    else:
        note(17,21,'M12    /    BRANCH GUARD      •      BATTERY MODULE      /      10 A INPUT BASELINE',3.25)
        note(423,21,'LAYOUT REVIEW     /     KEEP UNPOWERED',2.65)
        line(17,27,577,27,.6)
        panels=[
            ('01    /    Kelvin current measurement','R502 is external. Trim C530 to measured L/R. BR_I = 0.25 V + 0.20 V/A.'),
            ('02    /    Reference and bias buffer','2.50 V reference. The buffer drives both shunt reference pins and the RMS input.'),
            ('03    /    Peak and reverse paths','Nominal static pickup at +7.08 A and -0.75 A. Verify delay and overshoot.'),
            ('04    /    Mean power envelope','Filtered voltage plus current. Check covariance and the allowed voltage window.'),
            ('05    /    True RMS path','Nominal 5.26 A crossing. Verify DC, harmonics, crest factor and recovery.'),
            ('06    /    Hardware trip and rail supervision','The fault OR reaches BRANCH_TRIP directly. POWER_OK must cover rails and reference.'),
            ('07    /    Asynchronous latch and interlocks','BR_CLEAR requires external dead and open proof. BR_PRE_N dominates the clock.'),
            ('08    /    Fixture supplies and observation','Supply symbols denote the external fixture boundary. PGND is common to both rails.'),
            ('09    /    Integration gates','Exposure of the Kelvin nodes to a live bus is outside this review.'),
        ]
    def cell(i):
        cols=2 if interlock else 3
        x=(21 if interlock else 17)+(i-1)%cols*188;y=32+(i-1)//cols*110
        title,caption=panels[i-1]
        box(x,y,184,106)
        note(x+4,y+6,title,2.35);line(x,y+12,x+184,y+12)
        note(x+4,y+100,caption,1.45);line(x+4,y+94,x+180,y+94,.14)
        def col(pos,start,step,refs):
            for j,r in enumerate(refs.split()):
                put(r,x+(46 if pos==1 else 138),y+start+step*j)
        return col
    if interlock:
        col=cell(1);col(1,39,0,'U631');col(1,68,15,'C631 R631')
        col(2,25,15,'TP1301 TP1313 TP1315 TP1316 TP1317')
        col=cell(2);col(1,39,0,'U632');col(1,70,0,'C632')
        col(2,25,15,'TP1303 TP1304 TP1305 TP1308 TP1314')
        col=cell(3);col(1,32,0,'U633');col(1,56,15,'C633 R633')
        col(2,29,21,'TP1302 TP1306 TP1307')
        col=cell(4);col(1,39,0,'U634');col(1,68,15,'C634 R634')
        col(2,29,17,'TP1309 TP1310 TP1311 TP1312')
        note(21,257,'LOGIC FIXTURE    /    EXTERNAL SAFETY PATHS REQUIRED',2.35)
        note(21,267,'U630, U635, U636, U612 and U617 remain external. No onboard dead proof or rail supervision.',1.5)
        note(21,275,'Check asynchronous timing and missing supply states before a powered trial.',1.5)
    else:
        col=cell(1);col(1,33,0,'U505');col(1,56,13,'TP1201 TP1202 TP1203')
        col(2,26,14,'R530 R531 C530 C531 TP1211')
        col=cell(2);col(1,33,0,'U532');col(2,33,0,'U533')
        col(1,55,14,'C532 R532 C533');col(2,55,14,'C534 R533 R534')
        col=cell(3);col(1,30,0,'U530');col(2,30,0,'U539')
        col(1,49,12,'C535 R535 R536 R550');col(2,49,12,'C536 R537 R538 TP1219')
        col=cell(4);col(1,30,0,'U531');col(1,49,12,'C538 R542 R543 TP1216')
        col(2,28,17,'R539 R540 R541 C537')
        col=cell(5);col(1,33,0,'U535');col(2,33,0,'U536')
        col(1,52,11.7,'C540 R544 R545 C539');col(2,52,11.7,'C541 R546 R547 TP1215')
        col=cell(6);col(1,38,0,'U537');col(2,38,0,'U538')
        col(1,65,11.5,'C542 R549 TP1220');col(2,65,11.5,'C543 R548 TP1221')
        col=cell(7);col(1,38,0,'U534');col(1,66,14,'C544 TP1222')
        col(2,30,16,'TP1204 TP1205 TP1207 TP1218')
        col=cell(8);col(1,27,14.5,'TP1210 TP1208 TP1206 TP1209 TP1214')
        col(2,27,18,'TP1212 TP1213 TP1217 TP1223')
        cell(9)
        for i,t in enumerate([
            '01     No release for fabrication, assembly or powered testing.',
            '02     Review R502 routing, bias loss and input tracking over temperature.',
            '03     Check ratio grades, effective capacitance and phase lag.',
            '04     Demonstrate inhibit with V5 or V3V3 missing. Test reset timing.',
            '05     Validate the reference and sensors before arming each channel.',
            '06     External fuse, inductor limit and disconnect remain mandatory.',
            '07     A common measurement failure can defeat all four comparators.',
            '08     See README.md for pad assignments and evidence boundaries.',
        ]):note(399,275+9*i,t,1.73)
        note(17,373,'M12    /    SOURCE DATA',2.5)
        note(17,383,'Integrated L3.2 electrical capture   •   47 parts   •   23 additional fixture and probe pads   •   Battery and upgrade study only',1.7)
        note(17,393,'Nominal pickups are design targets. Characterization and independent fault protection remain open.',1.7)
    assert used==set(pins),set(pins)-used
    def library(prefix):
        return '\n'.join(f'(symbol "{prefix}{key}"\n{body})' for key,body in symbols.items())
    Path(project+'.kicad_sym').write_text('(kicad_symbol_lib (version 20241209)(generator "kicad_symbol_editor")\n'+library('')+')\n')
    Path('sym-lib-table').write_text('(sym_lib_table (version 7)(lib (name "Guard")(type "KiCad")(uri "${KIPRJMOD}/guard.kicad_sym")(options "")(descr "M12 review symbols"))(lib (name "Interlock")(type "KiCad")(uri "${KIPRJMOD}/Interlock.kicad_sym")(options "")(descr "M13 logic symbols")))\n')
    doc=f'''(kicad_sch (version 20250114) (generator "eeschema") (uuid "{sheet}") (paper "A2")
(title_block (title "M12   /   Branch guard") (rev "A") (company "Modular UPS     /     L3.2") (comment 1 "REVIEW ONLY    /    NO POWER"))
(lib_symbols
{library(lib+":")})
'''
    if interlock:doc=doc.replace('(paper "A2")','(paper "A3")').replace("M12   /   Branch guard","M13   /   Clock and fault interlock")
    doc+='\n'.join(art+instances)+'\n(sheet_instances (path "/"(page "1"))))\n'
    Path(project+'.kicad_sch').write_text(doc)
