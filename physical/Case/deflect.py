"""Linear orthogonal strip screen for the independent load deck and lower pan.

mm, newtons. w and slopes dw/dx, dw/dy at a rectilinear grid. Each strip
is an elastic beam carrying half the plate twist. No membrane stiffness.
Separate sections and all acceptance limits must be validated physically.
"""
from dataclasses import dataclass
from tempfile import TemporaryDirectory
from pathlib import Path
import csv,sys
from mass import DESIGN,TOTAL
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu
import spines,locks
from bearings import lands

GRAVITY=9.81
E=68000.
G=25500.
L=424.
D=355.
DECK_MASS=DESIGN['Deck']
TOTAL_MASS=TOTAL
HERE=Path(__file__).resolve().parent


@dataclass(frozen=True)
class Strip:
    axis:int
    centre:float
    a:float
    b:float
    web:float
    deep:float
    flange:float


def stiffeners(deck):
    if not deck:
        yield Strip(0,208.6,1.20,L-1.20,1.,87.95,30.)
        return
    for y in spines.AXES:
        yield Strip(0,y,12.,L-12.,2.,spines.BEAM_Z-spines.POST_LO,23.)
    for i,x,a,b,h in spines.rib_lines():
        # Complete the welded corner from each web centre to centre.
        a,b=(min((*spines.AXES,49.50,96.50,258.50,305.50),key=lambda n:abs(n-u)) for u in (a,b))
        yield Strip(1,x,a,b,spines.RIB_T,h,15.)
    for rear in (False,True):
        a,b=(49.5,96.5) if not rear else (258.5,305.5)
        x0,x1=(69.,187.) if not rear else (237.,355.)
        for y in (a,b):
            yield Strip(0,y,x0,x1,2.,31.80,15.)
        for x in (x0,x1):
            yield Strip(1,x,a,b,2.,31.80,15.)
    # The short receiver posts bind the rim webs to the four lock axes.
    for x in (12.,L-12.):
        for y,a in zip(locks.LOCK_Y,spines.AXES):
            if y!=a:
                yield Strip(1,x,min(a,y),max(a,y),8.,24.,8.)


def centres(deck):
    for land in lands():
        if land.upper==deck:
            n=2 if land.owner=='LoadOEM' and not deck else 4
            for key,c in land.centres():
                yield key,land,round(c.x,4),round(c.y,4),DESIGN[land.owner]/n


def points(row):
    return [round(float(x),4) for x in row]


def grid(deck,step):
    xs={0.,12.,L-12.,L} if deck else {1.2,L-1.2}
    ys={2.75,*locks.LOCK_Y,D-2.75} if deck else {1.2,D-1.2}
    for r in stiffeners(deck):
        a,b=(xs,ys) if r.axis==0 else (ys,xs)
        a.update([r.a,r.b])
        b.add(r.centre)
    def fill(values):
        seq=sorted(values)
        out=set()
        for a,b in zip(seq,seq[1:]):
            out.update(points(np.linspace(a,b,int(np.ceil((b-a)/step))+1)))
        return sorted(out)
    return fill(xs),fill(ys)


def width(line,i):
    return .5*(line[min(len(line)-1,i+1)]-line[max(0,i-1)])


def beam(length):
    a=length
    return np.array([[12.,6.*a,-12.,6.*a],[6.*a,4.*a*a,-6.*a,2.*a*a],
                     [-12.,-6.*a,12.,-6.*a],[6.*a,2.*a*a,-6.*a,4.*a*a]])/a**3


class Screen:
    def __init__(self,deck,step,eff):
        self.deck=deck
        self.axes=grid(deck,step)
        x,y=self.axes
        self.nodes={(a,b):3*(j*len(x)+i) for j,b in enumerate(y) for i,a in enumerate(x)}
        self.size=3*len(self.nodes)
        self.tributary=np.zeros(self.size)
        for j,b in enumerate(y):
            for i,a in enumerate(x):
                self.tributary[self.nodes[a,b]]=width(x,i)*width(y,j)
        self.tributary/=np.sum(self.tributary)
        if deck:
            locked=[self.nodes[a,b] for a in (12.,L-12.) for b in locks.LOCK_Y]
        else:
            locked=[v for (a,b),v in self.nodes.items() if a in (x[0],x[-1]) or b in (y[0],y[-1])]
        self.locked=np.array(locked,dtype=int)
        active=np.ones(self.size,dtype='?')
        active[self.locked]=False
        self.active=active
        indices=[]
        cols=[]
        data=[]
        ribs={}
        for r in stiffeners(deck):
            ribs.setdefault((r.axis,r.centre),[]).append(r)
        for axis in (0,1):
            coords=self.axes[axis]
            cross=self.axes[1-axis]
            for i,c in enumerate(cross):
                wid=width(cross,i)
                for a,b in zip(coords,coords[1:]):
                    x0,y0=(a,c) if axis==0 else (c,a)
                    x1,y1=(b,c) if axis==0 else (c,b)
                    p,q=self.nodes[x0,y0],self.nodes[x1,y1]
                    loc=[p,p+1+axis,q,q+1+axis]
                    tw=[p+2-axis,q+2-axis]
                    if deck:
                        inertia=wid*1.**3/12.
                    else:
                        # 1.2 base + 0.1 shear layer + 1.50 outside plate.
                        inertia=wid*((1.2**3+1.50**3)/12.+eff*1.2*1.5/2.7*1.45**2)
                    polar=2.*inertia
                    for r in ribs.get((axis,c),[]):
                        if a>=r.a and b<=r.b:
                            wall=r.web*r.deep
                            lip=r.flange*(1. if deck else 1.20)
                            inertia+=r.web*r.deep**3/12.+eff*wall*lip/(wall+lip)*((r.deep+1.)/2.)**2
                            polar+=r.deep*r.web**3/3.
                    k=E*inertia*beam(b-a)
                    for u in range(4):
                        for v in range(4):
                            indices.append(loc[u]); cols.append(loc[v]); data.append(k[u,v])
                    for u in range(2):
                        for v in range(2):
                            indices.append(tw[u]); cols.append(tw[v]); data.append(G*polar/(b-a)*(1. if u==v else -1.))
        self.k=coo_matrix((data,(indices,cols)),shape=(self.size,self.size)).tocsc()
        self.solve=splu(self.k[active,:][:,active]).solve

    def weights(self,x,y,t):
        # Four Gauss points per face, bilinear to the surrounding nodes.
        from collections import defaultdict
        ans=defaultdict(float)
        def bracket(line,q):
            i=int(np.searchsorted(line,q))
            assert 0<i<len(line),(q,line)
            a,b=line[i-1:i+1]
            ratio=(q-a)/(b-a)
            return [(a,1.-ratio),(b,ratio)]
        for dx in (-1.,1.):
            for dy in (-1.,1.):
                for a,u in bracket(self.axes[0],x+dx*t.width/(12.**.5)):
                    for b,v in bracket(self.axes[1],y+dy*t.depth/(12.**.5)):
                        ans[self.nodes[a,b]]+=u*v/4.
        assert abs(sum(ans.values())-1.)<1.e-7
        return ans

    def response(self,grav=0.,which='press',scale=1.):
        grav*=scale
        f=np.zeros(self.size)
        if self.deck:
            f-=grav*GRAVITY*DECK_MASS*self.tributary
            for x,y in ((128.,49.5),(296.,305.5)):
                # Apply directly along the continuous root rather than
                # concentrating hand force at one node of the return.
                links=[self.nodes[a,b] for a,b in self.nodes if b==y and abs(a-x)<54.]
                f[links]+=grav*GRAVITY*TOTAL_MASS/(2.*len(links))
        else:
            f-=grav*GRAVITY*1.30*self.tributary
        readings={}
        for code,t,x,y,mass in centres(self.deck):
            press=getattr(t,which)
            readings[code]=self.weights(x,y,t)
            for node,share in readings[code].items():
                f[node]+=share*(press if self.deck else -press-mass*GRAVITY*grav)
        u=np.zeros(self.size)
        u[self.active]=self.solve(f[self.active])
        react=self.k@u-f
        assert np.max(np.abs(react[self.active]))<.001
        assert abs(np.sum(react[::3]+f[::3]))<.002
        ratios={k:float(sum(u[n]*v for n,v in points.items())) for k,points in readings.items()}
        return [float(x) for x in (min(u[::3]),max(u[::3]),max(abs(react[self.locked])))],ratios


def check():
    # Regression, one pin-roller beam, centre point.
    k=np.zeros((6,6))
    for i in (0,2):
        k[i:i+4,i:i+4]+=beam(50.)
    ids=[1,2,3,5]
    v=np.linalg.solve(k[ids,:][:,ids],[0.,100.,0.,0.])
    assert abs(v[1]-100.*100.**3/48.)<.001
    for deck in (False,True):
        checks=list(centres(deck))
        assert abs(sum(mass for tag,t,x,y,mass in checks)+DESIGN['Deck']+DESIGN['Shell']-TOTAL)<1.e-6
        assert abs(sum(t.press for tag,t,x,y,mass in checks)-400.)<1.e-6
        for step,eff in ((14.,.75),(8.,.75),(14.,0.)):
            model=Screen(deck,step,eff)
            for grav,press,scale in ((0.,'press',1.),(1.,'press',1.),(2.,'high',1.),
                                     (-2.,'low',1.),(2.,'high',24./TOTAL)):
                metrics,readings=model.response(grav,press,scale)
                yield ['Tray' if deck else 'Floor',step,eff,round(TOTAL*scale,4),grav,press,
                       *[round(x,5)+0. for x in metrics],min(readings,key=readings.get),
                       round(min(readings.values()),5),max(readings,key=readings.get),
                       round(max(readings.values()),5)]


def run(folder):
    results=list(check())
    with (folder/'Compliance.csv').open('w',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['Member','Grid_mm','Composite','Mass_kg','Lift_g','Bias',
                         'Min_mm','Max_mm','PeakReaction_N','LowLand','Low_mm','HighLand','High_mm'])
        writer.writerows(results)
    for row in results:
        if row[1]==8. and row[2]==.75:
            print(*row)
    def select(group,step,eff):
        row,=[r for r in results if r[:6]==[group,step,eff,TOTAL,2.,'high']]
        return row[6:9]
    a,b=select('Floor',8.,.75),select('Tray',8.,.75)
    assert min(a)>-.50 and b[1]<.85 and b[2]<155.
    assert select('Floor',14.,0.)[0]<-1.0
    for group,i in (('Floor',0),('Tray',1)):
        m=select(group,8.,.75)[i]
        n=select(group,14.,.75)[i]
        assert abs(m-n)<.05


if __name__=='__main__':
    if '--write' in sys.argv:
        run(HERE)
    else:
        with TemporaryDirectory() as d:
            run(Path(d))
            assert (Path(d)/'Compliance.csv').read_bytes()==(HERE/'Compliance.csv').read_bytes()
