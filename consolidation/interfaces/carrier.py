#!/usr/bin/python3
"""Inhibited quarter-brick carrier I1. Only the four rear lands carry force."""
from capture import *
C=D/'Carrier'
L=C/'Carrier.pretty'
coords=[(-25.4,-7.62),(-25.4,0),(-25.4,7.62),(25.4,7.62),
        (25.4,3.81),(25.4,0),(25.4,-3.81),(25.4,-7.62)]
places={'U2501':(30,21,'Quarter'),'J9001':(11,6,'Wire'),'J9002':(17,6,'Wire'),
        'J9003':(43,6,'Wire'),'J9004':(49,6,'Wire'),'R2504':(9.5,21,'Open')}
def libraries():
    L.mkdir(exist_ok=True)
    (C/'fp-lib-table').write_text('(fp_lib_table(version 7)(lib(name "Carrier")(type "KiCad")(uri "${KIPRJMOD}/Carrier.pretty")(options "")(descr "Quarter brick I1")))\n')
    for name in ['Quarter','Wire','Open']:
        out=f'(footprint "{name}"(version 20241229)(generator "pcbnew")(layer "F.Cu")\n'
        out+='(property "Reference" "REF**" (at 0 0)(layer "F.SilkS")(hide yes)(effects(font(size 1 1)(thickness 0.15))))\n'
        out+='(property "Value" "'+name+'" (at 0 0)(layer "F.Fab")(hide yes)(effects(font(size 1 1)(thickness 0.15))))\n'
        if name=='Quarter':
            out+='(attr through_hole)\n'
            for i,(x,y) in enumerate(coords,1):
                d,h=(3.2,1.85) if i in [4,8] else (2.45,1.25)
                out+=f'(pad "{i}" thru_hole {"rect" if i==1 else "circle"} (at {x} {y})(size {d} {d})(drill {h})(layers "*.Cu" "*.Mask"))\n'
            out+='(fp_rect(start -29.145 -18.605)(end 29.145 18.605)(stroke(width 0.12)(type default))(fill none)(layer "F.Fab"))\n'
            out+='(model "${KIPRJMOD}/Quarter.step"(offset(xyz 0 0 0))(scale(xyz 1 1 1))(rotate(xyz 0 0 0)))\n'
        elif name=='Wire':
            out+='(attr smd exclude_from_pos_files exclude_from_bom)\n(pad "1" smd rect (at 0 0)(size 3.2 6)(layers "F.Cu" "F.Mask"))\n'
        else:
            out+='(attr smd)\n'
            for i,x in enumerate([-1,1],1):
                out+=f'(pad "{i}" smd rect(at {x} 0)(size 1.15 1.35)(layers "F.Cu" "F.Mask"))\n'
        (L/(name+'.kicad_mod')).write_text(out+')\n')
def layout():
    import pcbnew as k
    system();os.chdir(C)
    with tempfile.TemporaryDirectory() as t:
        out=Path(t)/'nodes.xml'
        run('kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(out),'Carrier.kicad_sch')
        nodes={(p.get('ref'),p.get('pin')):(n.get('name'),p.get('pinfunction'),p.get('pintype')) for n in ET.parse(out).findall('./nets/net') for p in n.findall('node')}
    b=k.BOARD();b.SetCopperLayerCount(2);nets={}
    t=b.GetTitleBlock();t.SetTitle('S05 / I1 HOLD');t.SetRevision('I1');t.SetComment(0,'OFFLINE ONLY');b.SetTitleBlock(t)
    def xy(x,y):return k.VECTOR2I(k.FromMM(x+100),k.FromMM(y+50))
    for n in sorted({q[0] for q in nodes.values()}):
        net=k.NETINFO_ITEM(b,n);b.Add(net);nets[n]=net
    corners=[(0,0),(60,0),(60,42),(0,42),(0,0)]
    for p,q in zip(corners,corners[1:]):
        edge=k.PCB_SHAPE(b);edge.SetShape(k.SHAPE_T_SEGMENT);edge.SetLayer(k.Edge_Cuts);edge.SetWidth(k.FromMM(.05))
        edge.SetStart(xy(*p));edge.SetEnd(xy(*q));b.Add(edge)
    def label(x,y,s):
        t=k.PCB_TEXT(b);t.SetLayer(k.B_SilkS);t.SetPosition(xy(x,y));t.SetText(s);t.SetMirrored(True)
        t.SetTextSize(k.VECTOR2I(k.FromMM(.93),k.FromMM(.93)));t.SetTextThickness(k.FromMM(.15));b.Add(t)
    pads=[]
    for r,(x,y,name) in places.items():
        fp=k.FootprintLoad(str(L),name);fp.SetFPIDAsString('Carrier:'+name);fp.SetReference(r);fp.SetValue(P[r]['value'])
        fp.SetSheetfile('Carrier.kicad_sch');fp.SetSheetname('');fp.SetPosition(xy(x,y))
        b.Add(fp)
        if name!='Quarter':fp.Flip(xy(x,y),k.FLIP_DIRECTION_TOP_BOTTOM)
        fp.SetExcludedFromBOM(name=='Wire');fp.SetDNP(name=='Open')
        kp=k.KIID_PATH();kp.push_back(k.KIID(uid('Carrier'+r)));fp.SetPath(kp)
        fp.Reference().SetVisible(False);fp.Value().SetVisible(False)
        for pad in fp.Pads():
            i=pad.GetNumber();net,fn,pt=nodes[r,i]
            pad.SetPinFunction(fn);pad.SetPinType(pt);pad.SetNet(nets[net])
            u,v=k.ToMM(pad.GetPosition())
            pads.append([r,i,net,round(u-100,4),round(v-50,4),k.ToMM(pad.GetDrillSize().x),'PTH' if name=='Quarter' else 'B.Cu'])
    routes=[]
    def route(n,w,pts):
        length=0
        for a,z in zip(pts,pts[1:]):
            p=k.PCB_TRACK(b);p.SetNet(nets['/'+n]);p.SetWidth(k.FromMM(w));p.SetStart(xy(*a));p.SetEnd(xy(*z));p.SetLayer(k.B_Cu);b.Add(p)
            length+=k.ToMM(p.GetLength())
        routes.append([n,w,round(length,4)])
    route('RUN_IN',2.0,[(4.6,13.38),(11,6.98),(11,6)])
    route('EN_Q_N',.35,[(4.6,21),(8.5,21)])
    route('BUS_RET',.35,[(10.5,21),(10.5,28.62)])
    route('BUS_RET',2.0,[(4.6,28.62),(10.5,28.62),(11,28.62),(17,22.62),(17,6)])
    route('AUX_R',.6,[(55.4,24.81),(55.4,28.62)])
    route('AUX_R',3.0,[(55.4,28.62),(49,28.62),(43,22.62),(43,6)])
    route('RUN12',.6,[(55.4,17.19),(55.4,13.38)])
    route('RUN12',3.0,[(55.4,13.38),(49,6.98),(49,6)])
    for x,txt in [(11,'48+'),(17,'48-'),(43,'12-'),(49,'12+')]:label(x,1.65,txt)
    label(30,32,'S05   /   I1   /   HOLD');label(30,35,'R2504   OPEN');label(30,38,'NO POWER')
    label(9.5,18,'R2504')
    # 12 mm copper exclusion, all layers. Mount only via insulated back carrier.
    for layer in [k.F_Cu,k.B_Cu]:
        z=k.ZONE(b);z.SetIsRuleArea(True);z.SetLayer(layer);z.SetDoNotAllowFootprints(False);z.SetZoneName('Isolation lane')
        z.SetDoNotAllowTracks(True);z.SetDoNotAllowPads(True);z.SetDoNotAllowVias(True);z.SetDoNotAllowCopperPour(True)
        z.Outline().NewOutline()
        for xx,yy in [(24,0),(36,0),(36,42),(24,42)]:
            a=xy(xx,yy);z.Outline().Append(a.x,a.y)
        b.Add(z)
    path=Path('Carrier.kicad_pcb')
    k.SaveBoard(str(path),b)
    stack='(stackup(layer "F.Cu"(type "copper")(thickness 0.07))(layer "dielectric 1"(type "core")(thickness 1.46)(material "FR4")(epsilon_r 4.2)(loss_tangent 0.02))(layer "B.Cu"(type "copper")(thickness 0.07))(dielectric_constraints yes))'
    path.write_text(path.read_text().replace('(setup','(setup'+stack,1))
    write('Carrier/Pads.csv','Ref Pin Net u_mm v_mm Drill_mm Side',pads)
    write('Carrier/Routes.csv','Net Width_mm Length_mm',routes)
    report=C/'audit.json'
    run('kicad-cli','pcb','drc','--all-track-errors','--schematic-parity','--format','json','-o',str(report),str(path))
    data=json.loads(report.read_text());report.unlink()
    checks=[(x,len(data[x])) for x in ['violations','unconnected_items','schematic_parity']]
    for x,n in checks:
        if n:print(x,data[x][:2])
    write('Carrier/Checks.csv','Check Count',checks)
    assert not sum(n for x,n in checks)
    run('kicad-cli','pcb','export','step','--force','--no-dnp','--user-origin','100x50mm','-o','Carrier.step',str(path))
    run('kicad-cli','pcb','export','pdf','--mode-multipage','--common-layers','Edge.Cuts','--layers','F.Cu,B.Cu,B.Mask,B.Silkscreen','-o','Layers',str(path))
if __name__=='__main__':
    import sys
    if 'lib' in sys.argv:libraries()
    else:layout()
