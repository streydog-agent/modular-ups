"""OCC closest-point and challenge translations, after K01 relocation."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'compact-kit'))
from model import *
def main(redline=False):
    b=core();parts=assemble(b,hardware(b),True)
    boxes={p.uid:bounds(p.shape) for p in parts}
    records=[]
    def group(u,*keys):
        return [p for p in parts if p.unit==u and (not keys or p.part in keys or p.key in keys)]
    def screen(label,first,other,move):
        if redline:
            affected={'source foot 1':(.20,0,0),'source foot 2':(.20,0,0),'source foot 3':(.20,0,0),
                      'head foot':(.20,0,0),'head shield to station':(0,-1.20,0),
                      'inverter guard':(.41,0,0),'tray lateral':(0,.19,0),'tray axial':(.19,0,0)}
            if label not in affected:return
            move=affected[label]
        winner=1e6;delta=V(*move);total=0;closest=1e6
        for p in first:
            a=boxes[p.uid]
            for q in other:
                b=boxes[q.uid]
                lower=math.sqrt(sum(max(0,a[k]-b[k+3],b[k]-a[k+3])**2 for k in range(3)))
                if lower>max(winner,closest+delta.Length)+1e-6:continue
                if lower<winner:
                    d=p.shape.distToShape(q.shape)[0]
                    if d<winner:winner=d;pair=p.uid,q.uid
                shifted=p.shape.translated(delta)
                if lower<=delta.Length+1e-5:total+=shifted.common(q.shape).Volume
                if lower<=closest+delta.Length:closest=min(closest,shifted.distToShape(q.shape)[0])
        records.append([label,*pair,round(winner,6),*move,round(closest,6),round(total,6),
                        'reject' if total>1e-5 or closest<1e-5 else 'positive','HOLD'])
        print(records[-1],flush=True)
    wall=group('Chest','C02');rim=group('Tray','P04')
    for i in ('1','2','3'):
        u='Source'+i
        screen('source foot '+i,group(u,'S06'),group('Chest','C04'),(.35,0,0))
        screen('foot selected '+i,group(u,'S06'),group('Chest','C04'),(.2,0,0))
        screen('J101 shield '+i,group('Blank'+i),wall,(0,-1.1,0))
        screen('intake to deck '+i,group(u,'S13'),group('Tray','P03'),(0,0,1.6))
    screen('head foot',group('Head','H07'),group('Chest','C07'),(.35,0,0))
    screen('head stop',group('Head','MECH_Panel004'),wall,(1.25,0,0))
    screen('head shield to station',group('BlankHead'),group('Source2')+group('Source3'),(0,-1.5,0))
    screen('cover A',group('CoverA'),wall,(-1.25,0,0))
    screen('cover B',group('CoverB'),wall,(0,1.25,0))
    screen('tail plate',group('Tail','T02'),wall,(1.55,0,0))
    screen('inverter guard',group('BlankAC'),rim,(.90,0,0))
    screen('AC feet',group('Inverter','A01'),group('Tray','P08'),(.20,0,0))
    screen('tray lateral',rim,group('Chest','C12'),(0,.35,0))
    screen('tray axial',rim,group('Chest','C13'),(.35,0,0))
    screen('M4 clearance',group('Inverter','A03'),group('Inverter','A04'),(.175,0,0))
    for i in ('1','2'):
        screen('leaf '+i,group('Leaf'+i,'P11'),rim+group('Tray','P05'),(.35,0,0))
    write(T/('RedlineCorner.csv' if redline else 'Corner.csv'),'test moving fixed seated_gap_mm dx dy dz moved_gap_mm overlap_mm3 screen status',records)
    if redline:
        assert len(records)==8 and all(x[-2]=='positive' for x in records)
    else:assert any(x[-2]=='reject' for x in records)
if __name__=='__main__':main()
