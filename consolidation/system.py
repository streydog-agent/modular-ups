"""Derive active source variants and the system bank screen from the routed Power design."""
from pathlib import Path
import csv,io,math,sys

D=Path(__file__).resolve().parent
from limits.reservoir.parts import MPN as M, CAP_UF, AGED_MAX_UF
def rows(name):
    with (D/name).open() as f:
        return list(csv.DictReader(f))

def output(file,data,check):
    stream=io.StringIO()
    out=csv.DictWriter(stream,fieldnames=data[0],lineterminator='\n')
    out.writeheader()
    out.writerows(data)
    if check:
        if (D/file).read_text()!=stream.getvalue():
            raise ValueError('Stale '+file+' — rerun consolidation/system.py')
    else:
        (D/file).write_text(stream.getvalue())

def circuit():
    refs={r['reference']:r for r in rows('review/Index.csv') if r['board']=='Power'}
    values={'C502':M,'C524':'10n X7R 100V',**{f'C{i}':'2u2 100V' for i in range(504,510)}}
    selected={k:v for k,v in refs.items() if k.startswith('C') and 'HV_LOCAL' in v['pins']}
    assert selected.keys()==values.keys() and 'C503' not in refs
    assert refs['C502']['package']=='CP_APL90_LH_Formed_P10'
    assert refs['C502']['side']=='B.Cu'
    for ref,p in selected.items():
        assert p['value']==values[ref] and p['dnp']=='0' and p['pins']=='1=/HV_LOCAL 2=/PGND'
    result=[]
    for variant,n in [('instrument only',0),('one source',1),('compact',3),('expanded example',14),('maximum chain study',16)]:
        for ref,p in selected.items():
            result.append(dict(configuration=variant,source_count=n,PCB='Power',reference=ref,
                               value=p['value'],package=p['package'],quantity=n,release='HOLD'))
    return result

def banks(corner,upper):
    # Rated C +20%, C504–509 and C524 at nominal +20%. Round total bypass allowance up.
    bypass=16
    assert 1.2*(6*2.2+.010)<bypass
    maximum=round(upper+bypass,3)
    # Same proxy as engineering/analysis/sweep.py. Each scenario is an independent island.
    # Both head allocations and the upper end of the unsorted bank are explicit.
    result=[]
    for name,base in [('isolated',0),('compact',50),('additional',110),('both',160),('expanded high corner',163.2)]:
        for n in range(17):
            if not n and not base:continue
            mf=base+n*maximum/1000
            for ma in (0,1,2,2.5,3,3.5,4):
                rc=22.22*mf/1000
                drop=ma*22.22/1000
                delta=.07801
                t=rc*math.log((32-drop)/(delta-drop))+.1 if drop<delta else math.inf
                a=math.exp(-31.9/rc)
                result.append(dict(segment=name,sources=n,local_case=corner,upper_local_uF=maximum,
                    total_mF=round(mf,4),room_to_180_mF=round(180-mf,4),within_180_mF=mf<=180,
                    energy_50V_J=round(.5*mf*50**2/1000,6),leak_mA=ma,
                    time_32V_s=round(t,6) if math.isfinite(t) else 'unreachable',
                    limit_at_32s_mA=round(1000*(delta-32*a)/(1-a)/22.22,6),
                    timing_only=t<=32,release='HOLD'))
    return result

def verify(check=True):
    output('review/Reservoir.csv',circuit(),check)
    output('review/Banks.csv',banks('initial',1.2*CAP_UF)+banks('drift sensitivity',AGED_MAX_UF),check)
    print('PASS source reservoir, variant quantities and precharge sensitivity. HOLD.')
if __name__=='__main__':
    verify('--check' in sys.argv)
