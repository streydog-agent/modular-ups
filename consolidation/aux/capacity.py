"""Offline unchanged-copper R8223 population study. No dispatch or hardware control."""
import csv
from pathlib import Path
import sys
from evaluate import export, val, parallel

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'l32/dispatch'))
from rating import flow, useful, HEAD_AUX_W
from screening import STEPS

profiles=[(31.5,8200),(29.,12000),(28.,15000),(26.,24000),(24.4,180000)]
levels={'H':(24.,24.4),'M':(18.,18.3),'L':(12.,12.2)}

def full_scale(rs,c):
    vref=2.5*(1+c*.004)
    rh=val('R8221')*(1-c*.0035)+(20.,9.,0.)[c+1]
    rl=val('R8222')*(1+c*.0035)
    if rs:
        rl=parallel(rl,rs*(1+c*.0035)+(0.,.6,5.)[c+1])
    vbuf=vref*rl/(rh+rl)+c*(.003+2e-6*parallel(rh,rl))
    load=parallel(val('R610')*(1+c*.015),(100e3,170e3,1e99)[c+1])
    vp=vbuf*load/(load+val('R609')*(1-c*.0035)+(20.,9.,0.)[c+1])+c*.005
    return vp*(.0197/.005065,4.,.0203/.004935)[c+1]+c*.1

def run():
    trips=list(csv.DictReader((Path(__file__).resolve().parent/'Trip.csv').open()))
    early=min(float(r['fold_earliest_V']) for r in trips)
    late=max(float(r['fold_latest_V']) for r in trips)
    assert levels['H'][0]-.25>late and levels['M'][1]<early
    assert val('R8223')==profiles[0][1]
    ratios=[]
    cases=[]
    for vmax,r in profiles:
        values={'H':r,'M':None,'L':None}
        low=full_scale(None,1)
        high=full_scale(r,1)
        ceiling=216 if vmax<=24.4 else 208
        assert max(low,high)+.8<=10
        assert low*(late+.25)<=216 and high*vmax<=ceiling
        ratios.append(dict(profile_max_V=vmax,R8223_ohm=r,
            folded_min_A=full_scale(r,-1),folded_nom_A=full_scale(r,0),
            folded_max_A=high,folded_max_W=high*vmax,folded_margin_W=ceiling-high*vmax,
            folded_at_31p5_W=31.5*high,low_max_A=low,low_max_W=low*(late+.25),
            total_current_max_A=.8+max(low,high),installed=int(r==val('R8223'))))
        for name in ['HML','HHH','HHHH','HHHHH','HHHML','HHHHML','HHHHHML','HHHHHH','HHHHHHH']:
            for eta in (.88,.80):
                for loss in sorted(set(['none',*name])):
                    roster=name.replace(loss,'',1)
                    upper=[levels[k][1]*full_scale(values[k],1) for k in roster]
                    amps=[w/46 for w in upper]
                    if loss!='none':
                        amps.insert(name.index(loss),0)
                    seg,delta,pl=flow(amps,[.00035]*len(amps),.0004)
                    assert seg[0]<=64 and sum(upper)<=2944 and max(delta)<=.2
                    def ac(c):
                        ib=[full_scale(values[k],c)-(.10 if c==0 else 0.) for k in roster]
                        floor=sum(levels[k][0]*a*eta for k,a in zip(roster,ib))
                        return useful(max(0,floor-pl))[2]
                    corner=ac(-1)
                    cases.append(dict(profile_max_V=vmax,R8223_ohm=r,order=name,source_lost=loss,net_eta=eta,
                        upper_boost_W=sum(upper),bus_head_A=seg[0],segment_drop_mV=1000*max(delta),
                        extra_loop_loss_W=pl,nom_less_tracking_AC_W=ac(0),adverse_AC_W=corner,
                        headroom_to_450_W=corner-450,
                        current_step_bound_W=max(w for w in STEPS if w<=min(corner,450)),
                        authorized_W=0))
    export('Populations',ratios)
    export('Capacity',cases)
    print('DC floor for 450 W', (HEAD_AUX_W+450/.8)/.9)
    print('3 sources upper bound even at unity boost',useful(3*216)[2])
    for i in cases:
        if i['net_eta']==.88 and i['source_lost']=='none' and i['R8223_ohm'] in (8200,180000):
            print(i['order'], i['R8223_ohm'], *(round(i[k],2) for k in ('nom_less_tracking_AC_W','adverse_AC_W','current_step_bound_W')))

if __name__=='__main__':
    run()
