"""JBAT1 and J110 to the external jaw seats, terminal revision 77bcf27."""
from datum import *
from loom import CORES,packed,deployed,trace
from lead import stock,approach,plugged,R_GLAND,WING,YAW,LEADIN,SLEEVE,Z_POWER
import holder

STRIP={'F':5.5,'A':2.70,'B':2.70}
BARE={'F':2.794,'A':.62,'B':.62}
INS={'F':3.46,'A':1.30,'B':1.30}
PARTS={'F':'C3-K10','A':'C3-FLEX-24','B':'C3-FLEX-24'}
ELASTOMER='braided silicone'
POT='dielectric epoxy'
THERM_Z=-11.35
RT_Y=9.15
LANE=1.85
LAP_START=68.250


def tag(i,key):
    return ('W101' if not i else 'W102')+'_'+key


def wire(m,path,key,i,*,bare=False):
    a,data=trace(path)
    swatch=BRASS if bare else dict(F=RED if i==0 else BLACK,A=BLUE,B=AMBER)[key]
    material='tinned copper' if bare else 'tinned copper + MPPE'
    m.add(path.tag,tag(i,key)+' • '+('strip' if bare else 'jacket'),a,swatch,
          material,CUT,PARTS[key],role='internal')
    return data


def grip(m,length,start,ref,i):
    body=ring(6.8,5.4,start,length*X)
    m.add(ref,'Sleeve • installed tail',body,RED if not i else BLACK,
          ELASTOMER,'sleeve','CK-Sleeve-'+'PN'[i],role='internal')


def breakout(i):
    """Mated and packed use this identical preformed boot dress, in plug frame."""
    m=Model('Fanout'+'PN'[i],'Moving boot • insulated fanout')
    data=[]
    y=84.60+i*9
    grip(m,6.2,(-43.6,y,-.715),'Exit'+str(i+1),i)
    cuts={}
    for k in CORES:
        force=k=='F'
        vf,wf,_=CORES[k]
        x=-16.90 if force else -10.
        side=1. if k=='A' else -1.
        v=y if force else 84.6+side*1.5
        z=0. if force else -14.+3.*i
        name=tag(i,k)
        t=Bend((x+STRIP[k],v,z),-X,BARE[k],name+'_Crimp')
        t.line(STRIP[k])
        data+=wire(m,t,k,i,bare=True)
        f=Bend(t.p,-X,INS[k],name+'_Plug')
        if force:
            f.line(20.50)
        else:
            # The S has two different lead-ins because J110 is rotated.
            f.line(3.8+(5.2 if not i else 1.6))
            delta=V(0.,y+vf-v,-.715+wf-z)
            f.shift(delta/delta.Length,8.,delta.Length)
            f.line(f.p.x+37.4)
        assert (f.p-V(-37.4,y+vf,-.715+wf)).Length<1e-6
        f.line(6.20)
        data+=wire(m,f,k,i)
        cuts[k]=t.length+f.length
    return m,cuts,data


def bow(path,side,span,extra):
    """Symmetric four-arc spring of fixed span. Solve its exact excess."""
    assert extra>=0.
    if extra==0.:
        path.line(span)
        return
    low,high=0.,pi/2
    for _ in range(56):
        a=.5*(low+high)
        if span*(a/sin(a)-1.)>extra:
            high=a
        else:
            low=a
    radius=span/(4.*sin(a))
    assert radius>=(8. if path.d<2. else 19.1),radius
    before=path.p
    initial=path.length
    path.shift(side,radius,2.*radius*(1.-cos(a)))
    path.shift(-side,radius,2.*radius*(1.-cos(a)))
    assert abs(path.length-initial-span-extra)<1.e-7
    assert (path.p-before-X*span).Length<1.e-6


def flex(i,state,k):
    """Sliding core requirement between grips, including a residual bow."""
    values=[builder(i).developed(k) for builder in (packed,deployed)]
    value=values[0 if state=='Packed' else 1]
    return max(values)-value+(.09 if k=='F' else .45)


def force(m,i,state):
    """W101 ends at the B barrel. W102 goes to the insulated grip."""
    name=tag(i,'F')
    f=Bend((0.,0.,Z_POWER),X,INS['F'],name+'_Heel')
    f.line(SLEEVE)
    target=approach(i) if i else holder.B_END
    span=min(24.,target-SLEEVE)
    bow(f,-Y,span,flex(i,state,'F'))
    if i:
        f.toward(-Y,R_GLAND,WING-YAW[i])
        f.line(LEADIN+12.)
        assert (f.p-plugged(i).p).Length<1.e-6
        strip=holder.WET
    else:
        f.line(target-f.p.x)
        strip=holder.STRIP
    t=Bend(f.p,f.t,BARE['F'],name+'_Joint')
    t.line(strip)
    data=wire(m,f,'F',i)+wire(m,t,'F',i,bare=True)
    if not i:
        holder.inline(m)
        data+=holder.tails(m)[2]
    return f.length+t.length,data


def therm(i,state,k,drift,lap):
    """A and B form a sliding service bypass, never a jaw conductor."""
    vf,wf,od=CORES[k]
    sign=1. if vf<0. else -1.
    name=tag(i,k)
    f=Bend((0.,-vf,wf),X,od,name+'_Heel')
    f.line(SLEEVE)
    c=stock(i)
    p=c.move((LAP_START,sign*LANE+RT_Y,THERM_Z))-3.*c.u
    # N goes straight under the stock arm. P passes below the splice,
    # beside the holder flange, then drops to the insulated sensing bed.
    f.shift(-Z,8.,wf-(-5.35 if not i else p.z))
    bow(f,sign*Y,27.,flex(i,state,k)+drift)
    if not i:
        f.shift(-Y,36.,9.55)
        f.line(holder.BODY_X+holder.BODY_L+2.-f.p.x)
        f.shift(-Z,8.,f.p.z-p.z)
    # Approach the cabled side only. The other side can turn unimpeded.
    r=12.
    a=radians(YAW[i])
    dy=p.y-r*(1.-cos(a))-f.p.y
    f.shift(Y if dy>0 else -Y,26.,abs(dy))
    f.line(p.x-f.p.x-r*sin(a))
    f.toward(Y,r,YAW[i])
    assert (f.p-p).Length<1.e-6 and (f.t-c.u).Length<1.e-6
    f.line(3.+lap)
    t=Bend(f.p,c.u,BARE[k],name+'_Joint')
    t.line(3.)
    return f,t


def mouth(i,state,drift=0.,lap=0.):
    """Final jacket tangent to stock solder and insulated sense terminations."""
    pole='PN'[i]
    m=Model('Heel'+state+pole,'Clip • breakout and positive inline protection')
    grip(m,SLEEVE,O,'Sleeve',i)
    n,data=force(m,i,state)
    cuts={'F':n}
    for k in 'AB':
        f,t=therm(i,state,k,drift,lap)
        data+=wire(m,f,k,i)
        data+=wire(m,t,k,i,bare=True)
        cuts[k]=f.length+t.length
    return m,cuts,data


def catalogue_test():
    from sources import imported
    from clamp import stored,jaw
    plug=imported('Plug')
    for i in (0,1):
        m,cuts,rows=breakout(i)
        print('Plug',i,cuts)
        assert not m.strict()
        assert m.check()==([],[])
        conflicts=list(m.collisions(plug))
        assert not conflicts,conflicts
        for state,builder in zip(('Packed','Deployed'),(packed,deployed)):
            n,tail,table=mouth(i,state)
            full={k:round(cuts[k]+tail[k]+builder(i).developed(k),8) for k in CORES}
            print('Clamp',i,state,full,flush=True)
            n.merge(stored(i) if state=='Packed' else jaw(i,10.))
            assert not n.strict()
            assert n.check()==([],[])
            if state=='Packed':
                base=full
            assert base==full
            assert max(full.values())<650.
        plug.merge(m,prefix=str(i)+'_')


if __name__=='__main__':
    catalogue_test()
