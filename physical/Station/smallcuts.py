"""Die patterns, retainer outlines, precision shims and preformed strap blanks.

Sided tooling starts at the end of the source instance indicated by FaceNormal.
Rigid, free and compressed dimensions have separate fields. The backup bridge
at each thermal strap is a second, short length of the same slit stock.
"""
from math import pi,tan,atan2,degrees
from collections import Counter,defaultdict
from account import EXPECTED
from solid import *
import manufacture as shop
from ledgers import checkfile
from contour import lower,plain
import thermal,service,shared,sys


CODES=('Latch-1','Latch-2','ST-U3','ST-Bootee-clip','ST-Captive-washer','ST-Blind-ring',
       'ST-Inlet-ring','ST-Liner','ST-Liner-trunk','ST-Stop-ring','ST-FEC-liner',
       'ST-FEC-seal','ST-Can-film','ST-Can-end-L','ST-Can-end-R','ST-Can-side',
       'ST-Drag','ST-TIM','ST-Edge-Shim','ST-P2-film','ST-TS-foil0.2','ST-TS-foil0.215',
       'ST-TS-foil0.25','ST-TS-foil0.55')
STRIP=('ST-Band-25','ST-Band-50','ST-Band-FEC','ST-Band-TS9414','ST-Band-TS9415')
DOCK=('INV','INVguard','INVlock','INVrear')
FREE={'ST-TIM':2.032,'ST-Edge-Shim':.50,'ST-Drag':.75,'ST-FEC-seal':1.60,
      'ST-Can-end-L':1.10,'ST-Can-end-R':1.15,'ST-Can-side':.75,
      'ST-TS-foil0.2':.215,'ST-TS-foil0.215':.230,'ST-TS-foil0.25':.254,
      'ST-TS-foil0.55':.60,'ST-P2-film':.14}


def flat_projection(shape):
    # Select the largest end face of a uniform extrusion. No silhouette
    # assumption or manual redrawing of the split retaining-ring features.
    planar=[f for f in shape.Faces if isinstance(f.Surface,Part.Plane)]
    for f in sorted(planar,key=lambda q:q.Area,reverse=True):
        n=f.normalAt(0,0)
        u=next((v for v in (X,Y,Z) if abs(v.dot(n))<.00001),None)
        if u is None:
            continue
        # Prefer a reproducible end of the sheet.
        if next(v for v in n if abs(v)>1.e-6)<0:
            continue
        t=shape.Volume/f.Area
        solid=f.extrude(-t*n)
        if shape.cut(solid).Volume+solid.cut(shape).Volume>.0001:
            continue
        h=f.copy()
        p=App.Placement(O,App.Rotation(u,n.cross(u),n,'ZXY'))
        h.Placement=p.inverse().multiply(h.Placement)
        return plain(h),round(t,5),n
    raise ValueError(bounds(shape))


def band_trace(row):
    """Return the sharp design path in the local transverse plane."""
    k=row.ref[:-4]
    if k.startswith('R'):
        dims=thermal.RH['RH050' if k=='R415' else 'RH025']
        p,u,v,n,pts,edge,depth=thermal.heater_profile(k,dims)
        lap=4.
    else:
        p,n,u,v=thermal.frame(thermal.SENSORS[k])
        pts=thermal.trace(*thermal.AUX[k]) if k in thermal.AUX else service.KEEPER
        lap=3.70
    return p,u,v,n,[V(a,b,0.) for a,b in pts],lap


def unfold(code,item):
    p,u,v,n,points,lap=band_trace(item)
    t,w,r,k=.15,2.20,.47,.42
    ri=r-t/2
    # Start from the bottom centre. Travel in the positive U direction
    # and retain sign on re-entrant corners. K applies to both senses.
    assert points[0].x+points[1].x==0. and points[0].y==points[1].y
    points=points[1:]+points[:1]
    start=(points[0]+points[-1])/2.
    used=0.
    true=0.
    rows=[]
    previous=start
    for j,(a,b,c) in enumerate(zip(points[-1:]+points,points,points[1:]+points[:1]),1):
        h=(b-a).normalize()
        out=(c-b).normalize()
        angle=atan2(h.cross(out).z,h.dot(out))
        cut=r*tan(abs(angle)/2)
        run=(b-cut*h-previous).dot(h)
        assert run>.005,(code,run)
        used+=run
        true+=run
        arc=(ri+k*t)*abs(angle)
        global_vertex=p+u*b.x+v*b.y
        rows.append([code,item.ref,'B%02d'%j,*map(shop.decimal,(
            used,used+arc/2,used+arc,degrees(angle),ri,k,b.x,b.y,*global_vertex)),HOLD])
        used+=arc
        true+=r*abs(angle)
        previous=b+cut*out
    run=(start-previous).Length
    used+=run
    true+=run
    assert abs(item.shape.Volume-(true+lap)*w*t)<.00002,(item.ref,item.shape.Volume,(true+lap)*w*t)
    return used,rows,w,t,lap,n


def make(parts,write=False):
    count=Counter(EXPECTED)
    other=Counter(DOCK)
    found=defaultdict(list)
    for name,m in parts.items():
        for row in m.items.values():
            if row.part in CODES+STRIP:
                found[row.part].append((name,row))
    assert set(found)==set(CODES+STRIP)
    flats=shop.index()[0]
    table=[['ID','Part','Source','SourceInstance','Profile','NormalX','NormalY','NormalZ',
            'CutGauge_mm','Installed_mm','QtyStationKit','QtyLoadDock','Method','State']]
    bends=[['ID','SourceInstance','Bend','Start_mm','Mid_mm','End_mm','Turn_deg','Ri_mm','K',
            'SharpU','SharpV','X','Y','Z','State']]
    bridge=Counter()
    for i,part in enumerate(CODES+STRIP,1):
        pairs=found[part]
        assembly,row=pairs[0]
        code='SF-%02d'%i
        qty=sum(count[a] for a,r in pairs)
        dock=sum(other[a] for a,r in pairs)
        assert qty+dock>0
        assert all(abs(r.shape.Volume-row.shape.Volume)<.00002 for a,r in pairs),part
        print('Checking small profile',code,part,flush=True)
        metal=row.material in (SS,'301 spring',thermal.BAND)
        method='Fine blank' if metal else 'Knife'
        nb=0
        delta=0.
        if part=='ST-Can-film':
            # Cylindrical mid-layer .75, sides cut off at X116.65.
            length=2*(116.65-91.10)+(104.10-95.90)+pi*.75
            pattern=lower(block(0.,0.,0.,length,11.70,.1))
            installed=.10
            axis=Z
            assert abs(pattern.Area*installed-row.shape.Volume)<.00001,part
        elif part in STRIP:
            length,bent,w,installed,lap,axis=unfold(code,row)
            for _,instance in pairs[1:]:
                actual=unfold(code,instance)
                assert abs(actual[0]-length)<.00001 and actual[4]==lap
            pattern=lower(block(0.,0.,0.,length,w,installed))
            method='Slit and form'
            bends.extend(bent)
            bridge[lap]+=qty
            nb=len(bent)
            delta=shop.decimal(row.shape.Volume-(pattern.Area+lap*w)*installed)
        else:
            pattern,installed,axis=flat_projection(row.shape)
        thickness=FREE.get(part,installed)
        file=code+'_'+part+'.dxf'
        table.append([code,part,assembly,row.ref,file,*map(shop.decimal,axis),thickness,installed,
                      qty,dock,method,HOLD])
        shop.profile(flats,code,part,assembly,row.material,thickness,pattern,qty+dock,
                     write,folds=nb,delta=delta)
    for i,(length,qty) in enumerate(sorted(bridge.items()),1):
        code='SB-%02d'%i
        key='Lap-'+str(length)
        table.append([code,key,'Station','See thermal bands',code+'_'+key+'.dxf',0.,0.,1.,
                      .15,.15,qty,0,'Slit',HOLD])
        shop.profile(flats,code,key,'Station',thermal.BAND,.15,
                     lower(block(0.,0.,0.,length,2.2,.15)),qty,write)
    assert sum(bridge.values())==24
    checkfile('SmallStock.csv',table,write)
    checkfile('Segments.csv',bends,write)
    checkfile('Cutouts.csv',flats,write)
    print(len(flats)-1,'secondary patterns',len(bends)-1,'thermal bends',sum(bridge.values()),'laps')


if __name__=='__main__':
    from station import inventory
    make(inventory()|shared.exchanges(),'--write' in sys.argv)
