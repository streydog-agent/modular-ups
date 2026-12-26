"""Read R1 board lands in a separate KiCad 9 process."""
from pathlib import Path
import collections,csv
import pcbnew as pcb
D=Path(__file__).resolve().parent
boards=D.parent/'consolidation/source-integration'
rows=[]
for name in ('Control','Power'):
    board=pcb.LoadBoard(str(boards/name/(name+'.kicad_pcb')))
    for f in sorted(board.GetFootprints(),key=lambda f:f.GetReference()):
        ref=f.GetReference()
        pads=list(f.Pads())
        for p in pads:
            num=p.GetNumber()
            if not num:continue
            angle=p.GetOrientationDegrees()
            assert abs(angle%90)<1e-6
            w,d=pcb.ToMM(p.GetSize())
            if round(angle)%180:w,d=d,w
            u,v=pcb.ToMM(p.GetPosition())
            if name=='Control':u-=100;v-=50
            kind=p.GetShape()
            r=0
            if kind==pcb.PAD_SHAPE_ROUNDRECT:r=pcb.ToMM(p.GetRoundRectCornerRadius())
            elif kind in (pcb.PAD_SHAPE_CIRCLE,pcb.PAD_SHAPE_OVAL):r=min(w,d)/2
            elif kind!=pcb.PAD_SHAPE_RECT:assert kind==pcb.PAD_SHAPE_CUSTOM and ref in ('Q561','Q562')
            drill=pcb.ToMM(p.GetDrillSize())[0]
            for face,layer in [('F.Cu',pcb.F_Cu),('B.Cu',pcb.B_Cu)]:
                if p.GetLayerSet().Contains(layer):
                    rows.append([name,ref,num,p.GetNetname(),face,*[round(x,6) for x in (u,v,w,d,r,drill)],kind,round(angle)])
with open(D/'Lands.csv','w') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow('board ref pin net face u v width depth corner drill type angle'.split())
    w.writerows(sorted(rows))
print('Lands',collections.Counter((p[0],p[4]) for p in rows))
