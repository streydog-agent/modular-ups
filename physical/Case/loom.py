"""Two circular composite leads, controlled neutral path and three sliding cores.

Free state from the registered rear tangent of JBAT1 to the jaw grip. MM.
Bends are circular, transported V/W sections do not twist about the tangent.
"""
from datum import *
from lead import post,GAUGES,Z_POWER,FLOAT

# Distances from axis toward local V and W. Positive V in the plug frame
# becomes negative transverse at the jaw because tangent there is positive U.
CORES={'F':(0.,.715,3.46),'A':(.8,-1.60,1.30),'B':(-.8,-1.60,1.30)}
JAW_Z=126.
POST_Y=-380.
POST_PITCH=70.
CENTRE=-104.5
TURN_X=60.
# Jacket develops to the start of the separate formed ends. The purchased
# holder, tails and stepped splice consume part of the former 500 free.
FREE=(280.,461.)
END_Y=(105.10,49.80)
FINAL=(18.,14.)


def parallel(a,b):
    return (a-b).Length<1.e-6


class Lay:
    def __init__(self,origin,t,v=Y,w=Z):
        self.start=V(origin)
        self.t0=self.t=V(t).normalize()
        self.v0=self.v=V(v).normalize()
        self.w0=self.w=V(w).normalize()
        assert parallel(self.t.cross(self.v),-self.w)
        self.p=self.start
        self.length=0.
        self.segments=[]

    def line(self,length):
        assert length>1.e-6,length
        self.segments.append((self.p,self.t,length,None,None,None))
        self.p=self.p+length*self.t
        self.length+=length

    def turn(self,side,r,angle):
        assert abs(side.Length-1.)<1.e-6 and abs(self.t.dot(side))<1.e-6
        assert 0.<angle<360. and r>0.
        self.segments.append((self.p,self.t,r,side,angle,(side.dot(self.v),side.dot(self.w))))
        rot=App.Rotation(self.t.cross(side),angle)
        self.p=self.p+(side-rot.multVec(side))*r
        self.t,self.v,self.w=[rot.multVec(d) for d in (self.t,self.v,self.w)]
        self.length+=r*radians(angle)

    def offset(self,side,r,d):
        assert 0.<d<=2*r,(r,d)
        t=self.t
        a=degrees(acos(1-d/(2*r)))
        self.turn(side,r,a)
        self.turn((t-self.t*cos(radians(a))).normalize(),r,a)
        assert parallel(t,self.t)

    def path(self,tag,od,dv=0.,dw=0.):
        f=Bend(self.start+dv*self.v0+dw*self.w0,self.t0,od,tag)
        for p,t,length,side,angle,projection in self.segments:
            if side is None:
                f.line(length)
            else:
                # A slid wire with no imposed torsion. Sweep its true radius
                # in the parallel plane rather than charging the neutral arc.
                a,b=projection
                f.toward(side,length-a*dv-b*dw,angle)
        assert parallel(f.p,self.p+dv*self.v+dw*self.w)
        return f

    def developed(self,key):
        dv,dw,_=CORES[key]
        return self.length-sum((projection[0]*dv+projection[1]*dw)*radians(a)
                               for _,_,_,_,a,projection in self.segments if a is not None)

    def frame(self):
        return Frame(self.p,self.t,-self.v,self.w)


def packed(i,free=None):
    """Two horizontal return arcs share one centre with separate radii."""
    total=FREE[i] if free is None else free
    y0=BOOT_Y+9*i
    u=Lay((BOOT_X,y0,ZLOOM),-X)
    r=(49.85,42.)[i]
    d=y0-((55.25,55.)[i]-r)
    form=(80.,58.)[i]
    u.line(BOOT_X-TURN_X-sqrt(4*form*d-d*d))
    u.offset(-Y,form,d)
    assert abs(u.p.x-TURN_X)<1.e-5
    u.turn(Y,r,180.)
    if i:
        d=u.p.y-END_Y[i]
        r=42.5
        u.line(FREE[i]-u.length-2*r*acos(1-d/(2*r))-FINAL[i])
        u.offset(-Y,r,d)
    u.line(total-u.length)
    assert abs(u.p.y-END_Y[i])<1.e-5
    assert parallel(u.t,X) and parallel(u.v,-Y) and parallel(u.w,Z)
    assert abs(u.length-total)<1.e-7
    return u


def terminal(i,j):
    """Post axis in S01 from the three identical fixture spans."""
    assert i in (0,1) and 0<=j<3
    return CENTRE+126.*j+(.5-i)*POST_PITCH


def deployed(i,j=1,diameter=10.,free=None,travel=0.,*,radii=(45.,56.),turn=43.,aim=None):
    """Station basis. A single two-arc offset in a tilted plane raises the
    clip to the post while keeping the core section free of added twist."""
    span=FREE[i] if free is None else free
    dest=post(i,diameter)
    goal=V(terminal(i,j)-126.*j,POST_Y-travel,JAW_Z) if aim is None else V(aim)
    target=goal-V(dest.y,-dest.x,dest.z)
    plug=boot()
    root=plug.move((-43.60,84.6+9*i,-.715))
    r=radii[i]
    def arc(first):
        x=root.x-first*cos(radians(15))-55.*sin(radians(15))-r
        z=root.z+first*sin(radians(15))+55.*(1.-cos(radians(15)))
        delta=V(target.x-x,0.,target.z-z)
        dist=delta.Length
        a=acos(1.-dist/(2.*turn))
        loss=2.*turn*(a-sin(a))
        length=first+55.*radians(15.)+r*pi/2.+root.y-r-target.y+loss
        return length,delta,a
    lo,hi=13.,82.
    assert arc(lo)[0]<span<arc(hi)[0],(i,j,diameter,arc(lo)[0],span,arc(hi)[0])
    for _ in range(50):
        mid=.5*(lo+hi)
        if arc(mid)[0]<span: lo=mid
        else: hi=mid
    _,delta,a=arc(mid)
    u=Lay(root,-plug.u,plug.v,plug.w)
    u.line(mid)
    u.turn(-u.w,55.,15.)
    u.turn(-Y,r,90.)
    tail=14. if not i else 20.
    u.line(u.p.y-target.y-2.*turn*sin(a)-tail)
    u.offset(delta/delta.Length,turn,delta.Length)
    u.line(tail)
    assert parallel(u.frame().move(dest),goal)
    assert parallel(u.t,-Y) and parallel(u.v,-X) and parallel(u.w,Z)
    assert abs(u.length-span)<1.e-7
    return u


def trace(f):
    m=Model('Gauge')
    table=f.finish(m)
    return m.items[f.tag].shape,table


def sheath(u,name):
    a,data=trace(u.path(name,6.8))
    b,_=trace(u.path(name+'ID',5.40))
    shape=bore(a,b)
    shape.check(True)
    assert len(shape.Solids)==1
    assert abs(shape.Volume-u.length*pi*(3.4**2-2.7**2))<1.e-4
    return shape,data


def bundle(mode,i,*,cores=True,j=1):
    u=packed(i) if mode=='Packed' else deployed(i,j)
    pole='PN'[i]
    ref='W10'+str(i+1)
    m=Model(mode+pole+(str(j+1) if mode=='Deployed' else ''),'W10'+str(i+1)+' • battery harness')
    swatch=RED if i==0 else BLACK
    if cores:
        shape,table=sheath(u,ref)
        for key,(dv,dw,od) in CORES.items():
            path=u.path(ref+'_'+key,od,dv,dw)
            assert abs(path.length-u.developed(key))<1.e-7
            a,rows=trace(path)
            table+=rows
            m.add(path.tag,ref+' • '+key,a,dict(F=swatch,A=BLUE,B=AMBER)[key],
                  'tinned copper + MPPE',CUT,'6719' if key=='F' else '6712',role='inside',
                  note='Sliding core. Check lay and extension in both end fixtures.')
    else:
        shape,table=trace(u.path(ref,6.8))
    m.add(ref+'_cover',ref+' • jacket',shape,swatch,'braided silicone','sleeve',
          'CK-Sleeve-'+pole,note='6.8 gauge. ID5.40 free until both breakout necks.')
    return m,table


if __name__=='__main__':
    for mode,builder in zip(('Packed','Deployed'),(packed,deployed)):
        whole=Model(mode)
        for i in (0,1):
            u=builder(i)
            print(mode,'PN'[i],u.start,u.p,round(u.length,6),{k:round(u.developed(k),5) for k in CORES},flush=True)
            m,table=bundle(mode,i)
            assert not m.strict()
            assert m.check()==([],[])
            whole.merge(m)
        print('Nearest legs',whole.items['W101_cover'].shape.distToShape(whole.items['W102_cover'].shape)[0],flush=True)
        assert whole.check()==([],[])
