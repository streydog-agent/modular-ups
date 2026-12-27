"""Couple the two coils to the existing plate, floor and copper networks."""
from dataclasses import replace
from functools import lru_cache
from itertools import product
from math import pi

from balance import STRESSES, copper
from network import simulate
from power import dead_loss
from records import row
from stage import RHIGH, pair, wave


def station_aux(read):
    # #50 S4 and four new NC LED loads. One 1.05 W gate allocation includes
    # ordinary switching charge. The local ECO must budget all increments.
    direct = [float(r['each_station_W']) for r in read('verification/shared/Feeders.csv')
              if r['case']=='run']
    assert direct == [8.7096, 2.6, 4.15, 1.05]
    return sum(direct)+5.*(.055+4.*.005)


# Alternative estimates. No core-loss curve or hot AC-resistance limit
# is assumed proven. The magnetic corner also changes hot FET resistance.
TRIALS = {
    'loss_target': replace(STRESSES[1], L1=9.,L2=11.,split=.05,phase=175.,ns=35.,joint=.00015),
    'hot': replace(STRESSES[0],L1=9.,L2=11.,split=.05,phase=175.,joint=.00030),
    'swap': replace(STRESSES[0],L1=11.,L2=9.,split=-.05,phase=185.,joint=.00030),
    'low_L': replace(STRESSES[0],L1=8.1,L2=11.,split=.05,phase=175.,joint=.00030),
    'stress': STRESSES[-1],
}


@lru_cache(None)
def balance(post, current, trial):
    """Close the mean input and output energy with conservative loss probes.

    The external 40–65 mΩ force path ends at BOOST_IN. The full post
    and export heat is charged to the station even for remote conductors.
    """
    s = TRIALS[trial]
    force = {24.:.065, 26.:.050, 28.3:.040}[post]
    branch = .068
    auxiliary = .075
    lv,hv,j = post-.1*current,49.5,current*post*.90/48.1
    for _ in range(80):
        legs = pair(lv,hv,s.L1,current,f=s.kHz,shift=s.phase,share=s.split,L2=s.L2)
        boost,h = wave(legs),wave(legs,True)
        low,high,bias = copper(legs,j,s,.1)
        low.update(Qiso=.01012*boost.ms,Control=.00343*boost.ms,R501=.001*RHIGH*boost.ms)
        meta = {}
        for n,x in enumerate(legs,1):
            meta[f'leg{n}_charge_ms_A2'] = x.ms*x.on/x.span
            meta[f'leg{n}_deliver_ms_A2'] = x.ms*x.off/x.span
            low[f'Q{n+4}02'] = s.rmos*meta[f'leg{n}_charge_ms_A2']
            low[f'Q{n+4}03'] = s.rmos*meta[f'leg{n}_deliver_ms_A2']+dead_loss(x)
            # Charge one low-side crest, both Coss and reverse recovery
            # every cycle as in DP2. Check dead time independently.
            low[f'Switch{n}'] = 52.5*s.kHz*1.e-6*(x.hi*s.ns/2.+2*s.qoss+s.qrr)
            low[f'R59{n}'] = .001*RHIGH*x.ms
            dcr = .00260*(1.+.00393*(100.-25.))
            low[f'L50{n}_dc'] = dcr*x.mean**2
            low[f'L50{n}_ac'] = s.rac*dcr*(x.ms-x.mean**2)
            low[f'L50{n}_core'] = s.core
        # Replace once by measured per-device dissipation including leakage.
        # Treat diode high-reverse loss separately from forward conduction.
        reverse = 1.4 if trial=='stress' else .10
        high.update(D503=.475*j+.006*h.ms+reverse,D504=.475*j+.006*j*j+reverse,
                    C502=.214,R580=.364,MLCC=.060,GYC_HV=.50,export=branch*(j*j+.5**2))
        low.update(GYC_LV=.40)
        front = force*((current+auxiliary)**2+.3**2)
        available = post*current-front
        w = (available-sum(low.values())-sum(high.values()))/48.1
        new_lv,new_hv = (available-sum(low.values()))/current,48.1+sum(high.values())/j
        if max(abs(w-j),abs(new_lv-lv),abs(new_hv-hv))<1.e-10:
            break
        lv,hv,j = new_lv,new_hv,w
    else:
        raise ValueError('no physical root')
    assert abs(h.avg-j)<1.e-8
    losses = {**low,**high,'contacts':front,'aux':post*auxiliary}
    assert abs((current+auxiliary)*post-j*48.1-sum(losses.values()))<1.e-7
    values = dict(grid_mm=.1,sheet_factor=s.sheet,wear='clean',DC_W=j*48.1,
                  input_loss_W=sum(losses.values()),overlap_A2=(h.ms-sum(
                  x.ms*x.off/x.span for x in legs))*.5,**meta)
    values.update({k+'_W':v for k,v in losses.items()})
    return values,legs,bias


def temperature(b, aux, duct, contact, blade):
    # simulate's legacy retained term is added internally. Reconcile it here.
    base = dict(b)
    base['input_loss_W'] += aux-13.63775
    def run(one,two):
        v = dict(base)
        v['L501_core_W'] += one
        v['L502_core_W'] += two
        v['input_loss_W'] += one+two
        return simulate(v,duct=duct,mode=contact,blade=blade)
    r,t = run(0.,0.)
    hot = run(1.,1.)[1]
    assert abs(r['heat_W']-b['input_loss_W']-aux-r['seam_W'])<1.e-7
    return r,t,{k:hot[k]-t[k] for k in t}


def thermal(read):
    aux = station_aux(read)
    for trial,(post,current) in product(TRIALS,((24.,10.424),(24.,11.385),(24.,11.585),
                                                (26.,10.713),(28.3,9.858))):
        b,legs,bias = balance(post,current,trial)
        for duct, contact, blade in [('installed','screen',12.),('installed','adverse',12.),
                                     ('installed','screen',0.),('combined','screen',12.)]:
            r,t,g = temperature(b,aux,duct,contact,blade)
            s = TRIALS[trial]
            for inlet in (25.,35.):
                # Maximum core W/leg independently before winding/floor
                # limits, holding the *other* losses fixed. Negative means
                # that even removing the allocated core heat is insufficient.
                limit = min((97.-inlet-t[k])/g[k] for k in ('L501','L502'))+s.core
                floor = (min(30.,60.-inlet)-t['floor'])/g['floor']+s.core
                drive = b['DC_W']
                yield row(test=trial,post_V=post,boost_A=current,air=duct,contact=contact,
                    blade_K_W=blade,CFM=r['CFM'],inlet_C=inlet,aux_W=aux,DC_W=drive,
                    efficiency_excluding_aux=drive/(post*current),
                    including_post_aux=drive/(post*(current+.075)),bias_return_A=bias,
                    Rac_ratio=s.rac,core_W_each=s.core,trimmed_joint_mOhm=1.e3*s.joint,
                    L501_copper_W=b['L501_dc_W']+b['L501_ac_W'],
                    L502_copper_W=b['L502_dc_W']+b['L502_ac_W'],
                    L501_blades_W=2.*s.joint*legs[0].ms,L502_blades_W=2.*s.joint*legs[1].ms,
                    L1_trace_W=b['L1_IN_W']+b['SW1_W'],L2_trace_W=b['L2_IN_W']+b['SW2_W'],
                    L501_C=inlet+t['L501'],L502_C=inlet+t['L502'],floor_C=inlet+t['floor'],
                    board_C=inlet+t['board'],body_C=inlet+t['body'],total_heat_W=r['heat_W'],
                    to_floor_limit_K=min(30.,60.-inlet)-t['floor'],
                    max_core_each_for_coils_W=limit,max_core_each_for_floor_W=floor,
                    screen='reject' if min(limit,floor)<s.core or r['CFM']<5.
                        or max(x.hi for x in legs)>13.70 else 'partial')


def blades(read):
    seats = read('verification/thermal/Interfaces.csv')
    loads = read('mechanical/reports/Supports.csv')
    def face(a,b):
        r, = [q for q in seats if (q['lower'],q['upper'])==(a,b)]
        assert float(r['gap_mm'])==0.
        return float(r['face_mm2'])
    for ref in ('L501','L502'):
        support, = [x for x in loads if x['part']==ref and float(x['acceleration_g'])==30.]
        area = face(f'MP_{ref}_Bed',f'DP2_{ref}')
        feet = sum(face('MECH_Base',f'MP_{ref}_Bond{k}') for k in 'AB')
        assert area==360. and feet==144.
        for t,thick,plating,joint,fraction in (
                (25.,.76,.025,.10,1.),(100.,.71,.020,.30,.5),(125.,.71,.015,1.,.25)):
            rho = .017241*(1.+.00393*(t-20.))
            lead = rho*3.8/(thick*3.81)
            barrel = rho*1.6/(plating*(2.*(4.83-1.54)+pi*1.54)*fraction)
            # Contact trial is in addition to the two copper proxies in
            # this table only. Barrel assumes no solder conduction.
            for amps in (8.1,15.,27.):
                r = lead+barrel+joint
                heat = r*amps**2/1000.
                yield row(ref=ref,C=t,blade_mm=thick,plating_um=1000.*plating,
                    circumferential_fraction=fraction,lead_mOhm=lead,barrel_mOhm=barrel,
                    joint_mOhm=joint,assumed_A_rms=amps,surface_density_A_mm2=amps/(3.81*thick),
                    one_end_W=heat,pair_drop_mV=2.*r*amps,
                    to_97C_from_75C_K_W=22./heat,bed_mm2=area,feet_mm2=feet,
                    force_30g_N=float(support['winding_N']),feet_MPa=float(support['foot_mean_MPa']),
                    if_unrestrained_N_per_end=.037*9.80665*30./2.,
                    arch_Nmm=float(support['overturn_Nmm']),
                    screen='joint_trial' if amps==8.1 else 'overload_only')
