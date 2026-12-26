#!/usr/bin/python3
"""Place local packages, partition the isolated domains and route low-power nets."""
from capture import *
import sys,tempfile,xml.etree.ElementTree as ET
import pcbnew as k

mm=k.FromMM
F=k.F_Cu; BOTTOM=k.B_Cu
layers=[F,k.In2_Cu,k.In3_Cu,BOTTOM]
ALL=[F,k.In1_Cu,k.In2_Cu,k.In3_Cu,k.In4_Cu,BOTTOM]
ORIGIN=(100,50)
def vector(x,y):return k.VECTOR2I(mm(x),mm(y))
def pos(x,y):return vector(x+ORIGIN[0],y+ORIGIN[1])
def coord(xy):return tuple(round(t-z,5) for t,z in zip(k.ToMM(xy),ORIGIN))
def rectangle(zone,x0,y0,x1,y1):
    zone.Outline().NewOutline()
    for x,y in [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]:
        a=pos(x,y);zone.Outline().Append(a.x,a.y)
def trace(b,layer,net,x,y,X,Y,w):
    t=k.PCB_TRACK(b);t.SetStart(pos(x,y));t.SetEnd(pos(X,Y));t.SetLayer(layer);t.SetNet(net);t.SetWidth(mm(w));b.Add(t)
def via(b,net,x,y):
    v=k.PCB_VIA(b);v.SetPosition(pos(x,y));v.SetWidth(F,mm(.45));v.SetDrill(mm(.2));v.SetLayerPair(F,BOTTOM);v.SetNet(net);b.Add(v)
def label(b,x,y,t,side,h=.85):
    p=k.PCB_TEXT(b);p.SetLayer(side);p.SetPosition(pos(x,y));p.SetText(t);p.SetTextSize(vector(h,h));p.SetTextThickness(mm(.13))
    if side==k.B_SilkS:p.SetMirrored(True)
    b.Add(p)
def board(scratch,dry=False):
    sch=name+'.kicad_sch'
    subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(scratch/'net.xml'),sch],check=True)
    root=ET.parse(scratch/'net.xml')
    nodes={(p.get('ref'),p.get('pin')):(n.get('name'),p.get('pinfunction'),p.get('pintype')) for n in root.findall('./nets/net') for p in n.findall('node')}
    b=k.BOARD();b.SetCopperLayerCount(6)
    t=b.GetTitleBlock();t.SetTitle('Supervisor / OFFLINE REVIEW');t.SetRevision('R0');t.SetComment(0,'HOLD / not for fabrication');b.SetTitleBlock(t)
    nets={}
    for n in sorted(set(q[0] for q in nodes.values())):
        net=k.NETINFO_ITEM(b,n);b.Add(net);nets[n]=net
    outline=[(0,0),(60,0),(60,112),(0,112),(0,0)]
    for a,z in zip(outline,outline[1:]):
        l=k.PCB_SHAPE(b);l.SetShape(k.SHAPE_T_SEGMENT);l.SetLayer(k.Edge_Cuts);l.SetWidth(mm(.05));l.SetStart(pos(*a));l.SetEnd(pos(*z));b.Add(l)
    pads=[]
    for p in parts.values():
        fp=k.FootprintLoad(str(ROOT/'Supervisor.pretty'),p.land.split(':')[1])
        fp.SetFPIDAsString(p.land);fp.SetReference(p.ref);fp.SetValue(p.value);fp.SetSheetfile(sch);fp.SetSheetname('')
        fp.SetPosition(pos(p.x,p.y));fp.SetOrientationDegrees(p.rot)
        fp.SetExcludedFromBOM(p.mpn=='PCB feature');fp.SetDNP(p.dnp)
        kp=k.KIID_PATH();kp.push_back(k.KIID(uid(p.ref)));fp.SetPath(kp)
        fp.Reference().SetVisible(False);fp.Value().SetVisible(False)
        b.Add(fp)
        for pad in fp.Pads():
            pn=pad.GetNumber()
            if not pn:continue
            net,f,knd=nodes[p.ref,pn]
            pad.SetPinFunction(f);pad.SetPinType(knd);pad.SetNet(nets[net])
            x,y=coord(pad.GetPosition());w,h=k.ToMM(pad.GetSize())
            if pad.GetOrientationDegrees()%180:w,h=h,w
            pads.append([net,p.ref+'.'+pn,x,y,w,h])
    assert len(nodes)==len(pads)
    for layer in ALL:
        for i,rect in enumerate([(0,11,60,16),(0,80.5,60,85.5),(20,0,22,11),(38,0,40,11)]):
            z=k.ZONE(b);z.SetLayer(layer);z.SetIsRuleArea(True);z.SetZoneName('Isolation gap '+str(i))
            z.SetDoNotAllowTracks(True);z.SetDoNotAllowVias(True);z.SetDoNotAllowPads(True);z.SetDoNotAllowCopperPour(True);z.SetDoNotAllowFootprints(False)
            rectangle(z,*rect);b.Add(z)
    rects=[(.6,16.05,59.4,80.45),(.6,85.55,59.4,111.4),(.6,.6,19.95,10.95),(22.05,.6,37.95,10.95),(40.05,.6,59.4,10.95)]
    for ((power,ret),rect) in zip(DOM.items(),rects):
        for layer,n in [(k.In1_Cu,ret),(k.In4_Cu,power)]:
            z=k.ZONE(b);z.SetLayer(layer);z.SetNet(nets['/'+n]);z.SetZoneName(n)
            z.SetLocalClearance(mm(.16));z.SetMinThickness(mm(.16));z.SetPadConnection(k.ZONE_CONNECTION_FULL)
            rectangle(z,*rect);b.Add(z)
    for y,title in [(13.5,'RUN A       CAN FD       RUN B'),(83,'BUS ISOLATION    /    KEEP CLEAR'),(46,'SUPERVISOR R0    /    HOLD'),(50,'NO POWER     NO ASSEMBLY')]:
        label(b,30,y,title,k.B_SilkS,1.15)
    label(b,30,57.5,'R0  HOLD',k.F_SilkS)
    if not dry:
        with open(scratch/'input','w') as f:
            for (q,r),rect in zip(DOM.items(),rects):print('plane','/'+q,'/'+r,*rect,file=f)
            for row in pads:print('pad',*row,file=f)
        subprocess.run(['g++','-O3','-std=c++17','route.cpp','-o',str(scratch/'route')],check=True)
        with open(scratch/'input') as inp,open(scratch/'paths','w') as out:
            subprocess.run([str(scratch/'route'),'/INV_OK','/SCLK','/ADC_DO','/FEED_REQ','/PULSE_B','/WATCH_B','/WD_B','/PULSE_A','/LIMIT_CMD','/LIMIT_ECHO','/CT_B'],stdin=inp,stdout=out,check=True)
        # Staggered escapes switching back to F.Cu at the same point need
        # no via. Only prune if every incident trace uses the same layer.
        rows=(scratch/'paths').read_text().splitlines()
        incidence={}
        for row in rows:
            n,L,*data=row.split()
            if L!='v':
                for xy in (data[:2],data[2:4]):
                    incidence.setdefault((n,*xy),set()).add(L)
        for row in rows:
            n,L,*data=row.split()
            if L=='v':
                if n not in {'/'+s for pair in DOM.items() for s in pair} and len(incidence[n,*data])==1:continue
                via(b,nets[n],*map(float,data))
            else:trace(b,layers[int(L)],nets[n],*map(float,data))
    path=Path('Supervisor.kicad_pcb');project=Path('Supervisor.kicad_pro');desired=json.loads(project.read_text())
    k.SaveBoard(str(path),b)
    stack='(stackup\n'
    for idx,(layer,t) in enumerate(zip(['F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu'],[.035,.018,.018,.018,.018,.035])):
        if idx:
            d=[.14,.19,.798,.19,.14][idx-1]
            stack+=f'(layer "dielectric {idx}"(type "{"prepreg" if idx%2 else "core"}")(thickness {d})(material "FR4")(epsilon_r 4.2)(loss_tangent 0.02))\n'
        stack+=f'(layer "{layer}"(type "copper")(thickness {t}))\n'
    stack+='(dielectric_constraints yes))'
    path.write_text(path.read_text().replace('(setup','(setup'+stack,1))
    b=k.LoadBoard(str(path))
    if not dry:k.ZONE_FILLER(b).Fill(b.Zones())
    k.SaveBoard(str(path),b)
    current=json.loads(project.read_text());current['board']['design_settings']['rules'].update(desired['board']['design_settings']['rules'])
    current['net_settings']['classes'][0].update(desired['net_settings']['classes'][0])
    project.write_text(json.dumps(current,indent=2)+'\n')
if __name__=='__main__':
    dump();sheet();footprints()
    with tempfile.TemporaryDirectory() as scratch:board(Path(os.environ.get("ROUTE_TMP",scratch)),'--dry' in sys.argv)
