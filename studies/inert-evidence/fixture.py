from native import *
from plan import HERE, read, reach, csv_bytes
results=[]
inventory=[]
def fixture(name,parts):
    results.extend(create(HERE,name,parts))
    for label,shape,c in parts:
        if isinstance(shape,tuple):shape=(cylinder if len(shape)==5 else box)(*shape)
        inventory.append([name,label,*[round(t,5) for t in limits(shape)],round(shape.Volume,5),'HOLD'])
# Stand outside the two DM-02 long edges. Optical flags are independent of the seam.
parts=[('F01 / platen support',(-48,-42,-18,344,254,10),INK)]
for i,x in enumerate([86,172]):
    for j,y in enumerate([-35,199]):
        h=f'F{i+1}'+('R' if j else 'F')
        parts.extend([(h+' / witness pillar',(x-8,y,-8,16,8,134),TEAL),
                      (h+' / axial station',(x-.25,y-.5,0,.5,.5,115),ORANGE)])
    parts.extend([(f'BR{i+1} / optical bridge',(x-8,-35,126,16,242,8),GREY),
                  (f'CL{i+1} / seam sightline',(x-.25,-35,134,.5,242,.5),ORANGE)])
fixture('DockStand',parts)
# Manual reference surfaces in nominal gauge coordinates. Remove walls for loading.
w,d,h=314.6,282.6,224.6
parts=[('Z0 / datum bed',(-12,-12,-10,w+24,d+24,10),INK),
       ('X0 / left cheek',(-12,-12,0,12,d+24,h),TEAL),
       ('Y0 / front cheek',(0,-12,0,w,12,h),GREY),
       ('X1 / free right cheek',(w,-12,0,12,d+24,h),GREY),
       ('Y1 / free rear cheek',(0,d,0,w,12,h),TEAL),
       ('Z1 / free roof',(-12,-12,h,w+24,d+24,10),GREY)]
fixture('CaseGauge',parts)
K01=read('compact-kit/Packed.csv')
for i,k in enumerate('xyz'):
    lo=min(float(p[k+'0']) for p in K01)
    hi=max(float(p[k+'1']) for p in K01)
    if abs(lo)>1e-6 or abs(hi-(314,282,224)[i])>1e-6:raise ValueError('K01 gauge changed')
# Three separate local jaw gauges, key travel −20 to +8, ±0.45 permitted study offset.
parts=[]
for j,(diam,dy) in enumerate([(25,0),(25.5,.45),(25.5,-.45)]):
    x=180*j
    deck=box(x-45,-40,-34,165,80,8)
    track=box(x-20,-3.5,-35,28,7,11).multiFuse([cylinder(x+a,0,-35,3.5,11) for a in (-20,8)])
    deck=deck.cut(track).removeSplitter()
    name='J'+str(j+1)
    parts.extend([(name+' / slot',deck,INK),(name+' / sled',(x-3,-14,-26,22,28,6),TEAL),
                  (name+' / dowel',(x+8,0,-33,3.35,7),ORANGE),
                  (name+' / spacer',(x+8,dy,-20,8,3),TEAL),
                  (name+' / post',(x+8,dy,-17,diam/2,34),ORANGE)])
fixture('JawSlides',parts)
parts=[]
deck=box(-90,-660,-24,560,120,12)
for r in reach():
    if float(r[2])!=0:continue
    x,y=map(float,r[7:9]);name=r[0]+' / '+r[1]
    deck=deck.cut(cylinder(x,y,-25,4.1,14))
    parts.extend([(name+' / spigot',(x,y,-23,4,11),INK),(name+' / collar',(x,y,-12,10,6),TEAL),
                  (name+' / post',(x,y,-6,12.5,34),ORANGE)])
fixture('ReachBench',[('R01 / six origins',deck,GREY)]+parts)
(HERE/'Reopen.csv').write_bytes(csv_bytes('fixture format solids volume_mm3 volume_delta_mm3 span_delta_mm status',results))
(HERE/'FixtureParts.csv').write_bytes(csv_bytes('fixture label x0 y0 z0 x1 y1 z1 volume_mm3 status',inventory))
