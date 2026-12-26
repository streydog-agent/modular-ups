"""DP1 review sensitivities from saved sheet matrices, using the shared balance model."""
import csv
from math import acos, dist, tan
import os
from pathlib import Path
import sys
os.environ['OPENBLAS_NUM_THREADS'] = '1'
import numpy as np

D = Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'analysis'))
from formed import PAIRS, RHO, link_data
from stage import pair, AC450, FIXED
from power import loaded


def read(file):
    with (D/file).open() as f:
        return list(csv.DictReader(f))


def lengths():
    vertices = read('../../mechanical/reports/Return.csv')
    assert list(map(int,(r['vertex'] for r in vertices))) == list(range(14))
    points = np.array([[float(v[k]) for k in 'XYZ'] for v in vertices])
    assert tuple(points[0]) == (20.5,100.,95.5) and tuple(points[-1]) == (72.,122.5,11.95)
    length = sum(dist(a,b) for a,b in zip(points,points[1:]))
    for a,b,c,v in zip(points,points[1:],points[2:],vertices[1:]):
        angle = acos((b-a)@(c-b)/dist(a,b)/dist(b,c))
        length += float(v['radius'])*(angle-2*tan(angle/2))
    solid, = [r for r in read('../../mechanical/reports/Source.csv') if r['key']=='MP_M06']
    assert abs(float(solid['volume_mm3'])/(3.6*.6)-length) < 1.e-5
    # Retained J552/L552 and J571 lengths from Links.csv and P01 Cuts.csv.
    return length, (length+17.705764)*1e6*RHO/.96, 116.262*1.e6*RHO/.0509


def matrix(grid):
    rows = [p for p in read('Sheets.csv') if float(p['grid_mm'])==grid]
    result = {}
    for net in dict.fromkeys(p['net'] for p in rows):
        sub = [p for p in rows if p['net']==net]
        terminals = list(dict.fromkeys(p['from_port'] for p in sub))
        assert [(p['from_port'],p['to_port']) for p in sub] == [(a,b) for a in terminals for b in terminals]
        a = np.array([float(p['hot_mOhm']) for p in sub]).reshape((len(terminals),-1))
        assert np.array_equal(a,a.T) and np.linalg.eigvalsh(a).min()>0
        result[net] = a
    assert len(rows)==205
    return result


def account(result, sheets, contact, return_mohm, bias_mohm):
    legs = pair(result['effective_input_V'], result['effective_high_V'], 8.1, result['Iboost_A'])
    # Two Gauss points per linear interval integrate products exactly.
    knots = sorted(set([0.,1.]+[(x.phase+t)%1 for x in legs for t in (0.,x.on,x.span)]))
    a,b = np.array(knots[:-1]),np.array(knots[1:])
    z = np.array([-1.,1.])/np.sqrt(3)
    time = ((a+b)[:,None]/2+(b-a)[:,None]*z/2).ravel()
    w = np.repeat((b-a)/2,2)
    def currents(high):
        return np.array([[x.at(t,high)[0] for t in time] for x in legs])
    winding = currents(False)
    hi = currents(True)
    lo = winding-hi
    total = winding.sum(axis=0)
    assert abs(w@total-result['Iboost_A'])<1e-7
    assert abs(w@total**2-result['rms_R501_A']**2)<1e-7
    export = np.full(len(w),result['avg_D503_A'])
    ac = hi.sum(axis=0)-export
    zero = np.zeros_like(total)
    # Probe the ceramic-only AC return. PGND index order in sheets.py.
    pgnd = np.array([*lo,zero,export,zero,*([ac/6]*6)])
    assert np.max(abs(pgnd.sum(axis=0)-total)) < 1e-7
    def heat(net,j):
        return w@np.sum(j*(sheets[net]@j),axis=0)*.001
    l_in = heat('L_IN',winding)
    via = sum(heat(f'L{i+1}_IN',winding[i:i+1]) for i in range(2))
    bridge = sum(heat(f'SW{i+1}',np.stack([lo[i],hi[i]])) for i in range(2))
    leg_h = heat('LEG_H',hi)
    gnd = heat('PGND',pgnd)
    straps = [sum(sum(link_data(j)[2:]) for j in (left,right)) for _,left,right in PAIRS]
    each = [float(w@x**2) for x in winding]
    links = .001*np.dot(straps,each)
    joints = .001*contact*(2*(w@total**2)+4*sum(each))
    main = .001*return_mohm*(w@total**2)
    proxy = .004*sum(each)
    extra = l_in+via+bridge+leg_h+gnd+links+joints+main-proxy
    # Alternative DC calculation independent of the full-return loss above.
    # Assume zero difference between the two Control PGND ports.
    z = sheets['PGND']
    bias = (z[2]@(pgnd@w)+return_mohm*(w@total))/(bias_mohm+return_mohm+z[2,2])
    low = [straps[i]+sheets[f'L{i+1}_IN'][0,0]+sheets[f'SW{i+1}'][0,0] for i in range(2)]
    return dict(first_low_partial_mOhm=low[0],second_low_partial_mOhm=low[1],
                old_leg_proxy_W=proxy,J589_split_W=l_in,launch_W=via,SW_W=bridge,
                upper_to_D503_W=leg_h,front_PGND_W=gnd,formed_pair_W=links,ten_joints_W=joints,
                M06_plus_L552_W=main,extra_W=extra,bias_parallel_trial_A=bias)


def rows():
    length,ret,bias = lengths()
    common = link_data('J589')[2]/1000
    for step in (.125,.10):
        z = matrix(step)
        for contact in (0.,.100):
            for worn in (False,True):
                for v in (24,28):
                    for p in ((100/.8+FIXED+45)/3, AC450, 240., AC450/.9):
                        orig = loaded(v,p,10,worn,True,common)
                        add = 0.
                        for n in range(16):
                            result = loaded(v,p,10,worn,True,common+add)
                            stats = account(result,z,contact,ret,bias)
                            miss = stats['extra_W']-result['rms_R501_A']**2*add
                            if abs(miss)<1.e-8:
                                break
                            add += miss/result['rms_R501_A']**2
                        else:
                            raise ArithmeticError('balance')
                        yield dict(grid_mm=step,contact_mOhm=contact,path='worn' if worn else 'clean',
                                  Vpost=v,DC_W=p,initial_boost_A=orig['Iboost_A'],
                                  final_boost_A=result['Iboost_A'],post_A=result['Ipost_A'],
                                  command_margin_A=result['nominal_command_room_A'],
                                  post_W=result['post_W'],efficiency=result['DC_eta_incl_local_aux'],
                                  M06_mm=length,M06_plus_L552_mOhm=ret,J571_mOhm=bias,
                                  **stats,status='HOLD')


if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in ([],['--write'])
    data = [{k:(round(float(v),6) if isinstance(v,float) else v) for k,v in row.items()} for row in rows()]
    if '--write' in sys.argv:
        with (D/'Balance.csv').open('w') as f:
            writer = csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
    assert read('Balance.csv') == [{k:str(v) for k,v in row.items()} for row in data]
    print(len(data),'copper sensitivities compared. HOLD.')
