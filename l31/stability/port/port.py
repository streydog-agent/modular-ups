"""Offline averaged small-signal screens at BUS48. Run with Python 3.10+ and NumPy."""
from dataclasses import dataclass, replace
from itertools import product
from pathlib import Path
import csv
import numpy as np

OUT = Path(__file__).resolve().parent
TAU = 2 * np.pi
T = .001


@dataclass(frozen=True)
class Kit:
    name: str
    watts: int
    cans: int
    min_mF: float
    max_mF: float
    floor_W: float

    @property
    def nominal(self):
        return .0068 * self.cans

    @property
    def esr(self):
        return .20 / (TAU * 120 * self.nominal * .80)


KITS = (Kit('3H', 300, 6, 32., 50., 563.904),
        Kit('4H stress', 450, 6, 32., 50., 751.872),
        Kit('12H + 2L', 1500, 20, 120., 160., 2443.584))


@dataclass(frozen=True)
class Run:
    kit: Kit
    V: float = 48.
    mF: float = 0.        # 0 selects effective minimum
    mohm: float = 0.      # 0 selects tan-delta estimate
    source: str = 'VtimesI'
    ff: float = 20.       # Hz, zero freezes small-signal FF
    delay: float = 1.     # ms transport, excludes ZOH
    inner: float = 5000.
    inv: float = 200.     # Hz, zero selects flat negative incremental Y
    scale: float = 1.     # PI gain multiplier
    separate: bool = False
    notch: bool = False
    # Hypothetical inverter input network (uH, mF, series mOhm, capacitor mOhm).
    filt: tuple = ()

    @property
    def cap(self):
        return (self.mF or self.kit.min_mF) * 1e-3

    @property
    def esr(self):
        return self.mohm * .001 or self.kit.esr

    @property
    def p0(self):
        return self.kit.watts / .8 + 100

    @property
    def kp(self):
        return TAU * 12 * self.kit.nominal * self.scale

    def info(self):
        return dict(kit=self.kit.name, ac_W=self.kit.watts, dc_W=self.p0, mean_V=self.V,
                    C_mF=self.cap*1000, ESR_mohm=self.esr*1000, source=self.source,
                    FF_Hz=self.ff, delay_ms=self.delay, inner_Hz=self.inner,
                    CPL_Hz=self.inv, Kp_A_V=self.kp, Ki_A_Vs=self.kp*TAU*2.4,
                    separate_100W=self.separate, notch=self.notch)


def inverter(r, s):
    """Yin at cut, disturbance current transmission and standalone RHP poles."""
    tau = 1/(TAU*r.inv) if r.inv else 0.
    g = (r.p0 - (100 if r.separate else 0))/r.V**2
    if not r.filt:
        return -g/(1+s*tau), 1., 0
    L, C, R, Rc = np.array(r.filt)*[1e-6, 1e-3, 1e-3, 1e-3]
    # Refer the 80% budget to BUS48, including series I^2 R. Local P is lower.
    I0 = r.kit.watts/.8/r.V
    assert r.separate
    g = I0/(r.V - R*I0)
    # Local shunt admittance p/q. Series lead gives Yinput=p/(q+Zlead*p).
    p = [C*tau, C-g*Rc*C, -g]
    q = [tau*Rc*C, tau+Rc*C, 1]
    h = np.polyadd(q, np.polymul([L, R], p))
    poles = np.roots(h)
    assert np.min(np.abs(poles.real)) > 1e-6
    return np.polyval(p,s)/np.polyval(h,s), np.polyval(q,s)/np.polyval(h,s), int(sum(poles.real>0))


def response(r, f):
    """Continuous first harmonic of a delay + ZOH system. PI remains continuous."""
    s = 1j*TAU*f
    Yb = s*r.cap/(1+s*r.cap*r.esr)
    G = r.p0/r.V**2
    Ga = 100/r.V**2 if r.separate else 0.
    D = np.exp(-s*(r.delay*.001+T/2))*np.sinc(f*T)/(1+s/(TAU*r.inner))
    N = 1.
    if r.notch:
        a = s/(TAU*120)
        N = (a*a+1)/(a*a+a/3+1)
    F = N/(1+s/(TAU*r.ff)) if r.ff else 0.
    K = r.kp*(1+TAU*2.4/s)
    # 'power' omits V multiplication. 'bus_I' idealizes regulated bus current.
    beta = {'VtimesI': 1-D*N, 'power': 1., 'bus_I': 0.}[r.source]
    A = Yb + G*beta + D*N*K - Ga
    Zs = (1-D*F)/A
    Yin, trans, n_load = inverter(r, s)
    M = Zs*Yin
    return dict(Zs=Zs, Yin=Yin, M=M, ref=A/(Yb+K), n_load=n_load, Yb=Yb,
                G=G, Ga=Ga, D=D, N=N, F=F, K=K, trans=trans)


def rhp(z):
    # Clockwise contour. Start and end at positive real values, conjugate symmetry.
    phi = np.unwrap(np.angle(z))
    count = -(phi[-1]-phi[0])/np.pi
    assert abs(count-round(count)) < .001 and np.max(abs(np.diff(phi))) < np.pi/2
    return round(count)


def margins(r, freq):
    q = response(r, freq)
    M = q['M']
    k = np.argmax(abs(M))
    j = np.argmin(abs(1+M))
    ns = rhp(q['ref'])
    nc = ns + q['n_load'] + rhp(1+M)
    assert min(ns, nc) >= 0
    return dict(**r.info(), Zs_peak_ohm=max(abs(q['Zs'])),
                ratio_max=abs(M[k]), ratio_dB=20*np.log10(abs(M[k])),
                peak_Hz=freq[k], peak_phase_deg=np.angle(M[k], deg=True),
                min_return_distance=abs(1+M[j]), nearest_Hz=freq[j],
                source_RHP=ns, load_RHP=q['n_load'], coupled_RHP=nc,
                small_gain_screen=ns==q['n_load']==0 and abs(M[k])<1)


def ripple(r):
    q = response(r, 120.)
    idist = r.kit.watts/.8/r.V
    v = -q['Zs']*q['trans']*idist/(1+q['M'])
    i = q['trans']*idist + q['Yin']*v
    ib = q['Yb']*v
    ictrl = q['F']*i - q['K']*q['N']*v
    # Actual measured-voltage multiplication as in §17. Only apply to this mode.
    assert r.source == 'VtimesI'
    req = r.V*(ictrl + q['G']*q['N']*v)
    isrc = q['D']*req/r.V - q['G']*v
    assert abs(isrc - (ib+i-q['Ga']*v)) < 1e-10
    floor = r.kit.floor_W
    return dict(**r.info(), passive_Vpp=2*idist/abs(q['Yb']), Vpp=2*abs(v),
                crest_V=r.V+abs(v), trough_V=r.V-abs(v),
                bank_rms_A=abs(ib)/np.sqrt(2), can_rms_A=abs(ib)/np.sqrt(2)/r.kit.cans,
                bank_ESR_W=abs(ib)**2*r.esr/2, source_rms_ac_A=abs(isrc)/np.sqrt(2),
                req_amp_W=abs(req), req_min_W=r.p0-abs(req), req_max_W=r.p0+abs(req),
                floor_W=floor, floor_covers_sine=abs(req)<=min(r.p0,floor-r.p0),
                pp_under_limit=2*abs(v)<=1.2, pickup_crossed=r.V+abs(v)>=48.9,
                release_crossed=r.V-abs(v)<=48.4)


def emit(name, rows):
    with (OUT/(name+'.csv')).open('w', newline='') as fp:
        w = csv.DictWriter(fp, fieldnames=rows[0].keys(), lineterminator='\n')
        w.writeheader()
        for row in rows:
            w.writerow({k:format(x, '.9g') if isinstance(x,(float,np.floating)) else x
                        for k,x in row.items()})


def grid(n=1):
    return np.unique(np.r_[np.geomspace(.00001,1e5,10000*n),120.])


def resonance_root(r, hz):
    """Independent local complex zero of 1+M with D analytically continued."""
    def fun(s):
        q = response(r,s/(1j*TAU))
        return q['Zs']+1/q['Yin']
    s = 1j*TAU*hz
    for _ in range(25):
        v = fun(s)
        if abs(v)<1e-10:
            return s
        s -= v*.002/(fun(s+.001)-fun(s-.001))
    raise ArithmeticError('root not converged')


def filters():
    rows = []
    expansion = [Run(KITS[-1],separate=True,delay=d,ff=ff,filt=(200,4.7,R,5))
                 for d,ff,R in product((1.,3.),(20.,120.),(10.,16.5,20.,30.))]
    compact = [Run(KITS[0],separate=True,delay=d,ff=ff,mohm=m,filt=(150,4.7,4.,5))
               for d,ff,m in product((1.,2.),(20.,120.),(2.,0.))]
    for r in expansion + compact:
        hz = 161. if r.kit.watts==1500 else 204.
        result = None
        for step in (.01,.005):
            # Resolve the narrow passive peak and the closest approach to -1.
            f = np.unique(np.r_[grid(),np.arange(hz-22,hz+22,step)])
            a = margins(r,f)
            if result:
                assert result['coupled_RHP']==a['coupled_RHP']
                assert abs(result['ratio_max']/a['ratio_max']-1)<.001
                assert abs(result['min_return_distance']-a['min_return_distance'])<.001
            result = a
        root = resonance_root(r,hz)
        assert (root.real > 0) == (a['coupled_RHP']>0)
        rows.append(dict(L_uH=r.filt[0],Cf_mF=r.filt[1],R_mohm=r.filt[2],Rc_mohm=r.filt[3],
                         pole_per_s=root.real,pole_Hz=root.imag/TAU,**a))
    assert any(a['source_RHP']==a['load_RHP']==0 and a['coupled_RHP']>0 for a in rows)
    emit('Filters',rows)


def main():
    f = grid()
    ports, corners, ripples, traces = [], [], [], []
    for kit in KITS:
        base = Run(kit)
        for label, mod in [('reference', {}), ('FF frozen', dict(ff=0)),
                           ('fixed power plant', dict(source='power')),
                           ('bus current plant', dict(source='bus_I')),
                           ('separate overhead', dict(separate=True)),
                           ('lower inner pole', dict(inner=500)),
                           ('flat CPL', dict(inv=0)), ('PI half', dict(scale=.5)),
                           ('weak PI stress', dict(scale=.05, ff=0)),
                           ('notched', dict(notch=True))]:
            r = replace(base, **mod)
            ports.append(dict(case=label, **margins(r, f)))
        for v, c, esr, delay, ff, inv in product(
                (46., 48.48), (kit.min_mF, kit.max_mF), (2., kit.esr*1000),
                (1., 2., 3.), (0., 20., 120.), (20., 200., 2000., 0.)):
            corners.append(margins(replace(base, V=v,mF=c,mohm=esr,delay=delay,ff=ff,inv=inv), f))
        for v, c, esr, delay, (ff, notch) in product(
                (47.52, 48., 48.48), (kit.min_mF, kit.nominal*1000, kit.max_mF),
                (2., kit.esr*1000), (1., 2., 3.),
                [(0.,False),(10.,False),(20.,False),(40.,False),(120.,False),(20.,True)]):
            ripples.append(ripple(replace(base,V=v,mF=c,mohm=esr,delay=delay,ff=ff,notch=notch)))
        for ff in [0., 20.]:
            r = replace(base,ff=ff)
            ft = np.unique(np.r_[np.geomspace(.01,500,251),[1.,10.,12.,120.]])
            q = response(r, ft)
            for k,hz in enumerate(ft):
                row = dict(kit=kit.name, FF_Hz=ff, Hz=hz)
                for key in ['Zs','Yin','M']:
                    z = q[key][k] if key!='Yin' else 1/q[key][k]
                    prefix = 'Zin' if key=='Yin' else key
                    row.update({prefix+'_real':z.real,prefix+'_imag':z.imag})
                traces.append(row)
    filters()
    emit('Ports', ports)
    emit('Corners', corners)
    emit('Ripple', ripples)
    emit('Traces', traces)
    print(len(corners), 'corners. Largest ratio:', max(corners,key=lambda x:x['ratio_max']))
    print(len(ripples), 'ripple cases. Highest crest:', max(x['crest_V'] for x in ripples))
    assert all(x['coupled_RHP']==0 for x in corners)
    assert all(x['small_gain_screen'] for x in corners)
    assert any(x['coupled_RHP']>0 for x in ports)
    assert any(not x['floor_covers_sine'] for x in ripples)


if __name__ == '__main__':
    main()
