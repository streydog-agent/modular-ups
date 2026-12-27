"""Cold packaging checks. Narrow phase uses solid intersections in mm³."""
from math import hypot,pi,radians,sin,cos
from collections import Counter
from assemble import V,App,Part,apply,bounds,positive,pose
from fitcheck import Scene,lower
from jointparts import block
from loom import X,Y,Z
import carrier as ca


def contained(b):
    # A rounded rectangle is convex. This certificate needs all four
    # corners, plus the two height limits, to be strictly inside the void.
    return (b[2]>4.001 and b[5]<218.999 and
            hypot(max(11-b[0],b[3]-303,0),max(12-b[1],b[4]-270,0)) < 7.299)


def audit(parts,active,tag,scene=None):
    if scene is None:
        scene=Scene(parts)
    candidates=cleared=0
    misses=[]
    core=ca.edge(3.70,4,215)
    hollow=set()
    inside={k for k,v in scene.bb.items() if contained(v)}
    for k in sorted(active):
        q=scene.shapes[k]
        assert q.isValid() and q.Solids,k
        b=scene.bb[k]
        if b[3]-b[0]>130 and b[4]-b[1]>60 and b[5]-b[2]>7:
            if abs(q.common(core).Volume)<1e-6:
                hollow.add(k)
        if k.startswith('SourceShelf/Tape'):
            # A diagonal U-wrap crosses the station's bounding box. Verify
            # the through void and skip only objects wholly inside it.
            channel=block(b[0]-1,6.01,7.66,b[3]+1,178.79,190)
            assert abs(q.common(channel).Volume)<1e-6
        for m,v in scene.bb.items():
            if m in active and k>=m:
                continue
            candidates+=1
            if not positive(b,v):
                continue
            if (k in hollow and m in inside):
                cleared+=1
                continue
            if k.startswith('SourceShelf/Tape') and v[1]>6.01 and v[2]>7.66 and v[4]<178.79:
                cleared+=1
                continue
            overlap=scene.overlap(m,q)
            if overlap>1e-5:
                print(tag,k,m,round(overlap,5),flush=True)
                misses.append((k,m,round(overlap,5)))
    print(tag,len(active),'changed,',candidates,'pairs,',cleared,'clear of void,',
          scene.booleans,'solids,',len(misses),'hits',flush=True)
    return (len(parts),len(active),candidates,cleared,scene.booleans,len(misses)),misses

SEQUENCE=(
    ('Lid',),
    ('Harness3',),
    ('Leaf2',),
    ('Harness2',),
    ('Leaf1',),
    ('Harness1',),
    ('Inverter','BlankAC'),
    ('Tray',),
    ('HeadShelf','Head','CoverB','BlankHead'),
    ('SourceShelf','CoverA','Source1','Source2','Source3','Tail','Blank1','Blank2','Blank3'))


def vertical(items):
    """Clearance for the entire lift by conservative vertical prisms.

    Translate in +Z only. If the fixed solid ends below the moving bottom,
    a positive separation is automatic. Where XY boxes overlap, first
    prove containment inside the actual rounded aperture, then check the
    full vertical prism against each remaining fixed member. Hoops and
    posts need special handling only when the enclosing boxes overlap.
    """
    from dataclasses import replace
    objects=items.copy()
    for j,(x,y) in enumerate(ca.PIVOTS,1):
        k='Tray/Dog'+str(j)
        objects[k]=replace(objects[k],shape=ca.dog(x,y,90))
    for j,(x,y) in enumerate(ca.LOCS,1):
        k='Lid/Screw%02d'%j
        objects[k]=replace(objects[k],shape=ca.screw(x,y,8.35))
    scene=Scene(objects)
    b=scene.bb
    qs=scene.shapes
    # Void extends through the entire loading aperture. Aperture checks
    # are independent of any cosmetic overlap or ring orientation.
    case=ca.edge(3.65,4.,291)
    holes={'Chest':case,'Tray':ca.rounded(6,7,-5,302,268,300,5)}
    rings={'Chest':set(),'Tray':{'Tray/K088'}}
    for k,q in qs.items():
        if k.startswith('Chest/') and b[k][5]>4.1:
            if not positive(b[k],bounds(case)) or abs(q.common(case).Volume)<1e-5:
                rings['Chest'].add(k)
    # A lifting rim outside the same bore cannot contact a fixed member
    # inside it. This complementary test avoids sweeping a solid rectangle
    # instead of the thin annulus.
    rise={'Lid/Seal','Lid/Lip','Lid/Stops'}
    assert all(abs(qs[k].common(case).Volume)<1e-5 for k in rise)
    # Verify the inner cross-section of the fixed tray rim as well.
    assert abs(qs['Tray/K088'].common(holes['Tray']).Volume)<1e-5
    def inside(obj,host):
        v=b[obj]
        r=7.35 if host=='Chest' else 5.
        if hypot(max(11-v[0],v[3]-303,0),max(12-v[1],v[4]-270,0))<=r:
            return True
        return abs(qs[obj].cut(holes[host]).Volume)<1e-5
    cache={}
    rows=[]
    failures=[]
    for group in SEQUENCE:
        if group[0] in ('HeadShelf','SourceShelf'):
            # Lift the lower trays on the opened arms. The head-side
            # pair opens first, the other after the controller has left.
            for k,p in pulls(group[0]=='HeadShelf',90).items():
                assert k in objects
                objects[k]=p
                qs[k]=p.shape
                b[k]=bounds(p.shape)
                assert (k,'Chest') not in cache
        moving=sorted(k for k,p in objects.items() if p.unit in group)
        assert min(b[k][2] for k in moving)>=4.-1e-5
        assert {objects[k].unit for k in moving}==set(group)
        for k in moving:
            del objects[k]
        ymin=min(b[k][2] for k in moving)
        high=[k for k in objects if b[k][5]>ymin+1e-6]
        immediate=other=0
        nfail=len(failures)
        for key in moving:
            q=qs[key]
            low=b[key]
            bb=(*low[:5],low[5]+240)
            for fixed in high:
                if not positive(bb,b[fixed]):
                    continue
                immediate+=1
                host=objects[fixed].unit
                if fixed in rings.get(host,()):
                    if (key,host) not in cache:
                        cache[key,host]=inside(key,host)
                    if cache[key,host]:
                        continue
                if key in rise:
                    if (fixed,'Chest') not in cache:
                        cache[fixed,'Chest']=inside(fixed,'Chest')
                    if cache[fixed,'Chest']:
                        continue
                other+=1
                if key in {'Inverter/K'+str(i) for i in range(155,159)}:
                    assert fixed in {'Tray/K%03d'%i for i in range(92,96)}
                    # Exact upright 18 mm foot prism inside the keeper.
                    u=low
                    tool=ca.disk((u[0]+u[3])/2,(u[1]+u[4])/2,u[2],9.,250.)
                    assert abs(q.cut(tool).Volume)<1e-5
                    if abs(tool.common(qs[fixed]).Volume)<1e-5:
                        continue
                probe=block(*bb)
                v=probe.common(qs[fixed]).Volume
                if v>1e-5:
                    failures.append((key,fixed,round(v,4)))
        rows.append([' '.join(group),len(moving),len(objects),round(ymin,4),
                     immediate,other,len(failures)-nfail])
        print('Vertical',group[0],rows[-1][1:],flush=True)
    return rows,failures


def pulls(head,angle):
    import cradle
    class Fixture:
        def __init__(self):
            self.parts={}
        def add(self,u,k,f,label,s,c,stock):
            p=ca.Piece(u,f,k,label,c,s,stock)
            assert p.uid not in self.parts
            self.parts[p.uid]=p
    a=Fixture()
    cradle.pair(a,head,angle)
    return {k:p for k,p in a.parts.items() if p.family=='Pull'}


def motion(c,scene):
    """Release operations. Upper plate, pegs and trial cable remain installed."""
    s=scene.shapes
    b=scene.bb
    data=[]
    def add(name,pose,q,allowed=(),expect=None):
        n=0
        hits={}
        low=bounds(q)
        for k,v in b.items():
            if k in allowed or not positive(v,low):
                continue
            n+=1
            vol=scene.overlap(k,q)
            if vol>1e-5:
                hits[k]=round(vol,6)
        assert set(hits)==set(expect or []),(name,pose,hits)
        data.append([name,pose,*low,n,len(hits),' '.join(sorted(hits)),round(sum(hits.values()),5)])
    # Check passing shoulder, captive stop, and full driver access. The
    # 2.40 blade and 16 wide paddle straddle a long slot with a 12 neck.
    for i,(x,y) in enumerate(ca.LOCS,1):
        name='Lid/Screw%02d'%i
        q=ca.screw(x,y,8.35)
        add(name,'withdrawn',q,{name})
        key=ca.join(block(x-1.2,y-.21,ca.ROOF+.48,x+1.2,y+.21,ca.ROOF+15),
                    block(x-8,y-.21,ca.ROOF+13,x+8,y+.21,ca.ROOF+58))
        add(name,'drive',key,{name})
        # A round sweep of the paddle starts above every bumper. The
        # blade inside the slot rotates with its fastener.
        add(name,'thumb',ca.disk(x,y,ca.ROOF+12,11.,49.))
    # Withdraw the driver after unhooking the captive flap. Check the
    # actual complete extraction channel before lifting the key.
    add('Flat driver','withdraw',
        block(142.,49,ca.ROOF+.24,158.,167,ca.ROOF+.66),{'Lid/Key','Lid/Keeper'})
    # Positive rejection. Neither the inverter nor a lower occupied shelf
    # can pass the earlier retention features without rework or release.
    shift=s['Inverter/K171'].translated(Z*2)
    cuts=[]
    for i,(x,y) in enumerate(ca.PIVOTS,1):
        name='Tray/Dog'+str(i)
        v=shift.common(s[name]).Volume
        assert v>1
        cuts.append([name,'Reject lift while held',2,round(v,5)])
        # The outer circle follows both round ends throughout the turn.
        lo,hi=(y-2.65,y+8.25) if y<200 else (y-8.25,y+2.65)
        area=ca.ring(x,y,132.4,8.26,1.56,2.60).common(
             block(x-9,lo,131,x+9,hi,136))
        add(name,'sweep',area,{name})
        for alpha in (45,90):
            add(name,alpha,ca.dog(x,y,alpha),{name})
    for k,q in sorted(s.items()):
        if k.startswith('SourceShelf/'):
            ledge=block(3.,42.,114.,10.,82.,120.)
            v=q.translated(110*Z).common(ledge).Volume
            if v>1e-5:
                cuts.append([k,'Reject original tray ledge',110,round(v,5)])
    assert len(cuts)>4
    return data,cuts


def handling(c,scene):
    import cradle
    records=[]
    # The bottom lengths and their adhesive bed remain identical at every
    # grip angle. All moving material stays outboard of each shell face.
    vol=scene.shapes['Chest/Sling'].Volume
    for a in (0,15,30,45,60):
        q,cent=ca.webbed(a)
        assert abs(q.Volume-vol)<1e-4
        cap=ca.edge(0,5.11,198)
        assert q.common(cap).Volume<1e-5
        points=[]
        theta=radians(a)
        y,z=cent.y+25*sin(theta),cent.z-25*cos(theta)
        hand=Part.makeCylinder(13.,94.,V(110,y,z),X)
        free=round(min(1.-y-13,z-13),5)
        for h in (hand,ca.back(hand)):
            assert abs(h.common(q).Volume)<1e-5
            points.append(h)
        if a>=15:
            assert free>.5
            assert all(h.common(cap).Volume<1e-5 for h in points)
        records.append(['Underbody',a,round(vol,5),round(cent.y,5),round(cent.z,5),
                        round(y,5),round(z,5),free,'Grasp' if free>0 else 'Stowed'])
    return records


def arms(c,scene):
    """Sweep samples after emptying the upper deck and lifting the tray."""
    result=[]
    for head in (True,False):
        group='HeadShelf' if head else 'SourceShelf'
        trial=[]
        for angle in (0,15,30,45,60,75,90):
            trial.append((angle,pulls(head,angle)))
        active=set(trial[0][1])
        # Select all solids with a box intersecting the complete swept
        # envelope, including stationary supports on the moving pallet.
        zones=([block(7,185,108,14,276,151),block(300,185,108,307,276,151)] if head
               else [block(38,5.8,108,307,11.7,168),block(38,173.1,108,307,179,168)])
        fixed={k:p for k,p in c.parts.items()
               if p.unit in ('Chest',*SEQUENCE[-1],*(SEQUENCE[-2] if head else ()))
               and k not in active and any(positive(scene.bb[k],bounds(z)) for z in zones)}
        # Upper rail, wall and sling are excluded only by the checked
        # 3.65 inward boundary. The key and vertical tray stops remain.
        core=ca.edge(3.65,107,65)
        for k,p in list(fixed.items()):
            if p.unit=='Chest' and abs(p.shape.common(core).Volume)<1e-5:
                del fixed[k]
        for angle,pose_ in trial:
            boxes=[bounds(q) for q in zones]
            for p in pose_.values():
                b=bounds(p.shape)
                assert any(all(h[i]<=b[i]+1e-6 and h[i+3]>=b[i+3]-1e-6
                               for i in range(3)) for h in boxes),(p.uid,b)
            value,failed=audit(fixed|pose_,active,group+' '+str(angle))
            assert not failed,failed
            result.append([group,angle,*value])
    return result
