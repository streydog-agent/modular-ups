"""Cold-storage sensitivity. Seek guarded volumes inside the K01 envelope."""
from packing import *
import numpy as np,sys
sys.path.insert(0,str(R/'compact-kit'))
from model import harness
def box(r):return tuple(float(r[k]) for k in 'x0 y0 z0 x1 y1 z1'.split())
def pos(a,b):return all(min(a[i+3],b[i+3])>max(a[i],b[i])+1e-6 for i in range(3))
parts=read(R/'compact-kit/Packed.csv')
def apertures():
    # Use actual projected clear aisles for vertical access. Outer-wall clearance
    # and half-millimetre local setback included before extracting rectangles.
    m=np.zeros((314,282),dtype=bool)
    m[9:305,10:120]=True
    for p in parts:
        if p['unit'] in ('Harness1','Leaf1') and p['deck']!='Cable' and 'shelf' not in p['title']:
            x,y,_,X,Y,_=box(p)
            m[math.floor(x-.5):math.ceil(X+.5),math.floor(y-.5):math.ceil(Y+.5)]=False
    # All three harnesses have identical XY. Centre samples within 0.25 mm of
    # each other nominally, with a conservative square around each sample.
    for pole in (-1,1):
        for e in harness._stored(pole,0):
            for f in np.linspace(e.FirstParameter,e.LastParameter,math.ceil(e.Length/.2)+1):
                q=e.valueAt(f)
                m[math.floor(q.x+7-4.15):math.ceil(q.x+7+4.15),math.floor(q.y+7-4.15):math.ceil(q.y+7+4.15)]=False
    free=int(m.sum())
    output=[]
    for n in range(50):
        h=np.zeros(m.shape[1],dtype=int);best=0
        for i,row in enumerate(m):
            h=np.where(row,h+1,0)
            stack=[]
            for j,t in enumerate(h):
                y=j
                while stack and t<stack[-1][1]:
                    y,v=stack.pop();area=v*(j-y)
                    if area>best and min(v,j-y)>=6:
                        best=area;win=(i-v+1,y,i+1,j)
                stack.append((y,t))
        if best<90:break
        x,y,X,Y=win;m[x:X,y:Y]=False
        output.append([int(k) for k in win])
    return free,output
def cavities():
    slots=[]
    def space(label,zone,x,y,z,X,Y,Z):
        slots.append((label,zone,(x,y,z),(X-x,Y-y,Z-z)))
    free,holes=apertures()
    for j,(z,Z) in enumerate(((125,152.95),(155.75,183.45),(186.25,218))):
        for i,(x,y,X,Y) in enumerate(holes):
            space('H%d.%02d'%(j+1,i),'harness',x,y,z,X,Y,Z)
    # Removable cassette above OEM maximum 210 x 130 x 55 at Z132..187.
    space('AC top','upper',72,135,188,280,265,218)
    space('AC side','upper',56,135,188,70,265,218)
    # Substitutions require removal of the named reservation ONLY, and keep
    # local allowances restricted to circuits belonging in the same housing.
    for p in parts:
        u,k=p['unit'],p['key']
        if u=='Head' and k in ['MECH_Reserved','MECH_Reserved001','MECH_Reserved002',
             'MECH_Reserved004','MECH_Reserved005','MECH_Reserved007','MECH_Bank019','MECH_Bank020','MECH_Bank021']:
            margin=1.5;zone='Head'
        elif u.startswith('Source') and k in ('MECH_Reserved','MECH_Reserved003'):
            margin=1;zone='S'+u[-1]
        elif u=='Inverter' and k=='K230':
            margin=2.5;zone='AC'
        else:continue
        x,y,z,X,Y,Z=box(p)
        if u=="Head" and k in ("MECH_Reserved005","MECH_Reserved007"):Z=86.5
        space(u+'/'+k,zone,x+margin,y+margin,z+margin,X-margin,Y-margin,Z-margin)
    # Recess in the empty half of the tail. Clear all four board clips.
    space('Tail void','upper',289,84,16,305,167,104)
    space('rear channel','upper',12,259,12,124,277,117)
    space('AC back margin','upper',69,268,138,275,274,217)
    space('AC front margin','upper',60,126,138,275,132.5,217)
    # Six free shoulder strips. Keep clear of latch, strain, port, vent and snubber paths.
    for i,(x,X) in enumerate(((30,55),(79,104),(116,141),(165,190),(202,227),(251,276))):
        space('low'+str(i),'upper',x,174,17,X,180,58)
        space('high'+str(i),'upper',x,174,74,X,180,107)
    return slots,free
def trial(slots,scale,addon,variant):
    # Six possible orientations. Preserve the nominal body volume and axis
    # extents. A 35% guard can be distributed over the axes of the storage cell.
    pool=collections.defaultdict(list)
    for label,zone,start,dims in slots:pool[zone].append((label,start,dims))
    if addon:
        pool['shelf'].append(('Overhead',(7,8,124),(300,266,addon)))
    raw=read(D/'Shelf.csv')
    sequence=[]
    for p in raw:
        dims=tuple(float(p[k]) for k in ['dx','dy','dz'])
        sequence.append((p['cell'],p['partition'],p['reference'],dims))
    used=[];missing=[]
    def sort(r):
        d=r[-1]
        return (math.prod(d),min(d)) if variant%2==0 else (min(d),math.prod(d))
    for owner,m,ref,dims in sorted(sequence,key=sort,reverse=True):
        # Allocate less growth in Z for the largest sealed contactor packs.
        if sorted(dims)==[28.,30.,35.] and scale>1 and variant<2:enlarged=[{28:30,30:34,35:39}[x] for x in dims]
        else:enlarged=[math.ceil(x*scale*100)/100 for x in dims]
        size=sorted(enlarged)
        rotations=sorted(set((tuple(enlarged[t] for t in order),tuple(dims[t] for t in order)) for order in itertools.permutations(range(3))))
        pick=None
        for zone in (owner,'upper','harness','shelf'):
            for i,(label,start,lim) in enumerate(pool[zone]):
                if sorted(dims)==[28.,30.,35.] and scale>1 and variant<2:
                    if label=='AC top':opts=[((34,39,30),(30,35,28))]
                    elif label=='H3.00':opts=[((32,40,31.25),(30,35,28))]
                    else:opts=rotations
                else:opts=rotations
                if min(lim)+1e-6<size[0] or math.prod(lim)+1e-6<math.prod(dims)*scale**3:continue
                for padded,actual in opts:
                    gap=tuple(a-b for a,b in zip(lim,padded))
                    if min(gap)<-1e-7:continue
                    score=(math.prod(lim),min(gap),max(gap),padded[2])
                    if pick is None or score<pick[0]:pick=(score,i,label,start,lim,padded,actual,zone)
            if pick:break
        if not pick:
            missing.append((owner,m,ref,math.prod(dims)/1000));continue
        _,i,label,start,lim,padded,actual,zone=pick
        pool[zone].pop(i);rest=list(lim)
        for k in sorted(range(3),key=lambda j:(lim[j]-padded[j])/lim[j],reverse=True):
            offset=list(start);offset[k]+=padded[k];rest[k]-=padded[k]
            if rest[k]>=1:pool[zone].append((label,tuple(offset),tuple(rest)))
            rest[k]=padded[k]
        org=tuple(x+(a-b)/2 for x,a,b in zip(start,padded,actual))
        used.append([owner,m,ref,label,zone,*[round(x,5) for x in (*org,*actual,*padded)],'HOLD'])
    return used,missing

def main():
    slots,free=cavities()
    write('Pockets','label zone x y z width depth height cm3 status',
          [[a,b,*c,*[round(x,3) for x in d],round(math.prod(d)/1e3,4),'HOLD'] for a,b,c,d in slots])
    print('Projected aisle',free,'mm2 gross. Slots',len(slots),sum(math.prod(d) for a,b,c,d in slots)/1000,'cm3',flush=True)
    data=[]
    for addon,scale in [(0,1),(0,allow)]+[(n,allow) for n in range(8,47,2)]:
        options=[trial(slots,scale,addon,t) for t in (0,1)]
        used,miss=min(options,key=lambda o:sum(x[-1] for x in o[1]))
        add=addon+7 if addon else 0
        litres=314*282*(224+add)/1e6
        result=[round(scale**3,4),add,len(used),len(miss),round(sum(x[-1] for x in miss),3),round(litres,6),'HOLD']
        data.append(result);print(result,flush=True)
        if not addon and scale==1:
            write('Tight','owner partition reference pocket zone x y z width depth height ext_x ext_y ext_z status',used)
        if not addon and scale>1:write('Unstored','owner partition reference body_cm3',miss)
        if not miss and scale>1:
            write('Mixed','owner partition reference pocket zone x y z width depth height ext_x ext_y ext_z status',used)
            break
    write('Interleave','volume_factor extra_height placed missed missing_body_cm3 litres status',data)
if __name__=='__main__':main()
