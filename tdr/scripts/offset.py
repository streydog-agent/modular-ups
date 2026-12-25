"""Compare the approach of two interface proxies at nominal and +/-1.10 mm Y offsets."""
import sys
sys.path.insert(0,'../chain/source')
from base import Assembly,V
import dock
from collect import save
a,b=Assembly(),Assembly()
dock.right(a,'Head')
dock._upstream(b,'Source','J105A')
table=[]
for dy in (0,1.1,-1.1):
    for dx in (3.4,1.49):
        sizes={'Drawbar':0.,'Shroud':0.,'Guide':0.,'Other':0.}
        for _,tag,_,obj in b.items:
            t=obj.copy()
            t.translate(V(dx,dy,0))
            for _,id,_,shape in a.items:
                if not t.BoundBox.intersect(shape.BoundBox):continue
                v=abs(shape.common(t).Volume)
                if v<=1e-6:continue
                if 'Drawbar' in id:label='Drawbar'
                elif 'shroud' in id:label='Shroud'
                elif 'locating' in id:label='Guide'
                else:label='Other'
                sizes[label]+=v
        table.append([dy,dx]+[round(v,7) for v in sizes.values()])
print(table)
save('Approach_offset','Y offset mm|Opening mm|Drawbar mm3|Shroud mm3|Guide mm3|Other mm3',table)
