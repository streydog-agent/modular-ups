"""Two circular composite leads, controlled neutral path and three sliding cores.

Free state from the registered rear tangent of JBAT1 to the jaw grip. MM.
Bends are circular, transported V/W sections do not twist about the tangent.
"""
from datum import *

# Distances from axis toward local V and W. Positive V in the plug frame
# becomes negative transverse at the jaw because tangent there is positive U.
CORES={'F':(0.,.715,3.46),'A':(.8,-1.60,1.30),'B':(-.8,-1.60,1.30)}
JAW_Z=126.
TAIL_Y=-295.
POST_Y=TAIL_Y-100.
POST_PITCH=72.
CENTRE=-78.50
TANGENT=14.
TURN_X=60.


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


def packed(i,free=NEUTRAL):
    """Local lane. The two loops turn at X60 and are concentric at Y57.5."""
    y0=BOOT_Y+9*i
    u=Lay((BOOT_X,y0,ZLOOM),-X)
    R=66.
    d=BOOT_Y-5.5
    u.line(BOOT_X-TURN_X-sqrt(4*R*d-d*d))
    u.offset(-Y,R,d)
    assert abs(u.p.x-TURN_X)<1.e-5
    u.turn(Y,52.-9*i,180.)
    final=70.5-56.5*i
    d=u.p.y-final
    R=45.
    u.line(NEUTRAL-u.length-2*R*acos(1-d/(2*R))-TANGENT)
    u.offset(-Y,R,d)
    u.line(TANGENT+free-NEUTRAL)
    assert abs(u.p.y-final)<1.e-5
    assert parallel(u.t,X) and parallel(u.v,-Y) and parallel(u.w,Z)
    assert abs(u.length-free)<1.e-7
    return u


def terminal(i,j):
    """Post axis in S01 from the three identical fixture spans."""
    assert i in (0,1) and 0<=j<3
    return CENTRE+126.*j+18.*(j-1)+(.5-i)*POST_PITCH


def deployed(i,j=1,diameter=10.,first=68.,free=NEUTRAL,travel=0.):
    """Station coordinates. Solve the slack in the vertical S without stretch."""
    from adjust import post_y
    plug=boot()
    u=Lay(plug.move((-43.60,84.6+9*i,-.715)),-plug.u,plug.v,plug.w)
    u.line(36.)
    u.turn(-u.w,55.,15.)
    u.turn(-Y,47.+11.*i,90.)
    u.line(first)
    delta=terminal(i,j)-126.*j-u.p.x-post_y(diameter)
    u.offset(X if delta>0. else -X,55.,abs(delta))
    # An up or down translation formed out of two R arcs consumes the
    # excess 2R(a−sin a) compared with its straight projected length.
    radius=50.
    def loss(z):
        amount=0.
        for h in (u.p.z,JAW_Z):
            a=acos(1.-(h-z)/(2*radius))
            amount+=2*radius*(a-sin(a))
        return amount
    low=JAW_Z-2*radius
    high=u.p.z
    need=free-u.length-(u.p.y-TAIL_Y+travel)
    assert loss(high)<need<loss(low),(i,j,diameter,need)
    for _ in range(55):
        z=.5*(low+high)
        if loss(z)>need:
            low=z
        else:
            high=z
    u.offset(-Z,radius,u.p.z-z)
    u.offset(Z,radius,JAW_Z-z)
    assert free-u.length>10.
    u.line(free-u.length)
    goal=V(terminal(i,j)-126.*j,POST_Y-travel,JAW_Z)
    assert parallel(u.frame().move((100.,post_y(diameter),0.)),goal)
    assert parallel(u.t,-Y) and parallel(u.v,-X) and parallel(u.w,Z)
    assert abs(u.length-free)<1.e-7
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
    assert abs(shape.Volume-NEUTRAL*pi*(3.4**2-2.7**2))<1.e-4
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
