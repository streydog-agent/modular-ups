"""Inverse airflow demand at unchanged motor dissipation. Not a fan recommendation."""
from data import save
from network import FLOW, simulate
from balance import solve, AC450
from air import CFM, Duct, fan, solution
from scipy.optimize import brentq
from itertools import product


def targets(include_floor=False):
    def peak(t):
        return max(t['body'],t['roof'],t['floor'] if include_floor else 0.)
    plant = Duct()
    for v,p,w in product((24.,28.),(AC450,240.,AC450/.9),(False,True)):
        b = solve(v,p,w)
        a,t = simulate(b)
        rise = peak(t)
        # Three equal stations, f is total fraction ingested from all exhausts.
        # Delta_in = f (Delta_in + Delta_out) when all inlets have equal rise.
        room = 30.-rise
        pickup = max(0.,room)*FLOW['installed']['mcp_W_K']
        fraction = max(0.,room)/(max(0.,room)+t['exhaust'])
        # Uniform imposed useful through-flow. Other loads remain unchanged.
        def error(q):
            FLOW['prescribed'] = solution(plant,q)
            _,r = simulate(b,'prescribed')
            return peak(r)-25.
        low = error(1.)
        high = error(13.5)
        if low > 0 and high < 0:
            q = brentq(error,1.,13.5)
            req = solution(plant,q)
            pressure = req['Pa']
            values = (q,pressure,fan(12,q),fan(13.8,q),pressure*q*CFM,req['Re'])
        else:
            values = ('',)*6
        yield dict(post_V=v,DC_W=p,wear=b['wear'],boost_A=b['boost_A'],
                   station_heat_W=a['heat_W'],temperature_C_above_intake=rise,
                   hotter_case_no_recirc_C=30+rise,hotter_case_plus5_C=35+rise,
                   maximum_inlet_for_case_C=60-rise,allowed_recirc_at_30_K=room,exhaust_above_inlet_K=t['exhaust'],
                   combined_pickup_limit_W=pickup,total_exhaust_fraction_limit=fraction,
                   per_neighbor_equal_fraction=fraction/2,
                   Q_for_35_CFM=values[0],system_Pa=values[1],fan_12_Pa=values[2],
                   fan_13p8_Pa=values[3],air_power_W=values[4],Re=values[5],
                   result='extrapolation' if values[0] else 'no crossing through 13.5 CFM')
    del FLOW['prescribed']


def bounds():
    # Short return and pressure limits at the existing 5 CFM project gate.
    d = Duct()
    q = 5.
    def margin(**settings):
        return solution(Duct(**settings))['margin_at_5CFM_Pa']
    for name,hi in [('bypass_cd',.5),('blocked',.7),('pocket_k',10.),('squeeze',.5)]:
        x = brentq(lambda value: margin(**{name:value}),0.,hi)
        trial = solution(Duct(**{name:x}))
        assert abs(trial['CFM']-q)<1.e-6
        yield dict(independent_variable=name,baseline=getattr(d,name),at_five_CFM=x,
                   gross_CFM=trial['gross_CFM'],static_Pa=trial['Pa'])


if __name__=='__main__':
    save('Required',targets())
    save('FloorRequired',targets(True))
    save('AirLimits',bounds())
