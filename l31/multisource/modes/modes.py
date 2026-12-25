"""Offline averaged L3.1 multiport study. SI internally. See README for boundaries."""
from pathlib import Path
import csv
from itertools import product
import numpy as np
from scipy.linalg import expm, eig, schur, solve_triangular
from scipy.optimize import brentq, minimize_scalar

OUT = Path(__file__).resolve().parent
W, T, V, ETA = 2*np.pi, 1e-3, 48., .88
CASES = dict(A=('HML',200), B=('HHHML',450), C=('H'*12+'LL',1500))
# Loaded post V, battery R0 mOhm, lead mOhm, polarization mOhm & ms, lead uH
PACK = dict(H=(24.,10,15,5,10,.5), M=(18.,30,20,10,20,2), L=(12.,60,25,15,30,5))
RC, CC, CH = 534., 5.10e-6, 3.3e-9
KINT = .0024/(CC+CH)
KHF = .0024*RC*(CC/(CC+CH))**2
TC = RC*CC*CH/(CC+CH)
COS, RAD = np.cos(W*120*T), .94
NK = (1-2*RAD*COS+RAD**2)/(2-2*COS)


class Plant:
    """Perturbations about specified mean. Positive d draws current from C502."""
    def __init__(self, case, missing=0, load='flat', corner='nominal', compact_esr=None):
        self.case, self.missing, self.load, self.corner = case, missing, load, corner
        text, self.ac = CASES[case]
        self.pos = np.array([p for p in range(1,len(text)+1) if p != missing])
        self.active = ''.join(text[p-1] for p in self.pos)
        self.n = n = len(self.pos)
        self.dproj = np.eye(n)-np.ones((n,n))/n
        self.P = self.ac/.8 + 100
        v,rb,rh,rp,tp,lf = np.array([PACK[t] for t in self.active]).T
        self.q = q = ETA*v/V
        self.I = I = self.P/V/q.sum()
        self.g = self.P/V**2
        self.ga = 100/V**2
        self.C, self.esr, cn = (.120,.002438,.136) if case=='C' else (.032,.008127,.0408)
        if compact_esr is not None:
            assert case != "C"
            self.esr = compact_esr
        self.kp = W*12*cn
        self.ki = self.kp*W*2.4
        self.rb,self.rh,self.rp,self.tp,self.lf = rb*.001,rh*.001,rp*.001,tp*.001,lf*1e-6
        overlap = np.minimum.outer(self.pos,self.pos)
        trunk = .0004+.00035*overlap
        self.rpath = trunk+.020*np.eye(n)
        self.lpath = 20e-9*(1+overlap)+100e-9*np.eye(n)
        self.vleg = V+trunk@(I*q)+1.75
        self.cin = self.co = 470e-6
        self.ri = self.ro = .020
        self.L,self.rL,self.gain,self.pwm = 68e-6,.025,1.,5.05e-6
        self.protect = False
        if corner=='stress':
            self.cin=self.co=376e-6
            self.ri,self.ro=.005,.060
            self.L,self.rL,self.gain,self.pwm=54.4e-6,.015,1.2,1/90000+50e-9
            self.protect=True
        if corner in ('spread_free','spread_locked'):
            g = (self.pos-1)%3
            self.L = np.array([54.4,68.,81.6])[g]*1e-6
            self.rL = np.array([.015,.025,.060])[g]
            self.gain = np.array([1.2,1.,.8])[g]
            fs = np.array([90,100,110])[g]*1e3 if corner=='spread_free' else 100e3
            self.pwm = .5/fs+50e-9
        for attr in ['L','rL','gain','pwm']:
            setattr(self,attr,np.broadcast_to(getattr(self,attr),(n,)))
        if load=='LC':
            self.rl,self.ll = (.0165,200e-6) if case=='C' else (.004,150e-6)
        else:
            self.rl,self.ll = 0.,0.
        self.gi = ((self.P-100)/V)/(V-self.rl*(self.P-100)/V)
        if I>9:
            return
        # Reconcile net bus efficiency exactly, without double-counting path loss.
        residual = v-(self.rh+self.rL)*I-q*self.vleg
        assert min(residual)>0 and np.isclose((q*I).sum()*V,self.P)
        self.continuous()
        self.hold()

    def continuous(self):
        n = self.n
        p = (13+int(self.protect))*n + dict(flat=1,LP=2,LC=4)[self.load]
        # State coefficients as rows. Columns [state, common battery A, n local draws].
        basis = np.eye(p+1+n)
        cmd,d = basis[p:p+1],basis[p+1:]
        ifeed,vpol,vci,i,vco,j,ref,cs,gm,integ,comp,a,b = np.split(basis[:13*n],13)
        vs = basis[13*n:(13+int(self.protect))*n] if self.protect else cs
        bb = basis[(13+int(self.protect))*n:p]
        summed = j.sum(axis=0,keepdims=True)
        if self.load=='flat':
            v = (bb[:1]+self.esr*summed)/(1-self.esr*self.g)
            il = -self.gi*v
        else:
            il = bb[1:2]
            v = (bb[:1]+self.esr*(summed-il))/(1-self.esr*self.ga)
        dvb = (summed+self.ga*v-il)/self.C
        rest = [dvb]
        self.load_alpha = None
        if self.load=='LP':
            rest += [W*200*(-self.gi*v-il)]
        if self.load=='LC':
            cf,ia = bb[2:3],bb[3:4]
            vi = cf+.005*(il-ia)
            rest += [(v-vi-self.rl*il)/self.ll,(il-ia)/.0047,W*200*(-self.gi*vi-ia)]
            # Clamp the sending-end voltage for the standalone load pole check.
            stiff = np.vstack(rest[1:])[:,p-3:p].copy()
            stiff[0,0] = -(.005+self.rl)/self.ll
            self.load_alpha = np.linalg.eigvals(stiff).real.max()
        # Compensation with separate finite-bandwidth paths. [2/2] Pade timing.
        w = self.gain[:,None]*(integ+KHF*comp)
        u = w-12*b
        vin = vci+self.ri*(ifeed-i)
        iout = self.q[:,None]*i-(self.I/self.vleg)[:,None]*u
        out = vco+self.ro*(iout-j-d)
        vpost = -self.rb[:,None]*ifeed-vpol
        dx = [(vpost-self.rh[:,None]*ifeed-vin)/self.lf[:,None],
              (self.rp[:,None]*ifeed-vpol)/self.tp[:,None],(ifeed-i)/self.cin,
              (vin-self.rL[:,None]*i-self.q[:,None]*out+u)/self.L[:,None],
              (iout-j-d)/self.co,np.linalg.solve(self.lpath,out-v-self.rpath@j),
              (cmd-ref)/1e-6,W*10e6*(i-cs),W*4e6*(ref-vs-gm),
              KINT*gm,(gm-comp)/TC,b/self.pwm[:,None],(w-6*b-12*a)/self.pwm[:,None]]
        if self.protect:
            dx += [W*20e3*(cs-vs)]
        rows = np.vstack(dx+rest)
        assert len(rows)==p
        self.A,self.B = rows[:,:p],rows[:,p:]
        self.out,self.D = out[:,:p],out[:,p+1:]
        self.obs = np.vstack([v,il,vpost.sum(axis=0)])[:,:p]
        self.branch,self.inductor = j[:,:p],i[:,:p]

    def hold(self):
        p,m = self.B.shape
        aug = np.zeros((p+m,p+m))
        aug[:p,:] = np.hstack([self.A,self.B])
        step = expm(T*aug)[:p,:]
        self.phi,self.gamma = step[:,:p], step[:,p:]

    def close(self,delay=1,ff=20,notch=True,adapt=False):
        """Sample v, line current and optional sum of post voltages at tick start."""
        p = len(self.A)
        size = p+2+4*notch+adapt+delay
        basis = np.eye(size)
        obs = self.obs@basis[:p]
        pi,ffstate = basis[p:p+2]
        states = []
        measured = obs[:2]
        if notch:
            d1,d2 = basis[p+2:p+4],basis[p+4:p+6]
            measured = NK*obs[:2]+d1
            states += [-2*COS*NK*obs[:2]+2*RAD*COS*measured+d2,NK*obs[:2]-RAD**2*measured]
        v,il = measured
        h,b = lp(ff)
        f = b*il+ffstate
        request = (self.g-self.kp)*v+pi+f
        if adapt:
            ha,ba = lp(20)
            filt = ba*obs[2]+basis[p+2+4*notch]
            request -= self.I*ETA/V*filt
            states += [ha*filt+ba*obs[2]]
        command = request/self.q.sum()
        pipeline = np.vstack([basis[size-delay:],command])
        xnext = self.phi@basis[:p]+self.gamma[:,:1]@pipeline[:1]
        ac = np.vstack([xnext,pi-T*self.ki*v,h*f+b*il,*states,pipeline[1:]])
        bc = np.vstack([self.gamma[:,1:],np.zeros((size-p,self.n))])
        cc = self.out@basis[:p]
        assert ac.shape==(size,size)
        return ac,bc,cc

    def multiport(self,f):
        """Analytic continuous n-port. Frozen supervisor with local loops closed."""
        s = (1j*W*np.atleast_1d(f))[:,None]
        w = self.pwm*s
        k = self.gain*(KINT/s+KHF/(1+TC*s))*(12-6*w+w*w)/(12+6*w+w*w)
        k /= (1+s/(W*4e6))*(1+s/(W*10e6))
        if self.protect:
            k /= (1+s/(W*20e3))
        zf = self.rb+self.rh+self.rp/(1+s*self.tp)+s*self.lf
        zin = self.rL+s*self.L+1/(1/zf+1/(self.ri+1/(s*self.cin)))
        ys = 1/(self.ro+1/(s*self.co))+self.q*(self.q+(self.I/self.vleg)*k)/(zin+k)
        yi = -self.gi if self.load=='flat' else -self.gi/(1+s/(W*200))
        if self.load=='LC':
            yi += 1/(.005+1/(s*.0047))
            yi = yi/(1+(self.rl+s*self.ll)*yi)
        zhead = 1/(yi-self.ga+1/(self.esr+1/(s*self.C)))
        zp = self.rpath+self.lpath*s[:,:,None]+zhead[:,:,None]
        sensitivity = np.linalg.inv(np.eye(self.n)+zp*ys[:,None,:])
        return sensitivity,sensitivity@zp


def lp(hz):
    w = np.pi*T*hz
    return (1-w)/(1+w),w/(1+w)


def norm(x):
    return np.linalg.svd(x,compute_uv=False)[...,0]


def transfer(a,b,c,d=0.):
    """Schur solve keeps closely spaced and nearly zero discrete poles."""
    tr,u = schur(a,output='complex')
    bb,cc = u.conj().T@b,c@u
    def h(z):
        mat = -tr
        mat[np.diag_indices(len(tr))] += z
        return cc@solve_triangular(mat,bb,check_finite=False)+d
    return h


def loop_metrics(m,delay=1,ff=20,notch=True,adapt=False):
    plant = transfer(m.phi,m.gamma[:,:1],m.obs)
    h,b = lp(ff)
    ha,ba = lp(20)
    def loop(f):
        z = np.exp(1j*W*T*f)
        v,il,vp = plant(z)[:,0]
        num = (m.kp+m.ki*T/(z-1)-m.g)*v-b*(z+1)/(z-h)*il
        if notch:
            num *= NK*(z*z-2*COS*z+1)/(z*z-2*RAD*COS*z+RAD**2)
        if adapt:
            num += m.I*ETA/V*ba*(z+1)/(z-ha)*vp
        return num*z**(-delay)/m.q.sum()
    grid=np.geomspace(.01,500,600)
    val=np.array([loop(f) for f in grid])
    ix=np.flatnonzero(np.diff(np.sign(abs(val)-1)))
    assert len(ix)==1
    fc=brentq(lambda f:abs(loop(f))-1,*grid[ix[0]:ix[0]+2])
    pm=np.angle(-loop(fc),deg=True)
    gm=[]
    for k in np.flatnonzero(np.diff(np.sign(val.imag))):
        x=brentq(lambda f:loop(f).imag,*grid[k:k+2])
        if loop(x).real < -1e-8:
            gm.append(-20*np.log10(abs(loop(x))))
    if val[-1].real<0:
        gm.append(-20*np.log10(abs(val[-1])))
    return fc,pm,min(v for v in gm if v>0),max((v for v in gm if v<0),default=None)



def dump(name, rows):
    def render(x):
        return format(x,'.11g') if isinstance(x,(float,np.floating)) else x
    with (OUT/(name+'.csv')).open('w') as fp:
        w = csv.writer(fp,lineterminator='\n')
        for row in rows:
            w.writerow(map(render,row))


def mode_rows(m):
    poles,vec = eig(m.A)
    # The one slow positive real pole is expected when the supervisor is absent.
    assert np.count_nonzero(poles.real>=0)==1 and 0 < poles.real.max() < 2
    active = np.flatnonzero((poles.imag>W*500)&(poles.imag<=W*20000))
    for k in active[np.argsort(poles.imag[active])]:
        j = m.branch@vec[:,k]
        i = m.inductor@vec[:,k]
        x,y = np.argsort(abs(j))[-2:][::-1]
        yield [m.case,m.missing,m.corner,poles[k].real,poles[k].imag/W,-poles[k].real/abs(poles[k]),
               abs(j.sum())/abs(j).sum(),abs(i.sum())/abs(i).sum(),m.pos[x],m.pos[y],
               abs(j[y]/j[x]),np.angle(j[y]/j[x],deg=True),np.linalg.norm(j)**4/sum(abs(j)**4)]


def check_multiport(m):
    for f in (7,178,2300,14000):
        s = 1j*W*f
        zfromstates = -(m.out@np.linalg.solve(s*np.eye(len(m.A))-m.A,m.B[:,1:])+m.D)
        _,z = m.multiport(f)
        assert np.allclose(z[0],zfromstates,rtol=2e-8,atol=2e-10)


def sampled_impedance(m,ac,bc,cc):
    h=transfer(ac,bc,cc,m.D)
    def z(f):
        return -h(np.exp(1j*W*T*f))
    # Independent direct solve at the digital notch and a non-notch frequency.
    for f in (17,120):
        mat = np.exp(1j*W*T*f)*np.eye(len(ac))-ac
        assert np.allclose(z(f),-(cc@np.linalg.solve(mat,bc)+m.D),rtol=1e-7,atol=2e-9)
    return z


def impedance(m,z,trace):
    proj=m.dproj
    fs = np.unique(np.r_[np.geomspace(.1,500,181),120,10,15])
    fh = np.geomspace(100,20000,421)
    low = np.array([z(f) for f in fs])
    sens,high = m.multiport(fh)
    def add(tag,ports,freq,sensitivity):
        sv,svd = norm(ports),norm(proj@ports@proj)
        for k,f in enumerate(freq):
            trace.append([m.case,m.missing,tag,f,sv[k],svd[k],sensitivity[k]])
    if m.missing==0:
        add('sampled',low,fs,[None]*len(fs))
        add('held',high,fh,1/norm(sens))
    k=norm(low).argmax()
    fit=minimize_scalar(lambda f:-norm(z(f)),bounds=(fs[k-1],fs[k+1]),method='bounded')
    assert fit.success
    # Band-limited differential response and minimum return difference on fixed grids.
    dist=1/norm(sens)
    return [-fit.fun,fit.x,norm(proj@low@proj).max(),dist.min(),fh[dist.argmin()],
            norm(proj@high@proj).max(),norm(proj@sens@proj).max()]


def radius(m,options):
    a,_,_=m.close(*options)
    z=np.linalg.eigvals(a)
    pair=[None,None]
    if m.load=='LC':
        select=z[(abs(z)>.80)&(np.angle(z)>W*T*145)&(np.angle(z)<W*T*225)]
        assert len(select)==1
        pair=[np.log(abs(select[0]))/T,np.angle(select[0])/(W*T)]
    return [m.case,m.missing,m.load,m.corner,m.esr*1000,*options,m.load_alpha,max(abs(z)),*pair]


def sensitivity(base):
    key=(base.case,base.missing)
    for delay in (0,1,2):
        for adapt in (False,True):
            yield radius(base,(delay,20,True,adapt))
    lpmodel=Plant(*key,load='LP')
    yield radius(lpmodel,(1,20,True,False))
    for low in (False,True):
        if low and base.case=='C':
            continue
        lc=Plant(*key,load='LC',compact_esr=.002 if low else None)
        assert lc.load_alpha<0
        for delay,ff,notch in product((1,2,3),(20,120),(True,False)):
            yield radius(lc,(delay,ff,notch,False))


def gain_check(a,metrics):
    # At a one-tick delay the final state is the held command for the next tick.
    for margin in metrics[2:]:
        for factor in (.99,1.,1.01):
            test=a.copy()
            test[-1]*=10**(factor*margin/20)
            rho=max(abs(np.linalg.eigvals(test)))
            if factor==1:
                assert abs(rho-1)<2e-8
            else:
                assert (rho>1)==(factor>1)


def boundary(m):
    # Deliberately straddle the low-ESR synthetic filter damping threshold.
    def resonance(esr_mohm,ff=120):
        lc=Plant(m.case,m.missing,'LC',compact_esr=esr_mohm*.001)
        return radius(lc,(2,ff,True,False))[-2:]
    critical=brentq(lambda x:resonance(x)[0],2.,8.127)
    assert abs(resonance(critical)[0])<1e-5
    return [m.case,m.missing,critical,3.8,*resonance(3.8),*resonance(3.8,20)]


def matrices(m,z):
    for f in (10,120,2949.53):
        mat = z(f) if f<500 else m.multiport(f)[1][0]
        for i,pi in enumerate(m.pos):
            for j,pj in enumerate(m.pos):
                yield [m.case,'sampled' if f<500 else 'held',f,pi,pj,mat[i,j].real,mat[i,j].imag]


def main():
    equi = ['case omitted_slot omitted_pack active AC_W bus_W needed_A command_margin_A floor_W status'.split()]
    basic = [('case omitted_slot max_radius dominant_real_per_s dominant_Hz crossover_Hz PM_deg GM_up_dB '
              'GM_down_dB held_max_real_per_s min_osc_zeta sampled_Zmax_ohm sampled_peak_Hz sampled_Zdiff_max_ohm '
              'held_sigma_min_I_plus_L held_min_Hz held_Zdiff_max_ohm held_Sdiff_max').split()]
    modes = [('case omitted_slot corner real_per_s Hz damping branch_sum_fraction inductor_sum_fraction '
              'strongest_slot second_slot amplitude_ratio phase_difference_deg effective_participants').split()]
    timing = [('case omitted_slot load corner bank_ESR_mohm transport_ms FF_Hz notch post_tracking '
               'stiff_filter_max_real_per_s max_radius LC_real_per_s LC_Hz').split()]
    ports = ['case controller Hz response_slot draw_slot Z_real_ohm Z_imag_ohm'.split()]
    limits = [('case omitted_slot critical_ESR_mohm test_ESR_mohm '
               'wide_real_per_s wide_Hz narrow_real_per_s narrow_Hz').split()]
    trace = ['case omitted_slot controller Hz Zmax_ohm Zdiff_ohm sigma_min_I_plus_L'.split()]
    spread = [('case omitted_slot corner max_radius crossover_Hz PM_deg GM_up_dB GM_down_dB '
               'min_osc_zeta min_osc_zeta_Hz').split()]
    for case,(text,ac) in CASES.items():
        for missing in range(len(text)+1):
            m=Plant(case,missing)
            state='infeasible' if m.I>9 else ('nominal_only' if m.I>8.9 else 'within_current_cap')
            lost=text[missing-1] if missing else ''
            equi.append([case,missing,lost,m.active,ac,m.P,m.I,9-m.I,8.9*V*m.q.sum(),state])
            if m.I>9:
                continue
            check_multiport(m)
            acd,bcd,ccd=m.close()
            zp=np.linalg.eigvals(acd)
            dom=zp[np.argmax(abs(zp))]
            assert abs(dom)<1
            z=sampled_impedance(m,acd,bcd,ccd)
            mm=list(mode_rows(m))
            modes.extend(mm)
            metrics=loop_metrics(m)
            gain_check(acd,metrics)
            if missing==0:
                ports.extend(matrices(m,z))
            if case!='C':
                limits.append(boundary(m))
            basic.append([case,missing,abs(dom),np.log(abs(dom))/T,abs(np.angle(dom))/(W*T),
                          *metrics,np.linalg.eigvals(m.A).real.max(),min(r[5] for r in mm),
                          *impedance(m,z,trace)])
            timing.extend(sensitivity(m))
            for corner in ('spread_free','spread_locked','stress'):
                test=Plant(case,missing,corner=corner)
                check_multiport(test)
                mm=list(mode_rows(test))
                modes.extend(mm)
                worst=min(mm,key=lambda row:row[5])
                rad=max(abs(np.linalg.eigvals(test.close()[0])))
                assert rad<1
                spread.append([case,missing,corner,rad,*loop_metrics(test),worst[5],worst[4]])
        print('Finished',case,flush=True)
    assert len(equi)==26 and len(basic)==20
    assert all(row[-3]<1 for row in timing[1:] if row[6]==20)
    assert any(row[-3]>1 for row in timing[1:] if row[5]==2 and row[7])
    for name,rows in [('Equilibria',equi),('Coupled',basic),('Modes',modes),
                      ('Timing',timing),('Impedance',trace),('Spread',spread),
                      ('Matrices',ports),('Boundary',limits)]:
        dump(name,rows)


if __name__=='__main__':
    main()
