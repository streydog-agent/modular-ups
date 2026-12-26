"""Alternative raised-base packaging sensitivity for the 1628 missing functional locations."""
from pack import *
def pack_group(entries,dim,method):
    pool=[((0,0,0),dim)]
    placed=[]
    def priority(x):
        d=x[1]
        if method%2:return min(d),math.prod(d)
        return math.prod(d),min(d)
    for ref,body in sorted(entries,key=priority,reverse=True):
        best=None
        for b in sorted(set(permutations(body))):
            g=tuple(math.ceil(v*1.35**(1/3)*100)/100 for v in b)
            for i,(origin,lim) in enumerate(pool):
                if min(a-c for a,c in zip(lim,g))<-.00001:continue
                rem=minus(lim,g)
                score=(math.prod(lim),min(rem),max(rem)) if method<2 else (min(rem),math.prod(lim),max(rem))
                if best is None or score<best[0]:best=(score,i,b,g)
        if not best:return placed
        _,idx,b,g=best;o,lim=pool.pop(idx)
        placed.append((ref,o,g,b))
        rest=list(lim)
        for k in sorted(range(3),key=lambda j:(lim[j]-g[j])/lim[j],reverse=True):
            delta=list(o);delta[k]=round(delta[k]+g[k],5)
            rest[k]=round(rest[k]-g[k],5)
            if min(rest)>=1:pool.append((tuple(delta),tuple(rest)))
            rest[k]=g[k]
    return placed
def assess():
    # Coordinates preserve the stationary 86 pitch. Source station 1 repeats.
    # At least 2 material + 1 internal air at each outside edge and a 4 web
    # between bays. Additional 3-wide X chase for protected risers only.
    unsolved=read(HERE/'Unallocated.csv');blocks=collections.defaultdict(list)
    for q in unsolved:
        if q['owner'] in ('S2','S3'):continue
        module=q['partition']
        if q['owner']=='S1':
            block='Post' if module in ('Raw','Front','Cooling') else 'Trunk'
        else:
            block='Bank' if module in ('Bank','HeadZero','Brake','HeadBias') else 'Head'
        blocks[block].append((q['reference'],vec(q,'dx dy dz')))
    trials=[];best={}
    areas={'Post':(7,10,68,68),'Trunk':(7,82,68,82),'Head':(-73,10,62,125),'Bank':(-73,139,62,122)}
    for tag,(x,y,w,d) in areas.items():
        entries=blocks[tag]
        start=math.ceil(sum(math.prod(b) for r,b in entries)*1.35/(w*d))
        for height in range(start,130,2):
            for method in range(4):
                out=pack_group(entries,(w,d,height),method)
                trials.append([tag,w,d,height,method,len(entries),len(out),'HOLD'])
                if len(out)==len(entries):break
            if len(out)==len(entries):
                best[tag]=(height,out);break
        if tag not in best:raise ValueError('search exhausted '+tag)
    clear=max(x[0] for x in best.values())
    added=clear+6;allitems=[];bounds=[];u={key(q) for q in unsolved}
    for tag,(h,items) in best.items():
        x,y,w,d=areas[tag]
        for module in (['S1','S2','S3'] if tag in ('Post','Trunk') else ['Head']):
            shift=(0 if module=='Head' else (int(module[1])-1)*86)
            for r,o,g,b in items:
                u.remove((module,r))
                start=plus(o,(x+shift,y,3))
                edge=end(start,g)
                if not inside(edge,(x+shift,y,3,x+shift+w,y+d,3+clear)):raise ValueError(r)
                if any(intersects(edge,a) for a in bounds):raise ValueError(r)
                bounds.append(edge)
                allitems.append([module,r,tag,*start,*g,*b,'HOLD'])
    if u:raise ValueError('unassigned')
    return trials,allitems,[(name,*areas[name],h,len(out),clear,added,round(313*281*(222.6+added)/1e6,6),'HOLD') for name,(h,out) in best.items()]
def key(p):return p['owner'],p['reference']
if __name__=='__main__':
    result,cells,summary=assess()
    save('CarrierTrials','bay width depth height method requested placed status',result)
    save('CarrierCells','owner reference bay x y z dx dy dz body_x body_y body_z status',cells)
    save('Carrier','bay x y width depth first_height unit_entries common_clear lift_mm litres status',summary)
    print(summary)
