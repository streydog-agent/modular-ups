"""Diagnostic heat allocations. Never add these back to the power balance."""
from data import D, read, save
from balance import TARGETS, solve
from itertools import product
from math import sqrt
from network import FLOW, Network, roof
from model import case


def source():
    rows = read(D.parents[1]/'studies/safety-rails/Loads.csv')
    groups = {name:sum(float(r['Input_W']) for r in rows if r['Domain']==name)
              for name in ('Station','Battery')}
    assert abs(groups['Station']-13.63775)<1.e-6 and abs(groups['Battery']-6.45)<1.e-6
    for r in rows:
        if r['Domain']=='Head':
            continue
        assert r['Scope']=='allocation only'
        yield dict(domain=r['Domain'],item=r['Allocation'],input_W=r['Input_W'],
                   group='retained' if r['Domain']=='Station' else 'aux at BAT_RAW',
                   modeled_W=r['Input_W'])


def joints():
    """Maximum joint-to-case thermal resistance for remaining 3 K allowance.
    Proxy split from studies/thermal-design. Body is not a remote jaw reference
    measurement. Include only the resistive share outside the K501 winding.
    """
    for v,p,worn,recirc in product((24.,28.),TARGETS,(False,True),(0.,5.)):
        b = solve(v,p,worn)
        t = case('joint',v,p,worn=worn,recirc=recirc)
        post2,i2,j2 = b['post_A']**2,b['boost_A']**2,(p/48)**2
        r = .010 if worn else .002
        pre = dict(clip_pair=r*post2,wire=.00676*post2,F101=.006*post2,
                   J101_pair=r*post2,K8101_pair=2*r*post2,R8400=.00206*post2)
        boost = dict(Q401_Q402=.0128*i2,R401=.00105*i2,K402=r*i2)
        out = dict(R502=.00206*j2,K501=(.100 if worn else .010)*j2,
                   F501_F1101=.046*j2,J104_links=.020*j2)
        for key,group in zip(('contacts','boost','export'),(pre,boost,out)):
            assert abs(sum(group.values())-b[key+'_W'])<1.e-7
        for name,h in {**pre,**boost,**out}.items():
            limit = 100 if name.startswith('R') else 125 if name=='Q401_Q402' else 70
            # Lump each group as one, except for two independent equal clips.
            unit = h/2 if name=='clip_pair' else h
            if name=='K501':
                unit += 1.33
            rise = limit-3.-t['body_C']
            yield dict(post_V=v,DC_W=p,wear=b['wear'],recirc_K=recirc,item=name,
                       group_I2R_W=h,modeled_W=unit,limit_C=limit,case_C=t['body_C'],
                       allowed_rise_K=rise,maximum_to_case_K_W=max(0.,rise/unit),
                       clip_at_15_K_W_C=15*unit+t['body_C'] if name=='clip_pair' else '')


def held():
    """Drive inhibited, retained rails on. Local bias and relay power held.
    Motor heat at a blocked rotor is a sensitivity only.
    """
    for v,worn,through,duct,motor in product((12.,24.,28.),(False,True),(0.,15.,64.),
                                           ('installed','low supply','combined','stall'),(1.,2.,3.)):
        # Non-unit stall current multipliers are dc supply stress probes,
        # with no resulting flow credit.
        if duct!='stall' and motor!=1:
            continue
        pre = .05482 if worn else .02282
        load = (2.76*motor+2.40)/.80
        u = v-.075*pre
        raw = (u+sqrt(u*u-4*pre*load))/2.
        aux = .075+load/raw
        flow = FLOW[duct]
        motor_air = 2.76 if flow['CFM'] else 0.
        seam = 2*through**2*(.001 if worn else .0002)
        total = v*aux+13.63775+seam
        n = Network()
        roof(n,flow,1,motor_air,2.20 if motor_air else 4.,.25)
        n.watts['case'] = total-motor_air
        t = n.solve()
        body = 35+t['case']
        yield dict(post_V=v,wear='worn' if worn else 'clean',through_A=through,duct=duct,
                   inlet_C=35,motor_multiplier=motor,aux_A=aux,aux_budget_headroom_A=.8-aux,
                   seam_W=seam,CFM=flow['CFM'],heat_W=total,body_C=body,seam_C=body+4*seam,
                   case_limit_margin_K=60-body,seam_margin_K=80-3-body-4*seam)


if __name__=='__main__':
    save('Allocations',source())
    save('Joints',joints())
    save('Inhibited',held())
