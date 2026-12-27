"""Read the occupied kit, substitute one common joint and replay both poses."""
import argparse
from dataclasses import replace
from pathlib import Path
import subprocess
import sys

from assemble import D, App, Part, V, Piece, bounds, positive, pose, apply, rows
from fitcheck import Scene, FIT, REOPEN, report, save, readback
from jointparts import (Interface, INDEX, SIDES, POWER, block, trunk, signals,
                        latches, carrier_reserve, branches, STEEL, TEAL, Y, Z)
import reservoir
import startup
import inlet
from slider import commutation, follower, BUTTON
import through

MODEL=D.parent/'parts'/'dock'/'Master.FCStd'
ROOT=D.parents[1]
STRUCTURE={
    'Source1':('MECH_Frame','MECH_Frame001','MECH_Frame002','MECH_Frame003'),
    'Head':('MECH_Frame004','MECH_Frame006','MECH_Lid'),
    'Tail':('Item015',),'CoverA':('K015',),'CoverB':('K025',)}
CHANGE={
    'Source1':{
        'MECH_Trunk':'A • four-pole termination allowance',
        'MECH_Trunk001':'B • four-pole termination allowance',
        'MECH_Trunk022':'Ten signals change to two rows',
        **{'P'+str(i):'New separated housing and through gauge' for i in (3,4,5,6)}},
    'Head':{'MECH_Reserved008':'P1 • replaced by six-way relief',
            'MECH_Reserved010':'P2 • replaced by six-way relief',
            'MECH_Reserved012':'J106 • replaced by J9106'},
    'Tail':{'Item0'+str(i):'Retire four-pole cap' for i in range(10,15)},
    'CoverA':{'K004':'New blank', 'K000':'Clock blank'},
    'CoverB':{'K024':'New blank', 'K017':'Clock blank'}}


def create(unit,side,g=INDEX,paired=False):
    j=Interface(unit,side,g)
    for fn in (Interface.base,Interface.keys,Interface.monitors,trunk,signals,latches):
        fn(j)
    if unit=='Source1' and side=='A':
        branches(j)
    commutation(j,paired=paired)
    j.finish()
    return j


def fixtures(unit):
    """Keep real hardware and remaining function volumes in the head."""
    assert unit=='Head'
    d=carrier_reserve()
    # #79 uses a split interposer around the five insulated terminations.
    # Replace every earlier switch/drive lump by its new reserved side. Keep
    # the actual Cincon, leads, four input and two output cans, and all seats.
    retire={'Control','Gate','R91101','R91106','R91206','U91101'}
    retire.update('Q91'+str(x) for x in (101,102,103,104,106,109,201,202,203,204,206))
    for k in sorted(retire):
        del d['CS_'+k]
    clock=block(-9.6,32.35,42.8,-6.9,40.7,47.6)
    large=block(-73,37.45,43,-26,42.65,81)
    east=block(-26,37.45,43,-7,40.45,81).cut(clock)
    west=block(-73,32.6,43,-7,36.1,81).cut(clock)
    for k,p in d.items():
        if k.startswith(('CS_J900','CS_Pin')):
            x,y,z,u,v,w=bounds(p.shape)
            west=west.cut(block(x-.20,32.5,z-.20,u+.20,36.2,w+.20))
    for k,s in (('High',large),('Short',east),('Front',west)):
        key='Interposer'+k
        d[key]=Piece(unit,'Transfer',key,'#79 interposer • '+k,TEAL,s,'Gauge replacing nominal switch boxes')
    d['Finder']=Piece(unit,'Transfer','Finder','K2501 | Finder 50.12 clearance',TEAL,
                       block(-24,54,16.8,-11,83,46.8),'Relay, seat and lead reserve')
    d['Transfer']=Piece(unit,'Transfer','Transfer','Transfer power components',STEEL,
                         block(-28,70,67,-8,105,84),'Upper reserve')
    d['Run']=Piece(unit,'Transfer','Run','RUN logic • laminate and body space',TEAL,
                   block(-28,84,21.65,-8,132,29.65),'Controller riser option')
    d['Fuse']=Piece(unit,'Transfer','Fuse','F2501 • 3AB protected relief',STEEL,
                    block(-27,85,30.4,-18,130,39.4),'Aperture for insulated sleeve')
    d['Verify']=Piece(unit,'Transfer','Verify','U97300 / 10 / 11 / 22 and associated passives',
                      TEAL,block(-53.5,84,66.5,-29.5,121,76.75),'888 mm² press monitor')
    return d


def prepare(stock,unit,g=INDEX):
    """Return a local variant, the geometry to audit and a trace of every old seat."""
    changes=[]
    def alter(k,purpose,shape=None):
        p=stock[k]
        if shape is None:
            del stock[k]
            vol=0
        else:
            assert len(shape.Solids)>0 and shape.isValid(),k
            stock[k]=replace(p,shape=shape)
            vol=shape.Volume
        changes.append((unit,k,purpose,round(p.shape.Volume,4),round(vol,4)))
    if unit=='Source1':
        stock,new=reservoir.assembled(stock)
    for k in sorted(list(stock)):
        if k.startswith(('MECH_Dock','MECH_Connector')):
            alter(k,'D10–21, S18–19, J105/106, clock replanned')
        elif unit=='Tail' and k in ('Item','Item001','Item002','Item003'):
            alter(k,'Clock termination insert')
        elif k in CHANGE[unit]:
            alter(k,CHANGE[unit][k])
    new={}
    def add(p):
        assert p.key not in stock and p.key not in new,p.key
        new[p.key]=p
        stock[p.key]=p
    def machine(target,cuts,why):
        for k in target:
            s=stock[k].shape
            volume=s.Volume
            for tool in cuts:
                if positive(bounds(s),bounds(tool)):
                    s=s.cut(tool)
            if volume-s.Volume>1e-5:
                if s.Volume<1e-5 and k.startswith('MP_Logic'):
                    alter(k,why)
                else:
                    alter(k,why,s.removeSplitter())
    for side in SIDES[unit]:
        j=create(unit,side,g)
        for p in j.mounted().values():
            add(p)
        move=V(g.pitch,0,0) if unit=='Source1' and side=='B' else V()
        machine(STRUCTURE[unit],[s.translated(move) for s in j.cuts],
                side+' mounting and sealed pockets')
    if unit=='Source1':
        # Keep #81's complete formed T19 candidate, including the hand-off
        # through the very small former logic reserve. No electrical credit.
        term,opening,_=through.return_set()
        for p in term:
            add(p)
        machine(('MECH_Interfaces007',),[opening],'J104.2 • new insulated return receiver')
        machine(('MP_Logic0',),[block(57,74,58,63.5,86,97)],
                'Reserved ascent at J554 for #81')
        machine(('MECH_Reserved003',),[block(6,17,69.5,11.4,29,81)],
                'M02 and M03 require transfer around pilot 1')
        machine(('MP_Logic1','MP_Logic2'),[block(6,42.15,63.2,37.05,81,88.8)],
                'Transfer M06 and M07 around starter and switch backs')
    if unit=='Tail':
        terminals,feed,_=through.cap()
        for p in terminals.values():
            add(p)
        machine(('Item015',),feed,'J1803 • individually insulated A/B')
    if unit=='Head':
        machine(('MECH_Reserved002','MECH_Reserved006'),
                [block(-54,43,63.6,-28,65,86.5),block(-53,64.5,64,-28,83.5,73.5),
                 block(-53.5,64,77,-33.5,135,86.5),block(-34,64,79,-29,70,84),block(-54,83.5,66,-29,121.5,77)],
                'Transfer metering and branches around moving pair')
        for p in fixtures(unit).values():
            add(p)
        # The top-actuated rear latch needs a dielectric sleeve to clear the
        # bank tapping space, plus two small notches in the lid fins.
        axle=V(-13.3,170.35,67)
        machine(('MECH_Bank019',),[Part.makeCylinder(2.9,32,axle)],
                'Bank rail reserve around lock spindle')
        machine(('MECH_Lid009','MECH_Lid010'),[Part.makeCylinder(3.4,9,axle+37*Z)],
                'Rear spindle key access')
    return stock,new,changes


def groups_installed(unit):
    return startup.STATIONS if unit=='Source1' else (unit,)


def local_context(data,unit):
    origin=pose(unit,False).inverse()
    return {p.key:p.placed(unit,origin) for p in data.values() if p.unit==unit}


def install(data,layouts,packed):
    """Apply the tested local template rigidly. Keep all other equipment present."""
    scope={u for unit in layouts for u in groups_installed(unit)}
    parts={k:p for k,p in data.items() if p.unit not in scope}
    active=set()
    for unit,(stock,new,_) in layouts.items():
        for u in groups_installed(unit):
            tr=pose(u,packed)
            for p in stock.values():
                if u=='Source1' and not packed and p.key.endswith('Nose'):
                    if p.key.startswith('JA_S96'):
                        a,y,z,b,v,w=bounds(p.shape)
                        assert a==BUTTON
                        p=replace(p,shape=block(follower(int(p.key[6:8]),0),y,z,b,v,w))
                q=p.placed(u,tr)
                assert q.uid not in parts
                parts[q.uid]=q
                if q.key in new:
                    active.add(q.uid)
    active.update(inlet.install(parts,packed))
    return parts,active


def run():
    import jointmodel as native
    import jointproof as proof
    import jointviews as views
    if not __debug__:
        raise SystemExit('Use Python assertions')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['record','verify','export'],nargs='?',default='verify')
    args=parser.parse_args()
    record=args.action=='record'
    if record:
        subprocess.run([sys.executable,'-B',__file__,'export'],check=True)
    print('Dock / parametric master',flush=True)
    items=native.master(create)
    if args.action=='export':
        save(MODEL,items,native.groups,{'Plain transit guards'},(4,88,54),246,
             (26,63),native.parameters,native.primitive)
        return
    proof.table('Reopen',REOPEN,readback(MODEL,items,native.groups,native.variations),record)
    views.drawings(items,record)
    proof.budgets(record)
    proof.loads(record)
    print('Dock / occupied kit',flush=True)
    data=startup.base('Deployed')
    through.regressions(local_context(data,'Source1'),record)
    layouts={u:prepare(local_context(data,u),u) for u in SIDES}
    proof.table('Edits','unit previous replacement before_mm3 remaining_mm3',
                [r for _,_,change in layouts.values() for r in change],record)
    proof.interfaces(layouts,record)
    proof.legacy(data,layouts,record)
    proof.approach(layouts,record)
    results=[]
    for name in ('Deployed','Packed'):
        packed=name=='Packed'
        parts,fresh=install(startup.base(name) if packed else data,layouts,packed)
        scene,result=proof.installed(parts,fresh,name,record)
        results.append(result)
        print('Dock /',name,result[1:],'members, changed, pairs, common tests, hits',flush=True)
        if not packed:
            proof.motion(parts,scene,record)
            through.through_reports(parts,scene,record)
            through.terminal_access(parts,record)
    proof.table('Audit','pose members changed candidate_pairs common_tests overlaps',results,record)
    print('Dock / both poses • engineering HOLD',flush=True)


if __name__=='__main__':
    run()
