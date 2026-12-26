"""Off-board sense connections. A wiring drawing only, no third board."""
import csv,json,uuid
from pathlib import Path
D=Path(__file__).resolve().parent
out=D/'Wiring'
def u(k):return str(uuid.uuid5(uuid.NAMESPACE_URL,'control-c/wire/'+str(k)))
def pt(x,y):return f'{1.27*x:.3f} {1.27*y:.3f}'
def font(h=1.27,ls=''):return f'(effects(font(size {h} {h})){ls})'
def prop(k,v,y):return f'(property "{k}" "{v}" (at {pt(0,y)} 0){font()})'
def line(x,y,a,b,width=.3):
    return f'(polyline(pts(xy {pt(x,y)})(xy {pt(a,b)}))(stroke(width {width})(type default)(color 28 99 107 1))(fill(type none))(uuid "{u((x,y,a,b))}"))'
art=[]
def label(x,y,txt,h=1.55):
    art.append(f'(text "{txt}" (exclude_from_sim no)(at {pt(x,y)} 0) {font(h,"(justify left)")} (uuid "{u((x,y,txt))}"))')
def symbol(name,ref,body,pins):
    return ('(symbol "'+name+'" (pin_names(offset 1.27))(exclude_from_sim no)(in_bom no)(on_board no)'+
            prop('Reference',ref,10)+prop('Value',name,-10)+
            '(symbol "'+name+'_0_1" '+body+')(symbol "'+name+'_1_1" '+
            ''.join(f'(pin passive line(at {pt(x,y)} {a})(length {1.27*l})(name "{n}"{font()})(number "{i}"{font(1)}))'
                    for i,(n,x,y,a,l) in enumerate(pins,1))+'))')
body='(rectangle(start -15.24 10.16)(end 15.24 -10.16)(stroke(width .35)(type default))(fill(type background)))'
lib={'Shunt':symbol('Shunt','R',body,[('FORCE+',-16,4,0,4),('K+',-16,-4,0,4),('FORCE-',16,4,180,4),('K-',16,-4,180,4)])}
for side,a in [('PortL',180),('PortR',0)]:
    lib[side]=symbol(side,'X','(circle(center 0 0)(radius 1.27)(stroke(width .25)(type default))(fill(type none)))',[('~',2 if a else -2,0,a,1)])
def library(prefix):return '\n'.join(v.replace('(symbol "'+k+'"','(symbol "'+prefix+k+'"',1) for k,v in lib.items())
sheet=u('sheet')
def add(ref,model,val,x,y):
    offset=11 if model=='Shunt' else 2.7
    count=4 if model=='Shunt' else 1
    art.append(f'(symbol(lib_id "Harness:{model}")(at {pt(x,y)} 0)(unit 1)(exclude_from_sim no)(in_bom no)(on_board no)(dnp no)(uuid "{u(ref)}")'
       +f'(property "Reference" "{ref}"(at {pt(x,y-offset)} 0){font()})(property "Value" "{val}"(at {pt(x,y+offset)} 0){font(1.37)})'
       +''.join(f'(pin "{i}"(uuid "{u(ref+str(i))}"))' for i in range(1,count+1))
       +f'(instances(project "Harness"(path "/{sheet}"(reference "{ref}")(unit 1)))))')
label(16,15,'CONTROL C    /    Four-terminal shunts',3.1)
label(16,22,'Station wiring only     •     External contacts and force wiring omitted from the PCB     •     HOLD',1.65)
rows=[]
for j,(ref,y,title,nets,vals,desc) in enumerate([
 ('R8400',47,'01     Total battery draw',('RAW_IN','POST_KP','BAT_RAW','POST_KN'),
  ('K8101.2 output','Control TP8401','All BAT_RAW loads','Control TP8402'),
  'Separate safety supply. Starter absent. No battery load may bypass this shunt.'),
 ('R502',91,'02     Positive branch after D504',('OUT_AN','OUT_KP','OUT_K','OUT_KN'),
  ('Power J553','Control TP1203','K501.1 input','Control TP1202'),
  'Keep force and Kelvin leads separate. Verify sense polarity, isolation and hot pickup.')]):
    label(16,y-17,title,2.0)
    art.append(line(16,y-14,218,y-14))
    add(ref,'Shunt','2 mOhm  /  Kelvin',116,y)
    for i,(net,val) in enumerate(zip(nets,vals)):
        r='X'+str(8501+4*j+i)
        left=i<2
        k=y+(-4 if i%2==0 else 4)
        add(r,'PortL' if left else 'PortR',val,38 if left else 194,k)
        a,b=(40,100) if left else (132,192)
        art.append(f'(wire(pts(xy {pt(a,k)})(xy {pt(b,k)}))(stroke(width 0)(type default))(uuid "{u(net)}"))')
        art.append(f'(label "{net}"(at {pt(a+20,k)} 0){font(1.38,"(justify left bottom)")}(uuid "{u(net+"lab")}"))')
        rows.append([ref,i+1,r,net,val,'HOLD'])
    label(16,y+17,desc,1.52)
art.append(line(16,114,218,114))
for i,t in enumerate(['TP8403   PACK_PWM from profile authority','TP8404   POST_AVG to independent monitor','TP8405   PACK_SET to independent monitor','TP1204   BRANCH_TRIP to external cutoff','TP1304   HARD_OK requires valid readback']):
    label(16,120+5*i,t)
label(16,149,'X markers identify endpoints only. Shunt pin numbers are logical. Verify the selected termination drawing.',1.22)
(out/'Harness.kicad_sym').write_text('(kicad_symbol_lib(version 20241209)(generator "kicad_symbol_editor")'+library('')+')'+'\n')
(out/'Harness.kicad_sch').write_text(f'(kicad_sch(version 20250114)(generator "eeschema")(uuid "{sheet}")(paper "A4")(title_block(title "External current sensing")(rev "C")(company "Modular UPS   /   HOLD"))(lib_symbols '+library('Harness:')+')\n'+'\n'.join(art)+'(sheet_instances(path "/"(page "1"))))\n')
(out/'sym-lib-table').write_text('(sym_lib_table(version 7)(lib(name "Harness")(type "KiCad")(uri "${KIPRJMOD}/Harness.kicad_sym")(options "")(descr "")))\n')
(out/'Harness.kicad_pro').write_text(json.dumps({'meta':{'filename':'Harness.kicad_pro','version':1}},indent=2)+'\n')
with (out/'Endpoints.csv').open('w') as f:
    writer=csv.writer(f,lineterminator='\n')
    writer.writerow('Shunt Pin Port Net Endpoint Release'.split())
    writer.writerows(rows)
