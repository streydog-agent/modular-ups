"""Count actual R2 pads, check inherited pin invariants and locate via/paste risks."""
from variant import k, D, OUT, ROOT, verify, csv, sys, locations, MPN
import input_board
from collections import Counter
import io,math
def write(name,header,rows):
    buf=io.StringIO()
    w=csv.writer(buf,lineterminator='\n')
    w.writerow(header.split()+['status'])
    for r in rows:w.writerow(list(r)+['HOLD'])
    if '--check' in sys.argv:assert buf.getvalue()==(D/name).read_text(),name
    else:(OUT/name).write_text(buf.getvalue())
def pins(b):
    return {(f.GetReference(),p.GetNumber()):(p.GetNetname(),k.ToMM(p.GetPosition())) for f in b.GetFootprints()
            for p in f.Pads() if p.GetNumber()}
def signatures(b):
    # KiCad UUIDs can vary across fresh saves. Compare electrical objects instead.
    pads=Counter((f.GetReference(),f.GetValue(),f.GetFPIDAsString(),f.GetLayer(),f.IsDNP(),p.GetNumber(),
                  p.GetNetname(),k.ToMM(p.GetPosition()),k.ToMM(p.GetSize()),p.GetShape()) for f in b.GetFootprints() for p in f.Pads())
    lines=Counter((t.GetClass(),t.GetNetname(),t.GetLayer(),k.ToMM(t.GetStart()),k.ToMM(t.GetEnd()),
                   t.GetWidth(k.F_Cu) if isinstance(t,k.PCB_VIA) else t.GetWidth(),
                   t.GetDrill() if isinstance(t,k.PCB_VIA) else 0) for t in b.GetTracks())
    zones=Counter((z.GetNetname(),z.GetLayer(),tuple(k.ToMM(p) for p in z.Outline().Outline(0).CPoints())) for z in b.Zones())
    return pads,lines,zones

def audit():
    caps=[];parts=[];links=[];hardware=[]
    for key in ['Power','Control']:
        A=ROOT/'consolidation/source-integration'/key
        B=OUT/key
        if '--skip-cli' not in sys.argv:verify(B,key)
        b=k.LoadBoard(str(B/(key+'.kicad_pcb')))
        a=k.LoadBoard(str(A/(key+'.kicad_pcb')))
        if OUT!=D:
            stored=k.LoadBoard(str(D/key/(key+'.kicad_pcb')))
            assert signatures(stored)==signatures(b),key
        old=pins(a);actual=pins(b)
        for item,p in old.items():
            r,num=item
            if r in ('R580','C502'):assert item not in actual
            elif r in ('J7825','J7827'):assert actual[item]==('/HV_LOCAL',p[1])
            else:assert actual[item]==p,(item,p,actual.get(item))
        power=key=='Power'
        adds=locations if power else input_board.positions
        assert set(actual)-set(old)=={(r,str(i)) for i in (1,2) for r in adds}
        refs={f.GetReference():f for f in b.GetFootprints()}
        vias=[t for t in b.GetTracks() if isinstance(t,k.PCB_VIA)]
        if power:
            for start in (7800,7810):
                for prefix,i,value in [('R',1,'324k matched'),('R',2,'267k matched'),('R',3,'30k9 matched'),('C',2,'1913p eff C0G')]:
                    assert refs[prefix+str(start+i)].GetValue()==value
        for r,(x,y) in adds.items():
            f=refs[r];part=f.GetValue()
            assert part==(MPN if power else input_board.MPN)
            assert f.GetLayer()==k.B_Cu
            X,Y=k.ToMM(f.GetPosition())
            assert abs(X-(0 if power else 100)-x)<1e-5 and abs(Y-(0 if power else 50)-y)<1e-5
            sx,sy=(77-x,107+y) if power else (8+x,25+y)
            num=1 if power or x<60 else -1
            caps.append([key,r,part,x,y,num,round(sx,3),round(sy,3),88.85 if power else 15.65])
            for p in f.Pads():
                i=int(p.GetNumber())
                n=p.GetNetname().lstrip('/')
                assert n==('HV_LOCAL' if power else 'BOOST_IN') if i==1 else n=='PGND'
                u,v=k.ToMM(p.GetPosition());w,h=k.ToMM(p.GetSize())
                assert abs(u-X-num*(2*i-3)*(4.2 if power else 2.7))<1e-4
                via_gap=min(math.hypot(max(abs(u-k.ToMM(t.GetStart())[0])-w/2,0),
                           max(abs(v-k.ToMM(t.GetStart())[1])-h/2,0))-k.ToMM(t.GetDrill())/2 for t in vias)
                parts.append([key,r,i,n,u,v,w,h,round(via_gap,4)])
                assert via_gap>0
        if not power:
            for ref in 'JP602 R535 R546 R8405 R8408'.split():
                f=refs[ref]
                assert f.IsDNP()
                links.append([ref,*[actual[ref,str(i)][0] for i in [1,2]],'DNP stencil suppression required'])
        hardware.append([key,len(refs),len(actual),len(vias),len(list(b.GetTracks()))-len(vias),len(adds),0])
    write('Position.csv','board ref MPN u v local_sign X Y Z',caps)
    write('Pads.csv','board ref contact net pcb_x_mm pcb_y_mm width_mm depth_mm nearest_via_drill_mm',parts)
    write('Inhibit.csv','ref terminal1 terminal2 condition',links)
    write('Native.csv','board sites pins vias segments new_hybrids released',hardware)
if __name__=='__main__':audit()
