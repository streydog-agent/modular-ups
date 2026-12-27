"""Cross-check optional hardware on the station template and in each kit pose."""
from math import hypot
from dataclasses import replace
from assemble import V,Part,pose,apply,bounds,D,rows,positive
from fitcheck import Scene
from loom import X,Y,Z
from jointparts import pinx,block
import station_loop
import startup
import fixtures as fx


def kit(stock,sensor,keyed,damper,packed):
    # Start at the current complete assembly. Retain all existing guards,
    # batteries' leads, caps, parking covers and terminal protection.
    out=fx.installation(stock,sensor,packed)
    assert all(k in out or k.startswith('Head/Consent_') for k in keyed)
    out.update(keyed)
    active=set(keyed)|set(sensor)
    if packed:
        guard=fx.blind(stock)
        out[guard.uid]=guard
        active.add(guard.uid)
        q=out['Head/S98603Nose'].shape
        assert abs(q.distToShape(guard.shape)[0]-.95)<1e-5
        assert abs(out['Head/S98603Bridge'].shape.distToShape(
            out['Head/S98603Tip1'].shape)[0]-.70)<1e-5
    for unit in startup.STATIONS:
        for k in damper.removed:
            del out[unit+'/'+k]
        for k in sorted(damper.active):
            p=damper.parts[k].placed(unit,pose(unit,packed))
            assert p.uid not in out
            out[p.uid]=p
            active.add(p.uid)
    return out,active


def meter(a,emit):
    """Branch ends at the local T, with both ideal transverse links included."""
    paths=station_loop.closure(a.loom.axes['LocalSw'],0)[10:17]
    assert paths[0][0]=='T16' and paths[-1][0]=='T21'
    paths.append(('J104 link',[V(44,110,24.3),V(43,98,22.5),V(43,95,22.5),V(46,95,22.5)]))
    vertices=[]
    for j,(segment,pts) in enumerate(paths):
        assert (paths[j-1][1][-1]-pts[0]).Length<1e-6
        for i,v in enumerate(pts):
            vertices.append([segment,i,*[round(t,6) for t in v]])
    emit('BranchPath','segment node x y z',vertices)
    loops=[]
    for r in (.50,.65,1.,1.29,1.60):
        length,coarse=station_loop.neumann(paths,r,1.)
        check,fine=station_loop.neumann(paths,r,.25)
        delta=round(abs(fine-coarse),4)
        assert check==length and 285<length<295 and delta<2
        loops.append([r,length,coarse,fine,delta])
    emit('Branch','equivalent_radius_mm length_mm coarse_nH refined_nH abs_delta_nH',loops)


def clearance(d,emit):
    """Repeat every released #55 trial plus the new interleaved stampings."""
    b={k:bounds(p.shape) for k,p in d.parts.items()}
    s={k:p.shape for k,p in d.parts.items()}
    all_checks=[]
    before=after=0
    tests=list(rows(D/'StationClearance.csv'))
    assert len(tests)==132
    for v in tests:
        k,w=v['member'],v['other']
        if w=='Open vent':
            y=b[k+'Valve']
            distance=y[4]-y[1]
            assert abs(distance-(4.50 if k.startswith('Boost') else 3.80))<1e-5
        else:
            distance=s[k].distToShape(s[w])[0]
        trial=float(v['approach_mm'])
        net=round(distance-trial,6)
        if v['result']=='reject':
            before+=1
        if net<=1e-5:
            assert v['result']=='reject',(k,w,net)
            after+=1
        all_checks.append([k,w,float(v['gap_mm']),round(distance,6),trial,net,v['case'],
                           'positive' if net>1e-5 else 'reject'])
    assert (before,after)==(17,9),(before,after)
    for k,w in [('LocalPGND','Site_R90192'),('LocalPGND','Site_U90163.PU.2'),
                ('LocalBridge','DP2_Power'),('LocalHV_LOCAL','MP_M03')]+[
                ('LocalC'+i+'Islands','LocalC'+i+'Seat') for i in ('1','2')]:
        distance=s[k].distToShape(s[w])[0]
        assert distance>.50,(k,w,distance)
        all_checks.append([k,w,'',round(distance,6),.45,round(distance-.45,6),
                           'Added stamp screen','positive'])
    emit('DampingGaps','member other previous_mm current_mm approach_mm remain_mm case result',all_checks)
    seats=[]
    # Dry and NC posts on the input side remain the original #55 branches.
    pairs=d.touch.copy()
    for i in (1,2):
        for sign in ('P','N'):
            prefix='Boost'+str(i)
            pairs.extend([(prefix+sign,prefix+t+sign) for t in ('Dry','Drain')])
    for k,w in pairs:
        v=s[k].common(s[w]).Volume
        g=s[k].distToShape(s[w])[0]
        assert abs(v)<1e-5 and g<1e-5,(k,w,v,g)
        seats.append([k,w,round(abs(v),6),round(g,6)])
    emit('DampingSeats','member other volume_mm3 gap_mm',seats)
    emit('Damping','member stock x0 y0 z0 x1 y1 z1 volume_mm3',
         [[k,d.parts[k].part,*b[k],round(s[k].Volume,6)] for k in sorted(d.active)])


def seat(run,emit):
    """Exercise the added dry NO contact independently of the two face proofs."""
    rows_=[]
    keys={}
    for gap in (0.,.10,.20,.35,.50,.90,1.20):
        detail=fx.sense(run,gap)
        # Withdraw the entire station. Only the insulating target can
        # enter the plunger volume. Internal springs follow the carriage.
        target=detail['Source1/S98603Strike'].shape.translated(X*gap)
        pieces={k:p for k,p in detail.items() if p.unit=='Head'}
        nose=pieces['Head/S98603Nose'].shape
        s={k:p.shape for k,p in pieces.items()}
        bridge=s['Head/S98603Bridge']
        travel=min(.90,gap)
        free=nose.distToShape(target)[0]
        e=[]
        for j in ('1','2'):
            cap=s['Head/S98603Tip'+j]
            de=cap.distToShape(bridge)[0]
            assert abs(de-max(travel-.2,0))<1e-6,(gap,j,de)
            e.append(round(de,6))
            assert abs(cap.distToShape(s['Head/S98603Barrel'+j])[0]-.015)<1e-5
        assert abs(free-(gap-travel))<1e-6
        assert abs(nose.common(target).Volume)<1e-5
        assert abs(nose.distToShape(bridge)[0])<1e-6
        # The mechanical target rests against the existing pressure insert.
        assert target.distToShape(run['Source1/JA_Insert'].shape.translated(X*gap))[0]<1e-5
        if gap==0:
            for k in ('Head/S98603Box','Head/S98603Bond'):
                v=s[k].common(run['Head/JB_Insert'].shape).Volume
                assert v>1.
                keys[k]=round(v,5)
        n=0
        for k in s:
            for w in s:
                if w<=k or not positive(bounds(s[k]),bounds(s[w])):
                    continue
                n+=1
                v=s[k].common(s[w]).Volume
                assert v<1e-5,(gap,k,w,v)
        rows_.append([gap,travel,round(free,5),*e,n,0,
                      'mechanically closed' if max(e)<1e-5 else 'open'])
    emit('Seat','gap_mm plunger_mm strike_gap_mm tip1_gap_mm tip2_gap_mm common_tests overlaps state',rows_)
    emit('OldInsert','member target conflict_mm3',[[k,'Head/JB_Insert',v] for k,v in keys.items()])


def mating(run,key,emit):
    """Offset keys and two physically different monitor windows."""
    data=[]
    for ref,count in (('J404',24),('J405',2)):
        for i in range(1,count+1):
            k='/DC_'+ref+'.'+str(i)
            head=key.get('Head'+k,run['Head'+k]).shape
            inv=key.get('Inverter'+k,run['Inverter'+k]).shape
            u,v=bounds(head),bounds(inv)
            y,z=(u[1]+u[4])/2,(u[2]+u[5])/2
            assert abs(y-(v[1]+v[4])/2)<1e-6 and abs(z-(v[2]+v[5])/2)<1e-6
            assert abs(u[3]-u[0]-4.50)<1e-6
            assert abs(u[0]+80)<1e-6 and abs(v[3]+80)<1e-6
            assert abs(head.common(inv).Volume)<1e-5 and head.distToShape(inv)[0]<1e-5
            if ref=='J405':
                assert (round(y,5),round(z,5))==fx.BIAS[i-1]
                old1,old2=run['Head'+k].shape,run['Inverter'+k].shape
                assert old1.distToShape(inv)[0]>45 and old2.distToShape(head)[0]>45
                assert key['Head/DC_Monitor'].shape.common(old1).Volume>1
                assert key['Inverter/DC_Monitor'].shape.common(old2).Volume>1
            data.append([ref,i,-80,round(y,4),round(z,4),4.50,4.20,4.70,1.,.05 if ref=='J404' else ''])
    emit('AC1Contacts','part pin seat_x y z working_mm low_mm high_mm recovery_mm current_trial_A',data)
    reject=[]
    for newplug,newsocket in ((True,True),(True,False),(False,True)):
        plug=key if newplug else run
        socket=key if newsocket else run
        mismatch=newplug!=newsocket
        for dy in ((-1.25,0,1.25) if mismatch else (0,)):
            for dz in ((-1.25,0,1.25) if mismatch else (0,)):
                # 3.00 gap leaves 0.45 of full-diameter pilot inside
                # each hard socket and exceeds the free pogo recovery.
                for gap in ((3.,) if mismatch else (8.,5.,4.,3.,2.,1.,0.)):
                    volumes=[]
                    for j in ('1','2'):
                        q=plug['Inverter/DC_Guide'+j].shape.translated(V(-gap,dy,dz))
                        w=socket['Head/DC_Socket'+j].shape
                        volumes.append(max(0.,round(q.common(w).Volume,6)))
                    assert (max(volumes)>1e-5)==mismatch,(dy,dz,volumes)
                    reject.append(['AC1' if newplug else 'Legacy','AC1' if newsocket else 'Legacy',
                                   dy,dz,gap,*volumes,'blocked' if mismatch else 'clear'])
    emit('AC1Keys','plug head Y_error Z_error gap_mm pilot1_mm3 pilot2_mm3 result',reject)
    # Rigid-body rejection independent of arbitrary planar translation or
    # roll. Requires simultaneous engagement of both hard cylindrical lands.
    old=hypot(111.50-42.,77.-18.50)
    new=hypot(110.55-42.95,77.-18.50)
    margin=old-new-2*(.19+.15+.08)-.18
    assert margin>.3
    emit('AC1Pitch','old_mm new_mm difference_mm max_per_end_mm pitch_error_mm surplus_mm',
         [[round(old,6),round(new,6),round(old-new,6),.42,.18,round(margin,6)]])
