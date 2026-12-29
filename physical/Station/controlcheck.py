"""Station witness, plunger, switch fixture and return hardware checks.

Rigid travelling strokes are checked in the installation axes. The selected
OP and overtravel bands are procurement and fixture gates only. A CAD touch
does not establish contact wetting, release, bounce, force or endurance.
"""
import sys
from math import pi
from datums import SWITCHES
from connectors import d2f
from solid import *
import boards,boot,deck,mounting,rail,role,roof
from ledgers import checkfile
from supportcheck import patches


def fixings(model,save):
    rows=[['Switch','Place','Bolt','Nut','Shank_mm','Grip_mm','Engage_mm',
           'HeadBearing_mm2','ClampMin_mm2','Torque_Nm','State']]
    items={k:p.shape for k,p in model.items.items()}
    group=[]
    for name in sorted(items):
        if not name.endswith('FixBolt'):
            continue
        tag=name[:-4]
        key=tag[:-4]
        axis=int(tag[-4])
        washer=tag+'Washer'
        nut=tag+('Nut' if tag+'Nut' in items else 'Seat')
        body=items[name]
        bearing_head=nut if nut.endswith('Nut') else name
        between=patches(items[bearing_head],items[washer])
        if key=='Role':
            grip=17.8
            label='S9671 + S9673'
            outer=['RoleStand','S9673','RoleStand','S9671',nut]
        elif key.endswith(('S90071','S90072','S9404','S9405')):
            label=key
            grip=5.8
            near=key+'Cheek' if 'S9007' in key else key[:2]+'Body'
            outer=[near,key,nut]
        elif key in ('S9402','S9403'):
            label=key
            grip=5.8
            outer=['UpperFront' if key=='S9402' else 'UpperRear',key,name]
        else:
            label=key
            grip=5.8
            outer=[key,nut]
        regs=[washer]+outer
        seats=[patches(items[a],items[b]) for a,b in zip(regs[:-1],regs[1:])]
        assert min(seats)>2.7,(name,regs,seats)
        assert between>=7.,(name,between)
        # Cylindrical major-diameter contact, independent of clipped corners.
        engage=patches(items[nut],body)/(pi*2.)
        assert 1.09<engage<3.05,(name,engage)
        envelope=bounds(body)
        long=max(v-u for u,v in zip(envelope,envelope[3:]))
        tall=.36 if nut.endswith('Nut') else 2.
        if key.endswith('S90071'):
            tall=mounting.VENT_HEAD
            assert model.items[name].part==mounting.VENT_PART
            air=boards.critical().items['C502Vent'].shape
            # 8 x 2 common screw, unchanged shank datum and switch backer.
            full=screw(2.,V(envelope[0]+tall,cy:=body.Solids[0].CenterOfMass.y,76.45),8.*X,
                       head=3.8,h=2.,hexsize=1.5)
            # Replay the original .60 cheek as well as the catalog seat.
            assert air.common(shift(full,-.20*X)).Volume>.06
            assert air.distToShape(body)[0]>.3249 and abs(cy-(93.55+6.5*axis))<1.e-5
            assert envelope[3]<125.81 and abs(engage-1.40)<.00001
            # Shop screwdriver alignment on a loose, terminated B carrier.
            # This is not a field route through C502 or the metal shell.
            blade=block(104.,cy-1.50,76.25,117.05,cy+1.50,76.65)
            handle=cyl(3.2,(113.8,cy,76.45),-100.*X)
            drive=union(blade,handle)
            for ref,obj in items.items():
                if ref.startswith('B_') and positive_overlap(bounds(drive),bounds(obj)):
                    assert obj.common(drive).Volume<.00001,ref
        length=long-tall
        rows.append([label,axis,model.items[name].part,model.items[nut].part,
                     round(length,3),grip,round(engage,4),round(between,3),
                     round(min(seats),4),'0.08..0.10',HOLD])
        group.append(key.split('_')[-1])
    group.sort()
    assert group==sorted((['Role']+[k for k in SWITCHES if k not in ('S9671','S9673')])*2)
    checkfile('SwitchSeats.csv',rows,save)
    print('Switch seating',len(rows)-1,'washer pairs and all shoulders',flush=True)


def spring(ref):
    seat,d,t,n,free=roof.SPRINGS[ref]
    high=84.90 if ref==roof.PRESS else 84.70
    at=high-seat
    lower=at-roof.FREE[ref]+roof.OP[ref]
    c=d/t
    k=68500*t**4/(8*d**3*n)
    F=k*(free-lower)
    stress=8*F*d/(pi*t**3)*((4*c-1)/(4*c-4)+.615/c)
    solid=(n+1)*t
    assert lower-.08>(n+1.05)*(t+.005)
    assert d+t<6.85 and d-t>4.65
    return [round(x,5) for x in (seat,d,t,n,free,c,at,lower,solid,k,k*(free-at),F,stress)]


def controls(model,save):
    rows=[['Switch','SeatZ','D_mm','d_mm','Active','L0_mm','Index','Lrest_mm',
           'Ldown_mm','Solid_mm','N_mm','Rest_N','Down_N','Shear_MPa','State']]
    for ref,key in ((roof.PRESS,'Start'),(roof.RESET,'Reset')):
        origin=V(SWITCHES[ref][0])
        held=Model('Pressed')
        cuts=[]
        roof.push(held,roof.hood(),ref,cuts,True)
        assert held.check(verbose=False)==([],[])
        housing=model.items['Controls'].shape
        low=held.items[key+'Stem'].shape
        act=held.items[ref+'_act'].shape
        hat=held.items[key+'Hat'].shape
        assert low.distToShape(act)[0]<.00001
        assert patches(held.items[key+'Hat'].shape,housing)>8.
        assert intersection(shift(hat,-.08*Z),housing)>.20
        spring_sh=held.items[key+'Spring'].shape
        assert abs(intersection(spring_sh,housing))<.00001
        assert abs(intersection(spring_sh,low))<.00001
        lift=roof.FREE[ref]-roof.OP[ref]
        free=model.items[key+'Stem'].shape
        assert abs(shift(low,lift*Z).cut(free).Volume)<.00001
        assert patches(free,housing)>11.18
        # The collar comes up through the entire carrier from below before
        # installing the switch. The hat and return spring follow from above.
        x,y,z,a,b,c=bounds(free)
        entry=cyl(5.50,((x+a)/2,(y+b)/2,60.),(z+.45-60.)*Z)
        assert abs(intersection(entry,housing))<.00001
        assert intersection(shift(free,.08*Z),housing)>.20
        assert free.distToShape(model.items[ref+'_act'].shape)[0]<.00001
        assert abs(bounds(low)[2]-origin.z-roof.OP[ref])<.00001
        rows.append([ref,*spring(ref),HOLD])
    checkfile('Returns.csv',rows,save)
    print('Return stops, spring bind and one-direction refusal',flush=True)


def service(model):
    key=model.items['ServiceKey'].shape
    pin=model.items['KeyPin'].shape
    beam=model.items['UpperFront'].shape
    # Basic M4 x 0.50 minor diameter. Require an unthreaded entry through
    # the installed thread. Former shoulder 3.34 cannot fit the former M4
    # coarse basic minor. Thread disengagement occurs before wire loading.
    assert 3.34>4.-1.082532*.70
    assert deck.KEY_TIP+.30<deck.KEY_DIA-1.082532*deck.KEY_PITCH
    assert deck.KEY_TRAVEL-deck.KEY_THREAD>.40
    assert deck.KEY_OFFSET-deck.KEY_STOP/2-.85>.20
    assert deck.KEY_TIP/2-deck.KEY_OFFSET+deck.KEY_STOP/2>.42
    for h in (0.,.50,1.,1.50,2.,deck.KEY_THREAD,2.65,deck.KEY_TRAVEL):
        item=shift(key,h*Z)
        assert abs(intersection(item,pin))<.00001,h
        assert abs(intersection(item,beam))<.00001,h
        test=Model('Service')
        d2f(test,'S9407',travel=deck.HELD+h)
        lever=test.items['S9407_act'].shape
        assert abs(intersection(item,lever))<.00001
        assert lever.distToShape(item)[0]<.00001,h
    assert shift(key,deck.KEY_TRAVEL*Z).distToShape(pin)[0]<.00001
    assert intersection(shift(key,2.9*Z),pin)>.005
    # The proof pin and cover screw bear on the skin. The original
    # Ø6.75 / Ø3.30 cone was 1.725 deep in only 1.20 stock.
    skin=model.items['Lid'].shape
    stud=model.items['S9406Stud'].shape
    foot=model.items['S9406Foot'].shape
    guard=model.items['S9408Foot'].shape
    assert (6.75-3.30)/2>1.20
    assert (6.60-5.)/2<1.20-.39
    assert patches(stud,skin)>11.
    assert patches(stud,foot)>7.
    assert patches(guard,skin)>6.
    assert intersection(shift(guard,.08*Z),skin)>.05
    assert intersection(shift(guard,-.08*Z),skin)>.05
    print('Thread clear, cross-pin stop, proof stud and upset guard register',flush=True)


def roles(model,parts):
    limit=role.RELIEF-role.RING-role.FLANGE
    assert abs(limit-.73)<.0001
    assert limit>.50+.20
    assert role.GUIDE-role.TIP>.12
    assert 125.-role.RELIEF>.30
    assert role.RING-(118.5+5.)>.19
    lid=model.items['Lid'].shape
    core=parts['Cap']
    for i,k in enumerate(('S9671','S9673'),1):
        cam=shift(core.items['Cam'+str(i)+'Tip'].shape,126.*X)
        button=parts['EndRole'].items[k+'Stop'].shape
        free=parts['VacantRole'].items[k+'Stop'].shape
        disc=parts['EndRole'].items[k+'Grade'].shape
        active=parts['EndRole'].items[k+'_act'].shape
        assert patches(cam,button)>5.
        assert patches(disc,active)>2.7
        assert patches(button,disc)>11.6
        assert intersection(cam,free)>3.
        assert abs(intersection(shift(button,limit*X),lid))<.00001
        assert patches(shift(button,limit*X),lid)>5.
        assert intersection(shift(button,(limit+.08)*X),lid)>.1
        # Two extremes of graded disc, both approaching the same master cap.
        for op in (5.38,5.80):
            t=role.BUMPER-118.5-op+.13
            assert .25<t<=.681
            a=Model('Probe')
            d2f(a,k,travel=op-.13)
            role.buttons(a,selections=(t,t))
            assert patches(a.items[k+'_act'].shape,a.items[k+'Grade'].shape)>2.7
    print('Both role discs, common cam, free stroke and oversized lift',flush=True)


def bounds_table(parts,save):
    data=[['Switch','Seat','ChangedBy','Free_mm','TargetOP_mm','Held_mm','TargetOT_mm',
           'MaxMD_mm','MinOTdata_mm','Tolerance_mm','MinimumHeldOT_mm','MinimumRelease_mm',
           'OFmax_N','RFmin_N','State']]
    body=parts['Station']
    inserted=Model('Inlet')
    boot.deploy(inserted,parts['Plug'])
    frames={'A':rail.locks(),'B':rail.locks()}
    for ref in SWITCHES:
        simple=ref in ('S9671','S9672','S9673')
        light=ref in ('S9671','S9673')
        op=5.50 if simple else 6.80
        free=5.95 if simple else 9.30
        closed=5.37 if simple else 6.55
        diff=.12 if simple else .50
        stroke=.25 if simple else .55
        eps=.08 if simple else .12
        stop=op-closed
        release=free-op-diff-eps
        assert stop-eps>.04 and stop+eps<stroke and release>.20-1.e-6
        force=.74 if light else 1.47 if simple else .78
        name=ref+'_act'
        if ref in ('S90071','S90072','S9404','S9405'):
            side='B' if ref in ('S90071','S9405') else 'A'
            key='Front' if ref.startswith('S9007') else 'Rear'
            comp=shift(frames[side].items[key].shape,126.*X if side=='B' else O)
            lev=body.items[side+'_'+name].shape
            fixture=side+' '+key+' bridge'
        elif ref in ('S9402','S9403'):
            key='Plug_BootLock'+('1' if ref=='S9402' else '2')+'Tip'
            comp=inserted.items[key].shape
            lev=parts['Engaged'].items[name].shape
            fixture=key
        elif ref in ('S9671','S9673'):
            fixture=ref+'Grade'
            comp=parts['EndRole'].items[fixture].shape
            lev=parts['EndRole'].items[name].shape
        elif ref=='S9685':
            fixture='PilotToken'
            comp=parts['Pilot'].items[fixture].shape
            lev=parts['Pilot'].items[name].shape
        elif ref in ('S9672','S9401'):
            fixture='StartStem' if simple else 'ResetStem'
            comp=shift(body.items[fixture].shape,-(free-closed)*Z)
            a=Model('Test')
            d2f(a,ref,travel=closed)
            lev=a.items[name].shape
        else:
            fixture='ServiceKey' if ref=='S9407' else ref+'Foot'
            comp=body.items[fixture].shape
            lev=body.items[name].shape
        assert lev.distToShape(comp)[0]<.00001 and abs(intersection(lev,comp))<.00001,ref
        adverse=Model('Unreleased')
        d2f(adverse,ref,travel=free)
        assert intersection(adverse.items[name].shape,comp)>.003,ref
        data.append([ref,'Plunger' if simple else 'Lever',fixture,free,op,closed,
                     round(stop,2),diff,stroke,eps,round(stop-eps,2),round(release,2),force,
                     .20 if ref=='S9672' else .05,HOLD])
    assert len(data)==15
    checkfile('Witnesses.csv',data,save)
    print('All',len(data)-1,'fitted operators contact their own switch',flush=True)


def check(parts,save=False):
    m=parts['Station']
    fixings(m,save)
    controls(m,save)
    service(m)
    roles(m,parts)
    bounds_table(parts,save)


if __name__=='__main__':
    from station import inventory
    check(inventory(),'--write' in sys.argv)
