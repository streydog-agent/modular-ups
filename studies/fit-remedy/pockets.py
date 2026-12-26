"""FreeCAD narrow-phase intersections for each replacement region, in the packed pose."""
from pack import *
import sys
sys.argv.append('--verify')
from design import assemble,case,reopen,limits,packed,box
def pocket_geometry():
    K=reopen('Packed')
    indices={row['unit']+'/'+row['key']:bounds(row) for row in read('compact-kit/Packed.csv')}
    for a,s,c in case():
        uid=next(k for k in K if k.endswith('/'+a.split()[0]))
        K[uid]=s;indices[uid]=limits(s)
    for key in ('Head/MECH_Shutter','Head/MECH_Shutter001'):
        del K[key];del indices[key]
    for a,s,c in assemble():
        uid='FM/'+a.split()[0]
        K[uid]=packed(s)
        indices[uid]=limits(K[uid])
    additions=spaces();rows=[];errors=[]
    occupied=[]
    for name,(o,d,z) in additions.items():
        field=box(*o,*d)
        bb=end(o,d)
        for key,b in occupied:
            if intersects(b,bb):errors.append((name,key,'other cell'))
        occupied.append((name,bb))
        excluded=set()
        if name in K:
            excluded.add(name)
            over=abs(field.cut(K[name]).Volume)
            if over>1e-5:errors.append((name,'outside allocation',over))
        elif z in ('S1','S2','S3'):
            offset=1 if name.endswith('/F501') else 4
            excluded={name.split('/')[0]+'/MECH_Interfaces00'+str(j) for j in range(offset,offset+3)}
        if not excluded<=K.keys():raise ValueError(excluded)
        count=0
        for uid,b in indices.items():
            if uid in excluded or not intersects(bb,b):continue
            count+=1
            v=abs(field.common(K[uid]).Volume)
            if v>1e-5:errors.append([name,uid,round(v,6)])
        rows.append([name,z,*o,*d,count,' '.join(sorted(excluded)),'HOLD'])
    print('errors',errors,flush=True)
    if errors:raise ValueError('pockets')
    save('Pockets','pocket owner x y z dx dy dz boolean_comparisons replaces status',rows)
if __name__=='__main__':pocket_geometry()
