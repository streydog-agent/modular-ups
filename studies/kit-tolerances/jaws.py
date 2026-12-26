"""H01 moving-arm envelope, gauge entry and retained-wedge challenge."""
from pathlib import Path
import sys
R=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(R/'compact-kit'),str(R/'studies/dock-datums')]
from model import *
import prints as pr
pr.REV='K01'
def draw(states,out):
    c=pr.new(T/'JawStudy.pdf','H01    /    cold clamp motion')
    pr.frame(c,'H01','Clamp, boot and post approach','Keeper, flex and insulated jaw motion')
    pr.txt(c,40,722,'CLOSED    /    PARKED KEEPER',12,pr.TEAL,'Bold')
    pr.txt(c,607,722,'OPEN    /    19° ON EACH ARM',12,pr.TEAL,'Bold')
    for j,(side,title) in enumerate([('P','Positive jaw and fuse boot'),('N','Negative jaw and anchor')]):
        y=503-212*j
        for i in range(2):
            x=40+i*567
            pr.rect(c,x,y,542,196,pr.FOG)
            pr.iso(c,states[side,i],x+65,y+13,380,169)
            pr.txt(c,x+12,y+12,side+'   /   '+title,10,pr.DARK,'Bold')
    pr.txt(c,40,250,'THROAT    /    Ø25 × 34 GAUGE',11,pr.TEAL,'Bold')
    pr.txt(c,420,250,'BRAKE AND INSULATION',11,pr.TEAL,'Bold')
    pr.txt(c,800,250,'FLEX POINT    /    OPEN ISSUE',11,pr.AMBER,'Bold')
    gap=min(p[5] for p in out if p[1]==19 and p[2]==25 and p[3]==0)
    pr.section(c,40,225,'The orange cylinder marks the final post position. At 19° per arm, the continuous straight approach from X−20 to X8 has a minimum gap of %.3f mm to the rigid model. Adjacent poles and batteries are absent.'%gap,331,12,pr.SLATE,18)
    pr.section(c,420,225,'The closed pose retains the blue wedge and cheeks. An attempted opening with these parts in place interferes. Check both proofs and the insulating pivot. Separate the brass force teeth from the sense teeth in all unmounted poses.',331,12,pr.SLATE,18)
    pr.section(c,800,225,'The boot follows the force half. The open view omits the keeper and moving cord. The existing channel needs 6.474 mm of take-up. No flex routing, grip force, probe clearance or retention rating is approved.',333,12,pr.SLATE,18)
    pr.txt(c,40,84,'Separate study poses only    /    Jaw.csv    •    JawApproach.csv    •    JawStudy.step    •    H01-M supplier request',11,pr.DARK,'Bold')
    c.save()
def main():
    states={};out=[];allparts=[]
    for side,tag in [(-1,'P'),(1,'N')]:
        a=Assembly();harness._clip(a,'Probe',side,V(),0)
        cols=[palette[r[2]] for r in a.items];raw=[r[-1] for r in a.items]
        states[tag,0]=list(zip(raw,cols))
        keeper=Part.makeCompound(raw[8:13]);centre=V(48,0,0)
        for angle in (17,18,19):
            moved=[]
            for j in (0,1):
                d=j*2-1
                ids=list(range(4*j,4*j+4))+([14]+list(range(20,len(raw))) if d==side else [])
                for i in ids:
                    shape=raw[i].copy();shape.rotate(centre,harness.Z,-d*angle)
                    moved.append((shape,cols[i]))
            moving=Part.makeCompound([s for s,_ in moved])
            blocked=moving.common(keeper).Volume
            assert blocked>1e-5
            moved.extend((raw[i],cols[i]) for i in range(15,20))
            solid=Part.makeCompound([s for s,_ in moved])
            for od,y in ((25,0),(25.5,.45),(25.5,-.45)):
                r=od/2
                post=Part.makeCylinder(r,34,V(8,y,-17))
                trail=Part.makeCylinder(r,34,V(-20,y,-17))
                sweep=Part.makeBox(28,od,34,V(-20,y-r,-17)).multiFuse([post,trail]).removeSplitter()
                assert sweep.isValid()
                gap=solid.distToShape(sweep)[0]
                overlap=sweep.common(solid).Volume
                out.append([tag,angle,od,y,round(solid.distToShape(post)[0],6),round(gap,6),round(overlap,6),round(blocked,6),
                            'reject' if gap<=1e-5 else 'positive','HOLD'])
                if angle==19 and od==25:states[tag,1]=moved+[(post,'E58B34')]
        for i in (0,1):
            allparts.extend(s.translated(V(i*168,-side*42,0)) for s,col in states[tag,i])
    write(T/'JawApproach.csv','pole half_angle_deg diameter_mm y_shift_mm end_gap_mm approach_gap_mm swept_overlap_mm3 retained_keeper_clash_mm3 screen status',out)
    draw(states,out)
    study=Part.makeCompound(allparts)
    study.exportStep(str(T/'JawStudy.step'))
    r=Part.read(str(T/'JawStudy.step'))
    assert r.isValid() and len(study.Solids)==len(r.Solids) and abs(study.Volume-r.Volume)<.01
if __name__=='__main__':main()
