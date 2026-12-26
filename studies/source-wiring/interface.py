"""Compare the eight SH-LF-02 departures and seven pickup joints against independent files."""
import csv, math
from pathlib import Path
D = Path(__file__).resolve().parent
R = D.parents[1]
def read(p):
    with open(p) as f:return list(csv.DictReader(f))
def xyz(row,n):
    return [float(row[k+n]) for k in 'xyz']
def close(a,b):
    assert math.dist(a,b)<.0001,(a,b)
kit={r['key']:r for r in read(R/'compact-kit/Deployed.csv') if r['unit']=='Source1'}
ports={p['Port']:p for p in read(R/'consolidation/limits/Wiring/Endpoints.csv')}
lands={r['ref']+'.'+r['pin']:r for r in read(R/'compact-kit/Lands.csv') if r['board']=='Control'}
ext={r['Ref']+'.'+r['Pin']:r['Net'] for r in read(R/'consolidation/interfaces/Pins.csv')}
items={p['part']:p for p in read(D/'Features.csv')}
paths=read(D/'Vertices.csv')
contacts={(p['item'],p['other']) for p in read(D/'Clearances.csv') if p['kind']=='touch'}
terminals=read(R/'studies/shunt-interfaces/Terminals.csv')
data=[]
for i,k in enumerate('M01 W01 M02 W02 M03 W03 M04 W04'.split()):
    key='X'+str(8501+i)
    pin=ports[key]
    terminal=next(t for t in terminals if t['port']==key)
    physical=pin['Shunt']+'.'+pin['Pin']
    assert physical==terminal['ref']+'.'+terminal['pin']
    assert terminal['terminal']==('I2','E2','I1','E1')[i%4]
    assert pin['Net']==terminal['net']==items[k]['net']
    frame=kit['MECH_Boards'+('001' if i>=4 else '')]
    centre=[(x+y)/2 for x,y in zip(xyz(frame,'0'),xyz(frame,'1'))]
    exit_pt=[x+float(terminal['local_'+h+'_mm']) for x,h in zip(centre,'xyz')]
    n=i^1
    name='MECH_Wiring'+(f'{n:03}' if n else '')
    face=kit[name]
    assert (k,name) in contacts
    axis=1 if i%2 else 2
    start=[(x+y)/2 for x,y in zip(xyz(face,'0'),xyz(face,'1'))]
    end=start.copy()
    start[axis],end[axis]=(xyz(face,m)[axis] for m in ('10' if i%4==0 else '01'))
    close(start,exit_pt)
    assert abs(math.dist(start,end)-4)<1e-6
    q=[r for r in paths if r['part']==k]
    close(end,xyz(q[-1 if i==4 else 0],'_mm'))
    data.append([key,physical,terminal['terminal'],pin['Net'],*start,*end,k,name,items[k]['start' if i==4 else 'end']])
for i,k in enumerate('W01 W02 W03 W04 A01 A02 A03'.split()):
    j='J'+str([8401,8402,1203,1202,8403,8404,8405][i])
    p='TP'+j[1:]+'.1'
    pad=lands[p]
    joint=items[j]
    assert joint['start']==p and pad['net']==joint['net']==items[k]['net']
    assert (k,j) in contacts and (j,'R1_Control_Lands') in contacts
    lo=xyz(joint,'0');hi=xyz(joint,'1')
    center=[(a+b)/2 for a,b in zip(lo,hi)]
    center[2]=(lo if pad['face']=='B.Cu' else hi)[2]
    close(center,[8+float(pad['u']),25+float(pad['v']),15.65 if pad['face']=='B.Cu' else 13.95])
    assert all(float(pad[d])-(hi[a]-lo[a])>.39999 for a,d in enumerate(['width','depth']))
    t=[r for r in paths if r['part']==k][-1 if i<4 else 0]
    dest=items[k]['start' if i<4 else 'end']
    if i>=4:assert ext[dest.rstrip('*')]==pad['net']
    data.append([p,j,pad['face'],pad['net'],*center,*xyz(t,'_mm'),k,'R1_Control_Lands',dest])
with open(D/'Interfaces.csv','w') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow('port pin contact net x0 y0 z0 x1 y1 z1 route mate opposite status'.split())
    for p in data:w.writerow(p+['HOLD'])
