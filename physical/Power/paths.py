"""Power signal paths and exposed switching geometry from the native layout."""
from sheet import *
from evaluate import table
from itertools import combinations
from math import ceil,dist,hypot,isclose
from heapq import heappush,heappop
import argparse
from tempfile import TemporaryDirectory


def pin_pairs():
    yield from [
        ('clock in','J575.1','U501.40'),('clock out','U501.41','J581.1'),
        ('demand','J576.1','R611.1'),('demand filtered','R611.2','U501.42'),
        ('demand tap','R611.2','TP601.1'),('average','U501.45','C601.1'),
        ('trip','J582.1','R573.1'),('trip gate','R573.2','Q570.1'),
        ('trip clamp','Q570.3','U501.27'),('limit clamp','U5804.4','U501.27'),
        ('fault to Control','U501.27','J574.1'),
        ('permit','U7803.1','Q7803.1'),('reset','J583.1','U7803.3'),
        ('permit block','Q7803.3','Q7804.1'),('permit disable','Q7803.3','Q7805.1'),
        ('permit fault','Q7804.3','U501.27'),('request','J573.1','R7807.1'),
        ('enable','R7807.2','U501.39'),('enable pull','Q7805.3','U501.43'),
        ('UVLO','J572.1','U501.10'),('bias','U8201.3','J570.1'),
        ('limit to Control','U5804.2','J584.1'),('peak setting','R518.1','U501.30'),
        ('battery +','R9670.2','J7819.1'),('battery -','R9670.4','J7820.1'),
        ('export +','R502.2','J7821.1'),('export -','R502.4','J7822.1'),
    ]
    for j in (1,2):
        n=4+j
        def line(name,a,b):
            return f'{name} {j}',a,b
        for sign,q,fet,ic,pad in [('high',3,3,(22,15),2),('low',2,2,(20,17),2)]:
            yield line(sign+' command',f'U501.{ic[j-1]}',f'R{n}1{q}.1')
            yield line(sign+' gate',f'R{n}1{q}.{pad}',f'Q{n}0{fet}.4')
        yield line('switch return',f'Q{n}03.3',f'U501.{(24,13)[j-1]}')
        yield line('bootstrap',f'C{n}12.1',f'U501.{(23,14)[j-1]}')
        for sign,shunt,rc,channel,mon,pin in [
                ('+',2,2,(35,2),0,8),('-',3,1,(36,1),1,1)]:
            yield line('LM input '+sign,f'R59{j}.{shunt}',f'R{n}7{rc}.1')
            yield line('LM output '+sign,f'R{n}7{rc}.2',f'U501.{channel[j-1]}')
            yield line('INA input '+sign,f'R59{j}.{shunt}',f'R58{j}{mon}.1')
            yield line('INA output '+sign,f'R58{j}{mon}.2',f'U580{j}.{pin}')
        for label,pin,out in [('hi',(4,8),(2,14)),('lo',(7,11),(1,13))]:
            yield line('monitor '+label,f'U580{j}.5',f'U5803.{pin[j-1]}')
            yield line('limit '+label,f'U5803.{out[j-1]}','U5804.2')


def projection(u,a,b):
    v=b[0]-a[0],b[1]-a[1]
    t=sum(x*(z-y) for x,y,z in zip(v,a,u))/sum(x*x for x in v)
    return tuple(round(y+x*min(1.,max(0.,t)),6) for x,y in zip(v,a))


@dataclass(frozen=True)
class Segment:
    first:tuple
    last:tuple
    style:str
    width:float

    @property
    def length(self):
        a,b=self.first,self.last
        if self.style=='barrel':
            i,j=sorted([a[0],b[0]])
            assert a[1:]==b[1:]
            return sum(stack.sheet_spacing()[i:j])
        return dist(a[1:],b[1:])


class Graph:
    """Track centrelines split at taps. No automatic plane connections.

    Resolve a non-centred track landing by a short line inside the pad.
    Prefer the drawn trace to a shortcut across a component land.
    """
    def __init__(self,b,net):
        self.pins={}
        self.links=defaultdict(list)
        def add(a,b,style,width=0.):
            if a!=b:
                self.links[a].append(Segment(a,b,style,width))
                self.links[b].append(Segment(b,a,style,width))
        segs=defaultdict(list)
        sites=defaultdict(set)
        terminals=defaultdict(list)
        for t in b.GetTracks():
            if t.GetNetname()!=net:
                continue
            if t.Type()==pcb.PCB_VIA_T:
                point=xy(t.GetPosition())
                for i,j in combinations(range(6),2):
                    add((i,*point),(j,*point),'barrel')
                for i in range(6):
                    sites[i].add(point)
            else:
                z=CU.index(t.GetLayer())
                a,c=xy(t.GetStart()),xy(t.GetEnd())
                segs[z].append((a,c,t.GetWidth()/1.e6))
                sites[z].update((a,c))
        for p in b.GetPads():
            if p.GetNetname()!=net or not p.GetNumber() or p.GetDrillSizeX():
                continue
            z=0 if p.IsOnLayer(F) else 5
            u=xy(p.GetPosition())
            self.pins[key(p)]=(z,*u)
            terminals[z].append((u,p))
        for z,parts in segs.items():
            for a,c,width in parts:
                points={a,c}
                for u in sites[z]:
                    if dist(projection(u,a,c),u)<1.e-6:
                        points.add(u)
                for u,p in terminals[z]:
                    q=projection(u,a,c)
                    if not p.HitTest(pt(*q)):
                        # Non-centred entry through a corner of a broad
                        # oblong pad. Use the centre of the in-pad chord.
                        l,t,r,b=bounds(p.GetBoundingBox())
                        if not (l<=max(a[0],c[0]) and min(a[0],c[0])<=r
                                 and t<=max(a[1],c[1]) and min(a[1],c[1])<=b):
                            continue
                        samples=ceil(dist(a,c)/.005)
                        hits=[]
                        for step in range(samples+1):
                            pos=tuple(round(x+(y-x)*step/samples,6) for x,y in zip(a,c))
                            if p.HitTest(pt(*pos)):
                                hits.append(pos)
                        if not hits:
                            continue
                        q=hits[len(hits)//2]
                    points.add(q)
                    add((z,*u),(z,*q),'pad')
                points=sorted(points)
                for u,v in zip(points,points[1:]):
                    add((z,*u),(z,*v),'line',width)

    def path(self,a,b):
        start,stop=self.pins[a],self.pins[b]
        todo=[(0.,start)]
        seen={start:0.}
        prev={}
        while todo:
            score,u=heappop(todo)
            if u==stop:
                path=[]
                while u!=start:
                    edge=prev[u]
                    path.append(edge)
                    u=edge.first
                return list(reversed(path))
            if score!=seen[u]:
                continue
            for edge in self.links[u]:
                v=edge.last
                t=score+edge.length+(1. if edge.style=='pad' else 0.)
                if t<seen.get(v,float('inf'))-1e-10:
                    prev[v]=edge
                    seen[v]=t
                    heappush(todo,(t,v))
        raise ValueError(f'No explicit track between {a} {start} and {b} {stop}')


def film(b,name,layer,scale):
    zones=[z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname().split('/')[-1]==name]
    traces=[t for t in b.GetTracks() if t.GetNetname().split('/')[-1]==name]
    segments=[t for t in traces if t.Type()==pcb.PCB_TRACE_T]
    vias=[t for t in traces if t.Type()==pcb.PCB_VIA_T]
    pads=[p for p in b.GetPads() if p.GetNetname().split('/')[-1]==name]
    image=cairo.ImageSurface(cairo.FORMAT_A8,int(WIDTH*scale),int(HEIGHT*scale))
    c=cairo.Context(image)
    c.scale(scale,scale)
    render(c,layer,zones,segments,pads,vias)
    image.flush()
    return np.frombuffer(image.get_data(),np.uint8).reshape(int(HEIGHT*scale),-1)>0


class Projection:
    def __init__(self,b):
        self.scale=s=20
        self.pg={l:film(b,'PGND',l,s) for l in [I1,I4]}
        self.ag={l:film(b,'AGND',l,s) for l in [I1,I4]}
        self.hot=film(b,'SW1',F,s)|film(b,'SW2',F,s)
        self.returns=np.array([xy(t.GetPosition()) for t in b.GetTracks()
             if t.Type()==pcb.PCB_VIA_T and t.GetNetname().split('/')[-1]=='PGND'])
        assert len(self.returns)>0

    def exposure(self,path):
        pg=ag=gap=longest=consecutive=switch=0.
        via=[]
        for seg in path:
            z=seg.first[0]
            if seg.style=='barrel':
                via.append(np.linalg.norm(self.returns-seg.first[1:],axis=1).min())
                consecutive=0.
                continue
            if seg.style!='line':
                continue
            l=I1 if z<3 else I4
            n=ceil(seg.length*self.scale)
            step=seg.length/n
            for j in range(n):
                x,y=(int((a+(b-a)*(j+.5)/n)*self.scale)
                     for a,b in zip(seg.first[1:],seg.last[1:]))
                if self.pg[l][y,x]:
                    pg+=step
                    consecutive=0.
                elif self.ag[l][y,x]:
                    ag+=step
                    consecutive=0.
                else:
                    gap+=step
                    consecutive+=step
                    longest=max(longest,consecutive)
                if self.hot[y,x]:
                    switch+=step
        return [pg,ag,gap,longest,switch,max(via) if via else '']


def area(points):
    # Signed projected area, including ideal straight package joins.
    x=np.array(points,float)
    return .5*np.sum(np.cross(x,np.roll(x,-1,axis=0)),axis=0)


def loop_metrics(paths):
    def chain(*labels):
        path=[]
        for label in labels:
            p=paths[label]
            path.extend([p[0].first]+[s.last for s in p])
        return [(x,y,-sum(stack.sheet_spacing()[:z])) for z,x,y in path]
    def panel(kind,j,p,n):
        flux=area(p+n[::-1])
        return [kind,j,*flux,np.linalg.norm(flux)]
    for j in (1,2):
        for line in ('LM','INA'):
            def side(s):
                return chain(f'{line} input {s} {j}',f'{line} output {s} {j}')
            yield panel(line,j,side('+'),side('-'))
        yield panel('High gate',j,chain(f'high command {j}',f'high gate {j}'),
                    chain(f'switch return {j}')[::-1])
    for k in ('battery','export'):
        yield panel(k,'',chain(k+' +'),chain(k+' -'))


def filters(b):
    """DC lead resistance at 85 C on both sides of each 1 Ω resistor.

    Retain the historical B2 DCM tracking stimulus exactly. Alter only
    differential series R in its first-order shunt/ESL filter calculation.
    """
    from math import exp
    trace=ROOT/'verification/distributed/phase/Tracking.csv'
    trial=[r for r in csv.DictReader(trace.read_text().splitlines()) if r['case']=='ceiling']
    assert len(trial)==7
    leads=[]
    for j in (1,2):
        n=j+4
        for target in ('LM','INA'):
            arms=[]
            for side in (0,1):
                net=f'{"BA"[side]}{j}_K'
                start=f'R59{j}.{side+2}'
                r=f'R{n}7{2-side}' if target=='LM' else f'R58{j}{side}'
                filtered=(f'CS{"BA"[side]}{"" if j==1 else "2"}_PROT'
                          if target=='LM' else f'LEG{j}_{"PN"[side]}')
                end=f'C{n}21.{2-side}' if target=='LM' else f'C58{j}0.{1+side}'
                drive=Network(b,net,[start,r+'.1']).solve().between(0,1)
                tail=Network(b,filtered,[r+'.2',end]).solve().between(0,1)
                arms.append(drive+tail)
            leads.append((target,j,*arms))
    def seen(peak,esl,tau):
        up,down=26.8/8.1,(26.8-55.1)/8.1
        rise,fall=peak/up,-peak/down
        idle=10.05056-rise-fall
        assert idle>0
        def ramp(last,start,slope,duration):
            err=(esl-tau)*slope
            return start+slope*duration+err+(last-start-err)*exp(-duration/tau)
        zero=0.
        for _ in range(12):
            top=ramp(zero,0.,up,rise)
            zero=ramp(top,peak,down,fall)*exp(-idle/tau)
        return top
    for name,j,plus,minus in leads:
        for r in trial:
            peak,esl,cap,original=(float(r[k]) for k in ['crest_A','Lsh_nH','C_nF','sensed_at_crest_A'])
            assert abs(seen(peak,esl,.002*cap)-original)<.00001
            tau=(2.+plus+minus)*cap*.001
            apparent=seen(peak,esl,tau)
            limit=13.686118 if name=='LM' else 15.902421
            yield [name,j,plus,minus,cap,esl,tau,peak,original,apparent,limit-apparent]


def generate(b,folder):
    db=Layout(b)
    projection=Projection(b)
    graphs={}
    paths={}
    totals=[]
    details=[]
    for title,a,t in pin_pairs():
        name=db.pads[a][0].GetNetname()
        assert name==db.pads[t][0].GetNetname(),(title,a,t)
        if name not in graphs:
            graphs[name]=Graph(b,name)
        try:
            path=graphs[name].path(a,t)
        except ValueError as error:
            print(error)
            continue
        assert title not in paths
        paths[title]=path
        layers=[sum(edge.length for edge in path if edge.first[0]==i and edge.style=='line')
                for i in range(6)]
        land=sum(s.length for s in path if s.style=='pad')
        barrels=[s.length for s in path if s.style=='barrel']
        total=sum(s.length for s in path)
        assert isclose(total,sum(layers)+land+sum(barrels),abs_tol=1.e-6)
        coverage=projection.exposure(path)
        assert isclose(sum(coverage[:3]),sum(layers),abs_tol=1.e-6)
        totals.append([title,name,a,t,*layers,land,len(barrels),sum(barrels),total,*coverage])
        for k,s in enumerate(path):
            z,x,y=s.first
            q,u,v=s.last
            details.append([title,k,stack.LAYERS[z],x,y,stack.LAYERS[q],u,v,
                            s.style,s.width or '',s.length])
    table(folder/'Signal.csv','Route Net A B F_mm In1_mm In2_mm In3_mm In4_mm B_mm '
          'Land_mm Via_count Barrel_mm Total_mm PGND_mm AGND_mm Else_mm Longest_else_mm '
          'SW_projection_mm Max_to_PGND_via_mm',totals)
    table(folder/'Segments.csv','Route Step Start_layer X0_mm Y0_mm End_layer X1_mm Y1_mm Mode Width_mm Length_mm',details)
    assert len(totals)==len(list(pin_pairs()))
    table(folder/'Loops.csv','Circuit Leg YZ_mm2 ZX_mm2 XY_mm2 Signed_vector_norm_mm2',loop_metrics(paths))
    table(folder/'Filter.csv','Circuit Leg Plus_ohm Minus_ohm Cap_nF ESL_nH Tau_us B2_true_A '
          'B2_nominal_A With_leads_A Before_early_A',filters(b))
    return paths


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--work',type=Path)
    ap.add_argument('--write',action='store_true')
    args=ap.parse_args()
    with TemporaryDirectory() as folder:
        folder=args.work or Path(folder)
        folder.mkdir(exist_ok=True)
        b=pcb.LoadBoard(str(HERE/'Power.kicad_pcb'))
        paths=generate(b,folder)
        if not args.work or args.write:
            for name in ['Signal','Segments','Loops','Filter']:
                out=HERE/'Evidence'/f'{name}.csv'
                source=folder/f'{name}.csv'
                if args.write:
                    out.write_bytes(source.read_bytes())
                assert out.read_bytes()==source.read_bytes(),name
        print(len(paths),'paths including explicit layer and pad centres')
