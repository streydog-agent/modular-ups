"""Rigidly register installed make-to-print parts and retain handed variants.

The same family code is not proof that two parts are interchangeable. Check
all signed orthonormal axis permutations with determinant +1 for matching
face and edge signatures, then compare OCC material in both directions.
Purchased pieces, compressed pads, roll forms and field leads have separate
procurement, grading or development schedules.
"""
from collections import defaultdict
import sys
from datums import HERE,read
from solid import *
from ledgers import checkfile
import field,shared


ROUTES=('machine','turn','turn + mill','wind','mould','Make','Select')
FAMILIES=('machine','turn','turn + mill','wind','mould','Make','Select')


def orientations():
    for a in (X,Y,Z,-X,-Y,-Z):
        for b in (Y,Z,X,-Y,-Z,-X):
            if a.dot(b)==0:
                c=a.cross(b)
                yield a,b,c


def key(x,precision=4):
    return round(x,precision) or 0.


def points(vertices,centre):
    return sorted(tuple(key(n,3) for n in p-centre) for p in vertices)


class Specimen:
    def __init__(self,model,row):
        self.shape=model.shape
        self.item=model
        self.row=row
        self.dim=bounds(self.shape)
        self.centre=(V(*self.dim[:3])+V(*self.dim[3:]))/2
        self.length=V(*self.dim[3:])-V(*self.dim[:3])
        self.vertices=[v.Point for v in self.shape.Vertexes]
        self.verts=points(self.vertices,self.centre)
        self.sig=(model.material,row['Process'],key(self.shape.Volume,3),key(self.shape.Area,3),
                  *sorted(key(v,3) for v in self.length))
    def match(self,dst):
        assert self.sig==dst.sig
        for u,v,w in orientations():
            rot=App.Rotation(u,v,w,'ZXY')
            span=rot.multVec(self.length)
            if any(abs(abs(b)-a)>.00001 for a,b in zip(dst.length,span)):
                continue
            origin=dst.centre-rot.multVec(self.centre)
            if points([origin+rot.multVec(p) for p in self.vertices],dst.centre)!=dst.verts:
                continue
            fitted=orient(self.shape,origin,u,v,w)
            v1=fitted.cut(dst.shape).Volume
            v2=dst.shape.cut(fitted).Volume
            if abs(v1)+abs(v2)<.00001:
                return origin,u,v,w
        return None


def register(models,write=False):
    zones=defaultdict(list)
    entries=[]
    for row in read(HERE/'Takeoff.csv'):
        if row['Process'] not in ROUTES:
            continue
        part=models[row['Assembly']].items[row['Instance']]
        assert part.part==row['Part'] and abs(part.shape.Volume-float(row['Volume_mm3']))<.0001
        piece=Specimen(part,row)
        candidates=zones[piece.sig]
        for index in candidates:
            source,items=entries[index]
            fit=source.match(piece)
            if fit:
                items.append((piece,fit))
                break
        else:
            candidates.append(len(entries))
            entries.append((piece,[(piece,(O,X,Y,Z))]))
    tasks=[['Job','Part','Process','Material','QtyStationKit','QtyLoadDock','Assembly','Instance',
            'X0','Y0','Z0','DX','DY','DZ','Volume_mm3','Solids','DistinctNames','State']]
    placements=[['Job','Part','Assembly','Instance','QtyStationKit','QtyLoadDock',
                 'OX','OY','OZ','UX','UY','UZ','VX','VY','VZ','WX','WY','WZ','State']]
    variants=defaultdict(set)
    order=sorted(entries,key=lambda pair:(FAMILIES.index(pair[0].row['Process']),
                          pair[0].row['Part'],pair[0].row['Assembly'],pair[0].row['Instance']))
    for i,(obj,pieces) in enumerate(order,1):
        code='MP-%03d'%i
        q=sum(int(r.row['QtyStationKit']) for r,t in pieces)
        d=sum(int(r.row['QtyLoadDock']) for r,t in pieces)
        names=sorted(set(r.item.part for r,t in pieces))
        for r,t in pieces:
            variants[r.item.part].add(code)
            placements.append([code,r.item.part,r.row['Assembly'],r.item.ref,
                r.row['QtyStationKit'],r.row['QtyLoadDock'],
                *[key(k,6) for vec in t for k in vec],HOLD])
        tasks.append([code,obj.item.part,obj.row['Process'],obj.item.material,q,d,
                      obj.row['Assembly'],obj.item.ref,
                      *map(key,obj.dim[:3]),*map(key,obj.length),key(obj.shape.Volume),
                      len(obj.shape.Solids),' | '.join(names),HOLD])
    checkfile('Jobs.csv',tasks,write)
    checkfile('Copies.csv',placements,write)
    print(len(tasks)-1,'shop shapes registered over',len(placements)-1,'installed instance keys')
    print('Different geometries under one family',
          {k:sorted(p) for k,p in variants.items() if len(p)>1})
    print('Same geometry across more than one family',
          [r[-2] for r in tasks[1:] if '|' in r[-2]])


if __name__=='__main__':
    from station import inventory
    register(inventory()|shared.exchanges()|{'Tools':field.stock()},'--write' in sys.argv)
