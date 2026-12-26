"""Offline R2 source, passive ripple paths, single loss, discharge and hard-short probes."""
from spectrum import D,np,save,read,cut,level,T
from itertools import product
from math import sqrt,log,pi,exp
from scipy.linalg import expm
from scipy.optimize import minimize_scalar
UPPER=1.20*1.30
CIN=10*47*UPPER+2.2*1.2
COUT=8*120*UPPER+16
def sheet(board):
    m=[r for r in read(D/'Matrices.csv') if r['board']==board and r['grid_mm']=='0.15']
    n=8 if board=='Power' else 12
    z=np.array([float(r['hot_mohm']) for r in m]).reshape(2,n,n)*.001
    assert np.allclose(z,z.transpose(0,2,1))
    return z

def ripple():
    harness={r['part']:float(r['R100_mOhm'])*.001 for r in read(D.parent/'source-wiring/Lengths.csv')}
    rfront=harness['M560']+harness['M561']
    rback=harness['M05']+harness['M06']+harness['M08']
    pos,neg=sheet('Control');rows=[]
    # Q561 drain and J563 return are the reference pair. Excite current demand there.
    # First port is incoming cable. Second is C551. Others are C7951 through 60.
    for kind,(rb,lb,c,esr,extra,lback,lp,ld) in {
        'close':(.010,.5,47,40,4,100,1,7),
        'far':(.085,4.5,37.6,40,8,300,3,14),
        'tired':(.085,4.5,26.32,80,12,500,5,16),
        'unequal':(.085,4.5,37.6,40,8,300,3,14)
    }.items():
        for f,load in [(120.,1.),(67500.,6.),(100000.,6.),(100000.,8.),(110000.,8.),(100000.,2.205882/(2*sqrt(3)))]:
            s=2j*pi*f
            ratio=.15 if f==120 else .75 if f<100000 else 1
            # Per-device parasitics span a 2:1 range, preserving a common network inductance.
            cb=np.ones(10)*c*1e-6
            rr=np.ones(10)*esr*1e-3
            ll=np.linspace(ld*.7,ld*1.3,10)*1e-9
            if kind=='unequal':cb[0]=56.4e-6;rr[0]/=2;ll[0]/=2
            if f==120.:rr=(.2 if kind=='tired' else .1)/(abs(s)*cb)
            zp=np.r_[rb+rfront+s*lb*1e-6, .006+s*1.5e-9+1/(s*1e-6), rr+s*ll+1/(s*cb)]
            z=pos+neg+np.diag(zp)+s*lp*1e-9
            for missing in (0,1,6,10):
                use=np.ones(12,bool)
                if missing:use[missing+1]=False
                q=np.zeros(12,complex)
                q[use]=np.linalg.solve(z[np.ix_(use,use)],np.ones(use.sum()))
                v=load/q.sum()
                current=v*q
                assert abs(current.sum()-load)<1e-8
                assert abs((z@current)[use]-v).max()<1e-8
                cu1=float((current.conj()@pos@current).real)
                cu2=float((current.conj()@neg@current).real)
                assert abs((abs(current)**2*zp.real).sum()+cu1+cu2-load*v.real)<1e-7
                amps=abs(current[2:])
                total=v+load*(rback+s*lback*1.e-9)
                rows.append(dict(span=kind,Hz=f,probe_rms_A=load,open_ref='C'+str(7950+missing) if missing else 'none',
                    cable_A=abs(current[0]),C551_A=abs(current[1]),highest='C'+str(7951+int(amps.argmax())),
                    hybrid_A=amps.max(),equiv_A=amps.max()/ratio,nominal_1p4A_room=1.4-amps.max()/ratio,
                    input_Vpp=2*sqrt(2)*abs(v),through_W01_Vpp=2*sqrt(2)*abs(total),
                    boost_cu_W=cu1,return_cu_W=cu2,hybrid_W=np.dot(rr,amps**2),hotspot_W=max(rr*amps**2),
                    M05_M06_M08_W=load**2*rback,M06_mV=load*harness['M06']*1000))
    save(D/'Input.csv',rows)
    # Polarization and actual PCB spreading of HV hybrids at imposed displacement current.
    p,g=sheet('Power');rows=[]
    for count,f,imposed,spread in product([8,7],[67500,100000],[6,8],[0,1]):
        s=2j*pi*f
        c=np.full(count,96.e-6);r=np.full(count,.030);l=np.linspace(6,12,count)*1.e-9
        if spread:c[0]*=1.5;r[0]*=.5;l[0]*=.5
        z=(p+g)[:count,:count]+np.diag(r+s*l+1/(s*c))+s*3e-9
        i=np.linalg.solve(z,np.ones(count));v=imposed/i.sum();i*=v
        cu=float((i.conj()@(p+g)[:count,:count]@i).real)
        assert abs(cu+np.dot(abs(i)**2,r)-v.real*imposed)<1e-8
        eq=abs(i).max()/(1 if f>=1e5 else .75)
        rows.append(dict(active=count,frequency=f,imposed_A=imposed,spread=spread,
            hottest='C'+str(7901+int(abs(i).argmax())),max_rms_A=abs(i).max(),equivalent_A=eq,room_A=2.-eq,
            copper_W=cu,individual_W=max(r*abs(i)**2),total_heat_W=v.real*imposed,rms_V=abs(v)))
    save(D/'Path.csv',rows)

def short():
    # Isolated charged, series RLC, ideal short. No fuse, replenishment or arc credit.
    rows=[]
    for loc,C,V in [('input',CIN,32),('local',COUT,52.5),
                    ('one_input',47*UPPER,32),('one_local',120*UPPER,52.5)]:
        for r,l in product([.005,.025,.100],[10e-9,100e-9,1e-6]):
            c=C*1e-6;z=np.array([[0.,-1/c],[1/l,-r/l]])
            start=np.array([V,0.])
            a=r/(2*l);w=1/sqrt(l*c)
            if w>a:
                b=sqrt(w*w-a*a);t=np.arctan2(b,a)/b;stop=pi/b
            elif w<a:
                b=sqrt(a*a-w*w);t=.5*log((a+b)/(a-b))/b;stop=None
            else:t=1/a;stop=None
            vp,ip=expm(z*t)@start
            assert abs(vp-r*ip)<1.e-6
            end=min(5.e-6,stop or 1.)
            ve,ie=expm(z*end)@start
            loss=(c*(V*V-ve*ve)-l*ie*ie)/2
            rev=(expm(z*stop)@start)[0] if stop else 0.
            rows.append(dict(node=loc,C_uF=C,V=V,R_mohm=1000*r,L_nH=1e9*l,stored_J=.5*c*V*V,
                 peak_A=ip,peak_us=t*1e6,before_5us_or_zero_I2t=loss/r,first_reversal_V=rev))
    save(D/'Short.csv',rows)

def storage():
    rows=[]
    for n,base in [(0,0),(1,0),(3,50),(14,110),(14,160),(16,160),(16,163.2)]:
        for k in (0,n) if n else (1,):
            C=base+(COUT*n+CIN*k)/1000
            current=.1792 if n==3 else .6717 if n>3 else 0
            estimate=current+.6048*n+.235*k+2*32/621.9*n
            for leakage in (1.,estimate,4.):
                residual=.07801;R=22.22;offset=leakage*R/1e3
                time=R*C*1.e-3*log((32-offset)/(residual-offset))+.1 if residual>offset else 'unreachable'
                rows.append(dict(head_mF=base,local=n,input=k,total_mF=C,margin_mF=180-C,
                    assumed_mA=leakage,end_mV=offset*1e3,ideal_s=time,ideal_resistor_J=C/1000*32**2/2))
    save(D/'Charge.csv',rows)
    rows=[]
    for key,c,u in [('input',CIN,32),('local',COUT,52.5),('one_input',47*UPPER,32),('one_local',120*UPPER,52.5)]:
        for r,supply in product([10000,6800],[0,50e-6,100e-6]):
            v=r*1.01*supply
            t=r*1.01*c*1e-6*log((u-v)/(.5-v)) if v<.5 else 'unreachable'
            rows.append(dict(node=key,C_uF=c,ohms=r,feed_uA=supply*1e6,initial_J=.5*c*1e-6*u*u,
                 initial_W=u*u/(.99*r),floor_V=v,ideal_s=t))
    save(D/'Isolation.csv',rows)

def reject():
    rows=[]
    for count,c,t,edge in product((8,7,6,0),(120.,96.,67.2),(0,2,5,10),(.65,.9,1.5)):
        if count==0 and c!=120:continue
        C=count*c or 13.21
        I=27.;L=81.6;Vs=31.5;v=level(T,1)
        z=sqrt(L/C);phi=min(t/sqrt(L*C),np.arctan2(z*I,v-Vs))
        V=Vs+(v-Vs)*np.cos(phi)+z*I*np.sin(phi)
        amps=I*np.cos(phi)-(v-Vs)/z*np.sin(phi)
        crest=sqrt(V*V+(L*amps**2+32**2)/C)
        work=C*Vs*(V-v)*.001
        assert abs(.5*C*(crest*crest-v*v)*.001-(.5*L*I**2*.001+.512+work))<1e-8
        bound=cut(C,edge,t)
        assert crest+edge<=bound+1e-7
        rows.append(dict(count=count,each_uF=c if count else 'all lost',effective_uF=C,edge_V=edge,cut_us=t,
              headroom_mJ=C*((52.5-edge)**2-v*v)*.0005,winding_mJ=L*I**2*.0005,
              post_mJ=work,extra_mJ=.512,exact_V=crest+edge,constant_current_bound_V=bound,
              reserve_V=52.5-bound))
    save(D/'Rejection.csv',rows)
if __name__=='__main__':ripple();storage();short();reject()
