"""Check every negotiated blind via for a geometrically safe through-barrel extension."""
from common import *
import pcbnew as k,math
def optimize(b):
    tracks=[];pads=[];vias=[];out=[]
    for t in b.GetTracks():
        n=t.GetNetname()
        if t.GetClass()=='PCB_VIA':
            if t.GetViaType()==k.VIATYPE_BLIND_BURIED:vias.append(t)
            continue # via to via spacing already imposed in negotiation, independent of span
        tracks.append((t.GetLayer(),n,*k.ToMM(t.GetStart()),*k.ToMM(t.GetEnd()),k.ToMM(t.GetWidth())*.5))
    for f in b.GetFootprints():
        for p in f.Pads():
            q=p.GetBoundingBox()
            pads.append((f.GetLayer(),f.GetReference()+'.'+p.GetNumber(),k.ToMM(q.GetLeft()),k.ToMM(q.GetTop()),k.ToMM(q.GetRight()),k.ToMM(q.GetBottom())))
    for t in vias:
        n=t.GetNetname()
        x,y=k.ToMM(t.GetPosition())
        front=t.TopLayer()==k.F_Cu
        layers=[k.In3_Cu,k.B_Cu] if front else [k.F_Cu,k.In2_Cu]
        closest=100.;target=''
        for l,r,x0,y0,x1,y1 in pads:
            if l in layers:
                d=math.hypot(max(x0-x,0.,x-x1),max(y0-y,0.,y-y1))
                if d<closest:closest=d;target='land '+r
        for l,a,x0,y0,x1,y1,w in tracks:
            if l not in layers or a==n:continue
            if max(x0-x,x1-x)<-1.5 or min(x0-x,x1-x)>1.5:continue
            if max(y0-y,y1-y)<-1.5 or min(y0-y,y1-y)>1.5:continue
            dx=x1-x0;dy=y1-y0
            f=min(1.,max(0.,((x-x0)*dx+(y-y0)*dy)/(dx*dx+dy*dy)))
            d=math.hypot(x-x0-f*dx,y-y0-f*dy)-w
            if d<closest:closest=d;target='track '+a
        change=closest>=.5005
        if change:
            t.SetViaType(k.VIATYPE_THROUGH);t.SetLayerPair(k.F_Cu,k.B_Cu)
        out.append((round(x-100,4),round(y-50,4),n,'F:In2' if front else 'In3:B',target,round(closest-.30,5),
            'through' if change else 'blind','HOLD'))
    write(OUT/'ViaTrial.csv','u_mm v_mm net span limiting_object conservative_gap_mm R1 release',sorted(out))
if __name__=='__main__':
    board=OUT/'Control/Control.kicad_pcb'
    b=k.LoadBoard(str(board))
    optimize(b)
    b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(board),b)
