"""Occupied two-substrate station and installation study, millimetres. HOLD."""
import argparse
from collections import Counter
from dataclasses import replace
from math import acos, hypot, pi
import subprocess
import sys

from assemble import D, App, Part, V, Piece, pose, apply, bounds, positive, rows
from fitcheck import Scene, REOPEN, report, save, readback
from jointparts import block, SIDES, INDEX
from loom import X, Y, Z
from station_body import Source
from headloom import Head
import joint
import startup
import station_rails
import station_front
import station_port
import station_cable
import station_catalog
import station_deck
import station_reserve

MODEL=D.parent/'Station.FCStd'
COORD='x0 y0 z0 x1 y1 z1'


def table(name,head,data,record):
    report(D/('Station'+name+'.csv'),head,data,record)


def study(data):
    here=joint.prepare(joint.local_context(data,'Source1'),'Source1')
    a=Source(here[0])
    station_rails.fit(a)
    station_deck.update(a)
    station_front.primary(a)
    station_front.driver(a,station_catalog.catalog())
    station_reserve.reserve(a)
    station_reserve.high(a)
    station_rails.tabs(a)
    station_rails.main_open(a)
    station_deck.populate(a)
    return a,here


def audit(parts,active,tag,cross=False,scene=None):
    """Split the moved copper by pad. Test each pair once.

    In the installed views, skip only the internal tests of rigid copies of
    a single local station. Check the seated pilot exception at its actual
    operating position and all exposed station to station interfaces.
    """
    if scene is None:
        scene=Scene(parts)
    hits=[]
    n=0
    live={k for k in active if k.endswith('Nose')}
    local={k:p.unit if p.unit in startup.STATIONS else '' for k,p in parts.items()}
    for k in sorted(active):
        q=scene.shapes[k]
        assert q.isValid() and q.Solids,k
        a=scene.bb[k]
        for m,u in scene.bb.items():
            if m in active and k>=m:
                continue
            if cross and local[k] and local[k]==local[m] and k not in live and m not in live:
                continue
            n+=1
            if positive(u,a):
                v=scene.overlap(k,scene.shapes[m]) if k.endswith('_Lands') else scene.overlap(m,q)
                if v>1e-5:
                    print('overlap',k,m,round(v,6),flush=True)
                    hits.append((k,m,round(v,6)))
    print(tag,len(parts),'occupied,',len(active),'updated,',n,'pairs,',scene.booleans,
          'common tests,',len(hits),'hits',flush=True)
    assert not hits,hits
    return [tag,len(parts),len(active),n,scene.booleans,len(hits)]


def views(a,here,data):
    layouts={u:joint.prepare(joint.local_context(data,u),u) for u in SIDES if u!='Source1'}
    h=Head(layouts['Head'][0])
    layouts['Head']=(h.stock,set(h.new)|set(layouts['Head'][1]),[])
    layouts['Source1']=(a.parts,a.active|set(here[1]),[])
    for packed in (False,True):
        tag='Packed' if packed else 'Deployed'
        material=startup.base(tag) if packed else data
        parts,fresh=joint.install(material,layouts,packed)
        inserted,wires=station_cable.install(parts,packed)
        active=inserted|fresh
        assert active<=set(parts),active-set(parts)
        yield tag,parts,active,wires


def inspection(a):
    # The exchange is a station cutaway. Keep the harness detached from
    # replicated stock in the fit check, and add a single keyed end here.
    keys=a.active-{'DP2_Control_Lands'}
    for group in station_catalog.EXTERNAL.values():
        keys.update(group.split())
    keys.update('DP2_L501 DP2_L502 DP2_D503 DP2_D504 MECH_Interfaces007 CR_Can '
                'CR_Wrap CR_Foil1 CR_Foil2 CR_Vent JA_Block JB_Block '
                'JA_Lead1 JA_Lead2 JA_Guide1 JA_Guide2 T19 T19_Jacket '
                'T19_Jaw T19_Upper T19_Lower T19_Throat MECH_Trunk004 MECH_Trunk010 '
                'FS_T14 FS_T15 FS_T16 FS_T17 FS_Door FS_Lock FS_Relay FS_Fork '
                'MP_M03 MP_M04 AX_TeeWeb AX_FanWeb W01_M560 W01_M561'.split())
    # Include the complete local drain and post carrier, including four
    # soldered eyes, both encapsulated barrels and all four relay toes.
    keys.update(k for k in a.parts if k.startswith('CR_'))
    keys.update(k for k in a.parts if k.startswith(('JA_P','JB_P')) and k[4:5].isdigit())
    return [a.parts[k] for k in sorted(keys)]+list(station_port.plug().values())


def group(p):
    if p.unit=='Harness1':
        return 'Separate pack plug',(0,-1,0)
    if p.key.startswith(('JA_','JB_','T19')) or p.key.startswith('MECH_Trunk'):
        return 'Joint, trunk and T19',(0,0,0)
    if p.key.startswith(('MECH_Panel','MECH_Frame','FS_')) or p.family in (
            'Battery port','Jaw proof','Pack key','Status','Manual arm'):
        return 'Rail and front insert',(0,-.65,0)
    if p.key.startswith(('Boost','LocalC','LocalBridge','LocalHV_LOCAL','LocalPGND','LocalLiner')):
        return 'Optional input and output space',(.8,0,0)
    if p.family.startswith('Control') or p.key.startswith('W01_') or (
            p.key.startswith(('Land_','Site_')) and bounds(p.shape)[2]<45):
        return 'Control and tap guards',(0,0,-1)
    if p.family.startswith('Power') or p.family in ('Wing mount',) or (
            p.key.startswith(('Land_','Site_')) and bounds(p.shape)[2]>45):
        return 'Power and tap hardware',(0,0,.8)
    if p.key.startswith(('CR_','MP_')):
        return 'Local reservoir and branch',(0,.6,0)
    if p.family in ('Start fuses','Starter path','Cold carrier','Jaw input'):
        return p.family,(-.6,0,0)
    return p.family,(0,0,0)


HEIGHTS=(('K402',25.7,23.9),('K8101',35.,33.),('K90008',35.,33.),
         ('LocalC18K2',1.8,1.4))


def primitive(doc,p):
    if p.key in {k for k,_,_ in HEIGHTS}:
        x,y,z,u,v,w=bounds(p.shape)
        o=doc.addObject('Part::Box','Envelope')
        o.Placement=App.Placement(V(x,y,z),App.Rotation())
        o.Length,o.Width,o.Height=u-x,v-y,w-z
        return o


def parameters(doc,sheet,objects):
    sheet.setColumnWidth('A',355)
    sheet.setColumnWidth('B',140)
    for j,(k,h,low) in enumerate(HEIGHTS,3):
        sheet.set('A'+str(j),f'{k} assembly height   /   {low:g}–{h:g} mm')
        sheet.set('B'+str(j),f'{h} mm')
    sheet.setStyle('A3:B6','bold','add')
    sheet.set('A7','Source pitch   /   both faces occupied')
    sheet.set('B7','86 mm')
    sheet.set('A8','Two PCB outlines only   /   layout pending')
    sheet.set('A9','Trial envelopes   /   launches stay fixed')
    doc.recompute()
    for j,(k,h,low) in enumerate(HEIGHTS,3):
        objects['Source1/'+k].setExpression('Height','Review.B'+str(j))


def probe_native(doc,objects):
    for j,(k,h,low) in enumerate(HEIGHTS,3):
        for value in (low,(low+h)/2,h):
            doc.Review.set('B'+str(j),f'{value} mm')
            doc.recompute()
            q=bounds(objects['Source1/'+k].Shape)
            assert abs(q[5]-q[2]-value)<1e-6


def main():
    if not __debug__:
        raise SystemExit('Use Python assertions')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['record','verify','export'],nargs='?',default='verify')
    args=parser.parse_args()
    record=args.action=='record'
    if record:
        subprocess.run([sys.executable,'-B',__file__,'export'],check=True)
    data=startup.base('Deployed')
    a,here=study(data)
    pieces=inspection(a)
    if args.action=='export':
        save(MODEL,pieces,group,{'Power and tap hardware'},(43,73,53),226,(30,62),
             parameters,primitive)
        return
    table('Reopen',REOPEN,readback(MODEL,pieces,group,probe_native),record)
    verify(a,here,data,pieces,record)
    print('Station • engineering HOLD',flush=True)


def service_checks(a,parts):
    """Screen opened center hatch including both installed neighbors."""
    import service
    nearby={}
    for i,p in parts.items():
        if p.unit in ('Source2','Harness2'):
            continue
        if p.unit.startswith(('Source','Head','Tail','Harness')):
            b=p.shape.BoundBox
            if b.YMin<12 and b.YMax>-200 and b.XMax>40 and b.XMin<225:
                nearby[i]=p.shape.translated(-X*86)
    assert {'Source1','Source3','Harness1','Harness3'}<={k.split('/')[0] for k in nearby}
    return service.screen({k:p.shape for k,p in a.parts.items()},
                          {k:{'deck':p.family,'item':p.part} for k,p in a.parts.items()},nearby)


def exchange(a,here,data,record):
    audit_rows=[audit(a.parts,a.active|set(here[1]),'Local source')]
    wires=[]
    extent=[]
    provisional=[]
    import station_checks
    for tag,parts,active,log in views(a,here,data):
        scene=Scene(parts)
        audit_rows.append(audit(parts,active,tag,True,scene))
        # #59 only, alternate independent head witness and DC protection
        # reserve. The contact requires a new pocket in the head insert.
        def spare(name,q,allowed):
            n,hits=station_checks.probe(scene,q)
            assert set(hits)==allowed,(tag,name,hits)
            provisional.append([tag,name,*bounds(q),n,' '.join(sorted(hits)),
                                round(sum(hits.values()),5)])
        if tag=='Deployed':
            spare('S98603 NO station-one flag',block(-10.8,72.6,28.5,0,78.6,35.5),{'Head/JB_Insert'})
            spare('Insulated strike',block(0,73.1,29,1,78.1,35),set())
            spare('Reject rear position',block(-10.8,87.4,29.3,0,93.4,36.3),
                  {'Head/JB_Insert','Head/Q91209'})
        dc=block(-195,89,68,-108,121,86)
        if tag=='Packed':
            dc=apply(dc,pose('Inverter',True).multiply(pose('Inverter',False).inverse()))
        spare('DC candidate volume',dc,set())
        wires.extend(log)
        grouped={}
        for k,p in parts.items():
            x=list(scene.bb[k])
            b=grouped.get(p.unit,x)
            grouped[p.unit]=[min(x[i],b[i]) if i<3 else max(x[i],b[i]) for i in range(6)]
        for u in sorted(grouped):
            b=grouped[u]
            extent.append([tag,u,*b,*[round(b[i+3]-b[i],5) for i in range(3)]])
        if tag=='Deployed':
            target=service_checks(a,parts)
            table('Service','ref stage '+COORD+' candidates collisions members',target,record)
    for s,t in zip(wires[:6],wires[6:],strict=True):
        assert s[1:3]==t[1:3] and abs(s[3]-t[3])<.001
        assert s[6]>26 and t[6]>26 and s[5]<500 and t[5]<500
    table('Extra','pose trial '+COORD+' candidates occupied mm3',provisional,record)
    table('Leads','pose unit pole free_mm inside_boot_mm to_contact_mm minimum_R_mm '
          'endX endY endZ',wires,record)
    table('Audit','pose occupied changed pairs common_tests hits',audit_rows,record)
    table('Units','pose unit '+COORD+' dx dy dz',extent,record)


def verify(a,here,data,pieces,record):
    import station_checks
    import station_loop
    import station_map
    scene=Scene(a.parts)
    table('Fit','member group title '+COORD+' solids mm3 stock',
          [[p.key,p.family,p.title,*scene.bb[p.key],len(p.shape.Solids),round(p.shape.Volume,5),p.part]
           for _,p in sorted(a.parts.items())],record)
    table('Changes','member purpose old_mm3 new_mm3',a.changed,record)
    station_map.coverage(a,record)
    station_map.dimensions(a,record)
    station_map.board_outlines(a,scene,record)
    station_checks.contacts(a,scene,record)
    station_checks.rejects(a,scene,record)
    station_checks.margin(a,scene,record)
    station_checks.timing(record)
    station_loop.audit(a,record)
    print('Reference, aperture, terminal and route checks complete',flush=True)
    station_checks.access(a,scene,record)
    print('Body, key and tool checks complete',flush=True)
    exchange(a,here,data,record)
    import station_art
    station_art.draw(a,scene,record)


if __name__=='__main__':
    main()
