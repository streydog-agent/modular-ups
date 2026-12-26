#!/usr/bin/python3
"""Compare exported, native and scheduled geometry. Emit review tables and atlas scene data."""
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
import pcbnew as k

from boards import (ATLAS, BOM, BOARDS, HERE, OUT, PLACEMENT, ROOT, SRC,
                    copper, digest, populations, table, write)
from cam import equal, read_cam, stencil


def mm(n):
    return round(n/1e6,6)


def point(p,x0,y0):
    return round(mm(p.x)-x0,6), round(mm(p.y)-y0,6)


def check_placements(items,rows):
    equal('fitted positions', [r['Ref'] for r in rows], [ref for ref,g in items.items() if g['status']=='FIT'])
    for r in rows:
        g = items[r['Ref']]
        expected = (g['u'],g['v'],g['rot'],g['side'],g['fp'].split(':')[1],g['value'])
        measured = (round(float(r['PosX'])-g['x0'],6),round(-float(r['PosY'])-g['y0'],6),
                    float(r['Rot']),r['Side'],r['Package'],r['Val'])
        if expected!=measured:
            raise ValueError(f"placement {r['Ref']} {expected} versus {measured}")


def audit(n,population,emit=False,base=OUT):
    rev,directory,x0,y0,w,h,count,omissions = BOARDS[n]
    project = SRC/directory
    pcb = project/(n+'.kicad_pcb')
    board = k.LoadBoard(str(pcb))
    assert board.GetCopperLayerCount()==count
    out = base/n
    cam = out/'cam'
    plots,hits,index = read_cam(cam,n)
    xml = ET.parse(out/'Circuit.xml')
    for lib in xml.findall('libraries/library'):
        assert (ROOT/lib.findtext('uri')).is_file()
    comps = {c.get('ref'):c for c in xml.findall('components/comp')}
    fp = {f.GetReference():f for f in board.GetFootprints()}
    assert len(board.GetFootprints())==len(xml.findall('components/comp'))==len(fp)
    assert set(fp)==set(comps)==set(population)
    assert {r for r,f in fp.items() if f.IsDNP()}==omissions
    assert {r for r,c in comps.items() if c.find('property[@name="dnp"]') is not None}==omissions
    erc = json.loads((out/'ERC.json').read_text())
    drc = json.loads((out/'DRC.json').read_text())
    assert not any(s['violations'] for s in erc['sheets'])
    assert not any(drc[a] for a in ['schematic_parity','unconnected_items','violations'])
    config = json.loads(pcb.with_suffix('.kicad_pro').read_text())['board']['design_settings']
    assert not config['drc_exclusions']
    copper_order = copper(n)
    expected_drill, pads, placements = [], [], []
    cu,mask,paste = [defaultdict(list) for _ in range(3)]
    xml_pins = [(node.get('ref'),node.get('pin'),net.get('name'))
                for net in xml.findall('nets/net') for node in net.findall('node')]
    items,xy,opencu = {},set(),[]
    groups = []
    for ref,row in population.items():
        f = fp[ref]
        c = comps[ref]
        fid = f.GetFPIDAsString()
        if n=='Carrier':
            row[3:5] = [f.GetValue(),fid]
            if ref=='U2501':
                assert row[6]==f.GetValue()
        assert row[3]==c.findtext('value')==f.GetValue() and row[4]==fid==c.findtext('footprint')
        lib,part = fid.split(':')
        path = Path(lib+'.pretty')/(part+'.kicad_mod')
        assert (project/path).is_file() or (HERE/'KiCad/footprints'/path).is_file()
        side = 'top' if f.GetLayer()==k.F_Cu else 'bottom'
        u,v = point(f.GetPosition(),x0,y0)
        status = row[5]
        operation = {'LAND':'INTEGRAL','DNP':'OPEN'}.get(status,'')
        if not operation:
            operation = 'HAND' if any(p.GetDrillSize().x for p in f.Pads()) else 'SMT'
        entry = items[ref] = dict(value=f.GetValue(),fp=fid,mpn=row[6],role=row[-1],status=status,op=operation,
                                 u=u,v=v,rot=f.GetOrientationDegrees(),side=side,pads=[],x0=x0,y0=y0)
        first = []
        for p in f.Pads():
            pin,net = p.GetNumber(),p.GetNetname()
            x,y = p.GetPosition().x,p.GetPosition().y
            a,b = point(p.GetPosition(),x0,y0)
            if pin:
                xy.add((ref,pin,net))
            if pin=='1':
                first.append((a,b))
            assert p.GetOrientationDegrees()%90==0
            dx,dy = p.GetSize().x,p.GetSize().y
            if int(p.GetOrientationDegrees())%180:
                dx,dy = dy,dx
            drill = p.GetDrillSize().x
            if drill:
                assert drill==p.GetDrillSize().y
                func = f'NonPlated,1,{count},NPTH' if p.GetAttribute()==k.PAD_ATTRIB_NPTH else f'Plated,1,{count},PTH'
                expected_drill.append((func,round(drill/1000),x,y))
            radius = 0
            if p.GetShape()==k.PAD_SHAPE_ROUNDRECT:
                radius = p.GetRoundRectCornerRadius()
            elif p.GetShape() in (k.PAD_SHAPE_CIRCLE,k.PAD_SHAPE_OVAL):
                radius = min(dx,dy)/2
            faces = ''
            for face,ly,lm,lp in [('F',k.F_Cu,k.F_Mask,k.F_Paste),('B',k.B_Cu,k.B_Mask,k.B_Paste)]:
                if p.IsOnLayer(ly):
                    faces+=face
                    if pin:
                        cu[face].append((ref,pin,net,x,y))
                if p.IsOnLayer(lm):
                    mask[face].append((ref,x,y))
                if p.IsOnLayer(lp):
                    assert operation in ['SMT','OPEN']
                    margin = p.GetSolderPasteMargin(lp)
                    paste[face].append((ref,x,y,dx+2*margin.x,dy+2*margin.y))
            if pin or drill:
                entry['pads'].append([pin,net,a,b,mm(dx),mm(dy),mm(radius),mm(drill),faces,p.GetPinFunction()])
                pads.append((ref,pin,net,p.GetPinFunction(),faces,a,b,mm(dx),mm(dy),mm(drill),mm(x),-mm(y),'HOLD'))
            if status=='DNP':
                assert pin in ('1','2') and faces
                opencu.append((n,ref,pin,net,faces,a,b,int(p.IsOnLayer(k.F_Paste) or p.IsOnLayer(k.B_Paste)),0,'HOLD'))
        assert len(first)<=1
        groups.append([*row,side,u,v,entry['rot'],*(first[0] if first else ('','')),operation])
    equal('numbered pads',xml_pins,xy)
    assert all(len({net for _,r,_,net,*_ in opencu if r==ref})==2 for ref in omissions)
    assert len(opencu)==len(omissions)*2
    for face in 'FB':
        equal(n+' '+face+' copper pads',[(r,p,net,x,y) for r,p,net,x,y,_ in plots[face+'.Cu'] if p],cu[face])
        equal(n+' '+face+' mask',[(r,x,y) for r,_,_,x,y,_ in plots[face+'.Mask'] if r],mask[face])
        equal(n+' '+face+' paste',[stencil(f) for f in plots[face+'.Paste']],
              [a for a in paste[face] if a[0] not in omissions])
    assert {r for face in 'FB' for r,*_ in paste[face] if r not in omissions}=={r for r,v in items.items() if v['op']=='SMT'}
    tracks, vias, zones = [], [], []
    for t in board.GetTracks():
        net = t.GetNetname()
        if isinstance(t,k.PCB_VIA):
            first, last = [copper_order.index(board.GetLayerName(layer))+1 for layer in (t.TopLayer(),t.BottomLayer())]
            kind = 'PTH' if (first,last)==(1,count) else 'Blind'
            p = t.GetPosition()
            expected_drill.append((f'Plated,{first},{last},{kind}',round(t.GetDrillValue()/1000),p.x,p.y))
            vias.append([net,*point(p,x0,y0),mm(t.GetWidth(t.TopLayer())),mm(t.GetDrillValue()),first,last])
        else:
            assert t.GetClass()=='PCB_TRACK'
            tracks.append([net,t.GetLayerName(),*point(t.GetStart(),x0,y0),*point(t.GetEnd(),x0,y0),mm(t.GetWidth())])
    outstanding = Counter(hits)
    for func,d,x,y in expected_drill:
        # Decimal NC rounds to one micrometre. Either neighbour can result at exact ties.
        choices = [(func,d,i,j) for i in {x//1000,x//1000+1} for j in {y//1000,y//1000+1}
                   if abs(x-i*1000)<=500 and abs(y-j*1000)<=500 and outstanding[func,d,i,j]>0]
        assert len(choices)==1,(n,func,d,x,y,choices)
        outstanding[choices[0]]-=1
    assert not +outstanding
    for z in board.Zones():
        for layer in copper_order:
            idx = board.GetLayerID(layer)
            if not z.IsOnLayer(idx) or not z.HasFilledPolysForLayer(idx):
                continue
            q = z.GetFilledPolysList(idx)
            for i in range(q.OutlineCount()):
                paths = [q.Outline(i)]+[q.Hole(i,j) for j in range(q.HoleCount(i))]
                zones.append([z.GetNetname(),layer,[[point(poly.CPoint(i),x0,y0) for i in range(poly.PointCount())] for poly in paths]])
    for which in ['top','bottom']:
        if emit and (out/'tmp.csv').exists():
            positions = [list(r.values()) for r in table(out/'tmp.csv') if r['Side']==which and items[r['Ref']]['status']=='FIT']
            write(out/(which+'.csv'),PLACEMENT,positions)
        rows = table(out/(which+'.csv'))
        assert all(r['Side']==which for r in rows)
        placements.extend(rows)
    check_placements(items,placements)
    summary = [n,rev,w,h,count,len(items),len(xy),len({net for _,_,net in xy}),len(vias),len(hits),
               sum(1 for g in items.values() if g['op']=='SMT'),len(placements),len(omissions),
               sum(len(paste[s]) for s in 'FB'),sum(len(plots[s+'.Paste']) for s in 'FB'),0,0,0,0,'HOLD']
    if emit:
        write(out/'Assembly.csv', BOM+' role side u_mm v_mm rotation pad1_u_mm pad1_v_mm operation',groups)
        write(out/'Pads.csv','ref pin net function copper_face u_mm v_mm dx_mm dy_mm hole_mm PosX PosY release',pads)
        write(out/'Plots.csv','file X2_function flashes segments drill_hits release',index)
        tools = Counter((f,d) for f,d,x,y in hits)
        write(out/'Drill.csv','span tool_mm count release',[(f,d/1000,ct,'HOLD') for (f,d),ct in sorted(tools.items())])
        write(out/'Rules.csv','setting value release',[(key,v,'HOLD') for key,v in sorted(config['rules'].items())])
    else:
        equal('BOM', [tuple(r.values()) for r in table(out/'Assembly.csv')], [tuple(map(str,g)) for g in groups])
    print(*summary,flush=True)
    return dict(name=n,rev=rev,width=w,height=h,qty=3 if rev=='R1' else 1,items=items,tracks=tracks,zones=zones,
                layers=copper_order,vias=vias),summary,opencu


def generate():
    allrows,configs,opens,scenes = [],[],[],{}
    for n,population in populations():
        scenes[n],summary,opencu = audit(n,population,True)
        configs.append(summary)
        opens+=opencu
        allrows.extend([g[:-1] for g in population.values()])
    write(HERE/'Procurement.csv',BOM,allrows)
    write(HERE/'OpenLinks.csv','board ref pad net face u_mm v_mm raw_paste held_paste release',opens)
    write(HERE/'Inventory.csv','board rev width_mm height_mm layers footprints pins nets vias drill_hits smt fitted omitted '
                               'raw_paste held_paste ERC DRC unconnected parity release',configs)
    return scenes


if __name__=='__main__':
    generate()
