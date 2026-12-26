"""Read Q01 and R1 from disk. Test pin identity, solve DC copper and compare existing protection envelopes."""
import csv,math,cmath,itertools,json
from collections import Counter
from variant import R,B,D,p,MPN,NEW
def write(file,head,rows):
    with (D/(file+'.csv')).open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(head.split()+['release'])
        for row in rows:w.writerow([round(i,7) if isinstance(i,float) else i for i in row]+['HOLD'])
def read(path):
    with path.open() as f:return list(csv.DictReader(f))
def board(d):
    return p.LoadBoard(str(d/'Control.kicad_pcb'))
def nets(b):
    return Counter((o.GetReference(),s.GetNumber(),s.GetNetname()) for o in b.GetFootprints() for s in o.Pads())
def unchanged(b):
    return Counter((o.GetReference(),o.GetValue(),o.GetFPIDAsString(),s.GetNumber(),s.GetNetname(),p.ToMM(s.GetPosition())) for o in b.GetFootprints() if o.GetReference()!='R501' for s in o.Pads())
old,new=board(R),board(B)
assert nets(new)==nets(old) and unchanged(new)==unchanged(old)
assert len(new.GetFootprints())==374 and new.GetCopperLayerCount()==6
assert (B/'Control.kicad_pro').read_bytes()==(R/'Control.kicad_pro').read_bytes()
fp=new.FindFootprintByReference('R501')
assert MPN in fp.GetValue() and NEW in fp.GetFPIDAsString()
pads=[]
for i in fp.Pads():
    pin=int(i.GetNumber())
    u,v=p.ToMM(i.GetPosition())
    bb=i.GetBoundingBox();size=p.ToMM(bb.GetSize())
    x,y=round(u-100,6),round(v-50,6)
    ref=['LV_FAST','CSB1','CSA1','L_IN'][pin-1]
    assert i.GetNetname()==ref
    assert abs(y-(73.475 if pin<3 else 81.525))<1.e-5
    assert abs(size[1]-2.55)<5e-6 and abs(size[0]-(5.60 if pin in (1,4) else .90))<5e-6
    assert x==(54.15 if pin in (1,4) else 58.20)
    pads.append([pin,ref,x,y,*[round(v,4) for v in size],8+x,25+y,13.95])
write('Lands','pin signal u v width depth X Y Z',sorted(pads))
def wire(b,net):
    return sum(p.ToMM(t.GetLength()) for t in b.GetTracks() if t.GetNetname()==net)
write('Kelvin','net from_pin to_pin R1_mm Q01_mm',[[n,'R501.'+pin,j,wire(old,n),wire(new,n)] for n,pin,j in [('CSB1','2','J566'),('CSA1','3','J567')]])
# Extend prior solver with the open circuit voltage at the pickup resistor.
# Ground port2 and force 1 A out of port1. R821x itself is omitted.
model=R.parents[1]/'limits/input/copper.py'
src=model.read_text().split('def main(')[0]
src=src.replace('    return dict(net=net,','''    u=147.025; v=108.95 if net=='LV_FAST' else 111.55
    index=labels[3,np.argmin(abs(y-v)),np.argmin(abs(x-u))]-1
    assert index>=0 and live[index], (net,h,index)
    volts=np.zeros(n);volts[live]=z*rs
    err=volts[index] if net=='LV_FAST' else volts[0]-volts[index]
    return dict(tap=1000*err,net=net,''')
ns={'__file__':str(model)}
exec(compile(src,str(model),'exec'),ns)
ns.update(layers=[p.F_Cu,p.In1_Cu,p.In4_Cu,p.B_Cu],depth=[0,.35,1.16,1.51])
paths=[]
for net,a,b in [('LV_FAST','Q562.5','R501.1'),('L_IN','R501.4','J562.1')]:
    for h in [.10,.08,.075]:
        for rev,brd in [('R1',old),('Q01',new)]:
            r=ns['measure'](brd,net,a,b,(145,73,169,155),h)
            paths.append([rev,net,a,b,h,r['hot_mohm'],r['tap'],r['hot_mohm']*.144])
write('Copper','rev net from to pitch_mm hot_mohm tap_mohm at12A_W',paths)
# Baseline #7 and #6 assumptions compared with a new stress allocation.
effects=[]; pickup=[]; comp=[]
cases=[('prior',.013),('TCR75',.01+75e-6*75),('TCR100',.01+.0001*75),('aged',.01+.0001*75+.01)]
base=read(R.parents[1]/'aux/Trip.csv')
for case,delta in cases:
    lo,hi=5*(1-delta),5*(1+delta)
    for temp in (70,100,125,150):
        rated=(1 if case=='prior' else 4)*(170-temp)/100
        for current in (10,12,18,27):
            power=current**2*hi/1000
            effects.append([case,temp,current,hi,power,rated,rated-power,current*hi,(20*current*hi/1000)])
    for envelope,nH,mohm in [('wide',10,1),('tight',5,.5)]:
        samples=[]
        for row in base:
            l=float(row['L_sense_nH']);c=float(row['force_added_mohm'])
            if l>nH or c>mohm:continue
            offset=.15+32/54.4*l
            threshold=float(row['Vref_effective'])*1000
            samples.append(((threshold/20.02-offset)/(hi+c),(threshold/19.98+offset)/(lo+c)))
        early=min(a for a,b in samples);late=max(b for a,b in samples)
        pkmin=38.5*24.375e-6*68100*.999/hi
        pkmax=62.25*25.625e-6*68100*1.001/lo
        pickup.append([case,envelope,lo,hi,early,late,pkmin,pkmax,pkmin-12.553,
                       math.sqrt((late+5*32/54.4)**2+1024/54.4)])
assert abs(pickup[0][4]-11.173)<.001
write('Heat','case derating_axis_C Irms_A fixed_high_mohm dissipation_W rating_W room_W pickup_mV U8210_ideal_V',effects)
write('Pickup','case range low_mohm high_mohm U8211_early_A U8211_late_A IPK_early_A IPK_late_A early_minus_12p553_A late_5us_1uF_A',pickup)
for nH,kHz in itertools.product((0,1,3,5,10),(5,67.5,90,100,110,500)):
    s=2j*math.pi*kHz*1000
    h=(1+s*nH*1e-9/.005)/(1+s*2*100e-9)
    comp.append([nH,kHz,nH*100,abs(h),math.degrees(cmath.phase(h)),(nH-1)*32/54.4/5,(nH*100+27*5.1375)])
write('Transfer','series_nH kHz ideal_Cdiff_nF ratio phase_deg ramp_residual_A step_100Aperus_mV',comp)
print('Q01. All nets retained. ERC, parity, clearance and magnetic limits checked separately.')
