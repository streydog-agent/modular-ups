"""Independent KiCad F.Cu and F.Mask check of every board-solder footprint."""
from itertools import product
from math import hypot
import sys
import pcbnew as k
from shop import record
from terminals import HERE, PADS, read


def relief(row,cx,cy,a,b,r):
    def distance(x,y):
        # Signed distance to a rectangle with corner radius r.
        u,v=abs(x-cx)-a+r,abs(y-cy)-b+r
        return r-(min(max(u,v),0.)+hypot(max(u,0.),max(v,0.)))
    return min(distance(x,y) for x,y in product(
        [float(row['X0']),float(row['X1'])],[float(row['Y0']),float(row['Y1'])]))


def compare():
    study=read(HERE/'Landings.csv')
    assert {r['Terminal'] for r in study}==PADS.keys() and len(study)==118
    gauges={r['ID']:int(r['AWG']) for r in read(HERE/'Cuts.csv')}
    margins=[]
    targets=[]
    for name,u,v in (('Power',0.,0.),('Control',55.,70.)):
        board=k.LoadBoard(str(HERE.parent/name/(name+'.kicad_pcb')))
        pins={f.GetReference()+'.'+p.GetNumber():p for f in board.GetFootprints() for p in f.Pads()}
        for r in study:
            key=r['Terminal']
            if not key.startswith(name+'.'):
                continue
            p=pins[key.split('.',1)[1]]
            assert (p.GetNetname().rsplit('/',1)[-1] if name=='Control' else p.GetNetname())==PADS[key]['Net']
            assert p.IsOnLayer(k.F_Cu) and p.IsOnLayer(k.F_Mask) and not p.IsOnLayer(k.F_Paste)
            assert p.GetShape() in (k.PAD_SHAPE_RECT,k.PAD_SHAPE_ROUNDRECT)
            margin=p.GetSolderMaskExpansion(k.F_Mask)/1.e6
            radius=p.GetRoundRectCornerRadius()/1.e6 if p.GetShape()==k.PAD_SHAPE_ROUNDRECT else 0.
            assert margin==(.025 if name=='Control' else 0.)
            width,height=p.GetSize().x/1.e6,p.GetSize().y/1.e6
            turn=p.GetOrientationDegrees()/90.
            assert turn==round(turn)
            if round(turn)%2:
                width,height=height,width
            x=18.+p.GetPosition().y/1.e6-v
            y=20.+p.GetPosition().x/1.e6-u
            room=relief(r,x,y,height/2.,width/2.,radius)
            assert room>0., (key,room)
            # The installed fillet is an outer envelope. Compare a smaller
            # controlled wetting target before plating, mask or fixture error.
            target={}
            for c in 'XY':
                lo,hi=(float(r[c+n]) for n in '01')
                narrow = gauges[r['ID']]==22 and hi-lo<1.
                inset = .04 if narrow else .06
                target[c+'0'],target[c+'1']=lo+inset,hi-inset
            reserve=relief(target,x,y,height/2.,width/2.,radius)
            assert reserve>.09499, (key,reserve)
            targets.append(reserve)
            margins.append(room)
            yield [r['ID'],key,p.GetNetname(),round(x,6),round(y,6),height,width,radius,
                   margin,round(room,6),round(room-.10,6),
                   *[round(target[c],6) for c in ('X0','Y0','X1','Y1')],
                   round(reserve,6),round(reserve-.08,6),'HOLD']
    assert sum(x<.10-1.e-6 for x in margins)==100 and .0306<min(margins)<.0307
    print('Least inset footprint edge room',round(min(targets),6),'mm')
    print('Least edge room',round(min(margins),6),'mm. Loss at 0.10 offset',
          sum(x<.10-1.e-6 for x in margins),'of',len(margins))


if __name__=='__main__':
    assert sys.argv[1:] in ([],['--write'])
    record('Seats','ID Pin Net X Y SpanX SpanY CornerR MaskExpansion_mm EdgeRoom_mm '
           'After_0p10_mm TargetX0 TargetY0 TargetX1 TargetY1 TargetRoom_mm After_0p08_mm State',compare(),bool(sys.argv[1:]))
