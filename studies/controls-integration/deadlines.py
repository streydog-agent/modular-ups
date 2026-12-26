"""Joint recovery and expiry sensitivities. Not transistor or C-ext tolerance data."""
from network import schedule
from math import floor,ceil

def test(lib,save):
    rows=[]
    options=[('U604',30.1,1000,5000)]+[('U605',r,1000,3000) for r in (18.2,16.5,16.9,17.2,17.4)]
    for device,r_kohm,period,deadline in options:
        fitted=r_kohm in (18.2,30.1)
        for cap_error in ((0,2,5,10,20) if fitted else (2,5)):
            for retry in ((0,1,2) if device=='U605' else (0,)):
                # Bound from source issue, not time of wdog strobe.
                arrival=schedule(16,retry)['priority_us'] if device=='U605' else 0
                shortest=floor(r_kohm*100*.999*(1-cap_error/100)*.9)
                latest=ceil(r_kohm*100*1.001*(1+cap_error/100)*1.4)
                # No oscillator, scheduler, pulse or logic latency included.
                early=shortest-period-arrival
                late=deadline-latest-arrival
                rows.append(dict(device=device,population='R1' if fitted else 'alternate only',R_kohm=r_kohm,C_nom_nF=100,C_tolerance_percent=cap_error,
                    retry=retry,delivery_us=arrival,shortest_us=shortest,longest_us=latest,
                    remaining_retrigger_us=early,remaining_expiry_us=late,
                    screen='reject' if min(early,late)<=0 else 'conditional',authorized_W=lib.authorized_w()))
    assert any(r['screen']=='reject' for r in rows if r['retry']==1)
    assert all(min(r['remaining_retrigger_us'],r['remaining_expiry_us'])>=30 for r in rows
               if r['R_kohm']==17.2 and r['retry']==1)
    save('controls-integration/Watchdogs.csv',rows)
