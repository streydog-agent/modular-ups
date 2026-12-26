"""DP1 Power board construction. Pours and gate paths are explicit. Signal escape uses the reviewed Routes.txt paths."""
from pathlib import Path
import os,re,shutil,sys,subprocess,math,tempfile,json,hashlib
from collections import defaultdict
import pcbnew as k
from xml.etree import ElementTree as ET
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
OUT=Path(os.environ.get('DP_OUT',HERE)).resolve();C=OUT/'Power';D=ROOT/'consolidation/source-integration'
work=Path(os.environ.get('DP_WORK',tempfile.mkdtemp(prefix='dp-')))
work.mkdir(exist_ok=True,parents=True)
k.KIID.SeedGenerator(51702)
subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',work/'p.xml',C/'Power.kicad_sch'],check=True)
xml=ET.parse(work/'p.xml')
comps={c.get('ref'):c for c in xml.findall('components/comp') if c.findtext('footprint')}
pins={(node.get('ref'),node.get('pin')):(n.get('name'),node.get('pinfunction',''),node.get('pintype')) for n in xml.findall('nets/net') for node in n}
# Preserve In1 return and R1 capacitor/guard routing on the rear-adjacent inner layer.
fb=C/'Power.kicad_pcb'
txt=(D/'Power/Power.kicad_pcb').read_text()
q=(D/'Control/Control.kicad_pcb').read_text()
head=lambda t:t[t.index('\n\t(layers'):t.index('\n\t\t(pad_to_mask_clearance')]
t=head(q).replace('(thickness 0.035)','(thickness 0.07)').replace('(thickness 0.28)','(thickness 0.2)').replace('(thickness 0.31)','(thickness 0.4)')
txt=txt.replace('In2.Cu','In4.Cu')
txt=txt.replace(head(txt),t)
txt=txt.replace('(rev "R1 / HOLD")','(title "DP1 / LM5170-Q1 dual-phase boost")\n\t\t(rev "DP1 / HOLD")')
tmp=work/'base.kicad_pcb';tmp.write_text(txt)
b=k.LoadBoard(str(tmp))
F,G,P,S,A,B=k.F_Cu,k.In1_Cu,k.In2_Cu,k.In3_Cu,k.In4_Cu,k.B_Cu
assert b.GetCopperLayerCount()==6
def mm(v):return round(v*1e6)
def xy(x,y):return k.VECTOR2I(mm(x),mm(y))
def pos(p):return tuple(round(v,6) for v in k.ToMM(p))
def name(item):return item.GetNetname().lstrip('/')
nets={name(n):n for n in b.GetNetsByNetcode().values()}
def net(n):
    n=n.lstrip('/')
    if n not in nets:
        item=k.NETINFO_ITEM(b,n if n.startswith('unconnected-') else '/'+n);b.Add(item);nets[n]=item
    return nets[n]
def trace(n,l,w,*pts):
    for start,end in zip(pts,pts[1:]):
        if start==end:continue
        t=k.PCB_TRACK(b);t.SetStart(xy(*start));t.SetEnd(xy(*end));t.SetWidth(mm(w));t.SetLayer(l);t.SetNet(net(n));b.Add(t)
def via(n,x,y,d=.6,h=.3):
    v=k.PCB_VIA(b);v.SetPosition(xy(x,y));v.SetWidth(F,mm(d));v.SetDrill(mm(h));v.SetLayerPair(F,B);v.SetNet(net(n));b.Add(v)
def plane(n,l,pts,gap=.27):
    z=k.ZONE(b);z.SetLayer(l);z.Outline().NewOutline()
    for x,y in pts:z.Outline().Append(xy(x,y))
    z.SetNet(net(n));z.SetLocalClearance(mm(gap));z.SetMinThickness(mm(.25));z.SetPadConnection(k.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(k.ISLAND_REMOVAL_MODE_ALWAYS);b.Add(z)
def box(n,l,x,y,u,v,gap=.27):plane(n,l,[(x,y),(u,y),(u,v),(x,v)],gap)
def pad(r,i):return b.FindFootprintByReference(r).FindPadByNumber(str(i))
def pin(r,i):return pos(pad(r,i).GetPosition())
def move(f,x,y,angle,layer):
    if f.GetLayer()!=layer:f.Flip(f.GetPosition(),k.FLIP_DIRECTION_TOP_BOTTOM)
    f.SetOrientationDegrees(angle);f.SetPosition(xy(x,y))
    f.Reference().SetVisible(False);f.Value().SetVisible(False)
def smd(ref,x,y,a=0,l=B):
    f=b.FindFootprintByReference(ref);info=comps[ref];lib=info.findtext('footprint')
    if f and f.GetFPIDAsString()!=lib:b.Delete(f);f=None
    if not f:
        nick,label=lib.split(':')
        path=C if nick in ('PowerCard','WireHands','Boost') else Path('/usr/share/kicad/footprints')
        f=k.FootprintLoad(str(path/(nick+'.pretty')),label);assert f,lib
        f.SetFPIDAsString(lib);f.SetReference(ref);f.SetValue(info.findtext('value'))
        f.SetPath(k.KIID_PATH('/'+re.search(r'\(uuid "([a-f0-9-]+)"\)',(C/'Power.kicad_sch').read_text()).group(1)+'/'+info.findtext('tstamps')))
        f.SetSheetname('Root');f.SetSheetfile('Power.kicad_sch');b.Add(f)
        if label!='CSS4J_4026_K_Q01':
            f.Models().clear()
            if not ref.startswith(('J','TP')):
                model=label if (C/'Shapes'/(label+'.step')).exists() else 'R1_'+label
                assert (C/'Shapes'/(model+'.step')).exists(),(ref,model)
                shape=k.FP_3DMODEL();shape.m_Filename='${KIPRJMOD}/Shapes/'+model+'.step';f.Models().push_back(shape)
    move(f,x,y,a,l)
def front(r,x,y,a=0):smd(r,x,y,a,F)
# Protect the existing independent OVP channels and brake. Rebuild both active paths.
for t in list(b.GetTracks()):
    n=name(t);x,y=pos(t.GetStart())
    if n in ['PGND','HV_LOCAL']:
        if x<15 or y>42 or (n=='HV_LOCAL' and (y>=24 or (t.GetLayer()==A and y>25))):continue

        if n=='HV_LOCAL' and x in [27.5,8.96,14.04] and y==24.35:continue
    elif n in ('CAP_P','OUT_AN','DUMP_D','DUMP_G','G_H','G_L','RET10') or n.split('_')[0] in ('OVP','OVP5','CLR','REF','TAP','FAST','HOLD','MID') and n!='FAST_TRIP':continue
    b.Delete(t)
for t in b.GetTracks():
    if t.GetClass()=='PCB_VIA' and pos(t.GetPosition())==(5.55,23.05):
        t.SetPosition(xy(5.85,23.75))
        break
trace('PGND',F,.45,(4.85,22.4),(4.85,22.45),(5.85,23.45),(5.85,23.75))
for z in list(b.Zones()):
    n=name(z);l=z.GetLayer();x,y=pos(z.Outline().COutline(0).CPoint(0))
    if n in ['SW1','LEG_H','AGND'] or n=='PGND' and (l==A or l==F and x!=16.5):b.Delete(z)
    elif n=='HV_LOCAL' and l==F and x>6:b.Delete(z)
for d in list(b.GetDrawings()):
    if d.GetClass()=='PCB_TEXT':
        x,y=pos(d.GetPosition())
        if y<15 and x>22:b.Delete(d)
        elif 'M11' in d.GetText():d.SetText('DP1   /   180°   /   HOLD')
for i in range(6):front('C'+str(504+i),16.4+3.26*i,20.55,90)
for r,x,y in [('J591',18.4,13),('J551',18.4,21),('J589',55.5,5.3),('J590',63,21),('J592',63,13)]:smd(r,x,y,180)
for i in [0,1]:
    front('R59'+str(i+1),29.525+24*i,14,180 if not i else 0)
    front('D'+str(502+100*i),46+17*i,37.5)
    for j,x in enumerate((37.8,46.5)):
        p=503+100*i-j;xx=x+17*i
        front('Q'+str(p),xx,30,180)
        front('R'+str(p+10),xx+2.825,25.15,-90)
        front('R'+str(p+12),xx+(5.05 if not j else .6),25.15,90)
smd('U501',43,15,180)
for r,x,y,a in [
 ('C510',43.0,24.35,0),('C518',43.0,21.8,0),('C512',39.35,21.55,180),('C612',46.65,21.55,0),
 ('D511',38,23.95,180),('D611',48,23.95,0),('R511',33.55,23.9,0),('R621',52.45,23.9,180),
 ('R529',47.0,26.2,180),('C527',42.8,26.85,0),
 ('C521',35.55,12.45,-90),('D512',31.6,12.45,-90),('D513',33.6,12.45,90),
 ('R571',29,11.75,0),('R572',29,13.6,0),('C522',35.55,10.02,0),('C523',30.62,15.46,180),
 ('C621',50.45,12.45,-90),('D612',54.4,12.45,-90),('D613',52.4,12.45,90),
 ('R671',56.15,8.2,180),('R672',56.15,6.45,180),('C622',50.45,10.02,180),('C623',55.36,15.22,0),
 ('C511',33.98,15.4,180),('C524',52.14,15.36,0),
 ('R518',33.98,17.35,180),('R519',55.36,16.91,0),('C525',55.36,18.61,0),('R520',30.8,21.38,180),('C526',27.6,21.38,180),
 ('C513',30.6,17.19,180),('C519',52.14,17.12,0),('C514',51.74,20.45,0),
 ('R510',26.78,15.46,0),('R525',26.80,17.10,180),('R570',32.25,8.25,0),
 ('R526',50.15,26.65,0),('R522',19,2.25,0),('R524',19,4.1,180),('Q570',21.1,7.5,180),
 ('R528',31.75,19.05,180),('C516',27.5,19.20,180),('C517',35.1,19.06,180),
 ('R628',55.12,20.32,0),('C616',50,4.45,0),('C520',52.14,18.84,0),
 ('R516',49.35,6.45,0),('R517',49.35,8.17,0),('R611',45.95,1.85,90),('R610',47.85,1.85,90),('C601',49.75,1.85,90),
 ('R527',33,4.5,180),('C515',36.35,4.5,180),('R627',33,6.35,180),('C615',36.35,6.35,180),
 ('R521',39.5,4.5,0),('R1802',39.5,6.35,0),('R607',36.3,8.2,0),
 ('TP579',28.5,4.6,90),('TP580',25.5,4.6,90),('TP638',29,7.1,90)
]:smd(r,x,y,a)
front('R671',52.58,8.05,90)
front('R672',49.7,8.05,90)
front('C616',49,19.75,0)
assert set(f.GetReference() for f in b.GetFootprints())==set(comps),set(comps)-set(f.GetReference() for f in b.GetFootprints())
for f in b.GetFootprints():
    ref=f.GetReference();cmp=comps[ref];assert f.GetFPIDAsString()==cmp.findtext('footprint'),ref
    f.SetValue(cmp.findtext('value'))
    for p in f.Pads():
        idx=p.GetNumber()
        if not idx:continue
        n,role,kind=pins[ref,idx]
        p.SetNet(net(n));p.SetPinFunction(role);p.SetPinType(kind)
# Local PGND thermal field and quiet plane. R529 is the only AGND bond.
for dx in (-1.65,-.55,.55,1.65):
    for dy in (-1.65,-.55,.55,1.65):via('PGND',43+dx,15+dy)
trace('PGND',B,.28,(43.25,19.25),(43.25,17.95))
plane('AGND',A,[(16.5,.7),(60.5,.7),(60.5,6.85),(65.7,6.85),(65.7,27.5),(37.35,27.5),(37.35,18.05),(16.5,18.05)])
# Six existing ceramic paths remain downstream of D503 only.
box('HV_LOCAL',F,7.9,20.9,34.35,22.85)
box('PGND',F,15.0,18.2,34.35,19.95)
for x in (15.05,21.75,22.65,23.55):via('PGND',x,18.06)
for x in [15.12,21.7,22.65,23.6,24.55]:via('HV_LOCAL',x,20.91)
for x in [8.96,14.04,27.5]:trace('HV_LOCAL',F,1.85,(x,24.35),(x,21.65))
# Rear terminations, paired per coil. Vias beyond solder mask openings.
box('PGND',F,53.62,1,60.26,9.85)
for x in [54.5,55.5,56.5,57.5,58.5]:via('PGND',59.75,x-51.25,.68)
for x in [17.1,18.3,19.5,20.7,21.6]:via('PGND',x,.91,.65)
b.FindFootprintByReference('J552').Reference().SetVisible(False)
for x,sw,ln in [(18.4,'SW1','L1_IN'),(63,'SW2','L2_IN')]:
    box(sw,B,x-2.72,17.27,x+2.72,26.74 if sw=='SW1' else 24.75)
    box(ln,B,x-2.72,9.25,x+2.72,16.75)
    for j in range(5):
        via(sw,[16.18,17.1,17.95,19.3,20.3][j],25.45,.78,.38) if sw=='SW1' else via(sw,59.55,19.4+.91*j,.78,.38)
        via(ln,x+3.45,11.47+j,.78,.38)
    box(ln,B,x+1.5,10.68,x+4,16.1)
box('SW2',B,58.9,18.38,62.5,24.22)
box('L1_IN',F,21.2,10.45,27.16,16.15)
box('L2_IN',F,55.95,11.96,67.24,17.85)
box('L2_IN',F,59.97,10.72,67.24,13.2)
box('L_IN',B,51.55,1.06,58.25,9.5)
for y in [1.52,2.53,3.54,4.55,5.56]:via('L_IN',52.18,y,.72,.32)
plane('L_IN',F,[(31.6,1.06),(52.92,1.06),(52.92,8.67),(47.8,8.67),(47.8,12.12),(51.02,12.12),(51.02,17.85),(47,17.85),(45.14,16.63),(45.14,10.9),(37.85,10.9),(37.85,16.12),(31.6,16.12)])
plane('SW1',P,[(15.6,24.45),(22,24.45),(25.05,27.5),(45,27.5),(45,34.3),(39.5,34.3),(39.5,32.25),(21.3,32.25),(15.6,26.55)])
plane('SW2',P,[(57.78,18.45),(61.55,18.45),(61.55,24.35),(62.2,26.75),(62.2,30.25),(62.2,34.3),(57.78,34.3)])
# D503 guard rail. No intentional capacitance before the diode.
box('LEG_H',S,23.45,22.82,57,35.68)
trace('LEG_H',F,2,(24.96,24.35),(24.96,26.95),(30.04,26.95),(35.6,26.95),(35.6,30))
trace('LEG_H',F,2,(30.04,26.95),(30.04,24.35))
for i in (0,1):
    dx=i*17;sw='SW'+str(i+1)
    box('LEG_H',F,34.02+dx,27.28,39.64+dx,34.8)
    box(sw,F,39.94+dx,29.01,48.38+dx,34.3)
    box(sw,F,42.36+dx,26.94,48.38+dx,38.97)
    box('PGND',F,48.69+dx,29.02,50.61+dx,36.95)
    box('PGND',F,47.0+dx,35.1,50.61+dx,39)
    for x in [35,36,37,38,39]:
        for y in [33.0,34.05]:via('LEG_H',x+dx,y,.78,.38)
    for y in [29.4,30.4,31.4,32.4,33.4]:
        via(sw,42.0+dx,y,.78,.38)
        via('PGND',50.45+dx if not i else 67.02, y if not i else 32.8+.80*(y-29.4),.75,.35)
    for j in [0,1]:
        q='Q'+str(503+i*100-j);gate='R'+str(513+i*100-j);pull='R'+str(515+i*100-j)
        n=name(pad(q,4));ret=name(pad(q,1))
        trace(n,F,.46,pin(gate,2),pin(q,4))
        x,y=pin(gate,2);u,v=pin(pull,1)
        trace(n,F,.42,(x,y),(u-abs(y-v) if not j else u+abs(y-v),y),(u,v))
        x,y=pin(pull,2)
        if not j:trace(ret,F,.36,(x,y),(x+.97,y),(x+1.27,y+.30),(x+1.27,27.65))
        else:
            trace(ret,F,.32,(x,y),(x-1.12,y),(x-1.12,27.07));via(ret,x-1.12,27.07)
# Signal routing, fixed gate loops, terminal escapes.
exec((HERE/'paths_dp.py').read_text())
def save():
    b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(fb),b)
save()
