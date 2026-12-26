"""High-volume alternative beneath supported stations, excluding the omitted support structures."""
from exports import occupancy,create,renderstream,HERE,read,box,Part,sys,Path,save,teal,blue,slate,light,amber
from collections import defaultdict
def build():
    bays=read(HERE/'Carrier.csv')
    h=float(bays[0]['lift_mm'])
    items=[];layers=defaultdict(list)
    for group in ('Head','S1','S2','S3'):
        head=group=='Head'
        x,y,w,d=(-76,7,72,257) if head else (4+(int(group[1])-1)*86,7,78,160)
        shell=box(x,y,0,w,d,h-2)
        # 1 mm setback to inner cover, 2 mm floor, 2 mm cover, 2 mm partition.
        for field in bays:
            if (field['bay'] in ('Head','Bank'))!=head:continue
            X,Y,W,D=(float(field[k]) for k in ('x','y','width','depth'))
            X+=0 if head else x-4
            shell=shell.cut(box(X-1,Y-1,2,W+2,D+2,h-2))
        shell=shell.cut(box(x+w-5,y+2,2,3,d-4,h-2))
        items.extend([(group+' / open base',shell,slate),(group+' / support plate',box(x,y,h-2,w,d,2),light)])
    for p in read(HERE/'CarrierCells.csv'):
        layers[p['owner']+' / '+p['bay']].append(occupancy(p))
    for l,v in sorted(layers.items()):
        items.append((l,Part.makeCompound(v),teal if l.endswith(('Post','Head')) else amber))
    with open(Path(sys.argv[1])/'Base.tri','wb') as stream:
        for n,s,c in items:
            if 'support plate' not in n:renderstream(stream,'Base','Base',n,c,s)
    save('BaseReopen','name format solids volume_mm3 difference_mm3 max_axis_delta_mm status',create(HERE,'Base',items,check=False))
if __name__=='__main__':build()
