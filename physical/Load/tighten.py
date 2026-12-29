"""Seat all 90° heads. Regress unseated cones and blind thread entries.

Sizes in the assembly are nominal major envelopes. No thread strength,
friction, actual supplier conformity or production fit is inferred.
"""
from release_fit import fixed
from loadkit import *


def verify(items,write=False):
    a={k:p.shape for k,p in items.items.items()}
    rows=[]

    def test(key,seat,receiver,direction,advance,entry=False):
        bolt=a[key]
        q=shift(bolt,direction*advance)
        s=a[seat]
        t=a[receiver]
        gap=bolt.distToShape(s)[0]
        assert abs(gap-advance/sqrt(2.))<.0001,(key,gap)
        assert q.distToShape(s)[0]<.0001,key
        assert intersection(q,s)<1e-5,key
        reject=intersection(shift(q,.03*direction),s)
        assert reject>.001,(key,reject)
        clash=intersection(q,t)
        note='As machined'
        if key.startswith('FuseBlankBolt'):
            # A projected Ø4.30 seat must continue through the thin cover.
            # Cut LD-87's final entry with its assigned cover in one setup.
            assert clash>.001,(key,clash)
            x,_,z=vec(bolt.Solids[0].CenterOfMass)
            t=bore(t,cone(2.72,2.,(x,60.09,z),.36*Y))
            note='LD-87 entry Ø2.70 × 90° through cover'
        elif entry:
            # The top pair on LD-01 need a thread entry chamfer. A sharp
            # cylinder fouls the last 0.10 of the tapered head envelope.
            assert clash>.01,(key,clash)
            x,y,_=vec(bolt.Solids[0].CenterOfMass)
            t=bore(t,cone(4.62,4.,(x,y,83.01),-.31*Z))
            note='LD-01 top tap entry Ø4.60 × 90°'
        after=intersection(q,t)
        assert after<1.e-5,(key,after)
        print(key,'advance',mm(advance),'into',seat,'extra 0.03 rejects',mm(reject),flush=True)
        rows.append([key,seat,receiver,pstr(direction),mm(advance),mm(gap),
                     mm(clash),note,mm(after),mm(reject),HOLD])

    for i in (11,27):test('SeatBolt'+str(i),'SeatTongue','ParkPlate',X,.055)
    for x in ('49_5','34_5'):test('Bridge'+x,'INVlock_Front','LockBoss',-Z,.280,True)
    for i in (1,2):
        n=str(i)
        test('CarrierBolt'+n,'RearFrame','Dock4',-Y,.010)
        test('FuseBlankBolt'+n,'FuseBlank','FuseShoulder'+n,Y,.088)
        test('BedBolt'+n,'Bed','RearPost',Z,.118)
        test('PoleScrew'+n,'PolePlinth','PoleFrame',Z,.018)
        test('RockerScrew'+n,'RockerPlinth','SwitchWall',Z,.018)
    for i in range(1,4):test('ShieldSet'+str(i),'PolePanel','PoleFrame',-X,.035)
    for i in range(1,5):test('ShoeScrew'+str(i),'Bed','ShoeBar'+str(i),Z,.148)
    for i in range(1,6):test('LidBolt'+str(i),'DockRoof','LidBoss'+str(i),-Z,.010)
    assert len(rows)==26
    schedule(HERE/'Heads.csv','Fastener Seat Receiver UnitTravel Advance_mm Clearance_mm '+
             'UnfinishedCommon_mm3 Finish FinishedCommon_mm3 OvertravelCommon_mm3 State',rows,write)


if __name__=='__main__':
    unit=fixed('LoadAdapter').merge(fixed('LoadParking')).merge(fixed('LoadOEM')).merge(station(True))
    verify(unit,'--write' in sys.argv)
