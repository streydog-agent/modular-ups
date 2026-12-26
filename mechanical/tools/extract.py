"""Read both DP2 projects. Normalize units, without changing a KiCad document."""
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
lands=[];placements=[];drills=[];outline=[]
for name,origin,dx,dy in [('Power',(0,0),68,56),('Control',(100,50),70,106)]:
    def pos(p):return [round(x-a,6) for x,a in zip(pcb.ToMM(p),origin)]
    path=K/name
    board=pcb.LoadBoard(str(path/(name+'.kicad_pcb')))
    assert abs(pcb.ToMM(board.GetDesignSettings().GetBoardThickness())-1.6)<1e-7
    edges=[e for e in board.GetDrawings() if e.GetLayer()==pcb.Edge_Cuts]
    # Reconstruct the oriented loop, including the router relief in Power.
    assert all(int(e.GetShape()) in (pcb.SHAPE_T_SEGMENT,pcb.SHAPE_T_ARC) for e in edges)
    start=([0,-29] if name=='Power' else [0,0])
    a=start
    count=len(edges)
    for j in range(count):
        matches=[e for e in edges if a in (pos(e.GetStart()),pos(e.GetEnd()))]
        assert len(matches)==(2 if j==0 else 1)
        e=max(matches,key=lambda s:pos(s.GetStart())[0]+pos(s.GetEnd())[0])
        edges.remove(e)
        b=pos(e.GetStart()) if pos(e.GetEnd())==a else pos(e.GetEnd())
        mid=pos(e.GetArcMid()) if int(e.GetShape())==pcb.SHAPE_T_ARC else ['','']
        outline.append([name,j,*a,*b,*mid])
        a=b
    assert a==start and count==(10 if name=='Power' else 4)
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
            angle=p.GetOrientationDegrees();assert abs(angle%90)<1e-6
            if drill:
                if round(angle)%180:drill,hole=hole,drill
                if drill!=hole:assert ref in ('L501','L502') and p.GetDrillShape()==pcb.PAD_DRILL_SHAPE_OBLONG
                kind={pcb.PAD_ATTRIB_NPTH:'NPTH',pcb.PAD_ATTRIB_PTH:'PTH'}[p.GetAttribute()]
                if ref in ('L501','L502'):
                    assert kind==('PTH' if pin else 'NPTH')
                    if not pin:assert not p.GetNetname()
                drills.append([name,ref,pin,u,v,drill,hole,kind])
            if not pin:continue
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
write('Drills','board ref pin u v drill depth plating',drills)
write('Outline','board vertex u v uEnd vEnd uMid vMid',outline)
print('KiCad 9',len(placements),'footprints',len(lands),'numbered faces',len(drills),'component holes')
# Compare the proposed ceramic landing to filled copper on the live board.
board=pcb.LoadBoard(str(K/'Power/Power.kicad_pcb'))
grid=[]
for node,x,w,d in [('/SW1',31.60,5.2,2.5),('/SW2',14.60,5.2,2.5),
                   ('/LEG_H',40.05,4.6,1.7),('/LEG_H',23.05,4.6,1.7)]:
    polys=[z.GetFilledPolysList(pcb.F_Cu) for z in board.Zones() if z.GetNetname()==node and z.GetLayer()==pcb.F_Cu]
    hit=0;nx=round(w/.05)+1;ny=round(d/.05)+1
    for i in range(nx):
        for j in range(ny):
            coord=pcb.VECTOR2I(round((77-x+w/2-.05*i)*1e6),round((28.2+j*.05)*1e6))
            if any(p.Contains(coord) for p in polys):hit+=1
    grid.append([node,round(x-w/2,4),135.2,round(x+w/2,4),round(135.2+d,4),.05,nx*ny,hit,'HOLD'])
write('FootZone','net X0 Y0 X1 Y1 step_mm samples inside status',grid)
