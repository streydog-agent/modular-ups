"""Extract physical solids inputs directly from the saved Control C PCB."""
import csv, json, hashlib
from pathlib import Path
import pcbnew as pcb

D = Path(__file__).resolve().parent
C = D.parent / 'Control'
file = C / 'Control.kicad_pcb'
digest = hashlib.sha256(file.read_bytes()).hexdigest()
board = pcb.LoadBoard(str(file))
mm = lambda value: round(pcb.ToMM(value), 5)
edges = board.GetBoardEdgesBoundingBox()
x0, y0 = round(mm(edges.GetLeft())), round(mm(edges.GetTop()))
def xy(p):
    return [round(mm(p.x)-x0,5),round(mm(p.y)-y0,5)]

placements = {r['Ref']:r for r in csv.DictReader((C/'placement.csv').open())}
parts, pads, dnps = [], [], set()
for f in sorted(board.GetFootprints(),key=lambda fp:fp.GetReference()):
    ref, face = f.GetReference(), board.GetLayerName(f.GetLayer())
    if f.IsDNP():
        dnps.add(ref)
    row, angle = placements[ref], f.GetOrientationDegrees()
    assert xy(f.GetPosition()) == [float(row['u_mm']),float(row['v_mm'])],ref
    assert (angle - float(row['rotation_deg']) - (180 if face=='B.Cu' else 0)) % 360 == 0,ref
    assert row['Value']==f.GetValue(),ref
    bounds = f.GetBoundingBox(False,False)
    pins=[]
    for pad in f.Pads():
        pin,net = pad.GetNumber(), pad.GetNetname()
        if pin:
            pins.append([pin,net])
        if not pin and not pad.GetDrillSize().x:
            continue
        size = pad.GetSize()
        r = 0
        if pad.GetShape() in (pcb.PAD_SHAPE_CIRCLE, pcb.PAD_SHAPE_OVAL):
            r = min(mm(size.x),mm(size.y))/2
        elif pad.GetShape()==pcb.PAD_SHAPE_ROUNDRECT:
            r = mm(pad.GetRoundRectCornerRadius())
        layers = [board.GetLayerName(i) for i in [pcb.F_Cu,pcb.In1_Cu,pcb.In2_Cu,pcb.B_Cu] if pad.IsOnLayer(i)]
        pads.append([ref,pin,net,*xy(pad.GetPosition()),mm(size.x),mm(size.y),r,
                     pad.GetOrientationDegrees(),mm(pad.GetDrillSize().x),layers])
    parts.append(dict(ref=ref,value=f.GetValue(),package=str(f.GetFPID().GetLibItemName()),
                      origin=xy(f.GetPosition()),angle=angle,face=face,pins=pins,
                      box=[*xy(bounds.GetCenter()),mm(bounds.GetWidth()),mm(bounds.GetHeight())]))
assert set(placements)=={p['ref'] for p in parts}
assert dnps=={'R535','R546','R8405','R8408','JP602'},dnps
assert float(placements['U8401']['rotation_deg'])==0 and float(placements['C8401']['u_mm'])==1.4
assert board.GetCopperLayerCount()==4 and mm(board.GetDesignSettings().GetBoardThickness())==1.6
poly = pcb.SHAPE_POLY_SET()
assert board.GetBoardPolygonOutlines(poly) and poly.OutlineCount()==1 and poly.HoleCount(0)==0
line=poly.COutline(0)
outline=[xy(line.CPoint(i)) for i in range(line.PointCount())]
data=dict(id='Control',outline=outline,parts=parts,pads=sorted(pads),dnp=sorted(dnps),sha256=digest)
assert digest==hashlib.sha256(file.read_bytes()).hexdigest()
Path('control.json').write_text(json.dumps(data))
print('KiCad',pcb.GetBuildVersion(),len(parts),'footprints',len(pads),'pads',sorted(dnps),'unpopulated')

# Compare revision C to the archived routed B file, independently of which
# board is active in review/geometry.json.
legacy = pcb.LoadBoard(str(D.parents[1]/'control/Control.kicad_pcb'))
parts_b = {}
for fp in legacy.GetFootprints():
    ref = fp.GetReference()
    parts_b[ref] = dict(value=fp.GetValue(), package=str(fp.GetFPID().GetLibItemName()),
                        origin=xy(fp.GetPosition()), angle=fp.GetOrientationDegrees(),
                        face=legacy.GetLayerName(fp.GetLayer()))
Path('baseline.json').write_text(json.dumps(parts_b))
