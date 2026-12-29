"""Dry assembly-order checks. Use the final hard parts in the STEP register.

A swept box is conservative. Only when that box touches the fixed material
do we fall back to sampled exact intersections, explicitly identifying those
pairs. Free pigtails and shop jigs must still be tried on a physical sample.
"""
from release_fit import fixed
from loadkit import *


def extract(m):
    return {k:p.shape for k,p in m.items.items()}


def select(d,*prefixes):
    return {k:p for k,p in d.items() if k.startswith(prefixes)}


def motion(label,moving,base,*points):
    # Record any pairs for which only sampled evidence is available.
    hard={k:bounds(p) for k,p in base.items()}
    tests=0
    sampled=set()
    for p0,p1 in zip(points,points[1:]):
        n=ceil((p0-p1).Length)
        for k,a in moving.items():
            b=bounds(a)
            box=tuple(b[i]+(min if i<3 else max)(p0[i%3],p1[i%3]) for i in range(6))
            prism=None
            for name,c in hard.items():
                if not positive_overlap(c,box):continue
                if prism is None:prism=block(*box)
                q=base[name]
                if prism.common(q).Volume<1e-5:continue
                sampled.add((k,name))
                for j in range(n+1):
                    s=shift(a,p0+(p1-p0)*(j/n))
                    if not positive_overlap(bounds(s),c):continue
                    v=s.common(q).Volume
                    tests+=1
                    assert v<1e-5,(label,k,name,j,n,v)
    print(label,'sampled',tests,'exact common volumes on',sorted(sampled),flush=True)


def clear(label,shape,d):
    b=bounds(shape)
    for k,a in d.items():
        if not positive_overlap(b,bounds(a)):continue
        v=shape.common(a).Volume
        assert v<1e-5,(label,k,v)


def frame(d):
    steel=select(d,'Plinth','Dock1','Dock2','Dock3','Dock4','Web','Beam','LowerDeck',
                 'RailStem','RailWing','RailPost','DockSole','LidBoss','S90007_Plate',
                 'SideBand','FrontBand','FrontStop','OperatorPanel','FuseEar')
    assert len(steel)==28,len(steel)
    s7={k:p for k,p in select(d,'S90007_').items() if k not in steel and '_Key' not in k}
    s8={k:p for k,p in select(d,'S90008_','BackerTab').items() if '_Key' not in k}
    motion('Seat switch',s7,steel,4.4*X+3.50*Y+90*Z,4.4*X+3.50*Y,4.4*X,O)
    for z in (7.,27.):
        clear('Seat driver',cyl(4.,(-31.70,108.50,z),90.*X),s7|steel)
    motion('Lock cassette',s8,steel|s7,90*Z,O)
    for y in (117.,152.):
        clear('Side screw',cyl(4.5,(-62.30,y,44.),-70.*X),steel|s7|s8)
    collar=select(d,'S9150_Collar')
    motion('Collar',collar,steel|s7|s8,90.*Z,O)
    stop=select(d,'S9150_Barrel','S9150_Red')
    motion('Operator',stop,steel|collar|s7|s8,-34.*Y,O)
    contact=select(d,'S9150_T')|{'S9150':d['S9150']}
    # With the contact clipped onto the collar already, Dock1 blocks
    # vertical insertion. Stage the prewired contact behind this head.
    reject=intersection(shift(contact['S9150_T11'],41*Z),steel['Dock1'])
    assert reject>.07
    motion('NC block',contact,steel|collar|stop|s7|s8,90.*Z+22.*Y,22.*Y,O)
    cassette=select(d,'FuseShoulder','FusePanel','FuseBoot','EntryLap','ExitLap','FH2101_')
    # The cured transition is level with the last 1.7 mm of LD-11. Keep
    # it above that panel until reaching the Y66 seating plane.
    reject=intersection(shift(d['FuseBoot'],-10.*Y),steel['OperatorPanel'])
    assert reject>.1,reject
    motion('Holder with cured boot',cassette,steel|collar|stop|s7|s8|contact,-58.*Y+2.5*Z,2.5*Z,O)
    for x in (-93.9,-64.90):
        for z in (65.,81.):
            clear('Face driver',cyl(3.8,(x,64.5,z),-68*Y),steel|cassette|stop)
    carrier=select(d,'RearFrame','Mask','C4Bolt','Post','Bond','SignalGrip','RemoteGrip')
    from carrier import board
    carrier['PCB']=board()
    motion('Wired tray rigid parts',carrier,steel|s7|s8,32.*Y,O)
    for z in (24.,71.):
        clear('Carrier driver',cyl(5.,(-18.,198.,z),56.*Y),steel|s7|s8|carrier)
    print('Seat, lock shelf and holder driver approaches clear',flush=True)


def transfer(d,park,refs,role):
    # Turn LD-02 screws only after detaching the guard. The 2 AF swept
    # diameter bounds the shaft. Test actual socket entry independently.
    bracket={k:p for k,p in d.items() if role[k]=='transfer'}
    lift={k:p for k,p in d.items() if role[k]=='lift'}
    deck={k:p for k,p in d.items() if role[k] not in ('transfer','lift')}
    guard=select(refs,'INVguard_')
    rail=select(refs,'INV_')
    bridges=select(refs,'INVlock_','INVrear_')
    # Use Station/retention.py's retracted position for both bridges.
    raised={k:(shift(p,3.10*Z) if k.endswith(('A','B')) else p) for k,p in bridges.items()}
    assert sum(k.endswith(('A','B')) for k in bridges)==4
    motion('Bridge carriers',lift|raised,bracket|deck|park|rail|guard,O,37.*Z)
    from carrier import board
    deck['PCB']=board()
    motion('Parked guard',bracket|park|guard,deck|rail,O,35.*X)
    for z in (11,27):
        bolt='SeatBolt'+str(z)
        eye=bracket['SeatEye'+str(z)]
        a=bracket[bolt]
        # -0.055 consumes the nominal 90° seat modelling clearance.
        for t in (-.055,0.,3.17):
            sh=shift(a,-t*X)
            clear('Bolt',sh,{k:p for k,p in bracket.items() if k!=bolt}|park)
            p=V(-2.43-t,145,z)
            loose={k:q for k,q in bracket.items() if k!=bolt}|park
            clear('Driver',cyl(2.36,p,-27.5*X),loose)
            clear('Long leg spin',cyl(46.,p-24.5*X,-11.*X),loose)
            clear('Socket',regular(1.98,p,1.12*X),{'bolt':sh})
        sh=shift(a,-3.17*X)
        assert abs(bounds(sh)[3]-.40)<1e-4
        reject=intersection(shift(sh,-.05*X),eye)
        assert reject>.1
        print('Seat bolt Z'+str(z),'back 3.17 leaves 0.60, another 0.05 rejects',mm(reject),'mm³')
    for x in (-5.1,5.1):
        for y in (87.50,159.50):
            shaft=cyl(2.36,(x,y,85.32),20.*Z)
            handle=cyl(65.6,(x,y,100.52),15.*Z)
            clear('Bridge driver',union(shaft,handle),lift|bridges|park|rail|guard|deck)


def appliance(d,flap):
    # Fit within the space created by separating the bed and dock. Use
    # the packed appliance coordinates only as a local datum.
    rocker=select(d,'SwitchWall','SwitchPin','HingeDisc')
    rocker['SwitchDoor']=flap
    axis=select(d,'NTS_','INV90001','FG','RockerPlinth','Bed','PolePlinth','RearPost','Shoe')
    # A straight drop intercepts the rocker. Come down forward of its
    # inactive gauge, then settle back. Fit the slit wire grip last.
    reject=intersection(shift(rocker['SwitchWall'],12*Z),axis['NTS_Off'])
    assert reject>1.,reject
    motion('Rocker shield',rocker,axis,2.70*X+60*Z,2.70*X,O)
    for y in (84.65,103.65):
        clear('Rocker shield driver',cyl(5.,(-87.8,y,4.3),-58.*Z),axis)
    frame={'PoleFrame':d['PoleFrame']}
    motion('Pole surround',frame,axis,24.*X,O)
    for y in (157.4,173.4):
        clear('OEM driver',cyl(10.,(-87.09,y,21.25),52.*X),axis|frame)
    # M2 heads cannot enter past the base outline vertically. Preload
    # in the detached cheek with tips 0.30 below the mating post.
    remote=select(d,'J402','RCLock','RCGrommet')
    for k,p in remote.items():
        if 'Bolt' not in k:continue
        remote[k]=shift(p,-3.30*Z)
        assert intersection(shift(p,-10.*Z),d['Bed'])>.1
    motion('Plug with captive cheek',remote,axis,-14.*X,O)
    for y in (185.9,190.5):
        clear('XH cheek driver',cyl(2.20,(-313.5,y,10.),-56.*Z),axis)


def main():
    d=extract(fixed('LoadAdapter'))
    park=extract(fixed('LoadParking'))
    roles={p['Instance']:p['Motion'] for p in read(HERE/'Exchange'/'LoadParts.csv')}
    frame(d)
    transfer(d,park,extract(station(True)),roles)
    from protect import door
    appliance(extract(fixed('LoadOEM')),door().shape)


if __name__=='__main__':main()
