"""Check the published reference results. Run after regeneration."""
from pathlib import Path
import csv, math
base=Path(__file__).resolve().parent
def read(stem):
    with (base/(stem+'.csv')).open() as f:
        return list(csv.DictReader(f))
def close(x,y,tol=.001):
    assert abs(float(x)-y)<tol,(x,y)
def select(rows,**keys):
    s=[r for r in rows if all(r[k]==str(v) for k,v in keys.items())]
    assert len(s)==1,(len(s),keys)
    return s[0]
def main():
    corners=read('port/Corners')
    assert len(corners)==864 and all(x['small_gain_screen']=='True' for x in corners)
    close(max(float(r['ratio_max']) for r in corners),.1087,.0001)
    pulse=read('switching/Pulses')
    grid=read('control/Periodic')
    assert len(grid)==486
    for kit,tag,ac,pp,no,peak,clip,pk in [
        ('3H','3H',300,.836,.660,48.806,24,26.25),('4Hstress','4H',450,1.202,.990,48.969,40,36.38),
        ('12H2L','14',1500,1.113,.884,48.917,16,117.50)]:
        p=select(pulse,kit=tag,operation='load',BUS48_V=48.,f_kHz=90.)
        close(p['coincident_pk_A'],pk,.01)
        z=dict(roster=kit,mF=32. if ac<1000 else 120.,delay_ms=1)
        a=select(grid,**z,set_V=48.,mode='lp20')
        close(a['Vpp'],pp)
        close(a['clipped_updates_pct'],clip)
        b=select(grid,**z,set_V=48.,mode='notch')
        close(b['Vpp'],no)
        close(b['clipped_updates_pct'],0)
        # Independent passive phasor at 48 V, using zero 120 Hz command response.
        r=.20/(2*math.pi*120*.8*.0068*(6 if ac<1000 else 20))
        close(b['Vpp'],2*ac/.8/48*math.hypot(r,1000/(2*math.pi*120*z['mF'])))
        close(select(grid,**z,set_V=48.48,mode='notch')['max_V'],peak)
    assert max(float(r['Vpp_change_12p5us_V']) for r in grid)<.000023
    assert max(float(r['repeat_error_V']) for r in grid)<.000001
    for stem,n,pm,gm in [('Sampled',2268,64.46,14.82),('Notched',1134,62.98,13.74)]:
        m=[r for r in read('control/'+stem) if r['matched']=='True']
        assert len(m)==n and max(float(r['max_pole_modulus']) for r in m)<.983
        close(min(float(r['PM_deg']) for r in m),pm,.01)
        close(min(float(r['GM_dB']) for r in m),gm,.01)
    for ff,growth in [(20,-16.85),(120,6.84)]:
        q=select(read('control/Resonance'),AC_W=300.,ESR_mohm=2.,inner_Hz=5000,delay_ms=2,ff_Hz=ff,notch=False)
        assert float(q['source_radius'])<1 and float(q['load_max_real_per_s'])<0
        close(q['mode_real_per_s'],growth,.01)
    for name,pm in [('seed30',47.90),('seed3',75.62),('slower3',82.60)]:
        inner=read('control/Inner')
        assert len(inner)==1458
        r=select(inner,id=name,L_uH=68,R_mohm=25,gain_multiplier=1,fSW_kHz=100,extra_delay_cycles=.5,CS_pole_kHz_or_0=0)
        close(r['PM_deg'],pm,.01)
    for name,mv in [('reference',141.445),('bypass',22.869)]:
        r=select(read('switching/Network'),kit='3H',layout=name,operation='load',BUS48_V=48.,f_kHz=90.)
        close(r['bus_mVpp'],mv)
    print('Reference comparisons, model cross-checks and convergence checks passed.')
if __name__=='__main__': main()
