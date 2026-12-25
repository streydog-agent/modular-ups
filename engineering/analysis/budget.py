"""Synthetic loaded-post corner budgets, excluding permission for any pack."""
from pathlib import Path
import sys,csv,math
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parents[1]/'l32/dispatch'))
from rating import Source
data=[]
for mv in (10400,12000,18000,24000,24400,24500,31500):
    for eta in (.75,.8,.88,.94):
        for name,path_mohm,amp in (('reference',25,10),('hot_or_aged',85,8)):
            v=mv*.001
            # Window is the declared lower to upper LOADED post voltage.
            hi=min(31.5,v*61/60)
            source=Source(v,hi,ceiling=amp,eff_low=eta)
            cmd=math.floor(1000*source.cap+1e-9)
            draw=cmd/1000+.9
            lower,upper=source.power(cmd*.001)
            assert draw<=amp and upper<=(216 if hi<=24.4 else 208)+1e-7 and cmd<=9000
            data.append(dict(screen=name,loaded_low_V=v,loaded_high_V=hi,eta=eta,
                path_mohm=path_mohm,total_limit_A=amp,max_command_mA=cmd,max_draw_A=draw,
                sag_V=draw*path_mohm/1000,required_open_V=v+draw*path_mohm/1000,
                path_loss_W=draw**2*path_mohm/1000,aux_allowance_W=.8*hi,
                branch_lower_W=lower,upper_input_W=upper,authorized_W=0))
with (out/'Budget.csv').open('w') as f:
    w=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n')
    w.writeheader()
    for r in data:w.writerow({k:round(x,6) if type(x)==float else x for k,x in r.items()})
