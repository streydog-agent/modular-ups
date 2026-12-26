"""Metrology of native KiCad 9 pad instances after a library transfer. Units mm."""
from collections import Counter, defaultdict
from itertools import combinations
from math import hypot, pi
from native import BOARDS, OUT, PCBA, PRETTY, SRC, k, table, write, read_gbr, stencil

FACES = [('F',k.F_Cu,k.F_Mask,k.F_Paste), ('B',k.B_Cu,k.B_Mask,k.B_Paste)]
EP = {('Power','U501'):'49', ('Control','U1802'):'33',
      ('Control','Q561'):'5', ('Control','Q562'):'5', ('Power','Q7801'):'5'}
N = 1000000


def mm(n):
    return round(n/N,6)


def geom(p):
    pos, size, dr = p.GetPosition(), p.GetSize(),p.GetDrillSize()
    ang = p.GetOrientationDegrees()%180
    assert ang in (0,90) and dr.x==dr.y
    x,y = (size.x,size.y) if not ang else (size.y,size.x)
    radius = p.GetRoundRectCornerRadius() if p.GetShape()==k.PAD_SHAPE_ROUNDRECT else 0
    layers = tuple(p.IsOnLayer(l) for l in (k.F_Cu,k.B_Cu,k.F_Mask,k.B_Mask,k.F_Paste,k.B_Paste))
    return p.GetNumber(),pos.x,pos.y,p.GetAttribute(),p.GetShape(),x,y,dr.x,radius,layers


def verify_geometry(plugin, lib, pcb, f, row):
    # Loading the unplaced .pretty record is essential. A DRC on cached graphics alone is insufficient.
    land = plugin.FootprintLoad(str(lib/PRETTY),row['land'])
    assert land and f.GetFPIDAsString().split(':')[1]==row['land']
    land.SetParent(pcb)
    land.SetPosition(f.GetPosition())
    if f.GetLayer()==k.B_Cu:
        land.Flip(land.GetPosition(),k.FLIP_DIRECTION_TOP_BOTTOM)
    land.SetOrientation(f.GetOrientation())
    assert sorted(map(geom,land.Pads()))==sorted(map(geom,f.Pads())),row['symbol']
    assert [m.m_Filename for m in land.Models()]==[m.m_Filename for m in f.Models()]
    assert land.IsDNP()==f.IsDNP()==(row['status']=='DNP')
    return land


def gap(a,b):
    # Exact signed gap for axis-aligned rounded rectangles. For overlap only the sign matters.
    x,y,w,h,r = a
    u,v,m,n,s = b
    dx,dy = abs(x-u)-(w+m)/2+r+s,abs(y-v)-(h+n)/2+r+s
    return hypot(max(dx,0),max(dy,0))+min(0,max(dx,dy))-r-s


def pieces(p,layer):
    _,x,y,_,shape,w,h,_,r,_ = geom(p)
    if shape in (k.PAD_SHAPE_OVAL,k.PAD_SHAPE_CIRCLE):
        r = min(w,h)/2
    elif shape == k.PAD_SHAPE_CUSTOM:
        # The two LFPAK drains are rectilinear. Recover horizontal strips from actual vertices.
        body = p.GetEffectivePolygon(layer)
        assert body.OutlineCount()==1 and body.HoleCount(0)==0
        poly = body.Outline(0)
        pts = [(poly.CPoint(i).x,poly.CPoint(i).y) for i in range(poly.PointCount())]
        ys = sorted({y for _,y in pts})
        boxes=[]
        for lo,hi in zip(ys,ys[1:]):
            xx = sorted(x for (x,y),(u,v) in zip(pts,pts[1:]+pts[:1]) if x==u and min(y,v)<=lo<max(y,v))
            a,b = xx
            boxes.append(((a+b)/2,(lo+hi)/2,b-a,hi-lo,0))
        assert sum(w*h for x,y,w,h,r in boxes)==body.Area()==40568000000000
        return boxes
    else:
        assert shape in (k.PAD_SHAPE_ROUNDRECT,k.PAD_SHAPE_RECT)
    return [(x,y,w,h,r)]


def union(pads,layer):
    result = k.SHAPE_POLY_SET()
    for p in pads:
        if p.IsOnLayer(layer):
            result.BooleanAdd(p.GetEffectivePolygon(layer))
    return result


def ep_record(pcb, f, key, result):
    num = EP[key]
    pads = [p for p in f.Pads() if p.GetNumber() in ('',num)]
    side,cu,mask,paste = next(a for a in FACES if a[1]==f.GetLayer())
    copper,opening,ink = [union(pads,i) for i in (cu,mask,paste)]
    area = lambda poly: round(poly.Area()/1e12,6)
    exposed = k.SHAPE_POLY_SET()
    exposed.BooleanIntersection(copper,opening)
    # Translate the entire stencil together, and test against a fixed exposed land.
    def overprint(dx,dy):
        shift = k.SHAPE_POLY_SET(ink)
        shift.Move(k.VECTOR2I(dx,dy))
        shift.BooleanSubtract(exposed)
        return area(shift)
    nominal = overprint(0,0)
    trial,x,y = max((overprint(i,j),i,j) for i in (-50000,0,50000) for j in (-50000,0,50000))
    net, = {p.GetNetname() for p in pads if p.GetNumber()}
    result.append([*key,num,net,side,sum(p.IsOnLayer(paste) for p in pads),area(copper),area(exposed),
                   area(ink),round(100*area(ink)/area(exposed),3),nominal,trial,mm(x),mm(y),'HOLD'])


def holes(out,b,drills,foils):
    # Distinct tool passes. Count neighbors only if their physical layer spans intersect.
    groups = defaultdict(list)
    nc = Counter()
    for idx,(left,right,dia,od,kind,x,y,net) in enumerate(drills):
        group=(left,right,dia,od,kind)
        key = f'{"NonPlated" if kind=="NPTH" else "Plated"},{left},{right},'+(
            'Blind' if left!=1 or right!=len(foils) else ('NPTH' if kind=='NPTH' else 'PTH'))
        nc[key,mm(dia)]+=1
        near = min(hypot(x-u,y-v)-(dia+d)/2
                   for j,(a,z,d,_,_,u,v,_) in enumerate(drills) if j!=idx and left<=z and right>=a)
        groups[group].append((near,x,y,net))
    assert nc=={(r['span'],float(r['tool_mm'])):int(r['count']) for r in table(OUT/b/'Drill.csv')}
    for (first,last,d,od,kind),entries in sorted(groups.items()):
        web,x,y,net=min(entries)
        t=float(foils[last-1]['end_mm'])-float(foils[first-1]['start_mm'])
        ring=(od-d)/2
        annuli = [mm(ring),mm(ring-100000),mm(ring-125000)] if kind!='NPTH' else ['']*3
        out['Drill'].append([b,kind,first,last,len(entries),mm(d),mm(od),*annuli,round(t,4),
                             round(t*N/d,4),mm(web),mm(x),mm(y),net,'HOLD'])


def barrel(out,vias):
    rows=table(SRC/'source-integration/Sharing.csv')
    for r in rows:
        if float(r['grid_mm']) not in (.08,.10): continue
        x,y = float(r['u_mm']),float(r['v_mm'])
        drill = vias[r['net'],x,y]
        assert drill in (.30,.40)
        wall = float(r['plating_mm'])
        # Annulus of copper around a finished drill. Uniform wall, no contact/cap credit.
        area=pi*wall*(drill+wall)
        resistance = 1.724e-8*(1+.00393*80)*.00124/(area*1e-6)
        cold,peak = float(r['at6p024_A']),float(r['at27_A'])
        out['Barrel'].append([r['grid_mm'],r['omitted_each_trio'],r['net'],x,y,drill,wall,round(area,6),
                              cold,peak,round(peak/area,2),round(1e3*resistance,5),
                              round(cold**2*resistance*1e3,4),round(peak**2*resistance*1e3,4),'HOLD'])


def screen(out,b,side,windows,pastes,vias,inventory,devices):
    if not windows:
        assert not pastes
        return
    def closest(parts):
        return min((gap(piece,other),ref,pin,r,p)
                   for i,(ref,pin,piece) in enumerate(parts)
                   for r,p,other in parts[i+1:] if (r,p)!=(ref,pin))
    web,ref,pin,r,p = closest(windows)
    thinnest = min(pastes,default=None)
    out['Mask'].append([b,side,ref+'.'+pin,r+'.'+p,mm(web),mm(web-100000),len(pastes),
                        *([thinnest[1],thinnest[2],round(thinnest[0],4)] if thinnest else ['']*3),'HOLD'])
    for ref,pin,piece in windows:
        row=devices[b,ref]
        if row['status']!='LAND' or not pin:
            continue
        x,y,w,h,rad=piece
        clear,peer = min((gap((x,y,0,0,0),other),r+'.'+p)
                         for r,p,other in windows if (r,p)!=(ref,pin))
        out['Access'].append([b,side,ref,pin,mm(x),mm(y),mm(w),mm(h),peer,mm(clear),mm(clear-1000000),'HOLD'])
    for lo,hi,d,od,_,x,y,net in vias:
        if (side=='F' and lo!=1) or (side=='B' and hi!=BOARDS[b][6]): continue
        dist,ref,pin=min((gap((x,y,d,d,d/2),box),ref,pin) for ref,pin,box in windows)
        if dist<=125000:
            out['Wick'].append([b,side,lo,hi,net,mm(x),mm(y),ref,pin,mm(dist),mm(dist-125000),
                                'NOMINAL' if dist<=0 else 'TRIAL','HOLD'])
            if dist<=0: inventory[ref]+=1


def physical(lib,temp,b,devices,after,out):
    rev,_,x0,y0,w,h,count,omissions=BOARDS[b]
    pcb=k.LoadBoard(str(temp/b/(b+'.kicad_pcb')))
    plugin=k.GetPluginForPath(str(lib/PRETTY))
    foils=[r for r in table(PCBA/'Stack.csv') if r['board']==b and r['kind']=='copper']
    assert len(foils)==count==pcb.GetCopperLayerCount()
    barrier(out,b,pcb)
    traces(out,b,pcb,foils)
    layers = [pcb.GetLayerID(r['layer']) for r in foils]
    data={(r,p):(net,func,ty) for r,p,net,func,ty in after[1]}
    pads=Counter()
    for row in table(OUT/b/'Pads.csv'):
        pads[row['ref'],row['pin'],row['net'],float(row['u_mm']),float(row['v_mm']),
             float(row['dx_mm']),float(row['dy_mm']),float(row['hole_mm'])]+=1
    vias,drills=[],[]
    for t in pcb.GetTracks():
        if isinstance(t,k.PCB_VIA):
            lo,hi=[layers.index(n)+1 for n in (t.TopLayer(),t.BottomLayer())]
            x,y=t.GetPosition().x-x0*N,t.GetPosition().y-y0*N
            vias.append((lo,hi,t.GetDrillValue(),t.GetWidth(t.TopLayer()),'VIA',x,y,t.GetNetname().lstrip('/')))
    if b=='Power': barrel(out,{(net,mm(x),mm(y)):mm(d) for lo,hi,d,_,_,x,y,net in vias})
    seen=set()
    expected,mask_flashes=Counter(),Counter()
    windows,pastes=defaultdict(list),defaultdict(list)
    for f in sorted(pcb.GetFootprints(),key=lambda f:f.GetReference()):
        ref=f.GetReference()
        row=devices[b,ref]
        library_fp=verify_geometry(plugin,lib,pcb,f,row)
        if (b,ref) in EP: ep_record(pcb,f,(b,ref),out['Thermal'])
        if ref in omissions:
            assert not any(p.IsOnLayer(layer) for p in f.Pads() for layer in (k.F_Paste,k.B_Paste))
        for p in sorted(f.Pads(),key=geom):
            pin,x,y,attr,shape,dx,dy,d,rad,ls=geom(p)
            u,v=x-x0*N,y-y0*N
            if pin:
                net,func,ty=data[ref,pin]
                assert p.GetNetname()==net
                seen.add((ref,pin))
            else:
                net,func,ty='','',''
            if pin or d:
                pads[ref,pin,net,mm(u),mm(v),mm(dx),mm(dy),mm(d)]-=1
            if d: drills.append((1,count,d,min(dx,dy),'NPTH' if attr==k.PAD_ATTRIB_NPTH else 'PTH',u,v,net))
            layers_used=' '.join(layer for layer,on in zip('F.Cu B.Cu F.Mask B.Mask F.Paste B.Paste'.split(),ls) if on)
            out['Pads'].append([b,ref,pin,net,func,ty,mm(u),mm(v),mm(w*N-u),mm(dx),mm(dy),mm(d),layers_used,
                                ('circle','rect','oval','trapezoid','roundrect','chamfer','custom')[shape],
                                mm(rad),'HOLD'])
            for side,cu,mask,paste in FACES:
                if p.IsOnLayer(mask):
                    assert p.GetSolderMaskExpansion(mask)==0
                    mask_flashes[side,ref,x,y]+=1
                    label=EP.get((b,ref),pin) if not pin else pin
                    for xx,yy,sx,sy,rr in pieces(p,mask):
                        windows[side].append((ref,label,(xx-x0*N,yy-y0*N,sx,sy,rr)))
                if p.IsOnLayer(paste):
                    assert p.GetSolderPasteMargin(paste).x==p.GetSolderPasteMargin(paste).y==0
                    assert row['operation']=='SMT' and shape in (k.PAD_SHAPE_ROUNDRECT,k.PAD_SHAPE_RECT)
                    expected[side,ref,x,y,dx,dy]+=1
                    area=dx*dy-(4-pi)*rad**2
                    perimeter=2*(dx+dy)-(8-2*pi)*rad
                    pastes[side].append((area/(perimeter*125000),ref,pin))
    assert seen==data.keys() and not any(pads.values())
    holes(out,b,drills+vias,foils)
    inventory=Counter()
    for side,_,_,_ in FACES:
        for layer,kind in [('Paste','Paste'),('Mask','Soldermask')]:
            path=OUT/b/'cam'/(b+'-'+side+'_'+layer+'.gbr')
            flashes,_=read_gbr(path,kind+(','+'Top' if side=='F' else ',Bot'),b)
            for flash in flashes:
                if layer=='Paste':
                    expected[(side,*stencil(flash))]-=1
                elif flash[0]:
                    mask_flashes[side,flash[0],flash[3],flash[4]]-=1
        screen(out,b,side,windows[side],pastes[side],vias,inventory,devices)
    assert not any(expected.values()) and not any(mask_flashes.values())
    assert inventory=={'Power':{'U501':16,'J7822':1},'Control':{'U1802':4}}.get(b,{}),(b,inventory)
    out['Regression'].append([b,rev,len(after[0]),len(seen),len(drills)+len(vias),sum(map(len,pastes.values())),
                              len(omissions),0,0,0,0,'HOLD'])
    return {(b,r,p):net.lstrip('/') for (r,p),(net,_,_) in data.items()}


HEADERS={
 'Pads':'board ref pin net function type u v rear_u dx dy drill outer_layers shape radius release',
 'Barrel':'grid_mm omitted_each_trio net u v hole wall area_mm2 A_6p024 A_27 peak_A_mm2 mOhm mW_6p024 mW_27 release',
 'Wick':'board face start end via_net u v nearest_ref pin hole_to_mask_mm residual_mm case release',
 'Drill':'board kind start end hits hole min_land nominal_ring ring_after_drill ring_after_etch depth aspect min_web u v net release',
 'Access':'board face ref pin u v dx dy nearest_mask center_to_other_mm margin_R1mm release',
 'Mask':'board face first second gap_mm web_after_50um_each paste_count min_AR_ref pin AR_at_125um release',
 'Thermal':'board ref pin net face windows copper_mm2 exposed_mm2 paste_mm2 paste_pct_exposed outside_mm2 max_outside_mm2 trial_dx trial_dy release',
 'Regression':'board revision sites unique_pins drills paste_flashes open_sites ERC DRC parity unconnected release',
}


def barrier(out,b,pcb):
    # Compare opposing pin rows, including no-connect lands on corresponding sides.
    # A board may have other conductors much closer than the package rows.
    boundaries={
      'Control': [('U707',4,4,5,'PGND','AUX_R'),('U1801',8,2,9,'PGND','CLK_R_ISO')],
      'ClockHead': [('U3801',8,2,9,'HEAD_RET','CLK_R_ISO')],
      'Supervisor': [('U2101',8,2,9,'HEAD_RET','BUS_RET'),('U2102',4,4,5,'BUS_RET','HEAD_RET'),
                     ('U2201',8,2,9,'HEAD_RET','AUX_R'),('U2607',8,2,9,'HEAD_RET','RUN_R_A'),
                     ('U2608',8,2,9,'HEAD_RET','RUN_R_B')],
      'Carrier': [('U2501',3,3,4,'BUS_RET','AUX_R')],
    }
    for ref,split,first,last,primary,secondary in boundaries.get(b,[]):
        f=pcb.FindFootprintByReference(ref)
        allpads={int(p.GetNumber()):p for p in f.Pads()}
        assert allpads[first].GetNetname().lstrip('/')==primary
        assert allpads[last].GetNetname().lstrip('/')==secondary
        values={n:pieces(p,k.F_Mask)[0] for n,p in allpads.items()}
        dist,i,j=min((gap(p,q),i,j) for i,p in values.items() for j,q in values.items() if i<=split<j)
        assert dist>0
        out['Barrier'].append([b,ref,first,primary,last,secondary,i,j,mm(dist),mm(dist-100000),'HOLD'])


def traces(out,b,pcb,foils):
    widths=defaultdict(list)
    for t in pcb.GetTracks():
        if t.GetClass()=='PCB_VIA': continue
        assert t.GetClass()=='PCB_TRACK'
        widths[t.GetLayerName()].append((mm(t.GetWidth()),mm(t.GetLength()),t.GetNetname()))
    for foil in foils:
        layer=foil['layer']
        tracks=widths[layer]
        cu_um=round(float(foil['thick_mm'])*1000)
        if tracks:
            lo,_,net=min(tracks)
            count=sum(t[0]==lo for t in tracks)
            detail=[lo,net,count,round(sum(t[1] for t in tracks if t[0]==lo),4),
                    round(lo-.05,4),round((lo-.05)*cu_um/1000,6)]
        else:
            detail=['']*6
        out['Foil'].append([b,layer,cu_um,foil['basis'],len(tracks),*detail,'HOLD'])


HEADERS.update({
 'Barrier':'board ref row1_return net1 row2_return net2 near1 near2 mask_gap_mm after_50um_each release',
 'Foil':'board layer um basis tracks min_mm example_net count_at_min length_at_min_mm trial_width_mm trial_area_mm2 release',
})
