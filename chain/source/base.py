"""Lightweight Open CASCADE shape collection in millimetres."""
import FreeCAD as App, Part
V=App.Vector
palette=dict(shell='D5E0E3',case='253A47',trim='455E6C',dark='11222F',blue='007C8D',metal='93A9AC',orange='FF892E',red='C82B32',gold='D5A354',pcb='228278',ink='071723',seal='00A48B',glass='0C2835',signal='E9E5D8',mark='DFECEA')
class Assembly:
    def __init__(self):self.items=[]
    def add(self,group,label,color,shape):
        assert color in palette and not shape.isNull(),(group,label,color)
        self.items.append((group,label,color,shape))
        return shape
    def box(self,group,label,color,x,y,z,w,d,h,r=0):
        s=Part.makeBox(w,d,h,V(x,y,z))
        if r:s=s.makeFillet(r,s.Edges)
        return self.add(group,label,color,s)
    def cyl(self,group,label,color,x,y,z,r,length,axis='z'):
        return self.add(group,label,color,Part.makeCylinder(r,length,V(x,y,z),dict(x=V(1,0,0),y=V(0,1,0),z=V(0,0,1))[axis]))
    def check(self,items=None,eps=1e-5):
        items=self.items if items is None else items
        b=[r[-1].optimalBoundingBox(False,False) for r in items];hits=[];candidates=0
        for i,(g,n,c,s) in enumerate(items):
            if not s.isValid() or len(s.Solids)<1:raise ValueError(('Invalid solid',g,n))
            for j in range(i):
                a,f=b[i],b[j]
                if min(min(a.XMax,f.XMax)-max(a.XMin,f.XMin),min(a.YMax,f.YMax)-max(a.YMin,f.YMin),min(a.ZMax,f.ZMax)-max(a.ZMin,f.ZMin))<1e-6:continue
                candidates+=1
                v=s.common(items[j][-1]).Volume
                if v>eps:hits.append((i,g,n,j,*items[j][:2],round(v,6)))
        return candidates,hits
