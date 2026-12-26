"""As-installed heat screens and conditional intercepts. No dispatch values."""
from data import save
from balance import solve, STRESSES, TARGETS, FIXED, AC450
from network import simulate, FLOW
from stage import IPK_LATE, RIPK
from itertools import product
from functools import lru_cache

# Study targets. Entries include no design permission or measured trip.
LIMITS = dict(Q502=125,Q602=125,Q503=125,Q603=125,D503=125,D504=125,Qiso=125,
              L501=100,L502=100,R501=100,R591=100,R592=100,R580=100,
              seam=80,K501=70,C502=105,body=60,roof=60)


@lru_cache(None)
def probe(v,p,worn,s,grid,duct,mode,split,subset,scale,through,fixed,blade,without,can):
    b = solve(v,p,worn,s,grid)
    a,t = simulate(b,duct,mode,subset,split,scale,through,fixed,blade,without,can)
    return b,a,t


def case(label,v=24.,p=240.,room=30.,recirc=5.,worn=False,stress=0,duct='installed',
         mode='screen',split=1.,subset=False,through=None,grid=.1,scale=1,
         base=0.,blade=12.,without='',can=.214):
    s = STRESSES[stress]
    b,a,t = probe(v,p,worn,s,grid,duct,mode,split,subset,scale,through,bool(base),blade,without,can)
    inlet = room+recirc if not base else base
    margin = {n:limit-(0. if n in ('body','roof') else 3.)-inlet-t[n] for n,limit in LIMITS.items()}
    first = min(margin,key=margin.get)
    failures = [k for k,w in margin.items() if w<0]
    rise = max(t['body'],t['roof'])
    if rise>30: failures.append('rise')
    if a['peak_K_W']>.65: failures.append('K/W')
    if a['CFM']<5: failures.append('flow')
    if b['cmd_margin_A']<0: failures.append('command')
    return dict(test=label,post_V=v,DC_W=p,ambient_C='' if base else room,
            recirc_K='' if base else recirc,inlet_C='' if base else inlet,fixed_C=base or '',
            wear=b['wear'],stress=s.name,duct=duct,contact=mode,low_fraction=split,
            scope='subset' if subset else 'station',blade_K_W=blade,omitted=without,
            C502_W=can,grid_mm=grid,roof_mesh=scale,boost_A=b['boost_A'],
            post_A=b['post_A'],post_loss_W=b['input_loss_W'],command_A_left=b['cmd_margin_A'],
            **a,**{n+'_C':inlet+val for n,val in t.items()},
            case_rise_K=rise,limiting_temperature=first,temp_margin_K=margin[first],
            required_room_le_C='' if base else room+margin[first],
            failed=' '.join(failures) if not base else 'fixed fixture')


def study():
    for v,p,w,ambient in product((24.,28.),TARGETS,(False,True),(20.,30.,40.)):
        yield case('load',v,p,ambient,worn=w)
    for v,p in product((12.,18.,31.5),TARGETS[:2]):
        yield case('other posts',v,p)
    for d in FLOW:
        yield case('flow',duct=d)
    for mode,split in product(('screen','plated','k8','k10','mask25','mask25k10','oldgap','adverse'),
                               (1.,'shared',.5,0.)):
        yield case('split',mode=mode,split=split)
    for t,m in product((60.,70.),('screen','plated','adverse')):
        yield case('fixture',base=t,mode=m)
    for x,y in product((1.,.5,0.),('tile','shoe','upper')):
        yield case('removed path',split=x,without=y)
    for n in range(len(STRESSES)):
        yield case('losses',stress=n)
    for v,p in product((24.,28.),TARGETS):
        yield case('mounted allocation',v,p,subset=True)
        yield case('no recirculation',v,p,recirc=0.)
        yield case('near hot battery',v,p,recirc=10.)
        yield case('stacked adverse',v,p,40.,worn=True,stress=5,mode='adverse',
                   duct='combined',through=64.,can=.577)
    for w in (False,True):
        yield case('seam stress',worn=w,through=64.)
    yield case('no blade heat path',blade=0.)
    yield case('high can loss',can=.577)
    yield case('coarser copper',grid=.125)
    yield case('finer roof',scale=2)


def intercepts(include_floor=False):
    # First failing demand in a sweep. Distinguish a flow veto from the
    # purely temperature-limited intercept and from electrical limitations.
    for v,room,duct,w in product((24.,28.),(20.,25.,30.,40.),
                               ('installed','low supply','inlet half','combined','stall'),(False,True)):
        last = None
        for p in range(30,306,5):
            row = case('grid',v,float(p),room,worn=w,duct=duct)
            fail = [k for k in row['failed'].split() if k not in ('flow','command')]
            if include_floor:
                rise = row['floor_C']-row['inlet_C']
                if row['floor_C']>60.: fail.append('floor')
                if rise>30.: fail.append('floor_rise')
                if rise/row['heat_W']>.65: fail.append('floor_K/W')
            if fail:
                break
            last = row
        q = last['DC_W'] if last else None
        # Purely arithmetic three-equal-source mapping, before common wire drops.
        ac = max(0,.8*(3*q-FIXED-max(45,.3*q))) if q else ''
        yield dict(post_V=v,ambient_C=room,recirc_K=5.,duct=duct,wear=row['wear'],CFM=row['CFM'],
                   flow_screen='below' if row['CFM']<5 else 'met',
                   last_temp_only_DC_W=q or '',three_equal_after_reserve_AC_W=ac,
                   command_margin_A=last['command_A_left'] if last else '',
                   next_DC_W=p if fail else '',temperature_or_rise=' '.join(fail) or 'grid exhausted',
                   interpretation='HOLD' if q else 'none from 30 W')


def winding():
    for v,p,index,mode in product((24.,28.),TARGETS,range(len(STRESSES)),('screen','adverse')):
        b = solve(v,p,False,STRESSES[index])
        a,t = simulate(b,mode=mode)
        for n in (1,2):
            name = f'L50{n}'
            C = 35+t[name]
            dcr = 2.60*(1+.00393*(C-25))
            mean = b[f'leg{n}_mean_A']
            ms = b[f'leg{n}_rms_A']**2
            peak = b[f'leg{n}_peak_A']
            copper = .001*dcr*(mean**2+STRESSES[index].rac*(ms-mean**2))
            actual = b[name+'_dc_W']+b[name+'_ac_W']
            limit = IPK_LATE*RIPK+32*.25/b[f'leg{n}_uH']
            yield dict(post_V=v,DC_W=p,stress=b['stress'],contact=mode,ref=name,
                       trial_uH=b[f'leg{n}_uH'],crest_A=peak,rms_A=ms**.5,
                       assumed_cu_W=actual,core_trial_W=b[name+'_core_W'],
                       winding_C=C,winding_to_100C_K=100-C,dcr_at_prediction_mOhm=dcr,
                       revised_cu_W=copper,cu_delta_W=copper-actual,
                       Isat25_minus_crest_A=30-peak,I90_minus_crest_A=27-peak,
                       late_250ns_A=limit,I90_minus_late_A=27-limit,I80_minus_late_A=24-limit)


if __name__=='__main__':
    save('Heat',study())
    save('Intercept',intercepts())
    save('FloorIntercept',intercepts(True))
    save('Windings',winding())
