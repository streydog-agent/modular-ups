"""Offline M18 checks. No power permission, no bitstream."""
from pathlib import Path
import csv
HERE=Path(__file__).resolve().parent

def schedule(n):
    if not 1<=n<=16: raise ValueError('invalid station count')
    return [(((j*(5 if n==14 else 1))%n)*1000+n//2)//n for j in range(n)]

def roster(rows):
    # Service read-back in independently verified physical order.
    n=len(rows)
    steps=schedule(n)
    return (len({r['id'] for r in rows})==n and all(
        r['id'] and r['n']==n and r['position']==j+1 and r['delay']==steps[j]
        and r['approved'] and 100<=r['fb']<=850 for j,r in enumerate(rows)))

def save(name,rows):
    with (HERE/name).open('w',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

def main():
    # Allocations in ns from station to station. No cancellation credit.
    pair=dict(receiver=60,line=15,synchronizer=20,rounding=10,oscillators=2,
              routing_io=10,signal_integrity=20,pll_and_gate=120)
    bound=sum(pair.values())
    timings=[]; profiles=[]
    for n in range(1,17):
        steps=schedule(n)
        assert len(set(steps))==n and max(steps)+6+25 < 995
        ordered=sorted(steps)+[1000]
        nominal=min(b-a for a,b in zip(ordered,ordered[1:]))*10
        gap=10000/n-bound
        assert gap>250
        good=[]
        for j,delay in enumerate(steps):
            slot=(j*(5 if n==14 else 1))%n
            assert abs(delay*10-slot*10000/n)<=5
            profiles.append(dict(n=n,position=j+1,slot=slot,delay_ticks=delay,
                reference_to_launch_ticks=delay+6,target_deg=round(360*slot/n,6),
                rounding_ns=round(delay*10-slot*10000/n,5),FB='MEASURE',PROFILE=0))
            good.append(dict(id=str(j),n=n,position=j+1,delay=delay,fb=333,approved=True))
        assert roster(good)
        for j in range(n):
            for change in [dict(id=''),dict(position=0),dict(n=0),dict(approved=False),dict(delay=-1),dict(fb=999)]:
                bad=list(good);bad[j]=dict(good[j],**change)
                assert not roster(bad)
        if n>1:
            assert not roster(good[::-1])
            assert not roster([good[0],*good[:-1]])
        # 50 mOhm per seam contact per pole.
        r=.05; rx=.0045
        drop=2*r*rx*n*(n+1)/2
        load=.162+n*rx
        assert 4.75-drop>=4.5 and load<=.300
        timings.append(dict(n=n,step=5 if n==14 else 1,min_programmed_gap_ns=nominal,
            pair_allocation_ns=bound,conditional_min_gap_ns=round(gap,3),link_load_mA=round(1000*load,1),
            last_drop_mV=round(drop*1e3,3),low_end_V=round(4.75-drop,5),status='HOLD'))
    save('Profiles.csv',profiles); save('Timing.csv',timings)
    # R516 = 40.2 kOhm with assumed 0.1% tolerance.
    assert 100e3/1.005*.99995 > .8*110e3*40/40.2/.999
    assert 100e3/.995*1.00005 < 1.2*90e3*40/40.2/1.001
    # K range is illustrative, no guaranteed IC characteristic.
    tmin=18.2*.99*.95*.9
    tmax=18.2*1.01*1.05*1.4
    assert 12<tmin<tmax<30
    print('136 station profiles, 16 chain lengths, roster corruption and timing checks PASS')
    print('Trial independent timeout range %.3f to %.3f us. Power inhibited.'%(tmin,tmax))
if __name__=='__main__':main()
