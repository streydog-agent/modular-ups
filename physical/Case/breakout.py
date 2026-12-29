"""JBAT1 and J110 to the external jaw seats, terminal revision 77bcf27."""
from datum import *
from loom import CORES,packed,deployed,trace

STRIP={'F':5.5,'A':2.70,'B':2.70}
BARE={'F':2.794,'A':.62,'B':.62}
INS={'F':3.46,'A':1.30,'B':1.30}
PARTS={'F':'C3-K10','A':'C3-FLEX-24','B':'C3-FLEX-24'}
ELASTOMER='braided silicone'
POT='dielectric epoxy'
THERM_Z=-6.50
RT_Y=-5.90
LANE=2.45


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


def mouth(i,state,drift=0.,lap=0.):
    """Insulated jaw wiring in local jaw frame. One slider per wire."""
    pole='PN'[i]
    m=Model('Heel'+state+pole,'Clamp • captured breakouts')
    data=[]
    cuts={}
    grip(m,12.,O,'Sleeve',i)
    for k,(vf,wf,od) in CORES.items():
        name=tag(i,k)
        f=Bend((0.,-vf,wf),X,od,name+'_Heel')
        f.line(12.)
        excess=flex(i,state,k)
        if k=='F':
            bow(f,-Y,24.,excess)
            strip=7.50
            goal=(36.,0.,.715)
        else:
            sign=1. if vf<0. else -1.
            f.shift(-Z,8.,wf-THERM_Z)
            bow(f,sign*Y,27.,excess+drift)
            f.shift(sign*Y,8.,LANE-abs(vf))
            f.line(59.50+lap-f.p.x)
            strip=3.
            goal=(59.50+lap,sign*LANE,THERM_Z)
        assert (f.p-V(goal)).Length<1.e-6
        t=Bend(f.p,X,BARE[k],name+'_Joint')
        t.line(strip)
        data+=wire(m,f,k,i)
        data+=wire(m,t,k,i,bare=True)
        cuts[k]=f.length+t.length
    return m,cuts,data


def catalogue_test():
    from sources import imported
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
            assert not n.strict()
            assert n.check()==([],[])
            if state=='Packed':
                base=full
            assert base==full
            assert max(full.values())<650.
        plug.merge(m,prefix=str(i)+'_')


if __name__=='__main__':
    catalogue_test()
