"""Version R1. Audit the actual generated jobs, stack and drill spans. Does not retain drill output."""
from pathlib import Path
import csv,math,re,json,os,hashlib,tempfile,subprocess,shutil,collections
import pcbnew as k
D=Path(__file__).resolve().parent
R=D.parents[1]
S=R/'consolidation/source-integration'
K=Path(os.environ.get('KICAD_DATA','/usr/share/kicad'))
def table(fn):
    with open(fn) as f:return list(csv.DictReader(f))
def emit(file,cols,data):
    with (D/(file+'.csv')).open('w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(cols.split());w.writerows(data)
def sign(p):
    name=str(p.relative_to(R)) if p.is_relative_to(R) else 'KiCad9/'+str(p.relative_to(K))
    return name,hashlib.sha256(p.read_bytes()).hexdigest(),'PENDING','HOLD'
pins={(p['reference'],p['pin']):p for p in table(S/'Pins.csv')}
# Independent second-source comparison by pad number. No vendor sign-off is implied.
symbols=[]
files={S/p for p in ['Pins.csv','U701.csv','Population.csv','ControlRoutes.txt']}
for lib,part,rs in [('MCU_ST_STM32G4','STM32G474R_B-C-E_Tx','U701'),('74xGxx','74LVC1G123','U604 U605'),
                     ('Driver_FET','UCC27511ADBV','U7821'),('Reference_Voltage','REF35102QDBVR','U7802 U7812'),
                     ('Regulator_Switching','AP63200WU','U702 U703')]:
    p=K/'symbols'/(lib+'.kicad_sym');files.add(p)
    rec=p.read_text().split('(symbol "'+part+'"')[1].split('\n\t(symbol "')[0]
    raw={n:v for v,n in re.findall(r'\(name "([^"]+)"[^"]*?\(number "(\d+)"',rec)}
    for ref in rs.split():
        assert set(raw)=={i for r,i in pins if r==ref}
        for pin in sorted(raw,key=int):
            name=raw[pin];now=pins[ref,pin]['role']
            ratio={'~{CLR}':'CLR_N','~{A}':'A','Cext':'CEXT','RCext':'REXT','PG10':'NRST','PB8':'PB8_BOOT0','V_{DD}':'VDD'}
            assert ratio.get(name,name)==now,(part,pin,name,now)
            symbols.append((ref,lib,part,pin,name,now,pins[ref,pin]['net'],'alternate function' if name in ('PB8','PG10') else 'mapped','HOLD'))
emit('Stock','ref library source pin stock_name board_name net comparison release',symbols)
def bb(obj):
    b=obj.GetBoundingBox()
    return tuple(k.ToMM(i) for i in [b.GetLeft(),b.GetTop(),b.GetRight(),b.GetBottom()])
def gap(a,b):
    return math.hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0))
def apart(net,span,box,hom,src):
    return net,span,box,hom,src
stack=[];checks=[];drills=[];mask=[];near=[];isolated=[];via_defs=[];rules=[];counts=[]
for board in ('Power','Control'):
    path=S/board;local=path/(board+'.kicad_pcb');b=k.LoadBoard(str(local))
    for pat in ('*.kicad_*','*lib-table'):files.update(path.glob(pat))
    config=json.loads(local.with_suffix('.kicad_pro').read_text())['board']['design_settings']
    assert not config['drc_exclusions']
    for key,val in sorted(config['rules'].items()):rules.append((board,key,val,'HOLD'))
    layers=[k.F_Cu,k.In1_Cu,k.In2_Cu]+([k.In3_Cu,k.In4_Cu] if board=='Control' else [])+[k.B_Cu]
    txt=local.read_text();section=txt.split('(stackup')[1].split('(pad_to_mask')[0]
    assert '(pad_to_mask_clearance 0)' in txt and '(tenting front back)' in txt
    h=0;cu={}
    for m in re.finditer(r'\(layer "([^"]+)"\s+\(type "([^"]+)"\)\s+\(thickness ([.\d]+)\)',section):
        layer,kind,d=m.groups();end=round(h+float(d),5)
        stack.append((board,layer,kind,h,end,d,'HOLD'))
        if kind=='copper':cu[layer]=(h,end)
        h=end
    assert h==1.6 and len(cu)==len(layers),(board,cu,h)
    vias=[];objects=[];pads={k.F_Cu:[],k.B_Cu:[]};hits=collections.Counter()
    def add(name,n,span,bounds,tag):objects.append((name,n,span,bounds,tag))
    for f in b.GetFootprints():
        fp,part=f.GetFPIDAsString().split(':')
        file=Path(fp+'.pretty')/(part+'.kicad_mod')
        files.add(path/file if (path/file).is_file() else K/'footprints'/file)
        for p in f.Pads():
            ref=f.GetReference()+'.'+p.GetNumber()
            layers_here=[l for l in layers if p.IsOnLayer(l)]
            if layers_here:add(ref,p.GetNetname(),layers_here,bb(p),'pad')
            for side,ms,ps in [(k.F_Cu,k.F_Mask,k.F_Paste),(k.B_Cu,k.B_Mask,k.B_Paste)]:
                if not p.IsOnLayer(ms):continue
                opening=k.ToMM(p.GetSolderMaskExpansion(ms))
                paste=' '.join(map(str,k.ToMM(p.GetSolderPasteMargin(ps)))) if p.IsOnLayer(ps) else 'closed'
                mask.append((board,ref,b.GetLayerName(side),p.GetNetname(),opening,paste,int(f.IsDNP()),'HOLD'))
                pads[side].append((ref,bb(p),p.GetEffectiveShape(side),opening))
    for t in b.GetTracks():
        via=t.GetClass()=='PCB_VIA'
        ls=[l for l in layers if t.IsOnLayer(l)]
        if via:
            top,bot=[b.GetLayerName(l) for l in (t.TopLayer(),t.BottomLayer())]
            depth=round(cu[bot][1]-cu[top][0],4)
            diameter=k.ToMM(t.GetWidth(k.F_Cu));hole=k.ToMM(t.GetDrill())
            hits[(top,bot,diameter,hole,depth)]+=1
            vias.append((t,ls,top+'-'+bot,hole))
        add(t.GetClass(),t.GetNetname(),ls,bb(t),'via' if via else 'route')
    # Edge rectangles of actual zone fills in the projected barrier calculation. Includes cutouts.
    for z in b.Zones():
        for l in layers:
            if not z.IsOnLayer(l) or not z.HasFilledPolysForLayer(l):continue
            q=z.GetFilledPolysList(l)
            for idx in range(q.OutlineCount()):
                for poly in [q.Outline(idx)]+[q.Hole(idx,j) for j in range(q.HoleCount(idx))]:
                    pts=[k.ToMM(poly.CPoint(i)) for i in range(poly.PointCount())]
                    for (x,y),(u,v) in zip(pts,pts[1:]+pts[:1]):
                        add('fill',z.GetNetname(),[l],(min(x,u),min(y,v),max(x,u),max(y,v)),'zone')
    if board=='Control':
        for domain,scope in [('CAN',{'CANH','CANL','AUX_R','CAN_5V'}),('clock',{'CLK_A','CLK_B','CLK_R_ISO','CLK5_ISO'})]:
            if domain=="clock":scope.update(pins["U1801",str(i)]["net"] for i in (10,11,14))
            inner=[p for p in objects if p[1] in scope]
            rest=[p for p in objects if p[1] not in scope]
            assert set(p[1] for p in inner)==scope
            for l in [None]+layers:
                # Conservative box separation in projection. Clipped polygons and round pads can exceed this value.
                a=[p for p in inner if l is None or l in p[2]]
                if not a:continue
                ab=(min(i[3][0] for i in a),min(i[3][1] for i in a),max(i[3][2] for i in a),max(i[3][3] for i in a))
                c=[p for p in rest if (l is None or l in p[2]) and gap(ab,p[3])<12]
                if not c:continue
                d,m,n=min((gap(i[3],j[3]),i[0]+' '+i[1],j[0]+' '+j[1]) for i in a for j in c)
                isolated.append((domain,b.GetLayerName(l) if l is not None else 'all projected',m,n,round(d,5),'HOLD'))
    off=(100,50) if board=='Control' else (0,0)
    for v,ls,span,hole in vias:
        pt=v.GetPosition();x,y=k.ToMM(pt);r=hole/2
        for side in sorted(set(ls)&set(pads)):
            d=1.5;land='beyond 1.50'
            for tag,bounds,sh,ex in pads[side]:
                if gap((x,y,x,y),bounds)>d+ex:continue
                g=k.ToMM(sh.Distance(pt))-ex
                if g<d:d=g;land=tag
            if d<r+.15:
                near.append((board,v.GetNetname(),span,round(x-off[0],5),round(y-off[1],5),b.GetLayerName(side),land,round(d-r,5),
                             'overlap' if d<r else 'near','HOLD'))
    for (top,bot,diam,hole,depth),n in sorted(hits.items()):
        ring=(diam-hole)/2
        via_defs.append((board,top,bot,n,diam,hole,depth,round(depth/hole,4),round(ring,4),round(ring-.075-.025,4),'HOLD'))
    with tempfile.TemporaryDirectory() as tmp:
        cp=Path(tmp)/board;shutil.copytree(path,cp)
        subprocess.run(['kicad-cli','pcb','export','drill','--excellon-separate-th','-o',str(cp)+'/',cp/local.name],check=True,stdout=subprocess.PIPE)
        for file in sorted(cp.glob('*.drl')):
            data=file.read_text();fn=data.split('TF.FileFunction,')[1].splitlines()[0]
            tools={int(n):float(d) for n,d in re.findall(r'^T(\d+)C([0-9.]+)',data,re.M)}
            h=collections.Counter();tool=None
            for line in data.splitlines():
                if re.fullmatch('T[0-9]+',line):tool=int(line[1:])
                if line.startswith('X'):h[tool]+=1
            for i,ct in sorted(h.items()):
                drills.append((board,file.name,fn,i,tools[i],ct,'HOLD'))
    print(board,len(vias),'vias')
for size in (.3,.4):
    assert sum(d[5] for d in drills if d[4]==size)==sum(d[3] for d in via_defs if d[5]==size)
assert sorted(d[5] for d in drills if d[2].endswith('Blind'))==[157,195]
emit('Stack','board layer kind start_mm end_mm thickness_mm release',stack)
emit('Rules','board parameter setting release',rules)
emit('Vias','board start end count land_mm drill_mm depth_Cu_mm aspect nominal_ring_mm stress_ring_mm release',via_defs)
emit('Drills','board check_file function tool diameter_mm hits release',drills)
emit('Mask','board pad face net expansion_mm paste_offsets_mm dnp release',sorted(mask))
emit('Wicking','board net span u_mm v_mm face land hole_to_opening_mm mode release',sorted(near))
emit('Isolation','island layer inside outside box_separation_mm release',isolated)
emit('Files','file sha256 independent_signature release',sorted(map(sign,files)))
print('symbol pins',len(symbols),'mask apertures',len(mask),'at risk',collections.Counter((a[0],a[-2]) for a in near))
