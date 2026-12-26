"""DP2 post-to-branch balance, using hot multiport resistances.
One common positive path. No credit for diverting PGND through J571.
"""
from data import MECH, read, save
from dataclasses import dataclass
from functools import lru_cache
from math import sqrt, hypot
from itertools import product
import numpy as np
from stage import pair, wave, CMD, FIXED, AC450, RHIGH
from power import dead_loss

RHO = 1.724e-8*(1+.00393*80)  # Hot Cu at 100 °C
TARGETS = ((100/.8+FIXED+45)/3,150.,AC450,240.,AC450/.9)

@dataclass(frozen=True)
class Stress:
    name: str = 'high'
    L1: float = 8.1
    L2: float = 8.1
    split: float = 0.
    phase: float = 180.
    kHz: float = 100.
    rac: float = 5.
    core: float = 2.
    rmos: float = .0094
    qoss: float = 121.
    qrr: float = 244.
    ns: float = 60.
    hot: float = 105.
    sheet: float = 1.
    joint: float = .0001


STRESSES = [
    Stress(),
    Stress('moderate',9.,9.,rac=2.,core=1.,rmos=.007,qoss=91.,qrr=122.),
    Stress('mismatch A',8.1,11.,.05,175.,100.508),
    Stress('mismatch B',11.,8.1,-.05,185.,100.508),
    Stress('magnetic',7.2,7.2,.05,175.,99.497,rac=8.,core=4.,hot=125.),
    Stress('combined',7.2,7.2,.05,175.,100.508,rac=8.,core=4.,hot=125.,ns=90.,
           sheet=1.5,joint=.0003),
]


@lru_cache(None)
def sheets(grid):
    rows = [r for r in read('Sheets.csv') if float(r['grid_mm'])==grid]
    result = {}
    for net in dict.fromkeys(r['net'] for r in rows):
        sub = [p for p in rows if p['net']==net]
        terminals = list(dict.fromkeys(p['from_port'] for p in sub))
        assert [(p['from_port'],p['to_port']) for p in sub]==list(product(terminals,repeat=2))
        a = np.array([float(p['hot_mOhm']) for p in sub]).reshape((len(terminals),-1))
        assert np.allclose(a,a.T) and np.linalg.eigvalsh(a).min()>0
        result[net] = a
    assert len(rows)==205
    return result


@lru_cache(None)
def links():
    runs = {r['route']:float(r['length_mm']) for r in read(MECH/'WireRuns.csv')}
    assert set(runs)=={'J589','M03','M04','M06','M07'}
    # Projecting transverse width normal to two slanted panels of J589.
    # Conservative single Cu section for each jacket except M04.
    add = sum(hypot(x,y)*(hypot(x,y)/y-1) for x,y in ((1.6,2.35),(6.6,19)))
    rho = RHO*1e6/.96
    # J552, J553 and J554 retained formed ends, plus retained AWG30 length.
    return dict(J589_mm=runs['J589'],J589_mOhm=rho*(runs['J589']+add),
                M06_mm=runs['M06'],M06_with_end_mOhm=rho*(runs['M06']+17.705764),
                J571_mOhm=RHO*1e6*116.262/.0509,
                out_mOhm=rho*(runs['M03']+runs['M07'])+RHO*1e6*runs['M04']/(5*.7)+.417935+.460526)


def copper(legs,j,s,grid):
    # Exact integral of linear pulse products on each sub-interval.
    knots = sorted(set([0.,1.]+[(x.phase+t)%1 for x in legs for t in (0.,x.on,x.span)]))
    a,b = np.array(knots[:-1]),np.array(knots[1:])
    z = np.array([-1.,1.])/sqrt(3)
    time = ((a+b)[:,None]/2+(b-a)[:,None]*z/2).ravel()
    w = np.repeat((b-a)/2,2)

    def currents(high):
        return np.array([[x.at(t,high)[0] for t in time] for x in legs])
    winding = currents(False)
    hi = currents(True)
    lo = winding-hi
    total = winding.sum(axis=0)
    lv = wave(legs)
    assert abs(w@total-lv.avg)<1e-7 and abs(w@total**2-lv.ms)<1e-7
    export = np.full(len(w),j)
    ac = hi.sum(axis=0)-export
    zero = np.zeros_like(total)
    # Capacitor sensitivity: equal bypass AC currents and constant export.
    # C502 loss and R580 heat allocations are separate probes, not computed
    # from this distribution. No C502 or J571 ripple current in this solve.
    pgnd = np.array([*lo,zero,export,zero,*([ac/6]*6)])
    hv = np.array([export,zero,*([ac/6]*6)])
    assert np.max(abs(pgnd.sum(axis=0)-total))<1e-7
    assert np.max(abs(hv.sum(axis=0)-hi.sum(axis=0)))<1e-7
    Z = sheets(grid)
    def heat(net,current):
        return w@np.sum(current*(Z[net]@current),axis=0)*.001*s.sheet
    wires = links()
    losses = dict(L_IN=heat('L_IN',winding),L1_IN=heat('L1_IN',winding[:1]),
                  L2_IN=heat('L2_IN',winding[1:]),SW1=heat('SW1',np.array([lo[0],hi[0]])),
                  SW2=heat('SW2',np.array([lo[1],hi[1]])),LEG_H=heat('LEG_H',hi),
                  PGND=heat('PGND',pgnd),J589=.001*wires['J589_mOhm']*lv.ms,
                  M06=.001*wires['M06_with_end_mOhm']*lv.ms,
                  joints=s.joint*(2*lv.ms+2*sum(x.ms for x in legs)))
    back = dict(HV_LOCAL=heat('HV_LOCAL',hv),OUT_AN=heat('OUT_AN',export[None,:]))
    # Independent linearized return probe, Control grounds equipotential.
    G = s.sheet*Z['PGND']
    r = wires['M06_with_end_mOhm']
    bias = (G[2]@(pgnd@w)+r*lv.avg)/(G[2,2]+r+wires['J571_mOhm'])
    return losses,back,bias


@lru_cache(None)
def solve(v,p,worn=False,s=STRESSES[0],grid=.1):
    j = p/48
    rpre,rnext,rout = (.05482,.02385,.16806) if worn else (.02282,.01585,.07806)
    i,a,h = p/(.88*v),v,50.
    for count in range(100):
        legs = pair(a,h,s.L1,i,f=s.kHz,share=s.split,shift=s.phase,L2=s.L2)
        lv,hv = wave(legs),wave(legs,True)
        u = v-rpre*(i+.075)
        if u<=sqrt(4*rpre*5.16/.8):
            raise ValueError('post drop')
        raw = (u+sqrt(u*u-4*rpre*5.16/.8))/2
        aux = .075+5.16/(.8*raw)
        ls,hs,bias = copper(legs,j,s,grid)
        pre = dict(contacts=rpre*(i+aux)**2,boost=rnext*i*i,aux=aux*raw)
        ls.update(Qiso=.01012*lv.ms,Control=(.00243+.001)*lv.ms,R501=RHIGH*.001*lv.ms)
        branch = {}
        for n,x in enumerate(legs,1):
            dcr = .0026*(1+.00393*(s.hot-25))
            ls['R59'+str(n)] = .001*RHIGH*x.ms
            ls[f'L50{n}_dc'] = dcr*x.mean**2
            ls[f'L50{n}_ac'] = dcr*s.rac*(x.ms-x.mean**2)
            ls[f'L50{n}_core'] = s.core
            ls[f'Q{n+4}02'] = s.rmos*x.ms*x.on/x.span
            ls[f'Q{n+4}03'] = s.rmos*x.ms*x.off/x.span+dead_loss(x)
            branch[f'overlap{n}_W'] = 52.5*s.kHz*1e-6*x.hi*s.ns/2
            ls[f'Switch{n}'] = 52.5*s.kHz*1e-6*(x.hi*s.ns/2+2*s.qoss+s.qrr)
            branch.update({f'leg{n}_peak_A':x.hi,f'leg{n}_rms_A':sqrt(x.ms),
                           f'leg{n}_mean_A':x.mean,f'leg{n}_mode':x.mode,
                           f'leg{n}_charge_ms_A2':x.ms*x.on/x.span,
                           f'leg{n}_deliver_ms_A2':x.ms*x.off/x.span})
        hs.update(D503=.475*j+.006*hv.ms+1.4,D504=.475*j+.006*j*j+1.4,
                  C502=.214,R580=.364,MLCC=.060,export=rout*j*j)
        na = raw-rnext*i-sum(ls.values())/i
        nh = 48+sum(hs.values())/j
        if na<=0:
            raise ValueError('supply')
        ni = j*nh/na
        if max(abs(i-ni),abs(a-na),abs(h-nh))<1e-10:
            break
        i,a,h = ni,na,nh
    else:
        raise ValueError('balance')
    add = {**pre,**ls,**hs}
    post = (i+aux)*v
    assert abs(hv.avg-j)<1.e-8 and abs(post-p-sum(add.values()))<1.e-7
    Z = sheets(grid)
    return dict(grid_mm=grid,stress=s.name,wear='worn' if worn else 'clean',post_V=v,DC_W=p,
                post_W=post,post_A=i+aux,boost_A=i,cmd_margin_A=CMD-i,aux_A=aux,eta=p/post,
                eff_LV_V=a,eff_HV_V=h,overlap_A2=.5*(hv.ms-sum(x.ms*x.off/x.span for x in legs)),leg1_uH=s.L1,leg2_uH=s.L2,f_kHz=s.kHz,
                phase_deg=s.phase,share_bias=s.split,sheet_factor=s.sheet,
                crest_A=lv.peak,aggregate_rms_A=lv.rms,D503_rms_A=hv.rms,
                input_loss_W=sum(add.values()),J571_alternate_A=bias,
                trace_1_mOhm=s.sheet*(Z['L1_IN'][0,0]+Z['SW1'][0,0]),
                trace_2_mOhm=s.sheet*(Z['L2_IN'][0,0]+Z['SW2'][0,0]),
                **branch,**links(),**{n+'_W':loss for n,loss in add.items()})


def cases():
    for grid,s,w,v,p in product((.125,.1),STRESSES,(False,True),(24.,28.),TARGETS):
        yield solve(v,p,w,s,grid)


if __name__ == '__main__':
    save('Balance',cases())
