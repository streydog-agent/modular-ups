"""Sanyo Denki 9GA0412P6G001 full-speed curves vs. S05/S10/S13 geometry.
Air path resistance and heat transfer are estimates, not fitted measurements.
"""
from data import MECH, read, save
from dataclasses import dataclass
from math import pi, exp, tanh, sqrt
from scipy.optimize import brentq

# Catalogue p27, 100% PWM. Sample interval 0.025 m³/min, pressure in Pa.
# Pin the 12 V free end to the lower of the table (0.42) and plotted 0.426.
CURVE = {
    12: ([318,311,293,262,236,212,183,154,125,113,110,108,100,88,72,49,25,0], .42),
    13.8: ([389,382,366,331,301,275,245,213,179,149,138,134,133,126,113,98,75,49,22,0], .471),
    10.2: ([240,234,214,188,168,144,118,93,84,82,79,70,57,37,17,0], .370),
}
CFM = .00047194745
RHO, MU, K, CP, PR = 1.165, 1.87e-5, .0267, 1006., .71

@dataclass(frozen=True)
class Duct:
    case: str = 'installed'
    fins: int = 35
    width: float = .5
    V: float = 12
    cap_gap: float = .8
    # Independent adverse allowances on passage, inlet and flow distribution.
    squeeze: float = 0.
    closed: int = 0
    blocked: float = 0.
    pocket_k: float = 3.
    factor: float = 1.
    h_scale: float = 1.
    frame: float = 40.
    bond_k: float = 2.
    stall: bool = False
    bypass_cd: float = 0.


TRIALS = [
    Duct('prior',15,1.4,cap_gap=.3),
    Duct('intermediate',21,1.05),
    Duct('broad',25,.9),
    Duct('fine',29,.7),
    Duct('narrow',33,.55),
    Duct(),
    Duct('slim',37,.5),
    Duct('integral root',bond_k=167.),
    Duct('poor root',bond_k=.5),
    Duct('low pressure loss',pocket_k=1.5),
    Duct('high pressure loss',pocket_k=6.),
    Duct('poor transfer',h_scale=.65,bond_k=.7),
    Duct('thick',squeeze=.05),
    Duct('tolerance',squeeze=.15,frame=40.3),
    Duct('deposits',squeeze=.2,h_scale=.8),
    Duct('low supply',V=10.2),
    Duct('inlet half',blocked=.5),
    Duct('quarter shut',closed=9),
    Duct('combined',V=10.2,squeeze=.15,closed=9,blocked=.5,pocket_k=6.,
         factor=.8,h_scale=.65,frame=40.3,bond_k=.7),
    Duct('stall',stall=True),
    Duct('leaky',bypass_cd=.20),
    Duct('short return',bypass_cd=.50),
    Duct('voltage proxy',V=13.8)
]


def fan(v, cfm):
    p, end = CURVE[v]
    q = cfm*60*CFM
    if q >= end:
        return 0.
    j = int(q/.025)
    a = (q-.025*j)/((end if j == len(p)-2 else .025*(j+1))-.025*j)
    return p[j] + (p[j+1]-p[j])*a


def solution(d,forced=None):
    # S13 slot area from the full thickness before underside relief.
    # Subtract the entire hub projection
    # as a sensitivity (partial overlap with bars). S11 shadows leftmost 0.7.
    grille = 71.4*147-9774.217717
    inlet = (grille-pi*7.3**2)*(1-d.blocked)
    pocket = 43*46-(4-pi)*1.5**2-d.frame**2-.7*46
    # Radial discharge into S05. Front, back, left, right, less two posts
    # per side at the edges and a 5 mm floor step in the back-left quadrant.
    deep = 111-d.cap_gap-20-83
    radial = 4*(40-10)*deep-2*(20-5)*5
    active = d.fins-1-d.closed
    pitch = (71.4-d.width)/(d.fins-1)
    gap = pitch-d.width-d.squeeze
    area = active*9*gap
    entrance = area-9*max(0.,1.4-d.width)*(1 if d.closed else 2)
    diameter = .002*gap*9/(gap+9)
    ar = gap/9
    # Fully developed rectangular duct Darcy f Re. Entrance and bends
    # receive separate minor-loss allocations. Transitional flow unverified.
    po = 96*(1-1.3553*ar+1.9467*ar**2-1.7012*ar**3+.9564*ar**4-.2537*ar**5)
    def system(q):
        def dyn(a):
            return .5*RHO*(q*CFM*1e6/a)**2
        speed = q*CFM*1e6/area
        re = RHO*speed*diameter/MU
        fr = po/re if re else 0.
        friction = dyn(area)*fr*.092/diameter
        external = 1.5*dyn(inlet)+dyn(entrance)+dyn(area)+friction
        # Optional short return through a 1.05 mm × Ø36 perimeter opening,
        # driven by the plenum-to-intake differential. Inlet grille, throat
        # and fin drops use fresh flow. Pocket losses use gross fan delivery.
        bypass = d.bypass_cd*pi*36*1.05*1.e-6*sqrt(2*external/RHO)/CFM
        internal = (dyn(radial)+d.pocket_k*dyn(pocket))*((q+bypass)/q)**2 if q else 0.
        return external+internal, friction, speed, re, q+bypass

    def residual(q):
        p,_,_,_,gross = system(q)
        return p-d.factor*fan(d.V,gross)
    q = forced if forced else (0. if d.stall else brentq(residual,0.,16.))
    pressure, friction, speed, re, gross = system(q)
    if q and not forced:
        assert abs(residual(q))<1.e-7
    # Constant-wall-temperature rectangular asymptote with a circular-duct
    # Hausen entrance correction as a proxy, no credit for the cover.
    nu_inf = 7.541*(1-2.61*ar+4.97*ar**2-5.119*ar**3+2.702*ar**4-.548*ar**5)
    gz = re*PR*diameter/.092
    dev = .0668*gz/(1+.04*gz**(2/3))
    h = d.h_scale*K*(nu_inf+dev)/diameter if q else 0.
    # Fin pair sidewalls, with half of each shared base bond per passage.
    mh = .0089*sqrt(2*h/(167*.001*d.width))
    eta = tanh(mh)/mh if q else 0.
    fin = h*.092*.0178*eta
    gfin = fin/(1+fin*.1/(d.bond_k*.092*d.width))
    ua = active*(h*.092*.001*gap+gfin)
    capacity = q*CFM*RHO*CP
    conductance = capacity*(1-exp(-ua/capacity)) if q else 0.
    return dict(case=d.case,V=d.V,fins=d.fins,fin_mm=d.width,open=active,gap_mm=gap,
                unrelieved_gap_mm=d.cap_gap,grille_mm2=grille,intake_mm2=inlet,
                under_mm2=radial,pocket_mm2=pocket,entry_mm2=entrance,area_mm2=area,Dh_mm=diameter*1e3,
                pocket_K=d.pocket_k,CFM=q,gross_CFM=gross,Pa=pressure,friction_Pa=friction,
                margin_at_5CFM_Pa=-system(5)[0] if d.stall else -residual(5),
                speed_m_s=speed,Re=re,h_W_m2K=h,eta=eta,UA_W_K=ua,mcp_W_K=capacity,
                air_W_K=conductance,isothermal_K_W=1/(conductance+(.25 if d.stall else 1/2.2)))


def geometry():
    members = {p['key']:p for p in read(MECH/'Source.csv')}
    for sku,start,end in [('S10B',102.,102.1),('S10D',102.1,111.)]:
        fins = sorted([p for p in members.values() if p['item']==sku],key=lambda p:float(p['x0']))
        assert len(fins)==Duct().fins
        for i,p in enumerate(fins):
            x=7.3+i*70.9/34
            assert int(p['solids'])==1
            vals = (x,68,start,x+.5,160,end,.5*92*(end-start))
            for dim,a in zip('x0 y0 z0 x1 y1 z1 volume_mm3'.split(),vals):
                assert abs(float(p[dim])-a)<1e-5, (p,dim)
    def dims(item,*values):
        p,=[p for p in members.values() if p['item']==item]
        for dim,a in zip('x0 y0 z0 x1 y1 z1 volume_mm3'.split(),values):
            assert abs(float(p[dim])-a)<1e-5, (p,dim)
    dims('S05',4,7,81,82,167,102,60232.153306)
    dims('S13',7.3,13,111,78.7,160,112,9577.437043)
    b=members['MECH_Fan']
    assert '9GA0412P6G001' in b['title']
    assert tuple(float(b[k]) for k in 'x0 y0 z0 x1 y1 z1'.split())==(9.5,17.5,90.2,49.5,57.5,110.2)


def compare():
    # Fixed Q, not the operating intersection. 100% PWM. Include the
    # five- and six-CFM acceptance probes as direct pressure comparisons.
    for step in range(31):
        q = step*.5
        pressure = solution(Duct(),q)['Pa'] if q else 0.
        yield dict(CFM=q,q_m3_min=q*60*CFM,fan10p2_Pa=fan(10.2,q),
                   fan12_Pa=fan(12,q),fan13p8_Pa=fan(13.8,q),duct_Pa=pressure,
                   fan12_margin_Pa=fan(12,q)-pressure)


if __name__=='__main__':
    geometry()
    save('Flow', map(solution,TRIALS))
    save('Pressure',compare())
