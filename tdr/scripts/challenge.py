"""Chair's independent checks. Run from tdr."""
from itertools import combinations
from math import log,pi,exp,sqrt
from collect import save,rows
def dispatch(order,omitted=0,res=.4):
    hi=[0 if j==omitted else 24.4 if p=='H' else 12.2 for j,p in enumerate(order,1)]
    lo=[0 if j==omitted else 24 if p=='H' else 12 for j,p in enumerate(order,1)]
    coeff=sum((.40+res*i)*v for i,v in enumerate(hi,1))/46
    cap=min(9,225/max(hi)-.1,2944/sum(hi)-.1,200/coeff-.1)
    cmd=int(cap*1000+1e-7)/1000
    net=.88*sum(lo)*(cmd-.10)
    return min(1500,.8*(net-max(45,.1*net)-100)),cmd,coeff*(cmd+.1)
cases=[]
for a,b in combinations(range(14),2):
    order=''.join('L' if i in [a,b] else 'H' for i in range(14))
    v,cmd,rise=dispatch(order)
    worst,idx=min((dispatch(order,j)[0],j) for j in range(1,15))
    cases.append([order,cmd,round(rise,5),round(v,3),round(worst,3),idx,int(v>=1500),int(worst>=1500)])
assert sum(c[-2] for c in cases)==87 and sum(c[-1] for c in cases)==20
save('Order_check','Head to tail|Command A|Rise mV|Base W|Worst remaining W|One limiting loss position|Base at 1500|All omissions at 1500',cases)
checks=[]
def check(ref,name,x,unit,basis):
    checks.append([ref,name,round(x,6),unit,basis])
check('ME1.1','Extra pitch per module at 20 L',(2e7/282/224-314)/3,'mm','Margins fixed. 3 identical additions.')
check('ME1.1','Case with +1 mm each source',317*282*224/1e6,'L','Case widened in X')
check('ME1.2','Separator overlap each edge',(298-297.6)/2,'mm','Centered')
check('SYS2.2','Jackery 2000 v2 diagonal',sqrt(335**2+292**2+264**2),'mm','Below 520 mm occupied span')
cap=.18
for p in [200,300]:
    e=cap*(47.52**2-46**2)/2
    check('PWR1.1','Recovery at %d W'%p,1000*e/(563.904-100-p/.8),'ms','Ideal 180 mF from 46 to 47.52 V, 3 H sources')
for c in [.12,.18]:
    check('EE1.2','Ripple crest at %.0f mF'%(c*1000),48.48+1875/(2*pi*120*c*48.48),'V','No ESR or inverter buffering, linearized')
V=51*exp(-60/(330*cap))
check('SAF2.1','Head voltage after 60 s',V,'V','51 V, 180 mF, 330 ohms only')
check('SAF2.1','Energy after 60 s',.5*cap*V**2,'J','Illustrative remaining head energy, no inference of safe access')
check('TH2.1','One worn pole',57.92**2*.0004,'W','Additional 0.40 milliohm at first seam')
check('TH2.1','Total rise with worn pole',175.22+57.92*.4,'mV','Before uncertainty')
R=22;B=11000;Vs=31.5
offset=Vs*R/(R+B);tau=.2*R*B/(R+B)
check('EE1.1','Indicated at 31.9 s',1000*(offset+(Vs-offset)*exp(-31.9/tau)+.010),'mV','Two hypothetical parallel 22 kΩ bleeds, ideal diodes')
check('EE1.1','Completion including 100 ms hold',tau*log((Vs-offset)/(.08801-.010-offset))+.1,'s','Illustrative 200 mF, compare 32 s. Bleed selection open.')
for j in range(4):
    net=.88*sum(v*(i-.1) for k,(v,i) in enumerate([(24,9),(24,7.1),(12,5.1)],1) if k!=j)
    check('PWR2.1','Unequal HHL omit '+str(j),.8*(net-max(45,net*.1)-100),'W','No omission at 0. Pack current limits assumed 10, 8 and 6 A.')
check('PWR1.2','Wider H bounds at 9 A',(12*26+2*12.2)*9.1,'W','Upper H 26 V. Exceeds 2944 W aggregate.')
check('PWR1.2','After one H omission',.8*(.9*.88*(11*24*(8.553-.1)+2*12*8.9)-100),'W','26 V high command cap 8.553 A for H only. Before dynamic proof.')
save('Checks','Finding|Scenario|Result|Unit|Limits',checks)
print('Reproduced 87 of 91, 20 after losses.',len(checks),'other sensitivities')
