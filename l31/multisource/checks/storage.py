"""Match the low-frequency equivalent of the switching trial and inspect frequency sensitivity."""
import sys
from pathlib import Path
import numpy as np
from roster import save,cases
root=Path(__file__).resolve().parents[1]
for sub in ('phases','modes'):
    sys.path.insert(0,str(root/sub))
from phases import points,record
from modes import Plant,loop_metrics,check_multiport,mode_rows
def model(key,missing,corn):
    m=Plant(key,missing,corner=corn)
    if m.I>9:return None
    count=2 if key=='C' else 1
    cb,cc=count*470e-6,4.7e-6
    m.co=cb+cc
    m.ro=((.020/count)*cb**2+.003*cc**2)/m.co**2
    m.continuous();m.hold()
    check_multiport(m)
    fc,pm,gm,_=loop_metrics(m)
    mode=min(mode_rows(m),key=lambda r:r[5])
    return dict(case=key,lost=missing,trial=corn,C_local_uF=m.co*1e6,R_local_mohm=m.ro*1000,
             crossover_Hz=fc,PM_deg=pm,GM_dB=gm,max_radius=max(abs(np.linalg.eigvals(m.close()[0]))),
             min_zeta=mode[5],mode_Hz=mode[4])
if __name__=='__main__':
    out=[]
    clock=[]
    for key,(roster,_) in cases.items():
        for loss in range(len(roster)+1):
            for corn in ('nominal','spread_free','spread_locked'):
                row=model(key,loss,corn)
                if row:out.append(row)
        p=next(points(key))
        for f in [75,90,100,110]:
            for a in record(p,1000.*f,54.4e-6,48.,2 if key=='C' else 1,2048):
                if a['mode'] in ('free','slots','stride'):
                    clock.append({k:a[k] for k in 'case f_kHz mode OR_positive branch_max_A bus_mVpp head_AC_Arms IL_peak_A'.split()})
    save('Storage',out);save('Frequency',clock)
