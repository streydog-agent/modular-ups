"""Offline averaged L3.2 multiport study. SI internally. See README for boundaries."""
from pathlib import Path
import csv
from itertools import product
import numpy as np
from scipy.linalg import expm, eig, schur, solve_triangular
from scipy.optimize import brentq, minimize_scalar

OUT = Path(__file__).resolve().parent
W, T, V, ETA = 2*np.pi, 1e-3, 47.90, .88
CASES = dict(A=('HML',200), B=('HHHML',450), C=('H'*12+'LL',1500), D=('HHH',300))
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
        self.P = self.ac/.8 + 103
        v,rb,rh,rp,tp,lf = np.array([PACK[t] for t in self.active]).T
        self.q = q = ETA*v/V
        self.I = I = self.P/V/q.sum()
        self.g = self.P/V**2
        self.ga = 103/V**2
        self.C, self.esr, cn = (.120,.002438,.136) if case=='C' else (.032,.008127,.0408)
        if compact_esr is not None:
            assert case != "C"
            self.esr = compact_esr
        self.kp = W*12*cn
        self.ki = self.kp*W*2.4
        self.rb,self.rh,self.rp,self.tp,self.lf = rb*.001,rh*.001,rp*.001,tp*.001,lf*1e-6
        overlap = np.minimum.outer(self.pos,self.pos)
        trunk = .0004+.00035*overlap
        self.rpath = trunk+(.18 if corner=="stress" else .070)*np.eye(n)
        self.lpath = 20e-9*(1+overlap)+100e-9*np.eye(n)
        self.vleg = V+self.rpath@(I*q)+1.75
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
        cb = .000752 if self.protect else .00094
        self.co = cb+4.7e-6
        self.ro = ((.095 if self.protect else .033)/2*cb**2+.003*(4.7e-6)**2)/self.co**2
        for attr in ['L','rL','gain','pwm']:
            setattr(self,attr,np.broadcast_to(getattr(self,attr),(n,)))
        if load=='LC':
            self.rl,self.ll = (.0165,200e-6) if case=='C' else (.004,150e-6)
        else:
            self.rl,self.ll = 0.,0.
        self.gi = ((self.P-103)/V)/(V-self.rl*(self.P-103)/V)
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




def check_multiport(m):
    for f in (7,178,2300,14000):
        s = 1j*W*f
        zfromstates = -(m.out@np.linalg.solve(s*np.eye(len(m.A))-m.A,m.B[:,1:])+m.D)
        _,z = m.multiport(f)
        assert np.allclose(z[0],zfromstates,rtol=2e-8,atol=2e-10)


