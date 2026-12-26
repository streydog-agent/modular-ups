"""Inspect KiCad's saved copper, including filled pours. No refilling or DRC changes."""
import csv, json, os
from pathlib import Path
import pcbnew as p
import sys
D=Path(__file__).resolve().parent
os.chdir(D)
sys.path.insert(0,str(D.parent/"control"))
import extension
rear=extension.components()
current_roles=dict(
    U531='Programmed battery trip', U8211='Boost peak and battery post trip',
    U618='Boost current buffer, gain 1.18', R8222='Gain lower arm', R8420='Gain feedback',
    TP1216='Battery trip output', R535='Branch crest setting', R546='Branch RMS setting',
    R541='Pack filter resistor', C537='Pack filter capacitor',
    U8401='Battery post current, 100 mV/A', U8402='Pack threshold modulator',
    U8403='Average boost trip', C8400='Post differential filtering',
    C8401='U8401 bypass', C8402='U8402 bypass', C8403='U8403 bypass',
    R8401='Post Kelvin positive', R8402='Post Kelvin negative', R8403='Pack PWM pulldown',
    R8404='Post filter', C8404='Post filter', R8405='Post current setting', R8406='Post divider',
    R8407='Boost filter', C8407='Boost filter', R8408='Boost average setting', R8409='Boost divider',
    TP8401='Post shunt positive', TP8402='Post shunt negative', TP8403='Battery limit PWM',
    TP8404='Filtered post current', TP8405='Battery threshold readback')
pop={r['Ref']:r for r in csv.DictReader(open('../../l32/electrical/population.csv'))}
old=json.loads(Path('../../boards/review/geometry.json').read_text())
source={r['ref']:b['id'] for b in old if b['id']!='ClockHead' for r in b['parts']}
roles={(b['id'],r['ref']):r['function'] for b in old for r in b['parts']}
drive={t['ref']:t for t in json.loads(Path('../boost/circuit.json').read_text())['parts']}
labels={'Power':('M05 • M11 • M06 • M18','Boost controller and power stage'),
        'Control':('M05 • M06 • M08 • M12 • M13 • M18','Input, bias, protection and phase'),
        'Tail':('H04 • M18','Combined end cap')}
def mm(x): return round(p.ToMM(x),5)
def inspect(path):
    name=path.stem
    sheet,title=labels[name]
    b=p.LoadBoard(str(path.resolve()))
    bb=b.GetBoardEdgesBoundingBox()
    x0,y0=round(mm(bb.GetLeft())),round(mm(bb.GetTop()))
    def point(q):return [round(mm(q.x)-x0,5),round(mm(q.y)-y0,5)]
    layers=[p.F_Cu]+[getattr(p,'In%d_Cu'%j) for j in range(1,b.GetCopperLayerCount()-1)]+[p.B_Cu]
    assert b.GetCopperLayerCount()==len(layers)
    pts=[];tr=[];zones=[];vias=[];pads=[]
    for t in b.GetTracks():
        if t.GetClass()=='PCB_VIA':
            vias.append([t.GetNetname(),*point(t.GetPosition()),mm(t.GetWidth(p.F_Cu)),mm(t.GetDrill())])
        else:
            assert t.GetClass()=='PCB_TRACK'
            tr.append([b.GetLayerName(t.GetLayer()),t.GetNetname(),*point(t.GetStart()),*point(t.GetEnd()),mm(t.GetWidth())])
    for z in b.Zones():
        if z.GetIsRuleArea(): continue
        for layer in layers:
            if not z.IsOnLayer(layer): continue
            shape=z.GetFilledPolysList(layer)
            for k in range(shape.OutlineCount()):
                lines=[shape.COutline(k)]+[shape.CHole(k,h) for h in range(shape.HoleCount(k))]
                zones.append([b.GetLayerName(layer),z.GetNetname(),[[point(line.CPoint(i)) for i in range(line.PointCount())] for line in lines]])
    for f in sorted(b.GetFootprints(),key=lambda f:f.GetReference()):
        ref=f.GetReference()
        bounds=f.GetBoundingBox(False,False)
        nets=[]
        for pad in f.Pads():
            if pad.GetNumber():nets.append([pad.GetNumber(),pad.GetNetname()])
            if not pad.GetNumber() and not pad.GetDrillSize().x: continue
            size=pad.GetSize()
            radius=(min(mm(size.x),mm(size.y))/2 if pad.GetShape() in (p.PAD_SHAPE_CIRCLE,p.PAD_SHAPE_OVAL)
                else mm(pad.GetRoundRectCornerRadius()) if pad.GetShape()==p.PAD_SHAPE_ROUNDRECT else 0)
            pads.append([ref,pad.GetNumber(),pad.GetNetname(),*point(pad.GetPosition()),mm(size.x),mm(size.y),radius,
                pad.GetOrientationDegrees(),mm(pad.GetDrillSize().x),[b.GetLayerName(i) for i in layers if pad.IsOnLayer(i)]])
        oldcard=source.get(ref,'new')
        if ref=='TP1351':oldcard='Interlock'
        if ref=='TP1805':oldcard='ClockTap'
        role={'TP1351':'PWM request','TP1805':'Local clock RX'}.get(ref) or roles.get((oldcard,ref)) or {'Q502':'Low-side MOSFET','Q503':'High-side MOSFET','D503':'Guard diode','D504':'OR diode','D502':'Switch clamp','R501':'Current sense'}.get(ref)
        role=role or dict(U631='Clock proof latch',U632='Qualification gates',U633='Clear inverter',U634='Trip OR',U505='Branch current amplifier',U530='Peak trip',U532='2.5 V reference',U533='Bias buffer',U534='Trip latch',U535='RMS converter',U536='RMS trip',U537='Trip OR',U538='Trip NOR',U539='Reverse trip',Q561='Isolation FET',Q562='Isolation FET',D501='Freewheel diode').get(ref)
        if not role:
            role={'TP':'Probe point','J':'External interface','H':'Mount','C':'Local capacitor','U':'Active device','R':'Resistor','D':'Diode','Q':'Transistor'}.get(ref.rstrip('0123456789'),'Component')
        if name=='Power':
            role={'C502':'820 µF 80 V APL90 polymer reservoir','J551':'L501 switch end','J552':'Inductor return','J553':'To R502 force input','J554':'Output return',
                  'R512':'Q502 gate series','R513':'Q503 gate series','R514':'Q502 gate pulldown','R515':'Q503 gate pulldown',
                  **{'C'+str(i):'HV ceramic bypass' for i in range(504,510)}}.get(ref,role)
        if name=='Power' and ref in drive:
            role=drive[ref]['function'];oldcard='M11 integration'
        if name=="Control" and ref in rear:
            role=rear[ref]["function"];oldcard=rear[ref]["group"]
        if name=='Control' and ref in current_roles:
            role=current_roles[ref]
            if oldcard=='new': oldcard='Control C'
        info=pop.get(ref,{})
        if info and info['Sheet'] not in sheet:info={}
        pts.append(dict(ref=ref,dnp=bool(f.IsDNP()),prior=oldcard,value=f.GetValue(),function=role,package=str(f.GetFPID().GetLibItemName()),
            origin=point(f.GetPosition()),angle=f.GetOrientationDegrees(),face=b.GetLayerName(f.GetLayer()),
            box=[*point(bounds.GetCenter()),mm(bounds.GetWidth()),mm(bounds.GetHeight())],
            crossref=info.get('Sheet','local'),baseline=info.get('Value',''),
            pnames=drive[ref]['names'] if name=='Power' and ref=='U501' else rear[ref]['names'] if name=='Control' and ref in rear else [pad.GetPinFunction() for pad in sorted((pad for pad in f.Pads() if pad.GetNumber().isdigit()),key=lambda pad:int(pad.GetNumber()))] if ref in current_roles else [],pins=sorted(nets,key=lambda k:int(k[0]) if k[0].isdigit() else 0)))
    poly=p.SHAPE_POLY_SET()
    assert b.GetBoardPolygonOutlines(poly) and poly.OutlineCount()==1 and poly.HoleCount(0)==0
    line=poly.COutline(0)
    outline=[point(line.CPoint(i)) for i in range(line.PointCount())]
    return dict(outline=outline,id=name,sheet=sheet,title=title,path=str(path),w=max(pt[0] for pt in outline),h=max(pt[1] for pt in outline),
                layers=[b.GetLayerName(i) for i in layers],parts=pts,pads=sorted(pads),tracks=sorted(tr),zones=sorted(zones),vias=sorted(vias))
boards=[inspect(Path(q)) for q in ('../power/Power.kicad_pcb','../limits/Control/Control.kicad_pcb','../tail/Tail.kicad_pcb')]
Path('geometry.json').write_text(json.dumps(boards,separators=(',',':')))
with open('Index.csv','w') as f:
    wr=csv.writer(f,lineterminator='\n')
    wr.writerow('board,reference,prior_card,value,role,package,side,anchor_x_mm,anchor_y_mm,angle_deg,reference_in_L32,L32_value,pins,dnp,release'.split(','))
    for b in boards:
        for r in b['parts']:
            wr.writerow([b['id'],r['ref'],r['prior'],r['value'],r['function'],r['package'],r['face'],*r['origin'],r['angle'],r['crossref'],r['baseline'],
                         ' '.join(pin+'='+net for pin,net in r['pins']),int(r['dnp']),'HOLD'])
        print(b['id'],b['w'],b['h'],len(b['parts']),len(b['tracks']),len(b['vias']))
