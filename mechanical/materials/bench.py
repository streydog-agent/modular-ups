"""Recovery on a level insulated surface with covers and shutters in place."""
from math import cos,radians
from assemble import V,Part,positive,bounds,D,rows,pose
from loom import X,Y,Z
from jointparts import INDEX,block
import station_cable
import cradle
import packcheck as pc


def carriers(parts,scene):
    """Map each pad, strap and shoe to an independently supported tile."""
    mounts={u:set() for u in ('Source1','Source2','Source3','Tail','Head')}
    groups={u:{k for k,p in parts.items() if p.unit==u} for u in (*mounts,'CoverA','CoverB')}
    for k,p in parts.items():
        if p.unit=='SourceShelf' and p.family!='Pull':
            box=scene.bb[k]
            choices=[u for u,(x,q) in zip(('Source1','Source2','Source3','Tail'),cradle.TILES)
                     if box[0]>x-.001 and box[3]<q+.001]
            assert len(choices)==1,(k,box)
            mounts[choices[0]].add(k)
        elif p.unit=='HeadShelf':
            mounts['Head'].add(k)
    for i in ('1','2','3'):
        groups['Source'+i].add('Blank'+i+'/J101')
    groups['Head'].add('BlankHead/H405')
    assert len(set.union(*groups.values()))==sum(map(len,groups.values()))
    return mounts,groups


def rail(scene,mounts,groups):
    # Carry both rails with the pivots fully open. Support every tile
    # independently before unloading the studs. Hands clear of pinch gaps.
    lifted=pc.pulls(False,90)
    fixed=set.union(*(mounts[u]|groups[u] for u in ('Source1','Source2','Source3','Tail')))
    fixed.update(groups['CoverA'])
    fixed=sorted(k for k in fixed if scene.bb[k][5]>107 and
                 (scene.bb[k][1]<15 or scene.bb[k][4]>170))
    motion=[]
    for side,sign in (('1',1),('2',-1)):
        mobile=[p for k,p in lifted.items() if k.endswith(side)]
        assert len(mobile)==9
        for dx,dy,dz in [(0,0,0),(0,0,-.75),(0,0,-cradle.DROP),
                         *[(-f*cradle.SHIFT,0,-cradle.DROP) for f in (.25,.50,.75,1)],
                         *[(-cradle.SHIFT,t,-cradle.DROP) for t in (.6,1.2,1.8,2.0)],
                         *[(-cradle.SHIFT,2.,t) for t in (0,2.5,5.,9.,18.)]]:
            n=0
            for p in mobile:
                q=p.shape.translated(V(dx,dy*sign,dz))
                b=bounds(q)
                for k in fixed:
                    if not positive(scene.bb[k],b):
                        continue
                    n+=1
                    v=scene.overlap(k,q)
                    assert abs(v)<1e-5,(p.uid,k,v,dx,dy,dz)
            motion.append([side,round(dx,6),dy*sign,dz,n,0])
        # A pure inward movement with an unsupported rail still up
        # encounters the swaged heads. No credit for a worn or torn tape.
        q=lifted['SourceShelf/Base'+side].shape.translated(Y*sign)
        for i in ('1','2','3','4'):
            k='SourceShelf/Stud'+i+side
            v=scene.overlap(k,q)
            assert v>.05,(side,k,v)
            motion.append([side+' held by '+i,0,sign,0,1,round(v,6)])
    return motion


def axial(scene,mounts,groups):
    """Use the actual overlapping joints and #64 draw advance at the bench."""
    data=[]
    reach=6.8+INDEX.grip*(1+cos(radians(8)))
    for u,v,plane in [('Head','CoverB',262.),('CoverA','Source1',21.),
                      ('Source3','Tail',279.),('Source2','Source3',193.),('Source1','Source2',107.)]:
        full=groups[u]|mounts.get(u,set())
        next_=groups[v]|mounts.get(v,set())
        i=1 if u=='Head' else 0
        axis=Y if i else X
        # Anything outside these planes stays monotonically farther away.
        left=min(scene.bb[k][i] for k in next_)
        right=max(scene.bb[k][i+3] for k in full)
        assert left>=plane-15. and right<=plane+13.5,(u,v,left,right)
        fixed=sorted(k for k in full if scene.bb[k][i+3]+reach>=left)
        moving=sorted(k for k in next_ if scene.bb[k][i]<=right+reach)
        for gap in (0.,.62,2.48,6.12,8.,9.30,10.2,12.2,24.,42.):
            n=0
            draw=min(gap,reach)
            dz=10. if gap>reach else 0.
            a={}
            for k in fixed:
                q=scene.shapes[k]
                d=0.
                if '/JB_Tongue' in k:
                    d=draw
                if k.startswith(tuple(u+'/JB_'+t for t in ('Shoe','Compliance','Thread'))):
                    d=max(0,draw-6.8)
                if d:
                    q=q.translated(axis*d)
                a[k]=(q,bounds(q) if d else scene.bb[k])
            for k in moving:
                h=dz if '/JA_Cross' in k else 0.
                dd=axis*gap+h*Z
                b=tuple(round(x+dd[t%3],6) for t,x in enumerate(scene.bb[k]))
                candidates=[(w,q) for w,(q,box) in a.items() if positive(b,box)]
                if not candidates:
                    continue
                s=scene.shapes[k].translated(dd)
                for w,q in candidates:
                    volume=s.common(q).Volume
                    n+=1
                    assert abs(volume)<1e-5,(u,v,gap,k,w,volume)
            # At 42 mm even the full static box plus the actual draw
            # displacement at the end of each guide must separate.
            rem=min(scene.bb[k][i]+gap for k in moving)-max(b[i+3] for _,b in a.values())
            if gap==42:
                assert rem>1,(u,v,rem)
            data.append([u,v,gap,round(draw,6),dz,n,0,round(rem,6)])
    return data


def pads(scene,mounts,groups):
    """Post-release vertical removal. Fold slack webs out over the sides.

    The indexed pockets are vertical extrusions. With the other tiles
    clear, only the feet can enter them. Recheck their exact solids at
    three depths. Include all other permanent and moving shelf pieces.
    """
    data=[]
    section={}
    for u in mounts:
        support=sorted(mounts[u])
        for k in support:
            if k.startswith('HeadShelf/Tape'):
                assert abs(scene.shapes[k].common(block(8.41,0,7.66,305.59,282,280)).Volume)<1e-5
            if k.startswith('SourceShelf/Tape'):
                foot=scene.shapes[k].common(block(0,0,0,320,282,7.65))
                section[k]=(foot,bounds(foot))
        for dz in (.5,2.5,4.25,6.,14.,62.,119.):
            n=0
            mobile=0
            for k in sorted(groups[u]):
                b=scene.bb[k]
                moved=(*b[:2],b[2]+dz,*b[3:5],b[5]+dz)
                for f in support:
                    if not positive(moved,scene.bb[f]):
                        continue
                    if f.startswith('HeadShelf/Tape') and moved[0]>8.41 and moved[3]<305.59 and moved[2]>7.66:
                        continue
                    if f.startswith(('SourceShelf/Tape','SourceShelf/Stud')):
                        # The flexible risers and swaged heads fold away
                        # from the channel. The loaded toes stay attached.
                        if moved[2]>=7.65:
                            continue
                        bearing,bb=section[f]
                        if not positive(moved,bb):
                            continue
                    else:
                        bearing=scene.shapes[f]
                    v=bearing.common(scene.shapes[k].translated(dz*Z)).Volume
                    assert abs(v)<1e-5,(u,k,f,dz,v)
                    n+=1
                mobile+=1
            data.append([u,dz,mobile,len(support),n,0])
    return data


def leads():
    data=[]
    reg={(p['pose'],p['unit'],p['pole']):p for p in rows(D/'StationLeads.csv')}
    assert len(reg)==12
    for packed in (True,False):
        tag='Packed' if packed else 'Deployed'
        for j in range(3):
            pair=[]
            for index,pole in [(-1,'P'),(1,'N')]:
                p=reg[tag,'Harness'+str(j+1),pole]
                v,angle,edges=station_cable.path(j,index,packed)
                length=sum(e.Length for e in edges)
                assert abs(length-float(p['free_mm']))<.0002
                r=min(1/max(1e-10,e.curvatureAt(e.FirstParameter+(e.LastParameter-e.FirstParameter)*i/1000))
                      for e in edges for i in range(1001))
                assert r>27.5,(tag,j,index,r)
                root=pose('Harness'+str(j+1),packed).multVec(v)
                pair.append(root)
                data.append([tag,j+1,pole,*[round(t,5) for t in root],angle,
                             round(length,5),float(p['to_contact_mm']),round(r,5),round(r-27.5,5)])
            assert (pair[0]-pair[1]).Length>(57.9 if packed else 90)
    return data


def sequence(parts,scene,emit):
    mounts,groups=carriers(parts,scene)
    emit('Rail','side dx dy dz common_tests held_volume_mm3',rail(scene,mounts,groups))
    emit('Slide','unit next gap_mm draw_mm cross_lift_mm common_tests hits axial_box_margin_mm',
         axial(scene,mounts,groups))
    emit('Tiles','unit dz members supports common_tests hits',pads(scene,mounts,groups))
    emit('Jaw','pose unit pole nose_x nose_y nose_z angle wire_mm through_boot_mm radius_mm '
         'margin_to_27_5_mm',leads())
