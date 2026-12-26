"""Power R1: preserve the reviewed M11 core, replace only the reservoir spur and add two trips."""
from common import *
import tempfile,shutil,math,subprocess
import pcbnew as k
from collections import defaultdict
B=P/'power'
sys.path.insert(0,str(B))
import capture
C=OUT/'Power'
C.mkdir(exist_ok=True,parents=True)
os.chdir(C)
for orig in (B/'Shapes',B/'PowerCard.pretty',P/'boost/Boost.pretty',P/'control/WireHands.pretty'):
    shutil.copytree(orig,C/orig.name,dirs_exist_ok=True)
if OUT!=D:
    for shape in (D/C.name/'Shapes').glob('R1_*.step'):shutil.copy(shape,C/'Shapes')
kelvin(C/'PowerCard.pretty')
(C/'PowerCard.pretty/Brake_4x3.kicad_mod').write_text((B/'PowerCard.pretty/Power_5x8.kicad_mod').read_text()
    .replace('Power_5x8','Brake_4x3').replace('2.75','2.25').replace('4.25','1.75').replace('(size 5 8)','(size 4 3)'))
s={};groups={};heights={}
def add(r,v,lib,nets,x,y,angle=0,h=1.,names=None,types={}):
    assert r not in s,r
    s[r]=(v,lib,pins(names,nets,types),x,y,angle,'R1')
    groups.setdefault(group,[]).append(r);heights[r]=h
def cap(i,n,x,y,a=0,v='100n X7R',g='PGND',lib=C0402):
    add('C'+str(i),v,lib,[n,g],x,y,a,.7 if lib==C0402 else 1.05 if lib==C0603 else 1.45)
def res(i,n,x,y,a=0,v='10k',g='PGND',lib=R0402):
    add('R'+str(i),v,lib,[n,g],x,y,a,.65)
def pad(ref,n,x,y,a=0,power=False,brake=False):
    add('J'+str(ref),n,WIRE if not brake else 'PowerCard:Brake_4x3',n,x,y,a,0,types={1:'power_out'} if power else {})
group='10   /   Positive spur only'
add('R580','WSK2512R0100DEA','PowerCard:WSK2512_T119_R1','HV_LOCAL NC NC CAP_P',3.35,28.7,-90,1.0,'I2 E2 E1 I1')
for number,rail,x,y in [(7825,'CAP_P',1.85,50.15),(7826,'PGND',4.85,50.15),
                        (7827,'CAP_P',1.85,53.8),(7828,'PGND',4.85,53.8)]:
    pad(number,rail,x,y,90)
logic='Package_TO_SOT_SMD:SOT-353_SC-70-5'
# The combinational path is set-dominant even if a reset request persists.
for i,(off,t) in enumerate([(0,'A'),(29.2,'B')]):
    group=str(11+i*2)+'   /   Trip '+t+'   •   Independent tap, reference and comparator'
    j=7800+10*i
    v='OVP5_'+t;node='MID_'+t;adc='TAP_'+t;ref='REF_'+t;now='FAST_'+t;q='OVP_'+t;rst='CLR_'+t+'_N';hold='HOLD_'+t
    # Total 7.628 M. Top capacitor bridges both top resistors. Effective bottom includes input C.
    res(j+1,'HV_LOCAL',8.1+off,45.65,v='4M080 matched',g=node,lib=R0603)
    res(j+2,node,11.45+off,45.65,v='3M548 matched',g=adc,lib=R0603)
    cap(j+1,'HV_LOCAL',8.1+off,47.55,v='100p 100V C0G',g=adc,lib=C0603)
    res(j+3,adc,11.5+off,47.55,v='400k matched')
    cap(j+2,adc,11.5+off,49.4,v='1907p eff C0G',lib=C0603)
    add('U'+str(j+1),'TLV3201DBVR',SOT5,[now,'PGND',adc,ref,v],15.75+off,46.9,0,1.45,'OUT GND IN+ IN- VCC',
        {1:'output',2:'power_in',3:'input',4:'input',5:'power_in'})
    cap(j+3,v,18.65+off,46.9,90)
    add('U'+str(j+2),'REF35250QDBVR',SOT6,['PGND','PGND',v,v,'NC',ref],15.75+off,51.65,0,1.45,'GND GND EN VIN NR VREF',
        {1:'power_in',2:'power_in',3:'input',4:'power_in',6:'output'})
    cap(j+4,v,18.85+off,52.45,90,v='1u 10V',lib=C0603)
    cap(j+5,ref,18.85+off,49.35,90,v='1u 10V',lib=C0603)
    group=str(12+i*2)+'   /   Trip '+t+'   •   Sticky guard, independent retained feed'
    for j1,(kind,left,right,out,y) in enumerate([('32',now,hold,q,46.9),('08',rst,q,hold,50.45)]):
        add('U'+str(j+3+j1),'SN74LVC1G'+kind+'DCKR',logic,[left,right,'PGND',out,v],
            21.85+off,y,0,1.1,'A B GND Y VCC',{1:'input',2:'input',3:'power_in',4:'output',5:'power_in'})
        cap(j+6+j1,v,24.05+off,y,90)
    res(j+4,rst,26.35+off,49.3,g=v)
    for j1,p in enumerate([v,'PGND',q,rst]):
        pad(j+j1+1,p,21.3+j1*2.1+off,53.85,power=(j1==0))
group='15   /   Dump switch   •   Leads to two external parallel 3 ohm pulse resistors'
add('Q7801','BSC035N10NS5ATMA1','Package_SON:Infineon_PG-TDSON-8_6.15x5.15mm','PGND PGND PGND DUMP_G DUMP_D',4.25,11.75,-90,1.35,
    'S S S G D',{4:'input'})
add('U7821','UCC27511ADBVR',SOT6,'RET10 G_H G_L PGND PGND OVP_B',4.95,18.85,0,1.45,'VDD OUTH OUTL GND IN- IN+',
    {1:'power_in',2:'output',3:'output',4:'power_in',5:'input',6:'input'})
res(7821,'G_H',1.55,18.85,180,'2R2','DUMP_G')
res(7822,'G_L',1.55,20.15,180,'2R2','DUMP_G')
res(7823,'DUMP_G',1.5,16.3,0)
res(7824,'OVP_B',7.35,21.69,-90)
cap(7821,'RET10',3.95,16.25,180)
cap(7822,'RET10',6.6,16.25,v='2u2 25V',lib=C0603)
pad(7821,'RET10',1.8,22.4,90,True)
pad(7822,'PGND',4.85,22.4,90)
pad(7823,'HV_LOCAL',11.1,20.5,brake=True)
pad(7824,'DUMP_D',11.1,15.85,brake=True)
# Extend the original capture with native symbols using the same net label style.
def extra():
    def uid(r):return capture.root if r=='sheet' else capture.ident('sym/'+str(r))
    code=(P/'control/schematic.py').read_text()
    start=code.index("    note(23,21,")
    code=code[:start].replace("project=lib='Control'","project='Power';lib='R1'").replace('global_label','label').replace(' (shape bidirectional)','')
    code+='''    x=617
    for title,refs in cells.items():
        # One panel per electrical function.
        i=list(cells).index(title);x=18+i%3*189;y=439+i//3*174
        box(x,y,186,169);line(x,y+14,x+186,y+14)
        note(x+3,y+7,title,1.82)
        yy=y+22;xx=x+47
        for r in refs:
            h=(len(pins[r])+1)//2*5.08+10 if len(pins[r])>2 else 17
            if yy+h>y+165:xx=x+137;yy=y+22
            put(r,xx,yy+h/2);yy+=h
    assert used==set(pins)
    return symbols,art+instances
'''
    ns={'cells':groups}
    exec(compile(code,'Control local symbol helpers','exec'),ns)
    symbols,items=ns['write'](s,uid)
    lib=[]
    for name,string in symbols.items():
        lib.append(f'(symbol "{name}"\n{string})')
        key='R1:'+name
        capture.libraries[key]=f'(symbol "{key}"\n{string})'
    Path('R1.kicad_sym').write_text('(kicad_symbol_lib (version 20241209)(generator "kicad_symbol_editor")\n'+'\n'.join(lib)+')\n')
    capture.sch.extend(items)
code=(B/'capture.py').read_text()
code=replace(code,"Path('../boost/circuit.json')",f"Path({str(P/'boost/circuit.json')!r})")
code=replace(code,"wire((x,66),(x,77))","wire((x,66),(x,77)) if i!=6 else label('CAP_P',x,77)")
code=replace(code,"for y in [66,99]:","for y in ([66,99] if i<5 else [99]):")
code=replace(code,"if i>0 or y==99:","if i>0 or y==99:")
code=replace(code,"    analog()","    analog()\n    extra()")
code=replace(code,'(paper "A2")','(paper "User" 600 820)').replace('C / review','R1 / HOLD')
capture.extra=extra
exec(compile(code,str(B/'capture.py'),'exec'),capture.__dict__)
capture.HERE=C
capture.main()
f=C/'sym-lib-table'
f.write_text((B/'sym-lib-table').read_text().rstrip()[:-1]+'''
  (lib (name "R1")(type "KiCad")(uri "${KIPRJMOD}/R1.kicad_sym")(options "")(descr "Power R1 additions"))
)
''')
table=(B/'fp-lib-table').read_text().rstrip()[:-1].replace('../boost/','').replace('../control/','')
for lib in ['Package_SON']:
    table+='  (lib (name "'+lib+'")(type KiCad)(uri "${KICAD9_FOOTPRINT_DIR}/'+lib+'.pretty")(options "")(descr "Stock"))\n'
(C/'fp-lib-table').write_text(table+')\n')
shutil.copy(B/'Power.kicad_pro',C)
k.KIID.SeedGenerator(7830)
shutil.copy(B/'Power.kicad_pcb',C)
b=k.LoadBoard(str((C/'Power.kicad_pcb').resolve()))
F,R,G,I=k.F_Cu,k.B_Cu,k.In1_Cu,k.In2_Cu
def mm(x):return round(x*1e6)
def xy(x,y):return k.VECTOR2I(mm(x),mm(y))
def pt(v):return tuple(round(z,6) for z in k.ToMM(v))
nets={n.GetNetname().lstrip('/'):n for n in b.GetNetsByNetcode().values()}
def net(name):
    if name not in nets:
        nets[name]=k.NETINFO_ITEM(b,name if name.startswith('unconnected-') else '/'+name);b.Add(nets[name])
    return nets[name]
def trace(n,l,w,*pts):
    for a,z in zip(pts,pts[1:]):
        if a==z:continue
        t=k.PCB_TRACK(b);t.SetStart(xy(*a));t.SetEnd(xy(*z));t.SetWidth(mm(w));t.SetLayer(l);t.SetNet(net(n));b.Add(t)
def via(n,x,y,d=.6):
    v=k.PCB_VIA(b);v.SetPosition(xy(x,y));v.SetWidth(F,mm(d));v.SetDrill(mm(.3));v.SetLayerPair(F,R);v.SetNet(net(n));b.Add(v)
def plane(n,l,pts,d=.4):
    z=k.ZONE(b);z.SetLayer(l);z.Outline().NewOutline()
    for x,y in pts:z.Outline().Append(xy(x,y))
    z.SetNet(net(n));z.SetLocalClearance(mm(d));z.SetMinThickness(mm(.25));z.SetPadConnection(k.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(k.ISLAND_REMOVAL_MODE_ALWAYS);b.Add(z)
def box(n,l,x,y,u,v):plane(n,l,[(x,y),(u,y),(u,v),(x,v)],.25)
def lookup(r,i):return b.FindFootprintByReference(r).FindPadByNumber(str(i))
title=b.GetTitleBlock();title.SetRevision('R1 / HOLD');b.SetTitleBlock(title)
for d in list(b.GetDrawings()):
    if d.GetClass()=='PCB_TEXT' and d.GetLayer()==k.F_SilkS and pt(d.GetPosition())[1]>44:
        d.SetLayer(k.F_Fab)
for f in b.GetFootprints():
    if f.GetReference() in ('Q502','Q503','D503','D504'):
        f.Reference().SetVisible(False)
for r,(value,lib,p,x,y,a,_) in s.items():
    libid,fp=lib.split(':')
    path=(C if libid in ['PowerCard','WireHands'] else K/'footprints')/(libid+'.pretty')
    f=k.FootprintLoad(str(path),fp)
    assert f,lib
    f.SetReference(r);f.SetFPIDAsString(lib);f.SetValue(value);f.SetPosition(xy(x,y));f.SetOrientationDegrees(a)
    f.Reference().SetVisible(False);f.Value().SetVisible(False)
    f.SetPath(k.KIID_PATH('/'+capture.root+'/'+capture.ident('sym/'+r)))
    f.SetSheetname('Root');f.SetSheetfile('Power.kicad_sch');b.Add(f)
    assert set(p)=={v.GetNumber() for v in f.Pads() if v.GetNumber()},r
    for obj in f.Pads():
        i=obj.GetNumber()
        if not i:continue
        name,n,kind=p[i]
        obj.SetPinFunction(name);obj.SetPinType(kind+('+no_connect' if n=='NC' else ''))
        obj.SetNet(net(n if n!='NC' else f'unconnected-({r}-{name}-Pad{i})'))
    f.Models().clear()
    if heights[r]:
        shape=k.FP_3DMODEL();shape.m_Filename='${KIPRJMOD}/Shapes/R1_'+fp+'.step';f.Models().push_back(shape)
# Move existing PGND via fence clear of the dump devices and keep the same count.
stitches={(x,y):p for (x,y),p in zip([(x,y) for y in (17.5,19.05) for x in (1.4,2.55,3.7,4.85)],
    [(8.45,17),(8.45,18.4),(5.25,21.34),(6.48,21.83),(6.5,22.9),(5.55,23.05),(3.45,21.45),(3.45,22.55)])}
for t in b.GetTracks():
    if t.GetClass()=='PCB_VIA' and t.GetNetname()=='/PGND' and pt(t.GetPosition()) in stitches:
        t.SetPosition(xy(*stitches.pop(pt(t.GetPosition()))))
assert not stitches
lookup('C502',1).SetNet(net('CAP_P'))
def change_plane(n,l,points):
    prev=[z for z in b.Zones() if z.GetLayer()==l and z.GetNetname()=='/'+n];assert len(prev)==1
    z=prev[0];z.Outline().RemoveAllContours();z.Outline().NewOutline()
    for x,y in points:z.Outline().Append(xy(x,y))
# Single interruption in only the positive C502 branch. Both Kelvin pads are deliberate NC.
change_plane('HV_LOCAL',I,[(.8,20.5),(7.9,20.5),(7.9,18.4),(35.8,18.4),(35.8,22.35),
    (22.5,22.35),(22.5,27.5),(9,27.5),(9,28),(.8,28)])
box('CAP_P',I,.8,29.5,9,48.5)
box('CAP_P',F,1.5,30.54,3.78,33.85)
box('HV_LOCAL',F,2.78,23.35,5.25,26.8)
for n,y,xs in [('HV_LOCAL',23.85,[3.15,4,4.85]),('CAP_P',33.4,[1.84,2.68,3.52])]:
    for x in xs:via(n,x,y,.68)
change_plane('PGND',G,[(7,.65),(61,.65),(61,7),(67.35,7),(67.35,55.3),
    (.7,55.3),(.7,49.45),(6.6,49.45),(6.6,39.7),(9.6,39.7),(9.6,28),(.65,28),(.65,7)])
# Connect both discharge and proof to the reservoir side even under an open R580.
trace('CAP_P',F,.45,(4,45.5),(1.85,47.65),(1.85,50.15))
trace('CAP_P',F,.24,(4,45.5),(3.28,46.22),(3.28,52.37),(1.85,53.8))
for y in (50.15,53.8):
    trace('PGND',F,.35,(4.85,y),(4.85,y+1.05));via('PGND',4.85,y+1.05)
trace('OVP_B',F,.23,(7.42,19.65),(7.42,21.11),(7.35,21.18))
trace('PGND',F,.23,(7.35,22.2),(7.2,22.2),(6.5,22.9))
# Dump commutation through J7823 and J7824, fed directly from the undamped rail.
box('DUMP_D',F,1.75,10.05,6.75,15.08)
trace('DUMP_D',F,2.3,(4.25,12.75),(8,12.75),(10.75,15.5),(11.1,15.85))
for x in [3.615,4.885,6.155]:
    trace('PGND',F,.55,(x,8.925),(x,7.98));via('PGND',x,7.98)
# UCC27511A split gate output. Preserve driver function even with a separate detector rail.
trace('DUMP_G',F,.32,(2.345,8.925),(1.25,8.925),(.8,9.375),(.8,16.11),(.99,16.3),(.99,18.8),(1.04,18.85),(1.04,20.15))
trace('G_H',F,.30,(2.06,18.85),(3.8125,18.85))
trace('G_L',F,.30,(2.06,20.15),(3.4625,20.15),(3.8125,19.8))
trace('RET10',F,.34,(3.8125,17.9),(4.43,17.2825),(4.43,16.25),(5.775,16.25))
trace('PGND',F,.44,(7.425,17.18),(8.27,17.18),(8.45,17),(8.45,18.4))
trace('PGND',F,.45,(6.0875,18.85),(6.0875,19.8),(6.0875,20.85),(4.85,21.6375),(4.85,22.4))
for x,y,xx,yy in [(2.01,16.3,1.77,17.1),(3.47,16.25,3.12,17.1),(7.425,16.25,7.425,17.18),(6.0875,20.85,6.0875,20.85)]:
    via('PGND',xx,yy);trace('PGND',F,.26,(x,y),(xx,yy))
trace('RET10',F,.35,(1.8,22.4),(1.8,21.4));via('RET10',1.8,21.4)
trace('RET10',F,.35,(3.8125,17.9),(2.35,17.9));via('RET10',2.35,17.9)
trace('RET10',R,.4,(1.8,21.4),(1.8,18.45),(2.35,17.9))
# Keep clear of the front pad row using the less crowded rear edge of the cell.
trace('OVP_B',F,.22,(6.0875,17.9),(7.42,17.9),(7.42,19.65));via('OVP_B',7.42,19.65)
trace('OVP_B',R,.22,(7.42,19.65),(7.42,31),(9.97,33.55),(15.2,33.55),
    (25.15,43.5),(47.55,43.5),(48.55,44.5))
# Isolated sky-side guard strip, two separate supply polygons. Kelvin routes to the switching bus.
box('OVP5_A',I,6.65,44.4,33.25,55.25)
box('OVP5_B',I,33.9,44.4,67.35,55.25)
for x,p in [(7.2,[(18.5,26),(18.5,33.1),(15,36.6),(15,42.8),(14.15,43.65),(8.05,43.65)]),
            (36.4,[(21.5,26),(21.5,41.9),(23.25,43.65),(35.55,43.65)])]:
    trace('HV_LOCAL',I,.24,*p,(x,44.5));via('HV_LOCAL',x,44.5)
# The two independent HV taps meet the high-side polygon before R580.
def routing():
    jobs=[];grouped=defaultdict(list);pos={}
    def obstacle(n,r,x,y,sx,sy,d,layer,solid):
        jobs.append(f'pad {n} {r} {x:.6f} {y:.6f} {sx:.6f} {sy:.6f} {d:.6f} {layer} {solid}')
    for ref,v in s.items():
        if ref[1:4] not in ('780','781') or ref=='Q7801':continue
        for p in b.FindFootprintByReference(ref).Pads():
            i=p.GetNumber();n=p.GetNetname().lstrip('/')
            r=ref+'.'+i
            bb=p.GetBoundingBox();x,y=pt(p.GetPosition());pos[r]=x,y
            obstacle(n,r,x,y,k.ToMM(bb.GetWidth())/2,k.ToMM(bb.GetHeight())/2,0,1,1)
            if v[2][i][1]!='NC':
                key=n if n!='HV_LOCAL' else 'HV_'+ref[3]
                grouped[key].append(r)
    for x,n,v,l in [(7.2,'HV_0','HV_LOCAL',1),(36.4,'HV_1','HV_LOCAL',1),(48.55,'OVP_B','OVP_B',2)]:
        r=n+'_tap';pos[r]=x,44.5
        obstacle(v,r,x,44.5,0,0,.30 if n!='OVP_B' else .11,l,1)
        if n!='OVP_B':obstacle(v,'-',x,44.5,0,0,.30,2,1)
        grouped[n].append(r)
    for name,options in grouped.items():
        n=name if not name.startswith('HV_') else 'HV_LOCAL'
        pwr=n.startswith('OVP5') or n=='PGND'
        seq=[options.pop(0)]
        while options:
            r=min(options,key=lambda s:min(math.dist(pos[s],pos[o]) for o in seq))
            seq.append(r);options.remove(r)
        for r in seq:jobs.append(f'{"P" if pwr else "T"} {n} {r} -')
    source=(P/'control/route.cpp').read_text().replace('W=490,H=1070','W=680,H=561')
    a=source.index('if(x<8');z=source.index('    string cmd,net,pin,to;',a)
    source=source[:a]+'''if(x<65||x>670||y<445||y>551)block[a]=block[a+N]=-1;
        if(x<73||x>665||y<451||y>549)via_block[a]=-1;
        plane[a]=x<327?netid("OVP5_A"):(x>345?netid("OVP5_B"):-1);
    }
'''+source[z:]
    with tempfile.TemporaryDirectory() as td:
        cpp=Path(td)/'guard.cpp';cpp.write_text(source)
        subprocess.run(['g++','-std=c++17','-O3',cpp,'-o',cpp.with_suffix('')],check=True)
        result=subprocess.run([cpp.with_suffix('')],input='\n'.join(jobs),text=True,stdout=subprocess.PIPE)
    for row in result.stdout.splitlines():
        net,l,x,y,q,u,v=row.split()
        if l!=q:via(net,int(x)/10,int(y)/10)
        else:trace(net,[F,R][int(l)],.2,(int(x)/10,int(y)/10),(int(u)/10,int(v)/10))
    return result.returncode
rc=routing() if '--place' not in sys.argv else 0
k.SaveBoard(str(C/'Power.kicad_pcb'),b)
b=k.LoadBoard(str((C/'Power.kicad_pcb').resolve()))
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones())
k.SaveBoard(str(C/'Power.kicad_pcb'),b)
shutil.copy(B/'Power.kicad_pro',C)
sys.exit(rc)
