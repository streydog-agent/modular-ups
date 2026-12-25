#!/usr/bin/python3
"""Rebuild either M12 or M13 review coupon from integrated L3.2 electrical data in this tree."""
from collections import defaultdict
from pathlib import Path
import csv, uuid, subprocess, tempfile, os, json
import pcbnew as k
import argparse
parser=argparse.ArgumentParser()
parser.add_argument("--interlock",action="store_true",help="Build M13 instead of M12")
interlock=parser.parse_args().interlock if __name__=="__main__" else False
project_name='Interlock' if interlock else 'guard'
w,h=(18,40) if interlock else (29,70)

root = Path(__file__).resolve().parent
os.chdir(root)
source = root.parent.parent/'l32/electrical'
def page(name):
    with (source/name).open() as stream:
        return [row for row in csv.DictReader(stream) if row['Sheet']==('M13' if interlock else 'M12')
            and row['Ref'] not in ('U630','TP630','U635','U636')]
values={r['Ref']:r['Value'] for r in page('population.csv')}
pins=defaultdict(dict)
for row in page('intended_nets.csv'):
    pins[row['Ref']][row['Pin']]=(row['Function'],row['Net'])
if not interlock:assert len(values)==47 and sum(map(len,pins.values()))==163
if not interlock:assert pins['U534']['3']==('CLK1','BR_CLEAR')

def uid(name):return str(uuid.uuid5(uuid.NAMESPACE_URL,('modular-ups/M13/' if interlock else 'modular-ups/M12/')+name))
sheet=uid('sheet')
# mm from NW on F.Cu. Orientation per KiCad. THT fixture pads have no header.
place={
    'R530':(9.0,5.15,-90),'R531':(6.6,5.15,-90),'C530':(7.8,7.77,180),
    'U505':(7.8,10.83,0),'C531':(11.65,11.13,0),
    'U532':(20,7.35,0),'C532':(14.5,6.7,180),
    'R532':(25.65,8.0,0),'C533':(25.65,11.4,180),
    'U533':(7.8,16.8,0),'C534':(11.65,15.85,0),
    'R533':(3.95,17.75,0),'R534':(3.95,19.8,180),
    'R539':(2.4,5.5,-90),'R540':(2.4,9.8,-90),
    'R544':(15,16.75,0),'R545':(15,18.8,180),
    'U535':(20,17.6,0),'C540':(24.85,17.3,0),'C539':(25.25,19.65,0),
    'R541':(3.95,25.35,0),'C537':(3.95,28.75,180),
    'U531':(7.8,27.8,0),'C538':(11.65,26.85,0),
    'R542':(11.65,29.1,180),'R543':(11.65,31.15,0),
    'U536':(20,27.8,0),'C541':(23.85,26.85,0),
    'R546':(23.85,29.1,180),'R547':(23.85,31.15,0),
    'U530':(7.8,38,0),'C535':(11.65,37.05,0),
    'R535':(11.65,39.3,180),'R536':(11.65,41.35,0),
    'R550':(3.95,39.3,0),
    'U539':(20,38,0),'C536':(23.85,37.05,0),
    'R537':(16.15,39.3,0),'R538':(16.15,41.35,180),
    'U537':(7.8,48,0),'C542':(13.5,46.05,0),
    'U538':(20,52,0),'C543':(25.65,50.05,0),
    'R548':(13.25,50.65,180),'R549':(13.5,48.3,0),
    'U534':(7.8,59,0),'C544':(13.5,57.05,0)
}
# The V5 end of the lower fixture row connects to the right-hand In2 spine.
sockets=[
    ('OUT_K',4,2.15,'V'),('OUT_KN',6.54,2.15,'-'),('OUT_KP',9.08,2.15,'+'),
    ('BRANCH_TRIP',11.96,67,'T'),('BR_CLEAR',14.5,67,'C'),('PGND',17.04,67,'G'),
    ('POWER_OK',19.58,67,'K'),('V3V3',22.12,67,'3'),('PGND',24.66,67,'G'),('V5',27.2,67,'5'),
]
probes=[
    ('BR_I',12.7,13.05,'I'),('BR_REF',17.25,12.25,'REF'),('BR_BIAS',8,20.55,'BIAS'),
    ('PGND',11.8,20.55,'G'),('BR_RMS',20,22.1,'RMS'),
    ('BR_POWER',4,31.75,'W'),('BR_HOT',16.2,31.75,'H'),
    ('BR_PEAK',4,42.35,'P'),('BR_REVERSE',20,42.35,'R'),
    ('BR_SET',12.35,53.95,'SET'),('BR_PRE_N',16.25,57.8,'PRE'),('BR_LATCH',4.7,63.8,'Q'),
    ('PGND',20,57.8,'G'),
]
if interlock:
    place={
        'U631':(6.25,9,0),'C631':(12,7.05,0),'R631':(12,9.45,0),
        'U632':(6.25,17.5,0),'C632':(12,15.55,0),
        'U633':(6.25,24.8,0),'C633':(10.1,23.85,0),'R633':(10.1,26,0),
        'U634':(6.25,32.5,0),'C634':(12,30.55,0),'R634':(12,32.95,0),
    }
    sockets=[]
    for y,names,labels in [
        (2.15,'PWM_REQ BR_CLEAR POWER_OK HARD_OK CLK_OK V3V3','R C P H K 3'),
        (37.85,'PGND CLK_BAD FAST_TRIP BRANCH_TRIP INPUT_LOSS FAST_PLUS','G B F T I +')]:
        for i,(net,mark) in enumerate(zip(names.split(),labels.split())):
            sockets.append((net,round(2.65+i*2.54,2),y,mark))
    probes=[('CLK_HELD',15.65,9.5,'Q'),('CK_LOST',15.65,18.5,'L'),
            ('CK_READY',15.65,14.3,'D'),('HELD_CLR_N',15.65,5.3,'N'),('PGND',15.65,27,'G')]
for n,(net,x,y,_) in enumerate(sockets+probes,1):
    ref='TP'+str((1300 if interlock else 1200)+n);values[ref]=net;pins[ref]['1']=('1',net);place[ref]=(x,y,0)
assert set(place)==set(values)==set(pins)
def footprint(ref):
    if ref.startswith('TP'):
        return 'TestPoint:'+('TestPoint_THTPad_D1.5mm_Drill0.7mm' if int(ref[2:])<=(1312 if interlock else 1210) else 'TestPoint_Pad_D1.0mm')
    if ref=='U532':return 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm'
    if ref=='U535':return 'Package_SO:MSOP-8_3x3mm_P0.65mm'
    if ref in ['U534','U537','U538','U631','U632','U634']:return 'Package_SO:TSSOP-14_4.4x5mm_P0.65mm'
    if ref=="U505":return "Package_TO_SOT_SMD:Texas_DDF0008A_SOT-8_1.6x2.9mm_P0.65mm"
    if ref.startswith("U"):return "Package_TO_SOT_SMD:SOT-23-5"
    lib='Resistor_SMD:R_' if ref[0]=='R' else 'Capacitor_SMD:C_'
    if ref=='C533':return lib+'1206_3216Metric'
    if ref in ['R539','R540','C530','C539','C532','C537']:return lib+'0805_2012Metric'
    return lib+'0603_1608Metric'

def kind(ref,pin):
    name,net=pins[ref][pin]
    if ref.startswith('TP13') and int(ref[2:])<=1312:
        if net in ['PGND','V3V3']:return 'power_out'
        return 'input' if net=='FAST_PLUS' else 'output'
    if ref in ['TP1206' ,'TP1208','TP1210']:return 'power_out'
    if ref in ['TP1205','TP1207']:return 'output'
    if ref=='TP1204':return 'input'
    if ref[0]!='U':return 'passive'
    if name in ['GND','VS','V+','V-','VIN','VCC','OUT_RTN']:return 'power_in'
    if name in ['Y','OUT','VOUT','Y1','Y2','Y3','Y4','Q1','Q1_N','Q2','Q2_N','TEMP']:return 'output'
    if name in ['RSV','NR','NC','DNC']:return 'passive'
    return 'input'

def project():
    data=json.loads(Path('/usr/share/kicad/template/kicad.kicad_pro').read_text())
    data['meta']['filename']=(project_name+'.kicad_pro')
    data['board']['design_settings']['rules']={
        'min_clearance':0.15,'min_track_width':0.15,'min_via_diameter':0.6,
        'min_via_annular_width':0.14,'min_through_hole_diameter':0.3,
        'min_copper_edge_clearance':0.5,'min_hole_clearance':0.2,'min_hole_to_hole':0.25}
    data['net_settings']['classes']=[dict(name='Default',clearance=.15,track_width=.16,via_diameter=.6,via_drill=.3)]
    Path((project_name+'.kicad_pro')).write_text(json.dumps(data,indent=2)+'\n')
    if interlock:return
    libs=sorted(set(footprint(r).split(':')[0] for r in place))
    fp_lines=['  (lib (name "'+lib+'")(type "KiCad")(uri "${KICAD9_FOOTPRINT_DIR}/'+lib+'.pretty")(options "")(descr ""))' for lib in libs]
    Path('fp-lib-table').write_text('(fp_lib_table\n  (version 7)\n'+'\n'.join(fp_lines)+'\n)\n')

def mm(x):return int(round(x*1e6))
def point(x,y):return k.VECTOR2I(mm(100+x),mm(50+y))
def size(x,y):return k.VECTOR2I(mm(x),mm(y))

def board():
    k.KIID.SeedGenerator(1300 if interlock else 1200)
    stage=tempfile.TemporaryDirectory()
    staging=Path(stage.name)
    (staging/(project_name+'.kicad_pro')).write_bytes(Path((project_name+'.kicad_pro')).read_bytes())
    b=k.NewBoard(str(staging/(project_name+'.kicad_pcb')))
    b.SetCopperLayerCount(4)
    labs=sorted({n for ps in pins.values() for fn,n in ps.values()}-{'NC'})
    nets={n:k.NETINFO_ITEM(b,n) for n in labs}
    for info in nets.values():b.Add(info)
    corners=[(0,0),(w,0),(w,h),(0,h),(0,0)]
    for a,z in zip(corners,corners[1:]):
        edge=k.PCB_SHAPE(b);edge.SetShape(k.SHAPE_T_SEGMENT);edge.SetStart(point(*a));edge.SetEnd(point(*z))
        edge.SetWidth(mm(.05));edge.SetLayer(k.Edge_Cuts);b.Add(edge)
    def silk(x,y,t,h=.85,back=False):
        label=k.PCB_TEXT(b);label.SetPosition(point(x,y));label.SetText(t)
        label.SetTextSize(size(h*.9,h));label.SetTextThickness(mm(.13))
        label.SetLayer(k.B_SilkS if back else k.F_SilkS);label.SetMirrored(back);b.Add(label)
    if interlock:
        silk(14.7,23,'M13',1)
        silk(9,9,'M13   /   REV A',1.1,True)
        silk(9,17,'INTERLOCK',1.25,True)
        silk(9,21,'REVIEW ONLY',1.05,True)
        silk(9,25,'NO POWER',1.05,True)
        for i,(net,x,y,name) in enumerate(sockets+probes,1):
            silk(x,.55 if i<=6 else 39.45 if i<=12 else y+1.65,name,.8)
    else:
        silk(20,1.65,'M12    /    GUARD    A',1.05)
        silk(22,61.5,'HOLD',1.7)
        silk(22,63.7,'NO POWER',.95)
        silk(5.3,67,'M12',1.5)
        for x,y,t in [(14.5,7.5,'KELVIN     +     -     V'),(14.5,29,'BRANCH GUARD'),(14.5,33,'M12    /    L3.2'),(14.5,39,'UNPOWERED REVIEW'),(14.5,62,'5   G   3   K   G   C   T')]:
            silk(x,y,t,1.15,True)
        for i,(net,x,y,name) in enumerate(sockets+probes,1):
            if i<=3:silk(x,.55,name,.80)
            elif i<=10:silk(x,68.85,name,.85)
            else:silk(x,y+1.65,name,.80)
    jobs=[];groups=defaultdict(list);rows=[]
    for ref,(x,y,angle) in place.items():
        lib,key=footprint(ref).split(':')
        f=k.FootprintLoad('/usr/share/kicad/footprints/'+lib+'.pretty',key)
        assert f is not None,ref
        lid=k.LIB_ID();lid.SetLibNickname(k.UTF8(lib));lid.SetLibItemName(k.UTF8(key));f.SetFPID(lid)
        f.SetPath(k.KIID_PATH('/'+sheet+'/'+uid(ref)))
        f.SetReference(ref);f.SetValue(values[ref]);f.SetPosition(point(x,y));f.SetOrientationDegrees(angle)
        f.Reference().SetVisible(ref.startswith('U'));f.Value().SetVisible(False)
        if ref.startswith('U'):
            f.Reference().SetTextSize(size(.74,.8));f.Reference().SetTextThickness(mm(.13))
            offset={'U532':3.65,'U535':2.9,'U505':-2.3,'U533':2.45,'U537':3.55,'U538':3.55,'U534':3.55,'U631':3.55,'U632':3.55,'U634':3.55}.get(ref,2.55)
            f.Reference().SetPosition(point(x,y-offset))
        assert len(f.Pads())==len(pins[ref])
        for pad in f.Pads():
            num=pad.GetNumber();name,net=pins[ref][num];idx=ref+'.'+num
            pad.SetPinType(kind(ref,num)+('+no_connect' if net=='NC' else ''))
            pad.SetPinFunction(name)
            if net=="NC":
                isolated=f"unconnected-({ref}-{name}-Pad{num})"
                nets[isolated]=k.NETINFO_ITEM(b,isolated);b.Add(nets[isolated]);pad.SetNet(nets[isolated])
            if net!='NC':
                pad.SetNet(nets[net]);groups[net].append(idx)
            box=pad.GetBoundingBox()
            u=pad.GetPosition().x/1e6-100;v=pad.GetPosition().y/1e6-50
            jobs.append(f'pad {net} {idx} {u:.5f} {v:.5f} {box.GetWidth()/1e6:.5f} {box.GetHeight()/1e6:.5f} {3 if pad.GetDrillSize().x else 1}')
        b.Add(f)
        box=f.GetBoundingBox(False,False)
        rows.append([ref,values[ref],footprint(ref),x,y,angle,round(box.GetWidth()/1e6,3),round(box.GetHeight()/1e6,3),0 if ref.startswith('TP') else 2.0])
    with open('Interlock_placement.csv' if interlock else 'placement.csv','w') as out:
        writer=csv.writer(out,lineterminator='\n')
        writer.writerow('Ref Value Footprint u_mm v_mm rotation_deg width_mm depth_mm allowance_mm'.split())
        writer.writerows(rows)
    planes=[
        (k.In1_Cu,'PGND',[(0,0),(29,0),(29,70),(0,70)]),
        (k.In2_Cu,'V5',[(0,0),(29,0),(29,70),(26.55,70),(26.55,21.5),(0,21.5)]),
        (k.In2_Cu,'V3V3',[(0,22),(26.05,22),(26.05,70),(0,70)])]
    if interlock:planes=[(k.In1_Cu,'PGND',corners[:-1]),(k.In2_Cu,'V3V3',corners[:-1])]
    for layer,net,poly in planes:
        z=k.ZONE(b);z.SetLayer(layer);z.SetNet(nets[net]);z.SetLocalClearance(mm(.2));z.SetMinThickness(mm(.2))
        z.SetZoneName(net);z.SetPadConnection(k.ZONE_CONNECTION_FULL)
        z.Outline().NewOutline()
        for x,y in poly:z.Outline().Append(point(x,y))
        b.Add(z)
    # Route each bypass directly from IC pad, reach its plane from the capacitor.
    direct={'505.6':531,'532.2':532,'533.5':534,'535.7':540,'531.5':538,'536.5':541,'530.5':535,'539.5':536,'537.14':542,'538.14':543,'534.14':544}
    if interlock:direct={'631.14':631,'632.14':632,'633.5':633,'634.14':634}
    def signal(n):
        for pin in groups.pop(n):jobs.append(f'T {n} {pin} -')
    first='TRIP_BASE TRIP_PRE' if interlock else 'OUT_KP OUT_KN BR_IN_P BR_IN_N OUT_K BR_TAP_MID BR_I BR_RAIL_BAD BR_PRE_N POWER_OK BR_SET'
    for n in first.split():signal(n)
    for a,cap in direct.items():
        n=pins['C'+str(cap)]['1'][1]
        jobs.append(f'D {n} U{a} C{cap}.1');groups[n].remove('U'+a)
    for n in ['PGND','V5','V3V3']:
        if n not in groups:continue
        for pin in groups.pop(n):
            if not pin.startswith('TP') or int(pin[2:6])>(1312 if interlock else 1210):jobs.append(f'P {n} {pin} -')
    for n in 'BR_B_DIV BR_ESR BR_RMS_IN BR_RMS BR_FAST_IN BR_PK_REF BR_REV_REF BR_PWR_REF BR_RMS_REF BR_VI_LP BR_BIAS BR_REF'.split():
        if n in groups:signal(n)
    if interlock:
        for n in 'PWM_REQ CLK_HELD POWER_OK CK_READY HELD_CLR_N CK_LOST'.split():signal(n)
    for n in list(groups):signal(n)
    with tempfile.TemporaryDirectory() as tmp:
        exe=tmp+'/route'
        subprocess.run(['g++','-O3','-std=c++17','route.cpp','-o',exe],check=True)
        routes=subprocess.run([exe,project_name],input='\n'.join(jobs),capture_output=True,text=True)
        if routes.returncode:print(routes.stderr);routes.check_returncode()
        for line in routes.stdout.splitlines():
            n,layer,x,y,other,X,Y=line.split()
            a=point(int(x)/10,int(y)/10);c=point(int(X)/10,int(Y)/10)
            if layer!=other:
                obj=k.PCB_VIA(b);obj.SetPosition(a);obj.SetWidth(k.F_Cu,mm(.60));obj.SetDrill(mm(.30));obj.SetViaType(k.VIATYPE_THROUGH)
            else:
                obj=k.PCB_TRACK(b);obj.SetStart(a);obj.SetEnd(c);obj.SetWidth(mm(.16));obj.SetLayer(k.F_Cu if layer=='0' else k.B_Cu)
            obj.SetNet(nets[n]);b.Add(obj)
    b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones())
    k.SaveBoard(str(staging/(project_name+'.kicad_pcb')),b)
    for suffix in ["pro","pcb"]:
        filename=project_name+".kicad_"+suffix
        (root/filename).write_bytes((staging/filename).read_bytes())
if __name__=='__main__':
    import schematic
    schematic.write(values,pins,kind,uid,footprint,sheet,interlock)
    project(); board()
