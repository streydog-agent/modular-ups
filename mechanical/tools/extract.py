"""Read both DP1 projects. Normalize units, without changing a KiCad document."""
import csv,hashlib,sys
from pathlib import Path
import pcbnew as pcb
D=Path(__file__).resolve().parents[1]/'reports'
K=D.parents[1]/'electronics'
out=Path(sys.argv[1]) if len(sys.argv)>1 else D

def write(name,columns,records):
    with (out/(name+'.csv')).open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(columns.split())
        w.writerows(sorted(records))
lands=[];placements=[];drills=[]
for name,origin,dx,dy in [('Power',(0,0),68,56),('Control',(100,50),70,106)]:
    def pos(p):return [round(x-a,6) for x,a in zip(pcb.ToMM(p),origin)]
    path=K/name
    board=pcb.LoadBoard(str(path/(name+'.kicad_pcb')))
    assert abs(pcb.ToMM(board.GetDesignSettings().GetBoardThickness())-1.6)<1e-7
    edges=[e for e in board.GetDrawings() if e.GetLayer()==pcb.Edge_Cuts]
    assert len(edges)==4 and all(int(e.GetShape())==0 for e in edges)
    assert sorted(pos(e.GetStart()) for e in edges)==sorted(pos(e.GetEnd()) for e in edges)==[[0,0],[0,dy],[dx,0],[dx,dy]]
    for f in board.GetFootprints():
        ref=f.GetReference();models=list(f.Models());filename=digest='';h=0
        if models and not f.IsDNP():
            assert len(models)==1
            m=models[0]
            assert m.m_Filename.startswith('${KIPRJMOD}/Shapes/')
            filename=Path(m.m_Filename).name
            digest=hashlib.sha256((path/'Shapes'/filename).read_bytes()).hexdigest()
            assert m.m_Offset.x==m.m_Offset.y==m.m_Rotation.x==m.m_Rotation.y==m.m_Rotation.z==0
            assert m.m_Scale.x==m.m_Scale.y==m.m_Scale.z==1
            h=m.m_Offset.z
        elif not f.IsDNP():assert ref.startswith(('TP','J','H')),ref
        placements.append([name,ref,f.GetValue(),f.GetLayerName(),*pos(f.GetPosition()),f.GetOrientationDegrees(),h,int(f.IsDNP()),filename,digest])
        for p in f.Pads():
            pin=p.GetNumber()
            u,v=pos(p.GetPosition())
            drill,hole=pcb.ToMM(p.GetDrillSize())
            if drill:
                assert hole==drill
                drills.append([name,ref,pin,u,v,drill])
            if not pin:continue
            angle=p.GetOrientationDegrees();assert abs(angle%90)<1e-6
            w,d=pcb.ToMM(p.GetSize())
            if round(angle)%180:w,d=d,w
            kind=p.GetShape();r=0
            if kind==pcb.PAD_SHAPE_ROUNDRECT:r=pcb.ToMM(p.GetRoundRectCornerRadius())
            elif kind in (pcb.PAD_SHAPE_CIRCLE,pcb.PAD_SHAPE_OVAL):r=min(w,d)/2
            elif kind!=pcb.PAD_SHAPE_RECT:assert kind==pcb.PAD_SHAPE_CUSTOM and ref in ('Q561','Q562')
            for layer in (pcb.F_Cu,pcb.B_Cu):
                if p.GetLayerSet().Contains(layer):
                    lands.append([name,ref,pin,p.GetNetname(),board.GetLayerName(layer),*[round(x,6) for x in (u,v,w,d,r,drill)],kind,round(angle)])
write('Lands','board ref pin net face u v width depth corner drill type angle',lands)
write('Components','board ref value face u v angle offset dnp model SHA256',placements)
write('Drills','board ref pin u v drill',drills)
print('KiCad 9',len(placements),'footprints',len(lands),'numbered faces',len(drills),'component holes')
# Preserve a separate trial over live F.Cu mask. Confirm actual zone occupancy
# under the AlN landing, using 50 um samples and the emitted via coordinates.
board=pcb.LoadBoard(str(K/'Power/Power.kicad_pcb'))
grid=[]
for node,x in [('/SW1',31.60),('/SW2',14.60)]:
    polys=[z.GetFilledPolysList(pcb.F_Cu) for z in board.Zones() if z.GetNetname()==node and z.GetLayer()==pcb.F_Cu]
    hit=0
    for i in range(105):
        for j in range(40):
            coord=pcb.VECTOR2I(round((77-x+2.60-.05*i)*1e6),round((33.2+j*.05)*1e6))
            if any(p.Contains(coord) for p in polys):hit+=1
    grid.append([node,x-2.6,140.20,x+2.6,142.15,.05,4200,hit,'HOLD'])
write('FootZone','net X0 Y0 X1 Y1 step_mm samples inside status',grid)
