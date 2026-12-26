#!/usr/bin/python3
"""Read both clock PCB files without saving them. Lengths and gaps in mm."""
import csv, math
from pathlib import Path
import pcbnew as k
D=Path(__file__).resolve().parent
R=D.parents[1]
E=R/'consolidation/head'
def read(p):
    with p.open() as f:return list(csv.DictReader(f))
def write(name,cols,rows):
    with (D/name).open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(cols.split());w.writerows(rows)
def pos(v):return (round(v.x/1e6-100,6),round(v.y/1e6-70,6))
def board(d):
    b=k.LoadBoard(str(d/'ClockHead.kicad_pcb'))
    pads={(x.GetReference(),t.GetNumber()):(t.GetNetname().lstrip('/'),*pos(t.GetPosition()),t.GetDrillSize().x/1e6)
          for x in b.GetFootprints() for t in x.Pads()}
    tracks=sorted((t.GetNetname().lstrip('/'), t.GetLayerName(), *pos(t.GetStart()),*pos(t.GetEnd()),t.GetWidth()/1e6)
                  for t in b.GetTracks() if t.GetNetname() in ('/CLK_A','/CLK_B'))
    return pads,tracks
a,u=board(R/'boards/clock')
b,v=board(E)
assert u==v and len(u)==14
assert a.keys()==b.keys() and len(a)==63 and all(a[t][0]==b[t][0] for t in a)
assert {k for k in a if a[k][1:3]!=b[k][1:3]}=={('J3805','1'),('J3805','2')}
write('Pins.csv','Ref Pin Net Old_u Old_v Old_drill Front_u Front_v Front_drill',
      [[*t,*a[t],*b[t][1:]] for t in sorted(a)])
write('Tracks.csv','Net Layer u1 v1 u2 v2 width length_mm',
      [[*c,round(math.dist(c[2:4],c[4:6]),6)] for c in v])
ports={(p['reference'],p['pin']):p for p in read(R/'studies/controller-architecture/Ports.csv')}
wires=[]
for p in read(E/'Leads.csv'):
    j,i=p['lead'].split('.')
    n,x,y,drill=b[j,i]
    assert n==p['net'] and drill==0 and a[j,i][-1]>0
    assert abs(float(p['x'])+51-y)<1e-6 and abs(float(p['y'])-46-x)<1e-6
    if j=='J3801':
        q='Control[1].J1801.'+i
        mate=next(z for z in read(R/'consolidation/review/PinMigration.csv') if 'J1801' in z.values() and i in z.values() and n in z.values())
        beyond='J1803.'+i+' -> '+({'2':'Tail.J1806.1','3':'Tail.J1806.2'}.get(i,'insulated NC'))
        missing='mate travel / stamped radius'
    elif j=='J3804':
        q='Supervisor.J2205.'+i
        peer=ports['J2205',i]
        assert peer['signal']==dict(CLK3_H='HEAD_3V3').get(n,n)
        beyond='Supervisor R0'
        # The earlier overlay stops at the edge of the pocket, not the upper board.
        missing=round(math.dist((float(p['end_x']),float(p['end_y']),float(p['end_z'])),
                         (-70+float(peer['X_mm']),45+float(peer['Y_mm']),89.6)),3)
    else:
        q='S18 protected CLK5.'+i;beyond='independent island';missing='supply unplaced'
    wires.append([j,i,n,x,y,round(77-x,3),q,beyond,p['pad_to_boundary_mm'],p['min_bend_mm'],missing])
assert len(wires)==9
write('Leads.csv','Ref Pin Net Face_u Face_v Mirrored_u Mate Next Boundary_mm Bend_mm Further_min_mm',wires)
timing=[]
for d,f in [('rear',R/'consolidation/review/ClockSweep.csv'),('front',E/'Sweep.csv')]:
    for n in (3,14,16):
        z=[r for r in read(f) if int(r['stations'])==n]
        assert len(z)==72
        peak=max(float(i['span_ns']) for i in z)
        timing.append((d,n,len(z),peak,round(15-peak,4),sum(float(i['span_ns'])>15 for i in z),
                       sum(int(i['recross_400mV']) for i in z),'HOLD'))
write('Comparison.csv','Assembly Stations Cases Peak_ns Margin_ns Above_15ns Recross Status',timing)
gaps={r['comparison']:float(r['nominal_mm']) for r in read(E/'Margins.csv')}
study=[('rear solder',0.10,1.00,0.20),('front floor',1.70,0,0.30),('floor stock',2.40,2,0.25),
       ('insert spacing',gaps['insert spacing'],0,0.30),('insert to wall',gaps['insert to wall'],0,0.30),
       ('clamp radial',gaps['jacket to clamp groove'],0,0.05),
       ('wire to board',gaps['wire to board'],0,0.20),
       ('wire to S06',gaps['wire to retained volumes'],0,0.50)]
write('Stack.csv','Interface Nominal_mm Assumed_min_mm Adverse_mm Surplus_mm Result',
      [[a,b,c,d,round(b-c-d,5),'REJECT' if b-c-d<1e-6 else 'conditional'] for a,b,c,d in study])
print('Front and rear • 63 pins, 14 segments, 9 conductors')
for line in timing:print(*line)
