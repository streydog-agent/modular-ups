"""Revised case and dielectric inserts for the cold 450 W mechanical study."""
from pathlib import Path
import sys
import argparse
import subprocess
from dataclasses import replace
from collections import Counter
from math import pi,hypot

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'tools'))
from assemble import V,App,Part,Piece,apply,bounds,positive,pose,rows
from fitcheck import Scene,report,save,readback,REOPEN
from loom import X,Y,Z
from jointparts import block
import station_fit as sf
import startup
import carrier as ca
import fixtures as fx
import cradle
import release
import inspection
import consent
import packcheck as pc

PACK=HERE/'Transport.FCStd'
TEST=HERE/'Interfaces.FCStd'
XYZ='x0 y0 z0 x1 y1 z1'
OUT=HERE/'reports'
CASE=('Chest','Lid','HeadShelf','SourceShelf','Tray','Leaf1','Leaf2')


def result(name,head,data,write):
    report(OUT/(name+'.csv'),head,data,write)


def bodies():
    data=startup.base('Deployed')
    a,here=sf.study(data)
    kits={tag:parts for tag,parts,_,_ in sf.views(a,here,data)}
    run,stored=kits['Deployed'],kits['Packed']
    assert len(run)==len(stored)==7320
    # Individual #59 and #50 changes are optional, not independent releases.
    sensor={'Deployed':fx.sense(run),'Packed':fx.sense(run,.90)}
    buttons=consent.build(run)[0]
    keyed={tag:fx.keyed(parts,tag=='Packed')|consent.install(buttons,tag=='Packed')
           for tag,parts in kits.items()}
    c=ca.Carry(stored)
    cradle.apply_to(c)
    release.lower_cover(c)
    release.carrier(c)
    damper=fx.Damping(a.parts)
    return kits,c,a,sensor,keyed,damper


def case_selection(members):
    items=[]
    for uid,p in sorted(members.items()):
        u,k=p.unit,p.key
        if u in startup.STATIONS:
            if not (p.family in ('Frame','Base','Alignment') or k in
                    ('MECH_Cooler','MECH_Cooler019','FS_Door','JA_Insert','JB_Insert',
                     'JawInsert','JA_Block','JB_Block','FS_Danger','MECH_Panel002','S98603Strike')):
                continue
        if u=='Head' and not (p.family in ('Frame','Base','Panel','Alignment') or k.startswith(
                ('MECH_Base','MECH_Lid','DC_Crown','JB_Block','JB_Insert','JB_HeadOnly',
                 'DC_Carrier','S98603','Consent_'))):
            continue
        if u=='Tail' and p.family=='Board':
            continue
        items.append(p)
    assert {p.unit for p in items}=={p.unit for p in members.values()}
    return items


def fixture_selection(kits,sensor,keyed,d):
    sensor=sensor['Deployed']
    parts=fx.installation(kits['Deployed'],sensor,False)|keyed['Deployed']
    keep=set(sensor)|set(keyed['Deployed'])
    for k,p in parts.items():
        if (k.startswith(('Head/DC_','Inverter/DC_')) or k in (
                'Head/K2501','Head/JB_HeadOnly','Head/JB_Block','Head/JB_Face1',
                'Source1/JA_Insert','Head/Q91209','Head/Flex','Head/MECH_Frame022')):
            keep.add(k)
    for k,p in d.parts.items():
        if k.startswith(('LocalC','Boost','LocalHV_LOCAL','LocalPGND','LocalBridge','LocalLiner')):
            if k=='BoostStop':continue
            parts['Source1/'+k]=p
            keep.add('Source1/'+k)
    return [parts[k] for k in sorted(keep) if parts[k].unit not in ('Source2','Source3')]


def grouping(p):
    u,k=p.unit,p.key
    if u=='Lid':
        return ('Fasteners' if k.startswith(('Ring','Screw')) else 'Lid'),(0,0,6.)
    if u=='Chest':
        return ('Exterior' if p.family in ('Grip','Wall','Liner') else 'Lower shell'),(0,0,0)
    if u in ('SourceShelf','HeadShelf'):
        return ('Source pallet' if u=='SourceShelf' else 'Head pallet'),(0,0,.3)
    if u.startswith('Harness'):
        return 'Harness '+u[-1],(0,0,2.+int(u[-1]))
    if u.startswith('Leaf'):
        return 'Divider '+u[-1],(0,0,2.50+int(u[-1]))
    if u=='Tray':
        return ('Swing keepers' if k.startswith(('Dog','Bias','Axle','Bushing')) else 'Tray'),(0,0,1.35)
    if u in ('Inverter','BlankAC'):
        return 'Inverter and guard',(0,0,3.6)
    if u in ('Head','BlankHead','CoverB'):
        return 'Controller and guards',(0,0,.30)
    if u.startswith('Source'):
        return 'Station '+u[-1]+' exterior',(0,0,.30)
    return 'End guards and caps',(0,0,.30)


def pack_inputs(doc,sheet,objects):
    sheet.setColumnWidth('A',370)
    sheet.setColumnWidth('B',140)
    for j,(name,value) in enumerate([
            ('Back out captive screws, then lift cover 0–60 mm','0 mm'),
            ('Fastener travel','=B3 < 8.35 mm ? B3 : 8.35 mm'),
            ('Cover rise','=B3 - B4'),
            ('Swing all four inverter keepers 0–90°','0 deg'),
            ('Plate thickness in this trial','1.016 mm'),
            ('Isolated transport only • no load authorization','')],3):
        sheet.set('A'+str(j),name)
        if value:sheet.set('B'+str(j),value)
    for line in ('A3:B3','A6:B6'):
        sheet.setStyle(line,'bold','add')
    doc.recompute()
    for key,o in objects.items():
        if key.startswith('Lid/'):
            c=o.Placement.Base.z
            addr='B3' if key.startswith('Lid/Screw') else 'B5'
            o.setExpression('Placement.Base.z',f'{c:.9f} mm + Review.{addr}')
        if key.startswith('Tray/Dog'):
            n=int(key[-1])-1
            x,y=ca.PIVOTS[n]
            angle=180 if y>200 else 0
            local=ca.dog(0,0,0)
            o.Shape=local
            o.Placement=App.Placement(V(x,y,0),App.Rotation(Z,angle))
            o.setExpression('Placement.Rotation.Angle',f'{angle} deg + Review.B6')


def check_inputs(doc,objects):
    for t,rotation in ((8.35,0),(68.35,45),(68.35,90),(0,0)):
        doc.Review.set('B3',f'{t:g} mm')
        doc.Review.set('B6',f'{rotation} deg')
        doc.recompute()
        assert abs(bounds(objects['Lid/Sheet'].Shape)[2]-219-max(0,t-8.35))<1e-5
        for j,(x,y) in enumerate(ca.LOCS,1):
            u=bounds(objects['Lid/Screw%02d'%j].Shape)
            assert abs(u[2]-(ca.ROOF-18+t))<1e-5
        for j,(x,y) in enumerate(ca.PIVOTS,1):
            actual=objects['Tray/Dog'+str(j)].Shape
            target=ca.dog(x,y,rotation)
            assert all(abs(a-b)<1e-5 for a,b in zip(bounds(actual),bounds(target)))
            assert abs(actual.common(target).Volume-target.Volume)<1e-4


def fixture_groups(p):
    k=p.key
    if k.startswith('Consent_'):
        if k.endswith(('Field','Card','Foot','Anchor')):
            return 'S06 gauges',(0,0,-.6)
        if k.endswith(('Push','Seal','Bezel')):
            return 'Consent keys',(0,0,.9)
        return 'Independent switch circuits',(0,0,.2)
    if k in ('MECH_Lid','MECH_Panel022'):
        return 'Controller roof',(0,0,.9)
    if k.startswith('DC_') or k.startswith('MECH_Frame02') or k=='K215':
        return ('Inverter' if p.unit=='Inverter' else 'Controller')+' key',(-1 if p.unit=='Inverter' else 0,0,0)
    if k.startswith('Local'):
        return 'Local damping',(0,.8,0)
    if k.startswith('Boost'):
        return 'Input damping',(0,-.6,0)
    if k=='S98603Strike':
        return 'Identical strikers',(1,0,0)
    if p.unit.startswith('Source'):
        return 'Station insert',(1,0,0)
    if k=='JB_Insert':
        return 'Controller pocket',(0,0,0)
    if k.startswith('S98603'):
        return 'Sealed witness',(-.4,0,0)
    return 'Adjacent mechanisms',(-.8,0,0)


def fixture_inputs(doc,sheet,objects):
    sheet.setColumnWidth('A',360)
    for j,(label,value) in enumerate([
            ('Insulated plunger withdrawal 0–0.90 mm','0 mm'),
            ('Contact recovery up to 0.20 mm','=B3 < 0.20 mm ? B3 : 0.20 mm'),
            ('Compression envelope only, springs hidden',''),
            ('GYC case maximum with terminal reserve','13.60 mm')],3):
        sheet.set('A'+str(j),label)
        if value:sheet.set('B'+str(j),value)
    doc.recompute()
    for k,o in objects.items():
        if k.startswith('Source1/'):
            c=o.Placement.Base.x
            o.setExpression('Placement.Base.x',f'{c:.9f} mm + Review.B3')
        if k.startswith('Head/S98603Return'):
            o.Visibility=False
        if k.startswith(('Head/S98603Nose','Head/S98603Bridge','Head/S98603Tip')):
            c=o.Placement.Base.x
            addr='B4' if k.startswith('Head/S98603Tip') else 'B3'
            o.setExpression('Placement.Base.x',f'{c:.9f} mm + Review.{addr}')
    consent.controls(doc,sheet,objects)


def fixture_read(doc,objects):
    consent.check(doc,objects)
    for t in (.10,.20,.50,.90,0):
        doc.Review.set('B3',f'{t:g} mm')
        doc.recompute()
        assert abs(bounds(objects['Head/S98603Nose'].Shape)[3]-t)<1e-5
        assert abs(bounds(objects['Source1/S98603Strike'].Shape)[0]-t)<1e-5
        for j in (1,2):
            q=objects['Head/S98603Tip'+str(j)].Shape
            assert abs(bounds(q)[3]+5.95-min(.20,t))<1e-5


def park(run,occupied):
    """Return guards to an empty cold case. Keep service hardware on its unit."""
    out={k:p for k,p in run.items() if p.unit not in (*CASE,'Clips')}
    selected=set()
    for k,p in occupied.items():
        if p.unit in CASE:
            assert k not in out
            out[k]=replace(p,shape=p.shape.translated(-740*X))
        elif k.startswith('Inverter/Handle') or p.unit in ('CoverA','CoverB'):
            s=pose(p.unit,False).multiply(pose(p.unit,True).inverse())
            q=apply(p.shape,s)
            if p.unit.startswith('Cover'):
                q=q.translated(4.25*Z)
            out[k]=replace(p,shape=q)
            selected.add(k)
    selected.update(k for k,p in out.items() if p.unit.startswith('Blank'))
    # Recessed blanks lie on the empty tray in this view. No travel on
    # loose caps or protection by gravity during handling is assumed.
    return out,selected


def extents(name,parts,scene):
    output=[]
    units=sorted({p.unit for p in parts.values()})
    lo=[min(scene.bb[k][i] for k in parts) for i in range(3)]
    hi=[max(scene.bb[k][i+3] for k in parts) for i in range(3)]
    if name=='Packed':
        assert (*lo,*hi)==(0.,.12,0.,314.,281.88,ca.TOP), (lo,hi)
    for u in ['Kit',*units]:
        subset=[scene.bb[k] for k,p in parts.items() if u=='Kit' or u==p.unit]
        x=[min(b[i] for b in subset) for i in range(3)]
        y=[max(b[i+3] for b in subset) for i in range(3)]
        output.append([name,u,len(subset),*x,*y,*[round(q-p,6) for p,q in zip(x,y)]])
    return output


def verify(kits,c,a,sensor,keyed,d,occupied,changed,record):
    def emit(name,header,data):
        result(name,header,data,record)
    inspection.clearance(d,emit)
    inspection.seat(kits['Deployed'],emit)
    inspection.mating(kits['Deployed'],keyed['Deployed'],emit)
    inspection.meter(a,emit)
    consent.proof(kits['Deployed'],emit)
    tests=[]
    sizes=[]
    heading='members changed pairs void_skips common_tests conflicts'
    for packed in (False,True):
        if packed:
            name,parts,active='Packed',occupied,changed|c.active
        else:
            name='Deployed'
            parts,active=inspection.kit(kits[name],sensor[name],keyed[name],d,False)
            parts,extra=park(parts,occupied)
            active.update(extra)
        scene=Scene(parts)
        if not packed:
            # Empty case structure is an exact translation of the audited
            # packed parts. Only its stowed covers and blanks have changed.
            assert max(b[3] for k,b in scene.bb.items() if parts[k].unit in CASE)<=-426.
            assert min(b[0] for k,b in scene.bb.items()
                       if parts[k].unit not in CASE and k not in extra)>-426.
        data,failed=pc.audit(parts,active,name,scene)
        assert not failed,failed
        tests.append([name,*data])
        sizes.extend(extents(name,parts,scene))
    emit('Kit','pose '+heading,tests)
    emit('Extents','pose item members '+XYZ+' dx dy dz',sizes)
    lifts,hits=pc.vertical(occupied)
    assert not hits,hits
    emit('Order','assembly removed left base_mm possible_pairs narrow_phase conflicts',lifts)
    moves,negative=pc.motion(c,scene)
    emit('Closure','member condition '+XYZ+' nearby conflicts against volume_mm3',moves)
    emit('Reject','member challenge travel_mm clash_mm3',negative)
    emit('Grip','member degrees volume_mm3 centre_y centre_z fingers_y fingers_z '
         'margin_mm condition',pc.handling(c,scene))
    emit('Pallet','unit degrees '+heading,pc.arms(c,scene))
    emit('Fingers','assembly approach '+XYZ+' common_tests conflicts',release.gauge(occupied))
    import bench
    bench.sequence(occupied,scene,emit)
    import budget
    budget.check(c,occupied,scene,emit)
    import drawings
    drawings.create(c,occupied,scene,record)


def main():
    if not __debug__:
        raise SystemExit('Use Python assertions')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('export','verify','record','case','interfaces'),
                        nargs='?',default='verify')
    run=parser.parse_args().action
    record=run=='record'
    if run in ('export','record'):
        # Each headless STEP exporter must finish before the next process
        # opens its own FreeCAD GUI and history-controlled inspection tree.
        for target in ('case','interfaces'):
            subprocess.run([sys.executable,'-B',__file__,target],check=True)
        if run=='export':
            return
    kits,c,a,sensor,keyed,d=bodies()
    occupied,changed=inspection.kit(c.parts,sensor['Packed'],keyed['Packed'],d,True)
    case=case_selection(occupied)
    fixtures=fixture_selection(kits,sensor,keyed,d)
    print('Inspection files',len(case),len(fixtures),flush=True)
    if run=='case':
        save(PACK,case,grouping,{'Lid','Fasteners'},(157,141,111),496,(28,60),pack_inputs)
        return
    if run=='interfaces':
        save(TEST,fixtures,fixture_groups,{'Adjacent mechanisms','Controller roof','S06 gauges'},
             (4,90,54),294,(26,56),fixture_inputs,consent.primitive)
        return
    result('TransportRead',REOPEN,readback(PACK,case,grouping,check_inputs),record)
    result('InterfaceRead',REOPEN,readback(TEST,fixtures,fixture_groups,fixture_read),record)
    verify(kits,c,a,sensor,keyed,d,occupied,changed,record)
    print('Materials, interfaces and transport • 0 units • 0 J • HOLD',flush=True)


if __name__=='__main__':
    main()
