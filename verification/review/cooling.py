"""Pressure-curve, heat accounting and fault sensitivity checks independent of the solver."""
from math import pi,tanh
from common import THERMAL,CAD,rows,table

CFM=.00047194745
parts={r['key']:r for r in rows(CAD/'Source.csv')}
flow={r['case']:r for r in rows(THERMAL/'Flow.csv')}
fins=sorted((r for r in parts.values() if r['item']=='S10D'),key=lambda r:float(r['x0']))
assert len(fins)==35
gaps=[float(b['x0'])-float(a['x1']) for a,b in zip(fins,fins[1:])]
assert abs(min(gaps)-70.9/34+.5)<1.e-5 and max(gaps)-min(gaps)<2.e-6
depth=(float(fins[0]['y1'])-float(fins[0]['y0']))/1000
height=(float(fins[0]['z1'])-float(parts['MECH_Cooler']['z1']))/1000
assert abs(depth-.092)<1.e-6 and abs(height-.009)<1.e-6
nom=flow['installed']
width=sum(gaps)/34000
rho=1.165
visc=1.87e-5


def pressure(q,ratio=1.):
    # Fan affinity-law trials about a narrow region of the published 12 V curve.
    # 100% PWM scan in thermal/air.py. No extrapolation to low-speed PWM.
    x=q*CFM*60/ratio
    for j,(low,high) in enumerate([(236,212),(212,183),(183,154),(154,125)]):
        start=.100+.025*j
        if start-1.e-10<=x<=start+.025+1.e-10:
            return ratio**2*(low+(high-low)*(x-start)/.025)
    raise ValueError(x)


def system(q):
    # Exact fully developed rectangular-duct series, retaining 128 odd terms.
    u=q*CFM
    loss=sum(tanh(i*pi*height/(2*width))/i**5 for i in range(1,256,2))
    viscous=12*visc*depth*u/(34*height*width**3)/(1-192*width*loss/(pi**5*height))
    area=34*height*width
    intake=(71.4*147-9774.217717-pi*7.3**2)*1.e-6
    pocket=(43*46-(4-pi)*1.5**2-40**2-.7*46)*1.e-6
    throat=area-1.8e-3*height
    radial=(4*30*(90.2-83)-2*15*5)*1.e-6
    minor=1.5/intake**2+1/radial**2+3/pocket**2+1/throat**2+1/area**2
    return .5*rho*u*u*minor+viscous


def bisect(f,lo,hi):
    assert f(lo)*f(hi)<0
    for _ in range(45):
        mid=(lo+hi)/2
        if f(mid)*f(lo)>0:
            lo=mid
        else:
            hi=mid
    return (lo+hi)/2


def speed():
    nominal=float(nom['CFM'])
    assert abs(system(nominal)-float(nom['Pa']))<.05
    assert abs(pressure(nominal)-float(nom['Pa']))<.001
    threshold=bisect(lambda x:pressure(5,x)-system(5),.90,1.)
    for rpm in [1.,.98,threshold,.95,.90]:
        q=bisect(lambda q:pressure(q,rpm)-system(q),4.,6.)
        yield [rpm,16000*rpm,q,system(q),pressure(5,rpm)-system(5),q-5]


def energy():
    for r in rows(THERMAL/'Heat.csv'):
        if (r['test']=='flow' and r['duct'] in ('installed','leaky','tolerance','low supply','combined','stall')):
            case=r['duct']
        elif r['test']=='split' and r['contact'] in ('oldgap','plated','mask25','adverse') and r['low_fraction']=='1.0':
            case=r['contact']
        else:
            continue
        def val(k):
            return float(r[k])
        q=val('CFM')
        assert abs(q-float(flow[r['duct']]['CFM']))<1.e-6
        wall=4. if not q or r['contact']=='adverse' else 2.2
        air=q*CFM*rho*1006*(val('exhaust_C')-val('inlet_C'))
        outside=(val('body_C')-val('inlet_C'))/wall
        residual=air+outside-val('heat_W')
        assert abs(residual)<2.e-5,(case,residual)
        if case=='installed':
            assert {'body','roof'}<=set(r['failed'].split())
        if case in ('tolerance','leaky','combined','low supply','stall'):
            assert q<5 and 'flow' in r['failed'].split()
        yield [case,q,air,outside,val('heat_W'),residual,val('Q502_C'),val('Q602_C'),
               val('L501_C'),val('L502_C'),val('C502_C'),val('body_C'),val('roof_C'),r['failed']]


if __name__=='__main__':
    table('Pressure','speed_fraction rpm_proxy CFM Pa margin_at_5CFM_Pa flow_margin_CFM',speed())
    table('HeatCheck','case CFM air_W wall_W sum_target_W error_W Q502_C Q602_C L501_C L502_C C502_C body_C roof_C failed',energy())
