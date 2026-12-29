"""1 mm diaphragm with four load rails and cross stiffeners, in the shelf frame."""
from datum import *
import handwell
from locks import POST_INSIDE,POST_LO,POST_OUTSIDE

INNER=(119.50,235.50)
BEAM_Z=POST_LO+31.
RIB_T=2.
AXES=(4.,*INNER,D-4.)


def main(i):
    return block(POST_INSIDE,INNER[i]-1.,POST_LO,L-POST_INSIDE,INNER[i]+1.,BEAM_Z)


def rim():
    # 2 mm folded rail with opposite return ears bearing on both receivers.
    x0=POST_INSIDE
    q=block(x0,3.0,POST_LO,L-x0,17.0,BEAM_Z)
    q=q.makeFillet(4.,[e for e in q.Edges if e.BoundBox.ZLength>25. and e.BoundBox.YMax<3.1])
    tool=block(x0+2.,5.,POST_LO-.1,L-x0-2.,18.,BEAM_Z+.1)
    tool=tool.makeFillet(2.,[e for e in tool.Edges if e.BoundBox.ZLength>25. and e.BoundBox.YMax<5.1])
    return bore(q,tool)


def local_ribs(j):
    lower=5. if j!=1 else 120.50
    upper=118.50 if j!=1 else 234.50
    for x,h in ((24.5,11.),(78.,11.),(141.,11.),(158.,11.),(222.,8.80),(267.,8.80),
                (307.,5.80),(356.,5.80),(388.,3.90),(398.,3.90)):
        if j!=1 and x in (78.,141.,158.):
            spans=((lower,49.50),(96.50,upper))
        else:
            spans=((lower,upper),)
        for a,b in spans:
            yield x,a,b,h


def rib_lines():
    i=0
    for j in range(3):
        for x,a,b,h in local_ribs(j):
            if j==2:
                x,a,b=L-x,D-b,D-a
            i+=1
            yield i,x,a,b,h


def floor():
    return roundrect(POST_OUTSIDE,2.75,SHELF,L-2.*POST_OUTSIDE,D-5.50,1.,1.50)


def ribs(m):
    for i in (0,1):
        rail=rim()
        if i:
            rail=orient(rail,V(L,D,0.),-X,-Y,Z)
        m.add('Rim'+str(i),'Carry • edge rail',rail,INK,CASE,FORM,'CK-Rim')
        m.add('Beam'+str(i),'Carry • diaphragm rail',main(i),SEAL,CASE,LASER,'CK-Rail')
    for i,x,a,b,h in rib_lines():
        s=block(x-.5*RIB_T,a,POST_LO,x+.5*RIB_T,b,POST_LO+h)
        m.add('Rib'+str(i),'Transfer rib • %.1f x %.1f'%(b-a,h),s,SEAL,CASE,LASER,
              'CK-Rib-%g-%g'%(b-a,h))


def liner(m):
    # Pre-cut dielectric pads lie inside the framed panels. Separate every
    # island for the cutting list. The grip inset has its own part number.
    parts=[]
    for j in range(3):
        ylo,yhi=AXES[j]+1.,AXES[j+1]-1.
        stock=block(POST_OUTSIDE+.3,ylo,POST_LO,L-POST_OUTSIDE-.3,yhi,TRAY)
        cuts=[]
        for i,x,a,b,h in rib_lines():
            if a<yhi and b>ylo:
                cuts.append(block(x-1.0,a-.03,POST_LO-.1,x+1.0,b+.03,TRAY+.1))
        if j!=1:
            cuts.append(handwell.axis(j).apply(handwell.footprint(POST_LO-.1,.45)))
        for y in (ylo,yhi):
            for x in (0.,L-24.):
                cuts.append(block(x,y-15.,POST_LO-.1,x+24.,y+15.,TRAY+.1))
        a=bore(stock,*cuts)
        parts.extend(a.Solids)
    parts.sort(key=lambda s:(round(s.CenterOfMass.y,2),round(s.CenterOfMass.x,2)))
    for i,p in enumerate(parts):
        b=dim(p)
        dx,dy=b[3]-b[0],b[4]-b[1]
        code=('CK-Liner-%g-%g'%(dx,dy) if abs(p.Volume-.25*dx*dy)<1.e-4
              else 'CK-Liner-Cut'+str(i))
        m.add('Liner'+str(i),'Lead pocket • dielectric liner',p,'94B0B3',PC,LASER,code)
