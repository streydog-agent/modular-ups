"""Native KiCad sheet and matching local symbols. Pin data supplied by build.py."""
from pathlib import Path
import json

def write(spec,uid,revision=None):
    dnp={'JP602'} | (revision.dnp if revision else set())
    project=lib='Control'
    pins={r:s[2] for r,s in spec.items()}
    values={r:s[0] for r,s in spec.items()}
    sheet=uid('sheet')
    def footprint(r):return spec[r][1]
    def kind(r,n):return pins[r][n][2]
    art=[]
    instances=[]
    symbols={}
    q=lambda value:json.dumps(value,ensure_ascii=False)
    def fx(size=1.27,j='',hide=False):
        return (f'(effects (font (size {size} {size}))'+(f' (justify {j})' if j else '')+(' (hide yes)' if hide else '')+')')
    def prop(name,val,x,y,hide=False,size=1.27):
        return f'(property "{name}" {q(val)} (at {x:.4f} {y:.4f} 0) {fx(size,hide=hide)})'
    def note(x,y,t,h=1.75):
        if revision:t=revision.text(t)
        art.append(f'(text {q(t)} (exclude_from_sim no) (at {x} {y} 0) {fx(h,"left")} (uuid "{uid(t+str(x)+str(y))}"))')
    def line(x,y,X,Y,weight=.24):
        art.append(f'(polyline (pts (xy {x} {y})(xy {X} {Y})) (stroke (width {weight})(type default)) (fill (type none)) (uuid "{uid(str((x,y,X,Y)))}"))')
    def box(x,y,w,h):
        line(x,y,x+w,y,.48);line(x,y,x,y+h);line(x+w,y,x+w,y+h);line(x,y+h,x+w,y+h)
    def symbol(ref):
        p='R' if ref=='JP602' else ref[0]
        is_chip=p in 'UQ' or len(pins[ref])>2
        is_tp=p=='T'
        name='Unit_'+ref
        length=3.81 if is_chip or len(pins[ref])==1 else 2.54 if p=='R' else 4.32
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
        elif len(pins[ref])==1:
            outline='(circle (center 0 0)(radius 1.27)(stroke (width .254)(type default))(fill (type none)))'
            geo['1']=(-5.08,0,0)
        else:
            if p=='D':
                length=3.81
                outline='(polyline (pts (xy -1.27 1.6)(xy -1.27 -1.6))(stroke(width .32)(type default))(fill(type none)))'
                outline+='(polyline (pts (xy -1.27 0)(xy 1.27 1.6)(xy 1.27 -1.6)(xy -1.27 0))(stroke(width .24)(type default))(fill(type outline)))'
            elif p=='L':
                length=2.54
                outline=''.join(f'(arc (start {x} 0)(mid {x+.635} .635)(end {x+1.27} 0)(stroke(width .254)(type default))(fill(type none)))' for x in (-2.54,-1.27,0,1.27))
            elif p=='R':
                outline='(rectangle (start -2.54 1.016)(end 2.54 -1.016)(stroke (width .254)(type default))(fill (type none)))'
            else:
                outline=''.join(f'(polyline (pts (xy {x} 1.78)(xy {x} -1.78)) (stroke (width .38)(type default))(fill (type none)))' for x in [-.76,.76])
            geo={'1':(-5.08,0,0),'2':(5.08,0,180)}
        attr='(pin_names (offset 1.016))' if is_chip else '(pin_names (offset 0)(hide yes)) (pin_numbers (hide yes))'
        body=attr+' (exclude_from_sim no)(in_bom '+('no' if is_tp or p=='J' else 'yes')+')(on_board yes)\n'
        body+=prop('Reference','TP' if is_tp else p,0,height+2.54)
        body+=prop('Value',name,0,-height-2.54)
        body+=prop('Footprint',footprint(ref),0,0,True)+prop('Datasheet','',0,0,True)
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
        if revision and ref in revision.omit:return
        assert ref not in used,ref
        used.add(ref)
        x=round(round(x/1.27)*1.27,3);y=round(round(y/1.27)*1.27,3)
        name,h,loc=symbol(ref)
        tp=ref.startswith(('TP','J')) and ref!='JP602'
        body=f'(symbol (lib_id "{lib}:{name}")(at {x} {y} 0) (unit 1)(exclude_from_sim no)(in_bom '+('no' if tp else 'yes')+f')(on_board yes)(dnp {"yes" if ref in dnp else "no"})(uuid "{uid(ref)}")\n'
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

    note(23,21,'MODULAR UPS     /     CONTROL B      •      10 A BATTERY INPUT      /      INPUT  +  BIAS  +  PROTECTION  +  TIMING',3.45)
    note(980,21,'PCB REVIEW ONLY    /    NO POWER',3.1)
    line(23,28,1162,28,.6)
    panels=[
            ('01    /    M05   •   Back-to-back disconnect','An external gate driver is required. Verify turn-off latency and loss of bias.'),
            ('02    /    M05   •   Freewheel and Kelvin shunt','R501 pads 1 and 4 carry force current. CSB1 and CSA1 use pads 2 and 3.'),
            ('03    /    M18   •   Isolated clock through line','Clock power and return remain isolated from the local power ground.'),
            ('04    /    M18   •   Clock receiver','CLK_RX feeds U1802. Check edge quality and delay at the last station.'),
            ('05    /    M12   •   Kelvin current measurement','R502 is external. Trim C530 to measured L/R. BR_I = 0.25 V + 0.20 V/A.'),
            ('06    /    M12   •   Reference and bias buffer','2.50 V reference. The buffer drives both shunt reference pins and the RMS input.'),
            ('07    /    M12   •   Peak and reverse paths','Nominal static pickup at +7.08 A and -0.75 A. Verify delay and overshoot.'),
            ('08    /    M12   •   Mean power envelope','Filtered voltage plus current. Check covariance and the allowed voltage window.'),
            ('09    /    M12   •   True RMS path','Nominal 5.26 A crossing. Verify DC, harmonics, crest factor and recovery.'),
            ('10    /    M12   •   Hardware trip and rail supervision','The fault OR reaches BRANCH_TRIP directly. POWER_OK must cover rails and reference.'),
            ('11    /    M12   •   Asynchronous latch and interlocks','BR_CLEAR requires external dead and open proof. BR_PRE_N dominates the clock.'),
            ('12    /    M12   •   Fixture supplies and observation','Supply symbols denote the external fixture boundary. PGND is common to both rails.'),
            ('13    /    M13   •   Request sample and hold','U631 resamples on every rising PWM_REQ. Independent inhibition is required.'),
            ('14    /    M13   •   Readiness, loss and clear gates','CK_LOST uses CLK_BAD and the held request. Check rail and clock fault timing.'),
            ('15    /    M13   •   Qualified clear input','Only a proved dead-state pulse from U630 may clear. U630 is external.'),
            ('16    /    M13   •   Direct trip merge','FAST_PLUS inhibits U507 via U1805. Measure propagation of the shortest fault.'),
            ('17    /    M08   •   Dedicated gate bias','V5 must be valid before arming. Rate startup inrush and load steps separately.'),
            ('18    /    M08   •   Bias window','The two open drains share BIAS_OK. Qualify actual hysteresis and delays.'),
            ('19    /    M05   •   Independent sense','R501 force taps serve the fast trip path. The Kelvin pair goes to Power.'),
            ('20    /    M05   •   Fault trip and command fold','FAST_TRIP is a fault ceiling. A separate average input limit is required.'),
            ('21    /    M06   •   Command reference','TP8200 requires a bounded external duty request. Return via AGND.'),
            ('22    /    M06   •   Filter and foldback','FOLD_HIGH reduces command gain through Q8220. Check the source envelope.'),
            ('23    /    M06   •   Buffer and permit','U619 selects ground without EN_PWM. Test unpowered feedthrough.'),
            ('24    /    M11   •   Analog harness','IOUT1 is a monitor only. Use a high impedance load at TP8201.'),
    ]
    if revision:revision.panels(panels)
    def cell(i):
        cols=4
        x=23+(i-1)%cols*199;y=36+(i-1)//cols*118
        title,caption=panels[i-1]
        box(x,y,193,112)
        note(x+4,y+6,title,2.35);line(x,y+12,x+193,y+12)
        note(x+4,y+105,caption,1.45);line(x+4,y+98,x+189,y+98,.14)
        def col(pos,start,step,refs):
            for j,r in enumerate(refs.split()):
                put(r,x+(48 if pos==1 else 145),y+start+step*j)
        return col

    col=cell(1);col(1,31,0,'Q561');col(1,63,0,'Q562');col(1,87,0,'C551')
    col(2,24,15,'J560 J561 J564 J565 R561')
    col=cell(2);col(1,30,0,'D501');col(1,63,0,'R501');col(2,24,15,'J562 J563 J566 J567 J568')
    col=cell(3);col(1,38,0,'J1801');col(2,38,0,'J1802');col(1,72,0,'C1803')
    col=cell(4);col(1,51,0,'U1801');col(2,32,21,'C1801 C1802 TP1805')
    col=cell(5);col(1,33,0,'U505');col(1,56,13,'TP1201 TP1202 TP1203')
    col(2,26,14,'R530 R531 C530 C531 TP1211')
    col=cell(6);col(1,33,0,'U532');col(2,33,0,'U533')
    col(1,55,14,'C532 R532 C533');col(2,55,14,'C534 R533 R534')
    col=cell(7);col(1,30,0,'U530');col(2,30,0,'U539')
    col(1,49,12,'C535 R535 R536 R550');col(2,49,12,'C536 R537 R538 TP1219')
    col=cell(8);col(1,30,0,'U531');col(1,49,12,'C538 R542 R543 TP1216')
    col(2,28,17,'R539 R540 R541 C537')
    col=cell(9);col(1,33,0,'U535');col(2,33,0,'U536')
    col(1,52,11.7,'C540 R544 R545 C539');col(2,52,11.7,'C541 R546 R547 TP1215')
    col=cell(10);col(1,38,0,'U537');col(2,38,0,'U538')
    col(1,65,11.5,'C542 R549 TP1220');col(2,65,11.5,'C543 R548 TP1221')
    col=cell(11);col(1,38,0,'U534');col(1,66,14,'C544 TP1222')
    col(2,30,16,'TP1204 TP1205 TP1207 TP1218')
    col=cell(12);col(1,27,14.5,'TP1210 TP1208 TP1206 TP1209 TP1214')
    col(2,27,18,'TP1212 TP1213 TP1217 TP1223')
    col=cell(13);col(1,39,0,'U631');col(1,68,15,'C631 R631')
    col(2,25,15,'TP1351 TP1313 TP1315 TP1316 TP1317')
    col=cell(14);col(1,39,0,'U632');col(1,70,0,'C632')
    col(2,25,15,'TP1304 TP1305 TP1308 TP1314')
    col=cell(15);col(1,32,0,'U633');col(1,56,15,'C633 R633')
    col=cell(16);col(1,39,0,'U634');col(1,68,15,'C634 R634')
    col(2,29,17,'TP1309 TP1311 TP1312')

    col=cell(17);col(1,31,0,'U8103');col(1,51,13,'L8200 D8200 C8200 C8201')
    col(2,27,17,'R8200 R8201 R8202 C8202')
    col=cell(18);col(1,32,0,'U8200');col(1,55,14,'C8203 R8206')
    col(2,28,19,'R8203 R8204 R8205')
    col=cell(19);col(1,35,0,'U8210');col(1,62,0,'C8210')
    col(2,28,19,'R8210 R8211 C8211')
    col=cell(20);col(1,34,0,'U8211');col(1,56,14,'C8212 C8213')
    col(2,26,14,'R8212 R8213 R8405 R8406' if revision else 'R8212 R8213 R8215 R8216 R8217')
    col=cell(21);col(1,32,0,'U8220');col(1,53,14,'C8220 C8221')
    col(2,29,17,'TP8200 R8220')
    col=cell(22);col(1,31,0,'U8221');col(1,54,0,'C8222');col(1,77,0,'R8420' if revision else 'Q8220')
    col(2,25,17,'R8221 R8222 C8223 R8223')
    col=cell(23);col(1,31,0,'U618');col(1,54,0,'C8224')
    col(2,31,0,'U619');col(2,54,14,'C8225 R609')
    col=cell(24);col(1,27,18,'J676 J677 J678');col(2,28,17,'R8224 TP8201')
    def side(y,h,label,footer):
        x=823
        box(x,y,339,h)
        note(x+5,y+6,label,2.35);line(x,y+12,x+339,y+12)
        note(x+5,y+h-7,footer,1.45);line(x+4,y+h-14,x+335,y+h-14,.14)
        def group(i,start,step,refs):
            for j,r in enumerate(refs.split()):put(r,x+56+113*(i-1),y+start+j*step)
        return group
    col=side(36,190,'25    /    M18   •   MachXO2 phase engine, clock source and local bypass',
             'Review image only. Lock the station identity at commissioning. Check all 16 positions against the isolated head reference.')
    col(1,69,0,'U1802');col(1,137,0,'X1801');col(1,158,0,'C8308')
    col(2,25,13,'C1804 C8301 C8302 C8303 C8304 C8305 C8306 C8307 C1805 R1801 R1805')
    col(3,28,16,'TP8310 TP8311 TP8312 TP8313 R8300 R8301 R8302 R8303 R8304')
    col=side(232,122,'26    /    M18   •   Power-on reset, pulse watchdog and returned clock',
             'U1803 tests edges independently. U1807 buffers the Power feedback. CLK_OK requires watchdog, phase proof and UVLO_D.')
    col(1,34,0,'U1806');col(1,62,0,'C8309')
    col(2,34,0,'U1803');col(2,58,16,'C1808 R1804 C1807')
    col(3,34,0,'U1807');col(3,58,16,'C1806 R8305')
    col=side(360,120,'27    /    M06   •   Loss logic and asynchronous interlock',
             'FAST_PLUS can clear the pre-arm latch without a firmware action. External rail, cutoff, enrollment and dead-state checks are required.')
    col(1,32,0,'U1805');col(1,58,16,'C1809 R1806 R8311')
    col(2,41,0,'U507');col(2,70,13,'C8310 R8306 R8310')
    col(3,30,18,'TP8314 R706')
    col=side(486,135,'28    /    M06   •   Cold arm, PWM latch and open commissioning link',
             'Auxiliary arm precedes run arm. JP602 stays unpopulated. EN_PWM has a hardware pulldown on each PCB.')
    col(1,40,0,'U612');col(1,72,14,'C8311 TP8315 R8307 TP8316')
    col(2,40,0,'U617');col(2,72,14,'C8312 R704 R8308')
    col(3,36,24,'JP602 R8309')
    col=side(627,117,'29    /    M11   •   Power harness and status',
             'Each J67x or J68x terminates at the corresponding Power land 100 numbers lower. Keep CSA1 and CSB1 separate at J567 and J566.')
    col(1,29,17,'J670 J671 J672 J673')
    col(2,29,17,'J675 J681')
    col(3,29,17,'J674 J682')
    if revision:revision.panels_extra(put,note,box,line)
    if not revision:note(23,762,'CONTROL B     /     REVIEW HOLD     •     JP602 OPEN',2.6)
    if not revision:note(23,774,'External V5 and V3V3, input conditioning, reversible isolation, branch switching and verified dead-state logic are required. V10_AUX serves U501 only.',1.95)
    if not revision:note(23,786,'Limit total battery input to 10 A average including auxiliaries. Apply voltage, power, current and temperature derating before issuing a command.',1.95)
    if not revision:note(23,798,'No fabrication, battery connection, live service or automatic restart is authorized.',1.95)
    assert used==set(pins),set(pins)-used
    def library(prefix):
        return '\n'.join(f'(symbol "{prefix}{key}"\n{body})' for key,body in symbols.items())
    Path(project+'.kicad_sym').write_text('(kicad_symbol_lib (version 20241209)(generator "kicad_symbol_editor")\n'+library('')+')\n')
    doc=f'''(kicad_sch (version 20250114) (generator "eeschema") (uuid "{sheet}") (paper "A0")
(title_block (title "Control   /   Input, protection and isolated clock") (rev "B") (company "Modular UPS     /     L3.2") (comment 1 "REVIEW ONLY    /    NO POWER"))
(lib_symbols
{library(lib+":")})
'''
    if revision:doc=doc.replace('(rev "B")','(rev "C")')
    doc+='\n'.join(art+instances)+'\n(sheet_instances (path "/"(page "1"))))\n'
    Path(project+'.kicad_sch').write_text(doc)

if __name__=='__main__':
    import build
    write(build.extract()[0],build.uid)
