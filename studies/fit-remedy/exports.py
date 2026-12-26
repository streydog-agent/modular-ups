"""FM01 comparison poses and installed coordinates. K01 neutral files remain separate."""
from design import *
from pack import spaces,raw,validate,plus,minus
import json,struct
cells=read(HERE/'Cells.csv')
shells=read(HERE/'Pockets.csv')
teal='008F8C';amber='E9A04A';brick='D55538';slate='3E5A67';light='ABC3C7';blue='4280AD'
def switched(q):
    return q['reference'] in ('S90011','S90012')
def occupancy(q):
    guard=vec(q,'dx dy dz');body=vec(q,'body_x body_y body_z')
    origin=plus(vec(q,'x y z'),tuple(x/2 for x in minus(guard,body)))
    return box(*origin,*body)
def deploy(owner,s):
    if owner=='Head':
        t=s.copy();t.rotate(V(),V(0,0,1),-90)
        t.translate(V(-262,299,-6))
        return t
    if owner=='AC':return s.translated(V(-387,-133.5,-124))
    return s.translated(V(-24,-6,-6))
def hardware():
    # Chassis braces/leadframes only. Insulation and flame barriers remain unqualified.
    fixed=[]
    def add(owner,tag,s):fixed.append((owner,tag,s))
    for n in range(3):
        o='S'+str(n+1)
        x=34+86*n
        # independent leadframe backings. One full-depth wall between the two jaw domains.
        for offset in (0,15.5):add(o,'Jaw carrier',box(x+13.5+offset,25,22.6,.8,20,63))
        add(o,'Jaw partition',box(x+14.5,25,22.6,1,20,63))
    add('AC','AC switch partition',box(9.5,183.65,134.5,42,2,73))
    add('AC','AC relay deck',box(9.5,141,161,42,42.5,2))
    add('AC','Meter substrate reserve',box(9.5,186,187,42,73,1.6))
    return fixed
def tote():
    # Contact body boxes are centred within 41.6 x 32.5 x 30 cells.
    body=box(72,135,188,208,130,29.4)
    for i in range(5):
        for j in range(4):
            cavity=box(72.6+i*41.6,135.6+j*32.5,188.6,40.4,31.3,29.4)
            body=body.cut(cavity)
    return [('Divided contact tote',body),('Tote closure',box(72,135,217.4,208,130,.6))]
def intersect(guards):
    objects=[(q,occupancy(q)) for q in cells]
    for name,s in guards:
        a=limits(s)
        for q,o in objects:
            if intersects(a,limits(o)) and s.common(o).Volume>1e-5:raise ValueError((name,q))
    for (l,s),(m,t) in combinations(guards,2):
        if intersects(limits(s),limits(t)) and s.common(t).Volume>1e-5:raise ValueError((l,m))
def renderstream(out,u,g,key,c,s):
    if not out:return
    verts,faces=s.tessellate(.12)
    out.write((json.dumps([u,g,key,c,len(verts),len(faces)])+'\n').encode())
    out.write(b''.join(struct.pack('fff',*v) for v in verts))
    out.write(b''.join(struct.pack('III',*f) for f in faces))
def run(pose,stream):
    cold=pose=='Packed'
    K=reopen(pose)
    orig={r['unit']+'/'+r['key']:r for r in read('compact-kit/'+pose+'.csv')}
    groups=collections.defaultdict(list)
    label='Transit' if cold else 'Allocated'
    skip={'Head/MECH_Shutter','Head/MECH_Shutter001'}
    service=[]
    active={q['pocket'] for q in cells if (cold or q['fit']=='matched') and not switched(q)}
    for p in shells:
        name=p['pocket']
        if name not in active:continue
        skip.update(p['replaces'].split())
        if name=='Inverter/K230':
            aperture=box(*vec(p,'x y z dx dy dz'))
            if not cold:aperture=deploy('AC',aperture)
            skin=K[name].cut(aperture)
            if abs(skin.Volume+aperture.Volume-K[name].Volume)>.001:raise ValueError('A09 shell')
            groups['Guarded bay wall',light].append(skin)
    # Prove every aligned operating location against deployed solids. The
    # deployed comparison is independent of the stored-pose field comparisons.
    if not cold:
        for name in sorted(active):
            o,d,z=spaces()[name];s=deploy(z,box(*o,*d));b=limits(s)
            count=0
            for key,r in orig.items():
                if key in skip or not intersects(b,bounds(r)):continue
                count+=1
                if s.common(K[key]).Volume>1e-5:raise ValueError((name,key))
            service.append([name,z,*printdims(s),count,'HOLD'])
        save('OperatingPockets','pocket owner x0 y0 z0 x1 y1 z1 checked status',service)
    records=[]
    for q in cells:
        if switched(q) or (not cold and q['fit']!='matched'):continue
        mode=q['fit']
        owner=q['owner']
        s=occupancy(q)
        if not cold:s=deploy(owner,s)
        colour={'transit':brick,'matched':teal,'local':amber}[mode]
        groups[owner+' / '+mode+' / '+q['partition'],colour].append(s)
        records.append([owner,q['reference'],q['partition'],mode,q['pocket'],*printdims(s),'HOLD'])
        renderstream(stream,owner,mode,q['pocket'],colour,s)
    for owner,tag,s in hardware():
        s=s if cold else deploy(owner,s)
        groups[tag,blue].append(s)
        renderstream(stream,owner,'separation',tag,blue,s)
    for n,s,c in assemble():
        s=packed(s) if cold else s
        groups['Compact blank / '+n,c].append(s)
        renderstream(stream,'Head','key',n,c,s)
        if n.startswith('S9001'):
            records.append(['Head',n[:6],'Panel','key','J406',*printdims(s),'HOLD'])
    if cold:
        for n,s in tote():
            groups[n,slate].append(s)
            renderstream(stream,'Tray','tote',n,slate,s)
        for n,s,c in case():
            skip.add(next(k for k in K if k.endswith('/'+n.split()[0])))
            groups[n,light].append(s)
            renderstream(stream,'Case','case',n,slate,s)
    for uid,row in orig.items():
        if uid in skip:continue
        unit=row['unit'];deck=row['deck']
        if unit.startswith('Source') and deck not in ('Cooler','Panel','Frame','Fan','Base','Dock'):continue
        if unit=='Head' and deck not in ('Frame','Panel','Base','Lid','Dock','Shutter'):continue
        if unit.startswith('Cover') or unit in ('BlankAC','BlankHead','Blank1','Blank2','Blank3','Clips'):continue
        if unit in ('Tray','Chest','Lid','Leaf1','Leaf2') and row['item'] not in ('P03','P05','P11','P12','P15'):continue
        renderstream(stream,unit,deck,row['key'],row['rgb'],K[uid])
    # Context is supplied by the pinned master. Export the delta as a true
    # positional overlay, without hidden duplicates of any K01 part.
    parts=[(k,Part.makeCompound(v),c) for (k,c),v in sorted(groups.items())]
    save(label,'owner reference partition fit pocket x0 y0 z0 x1 y1 z1 status',records)
    save(label+'Exclude','pose remove_before_overlay status',[(pose,s,'HOLD') for s in sorted(skip)])
    return create(HERE,label,parts,check=False)
def main():
    guards=hardware()
    intersect([(n,s) for o,n,s in guards]+tote())
    rows=[]
    for pose in ('Packed','Deployed'):
        with open(Path(sys.argv[1])/(pose+'.tri'),'wb') as stream:rows+=run(pose,stream)
    save('OverlayReopen','name format solids volume_mm3 difference_mm3 max_axis_delta_mm status',rows)
if __name__=='__main__':main()
