"""Compare actual Power R1 and Control R1 to the prior hot DC solver. Edge metric is a separate gate."""
from common import *
import types,math
import pcbnew as k
model=P/'limits/input/copper.py'
src=model.read_text().split('def main(')[0]
ns={'__file__':str(model)}
exec(compile(src,str(model),'exec'),ns)
old=rows(P/'limits/CopperC.csv');out=[]
for name in ('Control','Power'):
    board=k.LoadBoard(str(OUT/name/(name+'.kicad_pcb')))
    ctrl=name=='Control'
    bbox=(149,73,169,155) if ctrl else (22,0,68,29)
    check=[i for i in old if i['board']==name]
    active={i['net'] for i in check}
    ns['layers']=[k.F_Cu,k.In1_Cu,k.In4_Cu if ctrl else k.In2_Cu,k.B_Cu]
    ns['depth']=[0,.35,1.16,1.51] if ctrl else [0,.27,1.24,1.51]
    if ctrl:
        # No PGND or force connections on the inserted signal layers. Only through barrels carry these nets in this integration box.
        for z in board.Zones():
            if z.GetNetname() in active:assert z.GetLayer() in ns['layers']
        for t in board.GetTracks():
            if t.GetNetname() in active:
                if t.GetClass()=='PCB_VIA':
                    x,y=k.ToMM(t.GetPosition())
                    if bbox[0]<x<bbox[2] and bbox[1]<y<bbox[3]:assert t.GetViaType()==k.VIATYPE_THROUGH
                else:assert t.GetLayer() in ns['layers']
    if not ctrl:
        for h in (.25,.15):
            for net,a,b in [('DUMP_D','Q7801.5','J7824.1'),('PGND','Q7801.1 Q7801.2 Q7801.3','J552.1'),
                        ('HV_LOCAL','D503.2','J7823.1')]:
                check.append(dict(net=net,first=a,last=b,grid_mm=h,hot_mohm=''))
    for i in check:
        dump=i['hot_mohm']==''
        p=ns['measure'](board,i['net'],i['first'],i['last'],(0,0,68,29) if dump else bbox,float(i['grid_mm']))
        r=p['hot_mohm'];test=37 if dump else 12
        out.append([name,p['net'],i['first'],i['last'],p['grid_mm'],p['nodes'],i['hot_mohm'],r,test,round(r*test,6),round(r*test**2*.001,6),'HOLD'])
write(OUT/'Paths.csv','board net first last grid_mm nodes prior_mohm hot_mohm test_A drop_mV loss_W release',out)
print(len(out),'paths')
