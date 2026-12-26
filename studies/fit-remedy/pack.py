"""Partition-first 135% dimensional study. No electrical, access or assembly claims."""
from data import *
from itertools import permutations,product
from functools import lru_cache
confirm()

def coord(p):return vec(p,'x y z')
def size(p):return vec(p,'width depth height')
def plus(a,b):return tuple(round(x+y,6) for x,y in zip(a,b))
def minus(a,b):return tuple(round(x-y,6) for x,y in zip(a,b))
def order(p):return tuple(sorted(p))
def raw():
    items={}
    for q in read(BASE+'Shelf.csv'):
        k=q['cell'],q['reference']
        items[k]=order(vec(q,'dx dy dz')),q['partition']
    if len(items)!=1964:raise ValueError('population')
    return items
def spaces():
    limits={}
    for q in read(BASE+'Pockets.csv'):
        label=q['label']
        if label in ('low0','low1'):continue   # omit both shoulder recesses near the new key
        limits[label]=(coord(q),size(q),q['zone'])
    limits['AC front margin']=((69,125.5,138),(206,7.5,79),'upper')
    limits['AC back margin']=((69,267,138),(206,7.5,79),'upper')
    limits['Tail low']=((289,18,16),(16,65,19),'upper')
    limits['Tail high']=((289,18,81),(16,65,23),'upper')
    limits['Tail mid']=((294,41,41),(11,31,36),'upper')
    limits['AC right']=((282,127,188),(25,37,30),'upper')
    limits['AC end']=((282,127,138),(25,23,49),'upper')
    limits['AC rear lip']=((281.4,263.1,136),(24.4,10.8,81),'upper')
    limits['AC heel']=((282,223,201),(16,39,17),'upper')
    for i in range(3):
        for j in range(2):
            label=f'Source{i+1}/F'+('501' if j==0 else '1101')
            limits[label]=((54+86*i+14.4*j,54,24),(11.6,44,12.4),'S'+str(i+1))
    limits['Head/MECH_Distribution']=((235,212,30),(17,17,35),'Head')
    for i in (1,2):
        limits['Head/MECH_Distribution00'+str(i)]=((235-i*16,212,30),(12,17,35),'Head')
    return limits

def place(remaining,used,k,pocket,o,dims,actual,mode):
    body,partition=remaining.pop(k)
    if order(actual)!=body or any(d<a-1e-6 for d,a in zip(dims,actual)) or math.prod(dims)<math.prod(actual)*1.35-1e-5:
        raise ValueError((k,dims,actual,body))
    used.append([*k,partition,pocket,mode,*[round(q,5) for q in (*o,*dims,*actual)],'HOLD'])
def jaw_cells(m,used,limits):
    for n in (1,2,3):
        owner='S'+str(n)
        label='Source'+str(n)+'/MECH_Reserved003'
        for i,part in enumerate(('JawP','JawN')):
            origin=plus(limits[label][0],(15.5*i,0,0))
            groups=collections.defaultdict(list)
            for k,(dims,family) in m.items():
                if k[0]==owner and family==part:groups[dims].append(k)
            def add(at,guard,body):
                k=groups[order(body)].pop()
                place(m,used,k,label,plus(origin,at),guard,body,'matched')
            # Each independent series has a distinct polymer carrier and rear lacing reserve.
            add((.4,.2,0),(12.8,12,21.5),(12,10,20))
            for j in range(5):add((1.4,.2,21.5+j*6),(10.6,16.1,6),(10,15,5))
            for j in range(3):add((1,.2,51.5+j*3.8),(11.3,13.8,3.8),(11,13,3))
            for j in range(2):
                add((.5+5.7*j,13,0),(5.6,3,5.6),(5,2,5))
                add((.5+3.5*j,13,6),(3.4,3.4,4.2),(2.8,2.8,3.5))
                add((.5+3.5*j,13,10.5),(3.4,2.4,4.5),(3,2,4))
            for j in range(17):
                add((.5+1.92*(j%6),16.6,2.9*(j//6)),(1.9,1.9,2.8),(1.5,1.5,2.3))
            for j in range(14):
                add((.5+1.6*(j%7),16.6,9+2.6*(j//7)),(1.5,1.5,2.5),(1,1,2))
            if any(groups.values()): raise ValueError('jaw entries')
def fixed(m,used,limits):
    def ac(ref,o,d,b):
        place(m,used,('AC',ref),'Inverter/K230',o,d,b,'matched')
    ac('J90002',(9.5,141,163.5),(42,39,41),(40,30,40))
    for i in range(2):ac('K9000'+str(2+2*i),(10.5+20*i,141,134.5),(18.2,42.5,26),(14,42,25))
    for i,ref in enumerate(('U90068','U90071','U90069','U90070','U90078','U90079')):
        ac(ref,(9.5,186+36.5*(i%2),134.5+17.4*(i//2)),(42,36.5,17.2),(40,30,16))
    # Top group, mounted in one layer above a reserved horizontal substrate.
    ac('F90008',(9.6,186,189),(13.5,34,11.5),(12,32,10))
    ac('K90001',(23.5,186,189),(13.5,21.5,11.5),(12,20,10))
    ac('K90006',(37.5,186,189),(13.5,21.5,11.5),(12,20,10))
    ac('R90111',(23.5,208,189),(13.5,21.5,7),(12,20,6))
    ac('U90072',(37.5,208,189),(13.5,16,5.4),(10,15,5))
    for i in range(4):
        ac('U9007'+str(4+i),(10+14*(i%2),231+13*(i//2),189),(13.8,12,3.8),(13,11,3))
    ac('L90007',(38,225,189),(8,8,5.5),(7,7,5))
    ac('U90073',(38,234,189),(6,6,2.5),(5,5,2))
    small=sorted([k for k in m if k[0]=='AC'],key=lambda k:math.prod(m[k][0]),reverse=True)
    x,y=38,241
    for i,k in enumerate(small):
        a,b,c=m[k][0]
        # Thin passive group allocated as one layer in two rectangles.
        if i==0:x,y=10,220.25
        if i==4:x,y=38,241
        if i==7:x,y=38,245
        if i>=10:x,y=38+2*((i-10)%6),250+2.8*((i-10)//6)
        if i>=28:x,y=49,246
        ac(k[1],(x,y,189),(1.1*b,1.1*c,1.15*a),(b,c,a))
        x+=1.1*b+.1
    for n in (1,2,3):
        for ref in ('F501','F1101'):
            name=f'Source{n}/'+ref
            place(m,used,(f'S{n}',ref),name,*limits[name][:2],(10,32,12),'matched')
    for i,ref in enumerate(('F2101','R2101','R2102')):
        lab='Head/MECH_Distribution'+('00'+str(i) if i else '')
        o=limits[lab][0]
        place(m,used,('Head',ref),lab,o,((13,13,34) if i==0 else (8,13,22)),((10,12,32) if i==0 else (6,12,20)),'matched')
    for i,k in enumerate(k for k in list(m) if m[k][0]==(28.,30.,35.)):
        place(m,used,k,'AC top',(72+41.6*(i%5),135+32.5*(i//5),188),(41.6,32.5,30),(35,30,28),'transit')

@lru_cache(None)
def dims_possible(body):
    # Redistribute guard around a rigid oriented body. Each size rounds up to 0.01 mm.
    options=set()
    for a,b in (((1.105,1.105),) if max(body)<10 else ((1.105,1.105),(1.03,1.03),(1.02,1.12),(1.01,1.19),(1.07,1.07),(1.01,1.05),(1.065,1.25))):
        for f in set(permutations((a,b,1.35/(a*b)))):
            for d in set(permutations(body)):
                dims=tuple(math.ceil(d[i]*f[i]*100)/100 for i in range(3))
                options.add((dims,d))
    return sorted(options)
def put(m,used,pool,k,mode=0):
    raw=m[k][0];best=None
    for i,(name,o,lim,z) in enumerate(pool):
        if math.prod(lim)<1.35*math.prod(raw) or any(a<b for a,b in zip(order(lim),raw)):continue
        if z not in (k[0],'harness','upper'):continue
        if best is not None and (z!=k[0],math.prod(lim))>best[0][:2]:continue
        for d,b in dims_possible(raw):
            if any(d[j]>lim[j]+.000001 for j in range(3)):continue
            rem=tuple(lim[j]-d[j] for j in range(3))
            score=(z!=k[0],math.prod(lim),min(rem),sorted(rem)[1],d)
            if best is None or score<best[0]:best=(score,i,name,o,lim,z,d,b)
    if best is None:return False
    _,i,name,o,lim,z,d,b=best
    pool.pop(i)
    rem=list(lim)
    for j in sorted(range(3),key=lambda j:(lim[j]-d[j])/lim[j],reverse=True):
        offset=list(o);offset[j]=round(o[j]+d[j],6);rem[j]=round(lim[j]-d[j],6)
        if min(rem)>=1:pool.append((name,tuple(offset),tuple(rem),z))
        rem[j]=d[j]
    place(m,used,k,name,o,d,b,'local' if z==k[0] else 'transit')
    return True

def trial():
    m=raw();limits=spaces()
    used=[]
    fixed(m,used,limits)
    jaw_cells(m,used,limits)
    exclude={r[3] for r in used}
    pool=[(n,*v) for n,v in limits.items() if n not in exclude]
    # Restore S90011/12 only for the unchanged 1,964-envelope comparison.
    for k in sorted(list(m),key=lambda k:(min(m[k][0]),math.prod(m[k][0])),reverse=True):
        put(m,used,pool,k)
    return m,used
def validate(used,m):
    original=raw();lim=spaces();bb=[]
    for row in used:
        cell,ref,fam,name,scope,*numbers=row
        dims,f=original.pop((cell,ref))
        o=tuple(numbers[:3]);d=numbers[3:6];b=numbers[6:9]
        origin,field,z=lim[name];box=end(o,d)
        if not inside(box,end(origin,field)):raise ValueError((name,row))
        if any(intersects(box,a) for a in bb):raise ValueError(('collision',name,row))
        if f!=fam or order(b)!=dims or math.prod(d)<1.35*math.prod(b)-.0001:raise ValueError(ref)
        bb.append(box)
    if original!=m:raise ValueError('miscount')
if __name__=='__main__':
    m,used=trial()
    validate(used,m)
    print(len(used),len(m),sum(math.prod(d) for d,p in m.values())/1000)
    print(collections.Counter(d for d,p in m.values()))
    save('Cells','owner reference partition pocket fit x y z dx dy dz body_x body_y body_z status',used)
