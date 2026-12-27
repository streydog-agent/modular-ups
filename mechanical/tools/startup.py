"""Evaluate cold-start mechanics in complete, occupied FreeCAD assemblies."""
import argparse
import sys
import subprocess
from pathlib import Path
from zipfile import ZipFile

from assemble import D, App, Part, Piece, V, rows, write, positive, bounds, build, pose, apply, rgb, box
from loom import X, Y
from fusebay import pin
from coldparts import dock, start_switch, carrier, machine, BRICK, START, POSITIONS
import FreeCADGui as Gui

ROOT = D.parent
E = ROOT.parent/'electronics'
STATIONS = ('Source1','Source2','Source3')
MACHINED = ('Source1/MECH_Frame', 'Source1/MECH_Frame002',
            'Source1/MECH_Reserved003', 'Head/MECH_Frame006')
# Ports, pilot and adjacent latch are reference geometry only.
REFERENCE = ['Head/MECH_Frame004','Head/MECH_Dock004','Head/MECH_Dock008',
             'Source1/MECH_Dock009', 'Source1/MECH_Panel009',
             'Source1/MECH_Panel010', 'Source1/MECH_Panel011',
             'Source1/FS_Keeper0','Source1/FS_Flag0','Source1/MECH_Panel001']
REFERENCE += [unit+'/MECH_Connector'+(str(i).zfill(3) if i else '')
              for unit in ('Head','Source1') for i in range(6)]


def inserted():
    parts = {}
    def add(unit, family, key, label, shape, color):
        item = Piece(unit, family, 'CS_'+key, label, color, shape)
        assert item.uid not in parts and shape.isValid() and len(shape.Solids), key
        parts[item.uid] = item
    for group in (dock, start_switch, carrier):
        group(add)
    return parts


def base(name):
    """Read authoritative geometry, not meshes. Keep obsolete seats and plugs as obstructions."""
    meta = {r['unit']+'/'+r['key']:r for r in rows(D/(name+'.csv'))}
    parts = {}
    doc = App.openDocument(str(ROOT/(name+'.FCStd')))
    skip = {r['unit']+'/'+r['key'] for r in rows(D/'SharedOmissions.csv')}
    skip |= {k for k in meta if k.startswith('Head/I1_')}
    for obj in doc.Objects:
        if obj.TypeId != 'Part::Feature':
            continue
        for key, s in zip(obj.Members.split(), obj.Shape.childShapes(), strict=True):
            uid = obj.Unit+'/'+key
            r = meta.pop(uid)
            if uid in skip:
                skip.remove(uid)
                continue
            parts[uid] = Piece(obj.Unit, r['deck'], key, r['title'], r['rgb'], s, r['item'])
    assert not meta and not skip
    # Install the same 87 geometry gauges used by the existing shared study.
    for r in rows(D/'SharedFit.csv'):
        unit, key = r['gauge'].split('/')
        x,y,z,u,v,w = [float(r[k]) for k in 'x0 y0 z0 x1 y1 z1'.split()]
        if unit == 'Head':
            s = box(x,y,z,u-x,v-y,w-z)
            color = {'U':'039F94','L':'253A47','C':'DBB06F','R':'B4C9CB'}.get(key[0],'15576C')
        else:
            s = Part.makeCylinder(2, u-x, V(x,y+2,z+2), X)
            color = ('F09A40','12BCAD','5782F2','DD5073')[int(key[1])-3]
        pl = pose(unit, name=='Packed').multiply(pose(unit, True).inverse())
        p = Piece(unit, 'Shared rails', key, key+' / gauge', color, apply(s, pl))
        assert p.uid not in parts
        parts[p.uid] = p
    App.closeDocument(doc.Name)
    for u in STATIONS:
        assert all(u+'/DP2_'+name in parts for name in ('Power','Control'))
    assert 'Head/I1_Carrier' not in parts and 'Head/U91004' in parts
    return parts


def install(parts, cold, packed):
    # Reuse each station-local OCC object for all three copies. No special module.
    new = {}
    for key,p in cold.items():
        for unit in (STATIONS if p.unit == 'Source1' else ['Head']):
            q = p.placed(unit, pose(unit,packed))
            if (packed or unit != 'Source1') and unit in STATIONS:
                shift = {'CS_Button': -Y*.75, 'CS_Plunger': -X*1.5}
                if p.key in shift:
                    q.shape = q.shape.translated(shift[p.key])
                    q.title = q.title.replace('held', 'released')
            if key in MACHINED:
                assert q.uid in parts
            else:
                assert q.uid not in parts
            assert q.shape.isPartner(p.shape)
            new[q.uid] = q
            parts[q.uid] = q
    return new


def candidates(parts, fresh, packed):
    b = {r['unit']+'/'+r['key']:tuple(float(r[k]) for k in 'x0 y0 z0 x1 y1 z1'.split())
         for r in rows(D/('Packed.csv' if packed else 'Deployed.csv'))}
    b = {k:b[k] if k in b and k not in fresh else bounds(p.shape) for k,p in parts.items()}
    print('Bound',len(b),flush=True)
    fits, seat, hits, tested, distance = [], [], [], 0, 0
    fresh = {k:p for k,p in fresh.items() if p.key.startswith("CS_")}
    for k, p in fresh.items():
        a = b[k]
        near = []
        for other, t in b.items():
            if other == k:
                continue
            d = [max(a[j]-t[j+3],t[j]-a[j+3],0.) for j in (0,1,2)]
            if max(d) <= 4:
                near.append((sum(h*h for h in d)**.5, other))
        best = (4., 'outside 4 mm')
        for lower, other in sorted(near):
            if lower > best[0]+1e-6:
                break
            s = parts[other].shape
            if positive(a,b[other]):
                v = p.shape.common(s).Volume
                tested += 1
                if v>1e-5:
                    hits.append((k,other,round(v,5)))
            if lower <= best[0]+1e-6:
                gap = p.shape.distToShape(s)[0]
                distance += 1
                if gap < 1e-6:
                    seat.append([k,other])
                else:
                    best = min(best, (gap,other))
        fits.append([k, *a, round(best[0],6), best[1], 'HOLD'])
    print('Overlaps',hits,flush=True)
    assert not hits
    return sorted(fits), sorted(seat), [len(parts),len(fresh),len(fresh)*(len(parts)-1),tested,
                                         distance,len(hits),*build.outline(b.values())]


def access(cold, parts):
    """Failed physical contacts prevent a pass. A touch alone is not a rated contact."""
    tests = []
    def clearance(title, a, b, minimum=0., touch=False):
        gap = a.distToShape(b)[0]
        common = a.common(b).Volume
        assert gap >= minimum-1e-6 and common < 1e-5 and (not touch or gap<1e-6), (title,gap,common)
        tests.append([title, round(gap,6), round(common,6), 'HOLD'])
    for idx, unit in enumerate(STATIONS):
        for name in ('Contact1','Contact2','Dog'):
            a = parts[unit+'/CS_'+('Plunger' if name == 'Dog' else name)].shape
            if not idx:
                clearance(unit+' mates '+name,a,parts['Head/CS_'+name].shape,touch=True)
            else:
                prev = STATIONS[idx-1]
                # Include everything in preceding module, including its new mechanism.
                b = [p.shape for p in parts.values() if p.unit==prev and
                     p.shape.BoundBox.XMax>86*idx-6 and p.shape.BoundBox.YMin<40
                     and p.shape.BoundBox.ZMax>48 and p.shape.BoundBox.ZMin<75]
                clearance(unit+' remains open '+name,a,Part.makeCompound(b),1.)
    for i in POSITIONS:
        shell = parts['Source1/CS_Socket'].shape
        clearance('Shroud '+str(i)+' side play', parts['Head/CS_Nose'+str(i)].shape, shell, .50)
    # START pressed by a flat fingertip gauge. Include the head-side latch,
    # armed J101 boot, hatch and lamp strip. No live-service implication.
    x,z = START
    pressed = parts['Source1/CS_Button'].shape
    probe = pin(x,-75,z,7,75.5)
    corridor = box(x-8,-75,z-8,16,97,16)
    fixed = [p.shape for k,p in parts.items() if k!='Source1/CS_Button' and
             p.shape.BoundBox.intersect(corridor.BoundBox)]
    clearance('START 14 mm finger path', probe, Part.makeCompound(fixed), .35)
    clearance('START finger reaches face',probe,pressed,touch=True)
    clearance('START released',pressed.translated(-Y*.75),Part.makeCompound(fixed),.20)
    # Use the actual hatch hinge in the existing case. The station changes
    # are well above the full travel of this door.
    from service import moved
    additions = Part.makeCompound([p.shape for p in cold.values() if p.key.startswith('CS_')])
    doors = [p for p in parts.values() if p.unit=='Source1' and p.family=='Hatch']
    assert doors
    closest = min(additions.distToShape(Part.makeCompound([moved(p.key,p.shape,a)
                  for p in doors]))[0] for a in range(0,91,5))
    assert closest > 1
    tests.append(['Fuse cover sweep 0 to 90 by 5 degrees',round(closest,6),'', 'HOLD'])
    return tests


def transfer_devices(cold,head):
    """Check the historical eleven gauges and the live T4 power positions.

    The old Q91109 box is a geometric regression only. Q91209 had no
    corresponding gauge. Selection owns both real D2PAK reservations.
    """
    switching='BSC035N10NS5ATMA1'
    linear='IPB020N10N5LFATMA1'
    banks=(('911','ColdSwitch','C','/ColdSwitch/COLD_IN','/ColdSwitch/C_PRE','/START_N'),
           ('912','CarrierFeed','R','RUN_IN','R_PRE','/HEAD_RET_SHARED'))
    expected={}
    for bank,sheet,side,supply,pre,negative in banks:
        base='Q'+bank+'0'
        root='/'+sheet+'/'
        common=root if side=='C' else ''
        for n,source,gate,drain in (
            (1,common+side+'PLUS_SS','PG1',supply),
            (2,common+side+'PLUS_SS','PG2',pre),
            (3,common+side+'MINUS_SS','NG1',negative),
            (4,common+side+'MINUS_SS','NG2','/PRI_RET'),
            (6,'/VIN_PRI','_BYPASS',pre)):
            pins=' '.join([source]*3+[root+side+gate,drain])
            expected[base+str(n)]=(sheet,switching,'PG-TDSON-8',pins)
        gate,drain=('HOT_GATE','HOT_SENSE') if side=='C' else ('R_LIMIT','RUN_DS')
        expected[base+'9']=(sheet,linear,'D2PAK-3',' '.join([root+gate,root+drain,supply]))
    historical={k.split('CS_')[1] for k in cold if k.startswith('Head/CS_Q')}
    assert historical==set(expected)-{'Q91209'}
    def selected(r):
        return r.startswith(('Q9110','Q9120'))
    assert {k for k,v in head.items() if selected(k) or v in (switching,linear)}==set(expected)
    assert all(head[k]==v[1] for k,v in expected.items())
    items=[r for r in rows(E/'distribution/SharedHead/Parts.csv') if selected(r['Ref'])]
    assert len(items)==len(expected)
    assert all((r['Sheet'],r['Candidate_MPN'],r['Grade_or_task'])==expected[r['Ref']][:3]
               and r['Units_per_head']=='1' for r in items)
    current=[r for r in rows(E/'distribution/SharedHead/TransferPins.csv')
             if selected(r['Ref']) or r['MPN'] in (switching,linear)]
    assert len(current)==len(expected)
    assert {r['Ref']:(r['Sheet'],r['MPN'],r['Package'],r['Pin_order'])
            for r in current}==expected
    tap={r['Ref']:r for r in rows(E/'distribution/SharedStation/Parts.csv')}
    assert all(tap[k]['Candidate_MPN']==switching for k in ('Q9671','Q9672'))


def registration(cold):
    """Map U2501 pins and B-side tabs to the actual routed Carrier register."""
    pad = rows(E/'Carrier/Pads.csv')
    part = next(r for r in rows(E/'interfaces/Parts.csv') if r['Ref']=='U2501')
    assert part['MPN']==BRICK
    head = {r['Ref']:r['Candidate_MPN'] for r in rows(E/'distribution/SharedHead/Parts.csv')}
    assert head['U91001']==BRICK and head['C91001']=='EEU-FS1K181' and head['C91003']=='EEU-FS1E122'
    transfer_devices(cold,head)
    for ref,qty in [('C91001',4),('C91003',2)]:
        assert sum(head[ref] in p.title for p in cold.values())==qty
    step = Part.read(str(E/'Carrier/CQB100W8.step'))
    assert len(step.Solids)==9
    from coldparts import BODY
    x,y,z = BODY
    # KiCad's exchange file has +Y upwards, +Z out of carrier. In our
    # installed orientation these directions are -Z and -Y.
    step.rotate(V(), V(0,1,-1), 180)
    step.translate(V(x,y+12.7,z))
    body = [cold['Head/CS_'+k].shape for k in ('U91001','Base')]
    terminal = [cold['Head/CS_Pin'+str(n)].shape for n in range(1,9)]
    assembled = Part.makeCompound(body+terminal)
    assert abs(step.Volume-assembled.Volume)<1e-4
    for s in [body[0].fuse(body[1]).removeSplitter(), *terminal]:
        match, = [other for other in step.Solids if bounds(other) == bounds(s)]
        assert abs(match.common(s).Volume-s.Volume)<1e-4
    results = []
    for r in pad:
        ref, number = r['Ref'], r['Pin']
        if ref=='R2504':
            continue
        key = 'Pin'+number if ref=='U2501' else ref
        s = cold['Head/CS_'+key].shape
        a = bounds(s)
        xp = x+30-float(r['u_mm'])
        zp = z-21+float(r['v_mm'])
        assert abs((a[0]+a[3])/2-xp)<1.e-6 and abs((a[2]+a[5])/2-zp)<1.e-6
        gap = ''
        if ref=='U2501':
            gap = round((float(r['Drill_mm'])-(a[3]-a[0])-.1)/2,4)
            assert gap > 0
        results.append([ref, number, r['Net'], round(xp,5),round(zp,5),gap,'HOLD'])
    assert len(results)==13
    return results


def thermal(parts):
    # Normal-direction area by 0.03 mm interference into the actual neighbor.
    paths = []
    for first, second, scale in [('CS_Base','CS_Film',0.3), ('CS_Film','CS_Spreader',2.2),
                                 ('CS_Spreader','MECH_Frame004',8.0)]:
        a,b = [parts['Head/'+k].shape for k in (first,second)]
        assert a.distToShape(b)[0]<1e-6 and a.common(b).Volume<1e-5
        area = a.translated(-Y*.03).common(b).Volume/.03
        assert area > 1800
        paths.append([first,second,scale,round(area,4),'HOLD'])
    return paths


def save_native(target, items, *, kit=False):
    """Keep the inspection deck unfolded in the tree. Context can be toggled."""
    doc = App.newDocument(target.stem)
    doc.Label = 'Module 1 start   /   '+target.stem+'   /   HOLD'
    groups = {}
    if not kit:
        pose_cell = doc.addObject('Spreadsheet::Sheet','Review')
        pose_cell.set('A1','HOLD  /  inspection only')
        pose_cell.set('A2','Dock separation (0–35 mm)')
        pose_cell.set('B2','0 mm')
        pose_cell.set('A3','0 = seated, button held')
        pose_cell.set('A4','No motion qualification')
        pose_cell.setColumnWidth('A',240)
    visible = {'Starter','J9671','J91005','SYS12','Transfer','Reserve'}
    for (unit,group), deck in build.records(target.stem,items).items():
        if kit:
            group_name = unit
        else:
            group_name = unit+'   /   '+(group if group in visible else 'Housing and context')
        if group_name not in groups:
            g = groups[group_name] = doc.addObject('App::Part','Assembly')
            g.Label = group_name
            if not kit and unit=='Source1':
                g.setExpression('Placement.Base.x','Review.B2')
        for chosen in ([deck] if kit and group not in visible else [[p] for p in deck]):
            obj = doc.addObject('Part::Feature','Member')
            groups[group_name].addObject(obj)
            p = chosen[0]
            obj.Label = p.title if len(chosen)==1 else unit+'   /   '+group
            obj.Shape = p.shape if len(chosen)==1 else Part.makeCompound([q.shape for q in chosen])
            for prop, value in [('Unit',unit),('DeckName',group),('Status','HOLD'),
                                ('Members',' '.join(q.key for q in chosen))]:
                obj.addProperty('App::PropertyString',prop,'Inventory')
                setattr(obj,prop,value)
            obj.ViewObject.DisplayMode = 'Shaded'
            obj.ViewObject.LineWidth = 1
            if len(chosen)==1:
                obj.ViewObject.ShapeColor=rgb(p.color)
            else:
                obj.ViewObject.DiffuseColor=[rgb(q.color) for q in chosen for _ in q.shape.Faces]
            if kit and (unit in ('Lid','Clips') or group=='Reserved'):
                obj.Visibility=False
    for title,g in groups.items():
        if title.endswith('Housing and context'):
            g.Visibility=False
    doc.recompute()
    assert all('Invalid' not in o.State for o in doc.Objects)
    view = Gui.activeDocument().activeView()
    view.setCameraOrientation(App.Rotation(V(0,0,1),18).multiply(App.Rotation(V(1,0,0),62)))
    if not kit:
        rot=App.Rotation(V(0,0,1),22).multiply(App.Rotation(V(1,0,0),64))
        pos=V(-19,20,70)+rot.multVec(V(0,0,210))
        view.setCamera(f'OrthographicCamera {{ position {pos.x} {pos.y} {pos.z} '
                       f'orientation {rot.Axis.x} {rot.Axis.y} {rot.Axis.z} {rot.Angle} '
                       'focalDistance 210 height 123 }')
    else:
        view.fitAll()
    doc.saveAs(str(target))
    App.closeDocument(doc.Name)


def exchange(target, items):
    import Import
    doc = App.newDocument('Exchange')
    for p in items:
        obj=doc.addObject('Part::Feature','Member')
        obj.Label=p.uid
        obj.Shape=p.shape
    doc.recompute()
    Import.export(doc.Objects,str(target))
    App.closeDocument(doc.Name)


def readback(items):
    path=ROOT/'Startup.FCStd'
    with ZipFile(path) as z:
        assert z.testzip() is None
    doc=App.openDocument(str(path))
    doc.recompute()
    expected={p.uid:p for p in items}
    bodies=[]
    for o in doc.Objects:
        assert 'Invalid' not in o.State
        if o.TypeId!='Part::Feature':
            continue
        assert o.Status=='HOLD' and o.Shape.isValid()
        p=expected.pop(o.Unit+'/'+o.Members)
        assert p.title==o.Label and p.family==o.DeckName
        assert abs(p.shape.Volume-o.Shape.Volume)<.0001
        assert max(abs(x-y) for x,y in zip(bounds(p.shape),bounds(o.Shape)))<1e-5
        bodies.append(o.Shape)
    assert not expected
    for sep in (35,0):
        doc.Review.set('B2',str(sep)+' mm')
        doc.recompute()
        for obj in doc.Objects:
            if obj.TypeId=='App::Part':
                assert abs(obj.Placement.Base.x-(sep if obj.Label.startswith('Source1') else 0))<1e-6
    compound=Part.makeCompound(bodies)
    App.closeDocument(doc.Name)
    s=Part.read(str(ROOT/'Startup.step'))
    assert s.isValid() and len(s.Solids)==len(compound.Solids)
    assert abs(s.Volume-compound.Volume)<.01
    assert max(abs(a-b) for a,b in zip(bounds(s),bounds(compound)))<1e-4
    return [[len(items),len(compound.Solids),len(s.Solids),round(compound.Volume,4),round(s.Volume,4),
             *bounds(s),'HOLD']]


def draw(cold, folder):
    # Rigid transformations only, including the display of the two keyed faces.
    from dataclasses import replace
    layout=[]
    for p in cold.values():
        if not p.key.startswith('CS_'):
            continue
        m=V()
        shape = p.shape.copy()
        if p.unit=='Source1':
            m=V(16,-8,-4)
        elif p.family=='SYS12':
            if p.key in ('CS_Spreader','CS_Film'):
                m=V(-12,-17,-24)
            else:
                m=V(-12,-9,8)
        elif p.family=='Reserve':
            m=V(-12,4,20)
        elif p.family=='Transfer' and not p.key.startswith('CS_Flag'):
            shape.rotate(V(-40,36,63), V(0,0,1),180)
            m=V(62,7,44)
        layout.append(replace(p,shape=shape.translated(m)))
    build.mesh('Startup',layout,folder)


def run():
    if not __debug__:
        raise SystemExit('Assertions required')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['verify','record','view','export','Packed','Deployed'])
    parser.add_argument('scratch',type=Path)
    parser.add_argument('--kits',action='store_true',help='Save occupied inspection copies in scratch')
    args=parser.parse_args()
    temp=args.scratch
    temp.mkdir(parents=True,exist_ok=True)
    prefs=App.ParamGet('User parameter:BaseApp/Preferences/Document')
    prefs.SetBool('CreateBackupFiles',False)
    prefs.SetBool('SaveThumbnail',False)
    App.ParamGet('User parameter:BaseApp/Preferences/View').SetBool('AnimationEnabled',False)
    record=args.action=='record'
    def report(name, fields, data):
        out='Startup'+name+'.csv'
        write(temp/out,fields,data)
        path=D/out
        if record:
            path.write_bytes((temp/out).read_bytes())
        elif path.read_bytes() != (temp/out).read_bytes():
            raise SystemExit('Report differs: '+out)
    if record:
        # FreeCAD 1.0 GUI and headless OCC readers run separately to avoid
        # modal save prompts after exercising the inspection spreadsheet.
        subprocess.run([sys.executable,'-B',__file__,'export',str(temp)],check=True)
    cold=inserted()
    stock=base('Deployed')
    pockets=machine(stock)
    for k in MACHINED:
        cold[k]=stock[k]
    item=list(cold.values())+[stock[k] for k in REFERENCE]
    if args.action=='view' or record:
        draw(cold,temp)
    if args.action=='view':
        return
    if args.action in ('Packed','Deployed'):
        packed=args.action=='Packed'
        if packed:
            stock=base('Packed')
        install(stock,cold,packed)
        Gui.showMainWindow()
        Gui.getMainWindow().hide()
        save_native(temp/('Starter'+args.action+'.FCStd'),list(stock.values()),kit=True)
        return
    if args.action=='export':
        exchange(ROOT/'Startup.step',item)
        Gui.showMainWindow()
        Gui.getMainWindow().hide()
        save_native(ROOT/'Startup.FCStd',item)
        return
    report('Reopen','members native_solids STEP_solids native_mm3 STEP_mm3 x0 y0 z0 x1 y1 z1 status',readback(item))
    report('Pockets','unit key old_mm3 new_mm3 removed_mm3 status',pockets)
    report('Carrier','ref pin net x_mm z_mm hole_radial_room_max_pin_mm status',registration(cold))
    report('Thermal','from to thickness_mm contact_mm2 status',thermal(stock | cold))
    trace=[]
    for name in ('Deployed','Packed'):
        packed=name=='Packed'
        if packed:
            stock=base('Packed')
        fresh=install(stock,cold,packed)
        fits,seats,counts=candidates(stock,fresh,packed)
        trace.append([name,*counts,'HOLD'])
        if packed:
            assert counts[-3:]==[314,282,224]
        else:
            report('Fit','member x0 y0 z0 x1 y1 z1 gap_mm nearest_nonseat status',fits)
            report('Access','check nominal_gap_mm intersection_mm3 status',access(cold,stock))
    report('Audit','pose members new directed_pairs common_tests distances overlaps width depth height status',trace)
    if args.kits:
        # Bound the high-water mark for tessellation of the 10k-solid cases.
        for name in ('Packed','Deployed'):
            subprocess.run([sys.executable,'-B',__file__,name,str(temp)],check=True)
    print('Startup',trace,flush=True)


if __name__=='__main__':
    run()
