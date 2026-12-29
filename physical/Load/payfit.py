"""Check complete moving elbows, mains and permanent PE. Offline only."""
from payoff import *
from clearance import Solid,Stock,Moved,IDENTITY,frame,arr
from collections import defaultdict
import numpy as np
import foot
import braces
import bridle
import outlet
import feed
import remote
import load_exchange as exchange
from tempfile import TemporaryDirectory

MOTION='Stage Rise_mm Samples T_mm E_mm H_mm Xmin Ymin Zmin Xmax Ymax Zmax InletMin_deg InletMax_deg OutletMin_deg OutletMax_deg InOut_mm InPE_mm OutPE_mm JacketMin_mm Nearby RigidCommon_mm3 State'
TRIALS=((STAGE,HEIGHT,24),(254.,123.60,8),(260.,123.60,8),(254.,129.60,8),(260.,129.60,8))

def adapter():
    from carrier import board
    with TemporaryDirectory() as folder:
        f=Path(folder)/'dock.step'
        exchange.stream(exchange.FOLDER/'LoadAdapter.step.gz',f)
        return combine(Part.read(str(f)),station(True).shape,board())

@lru_cache(None)
def jaw(out,free=True):
    m=elbow('Grip',OUTPUT if out else INPUT,IDENTITY,output=out)
    if not out:
        rear(m,1. if free else 0.)
        actuators(m)
    return Solid('J9302' if out else 'J9301',m.shape)

def translate(d):
    return d,X,Y,Z

@lru_cache(None)
def fixtures():
    from branch_shell import shell
    from appliance_base import bed
    from protect import shields,door
    from branch_fit import branch
    g=Model('Branch').merge(shell()).merge(parkwell())
    a=cradle(0.,True)
    b=Model('Collar')
    for k,p in a.items.items():
        if p.role==SWING:b.items[k]=p
        else:g.items[k]=p
    o=Model('Appliance').merge(outlet.oem()).merge(bed()).merge(outlet.guard())
    o.merge(shields()).merge(feed.rings()).merge(door()).merge(remote.xh_lock()).merge(remote.guide())
    closed=outlet.gate()
    opened=outlet.gate(outlet.PULL,180.)
    m=bridle.retain()
    clip=bridle.pose(m,bridle.REST)
    up=bridle.pose(m,bridle.REST,90.,90.)
    return (Solid('Branch',g.shape),Solid('Band',b.shape),
            Solid('Folded',foot.foot().shape),Solid('Foot',foot.foot(foot.ANGLE).shape),
            Solid('Appliance',o.shape),Solid('Closed',closed.shape),Solid('Open',opened.shape),
            Solid('Hold',clip.shape),Solid('Rise',up.shape),
            Solid('Dock',adapter()),Solid('Desk',braces.surface().shape),
            Solid('Tools',braces.fitted().shape))

def survey(stage,height,n,strict=True):
    log=defaultdict(dict)
    phase=defaultdict(list)
    extents=defaultdict(list)
    end={}
    def save(k,result):
        val=log[p.title]
        if k not in val or result<val[k][0]:
            val[k]=(float(result),round(p.fraction,4))
            if result<-.001:
                print('Failure',p.title,k,val[k],flush=True)
                assert not strict,(p.title,k,val[k])
    q,band,heel,extended,appliance,covered,gate,still,rise,dock,case,hooks=fixtures()
    print('Loaded fixtures',flush=True)
    branch=Moved(q)
    last=''
    for p in sequence(stage,height,n):
        if p.title!=last:
            print('Survey',p.title,flush=True)
            last=p.title
        p.audit()
        # The independent rigid withdrawal test checks threads throughout
        # release. Use the maximally displaced screw envelope after release.
        jaw1=Moved(jaw(False,p.loose>0.),p.inlet[1])
        jaw2=Moved(jaw(True),p.outlet[1])
        transfer=translate(p.e*X-p.h*Z)
        high=p.title not in ('Raise','Separate','Pay')
        plant=Moved(appliance,transfer)
        cap=Moved(gate if high else covered,transfer)
        base=Moved(extended if p.title in ('Unseat','Lower','Level','Mate','Secure') else heel)
        rot=App.Rotation(W,p.swing)
        pivot=loc(0,CY,0)
        collar=Moved(band,(pivot-rot.multVec(pivot),rot.multVec(X),rot.multVec(Y),rot.multVec(Z)))
        holders=Moved(rise if p.title in ('Raise','Separate') else still,transfer)
        scope=[branch,collar,base,plant,cap,holders,Moved(dock,translate(-p.shift))]
        if p.title in ('Raise','Separate'):
            # Empty case initially stays left of the carrier. Support at
            # full height before sliding over the edge and thread hooks.
            scope.append(Moved(case,translate((p.e-stage)*X+(height-p.h)*Z)))
        elif p.roof is not None:
            scope.append(Moved(case,translate(p.roof*X)))
            if p.title!='Pay':scope.append(Moved(hooks,translate(O)))
        mains=[Stock(key,a,JACKET) for key,a in zip(('In','Out'),(p.inlet[0],p.outlet[0]))]
        pe=Stock('PE',p.pe,earth.FEED_OD)
        all_runs=[*mains,pe]
        # Extent of moving cord set and the two jaws relative to the
        # fixed appliance in the final row. Staged case separate.
        boxes=[jaw1.box,jaw2.box]+[np.array((c.points.min(axis=0)-c.r,
                                          c.points.max(axis=0)+c.r)) for c in all_runs]
        extents[p.title].extend(np.asarray(boxes)+arr(OEM_MOVE+p.t*X+p.shift))
        phase[p.title].append((clock(p.inlet),clock(p.outlet)))
        end[p.title]=(p.t,p.e,p.h)
        for w in all_runs:
            save(w.key+' self',w.selfgap())
            save(w.key+' desk',w.points[:,2].min()+p.h-FLOOR-w.r-w.sag)
        for a,b in combinations(all_runs,2):
            save(a.key+'/'+b.key,a.apart(b))
        for j,body in enumerate((jaw1,jaw2)):
            name=body.key
            save(name+' desk',body.box[0][2]+p.h-FLOOR)
            save(name+'/PE',body.gap(pe))
            save(name+'/other',body.gap(mains[1-j]))
            # Exclude only own pressure seat and first jacket diameter.
            save(name+'/own',body.gap(mains[j],lambda x:x[x[:,1]<-46.]))
            for obstacle in scope:
                if obstacle is collar and j and p.title in ('Raise','Separate','Pay','Seat','Open','Socket Draw'):
                    continue
                if not j and obstacle is branch and p.title not in ('Plug Lift','Plug Extend',
                  'Plug Clock','Plug Set','Plug Settle','Plug Rest','Close','Unseat','Lower','Level','Mate','Secure'):
                    continue
                if not j and obstacle is plant and p.title in ('Mate','Secure'):
                    continue
                save(name+'/'+obstacle.key,-body.hit(obstacle)*1e3)
        save('ends',-jaw1.hit(jaw2)*1e3)
        for w in all_runs:
            for x in scope:
                clip=None
                if x is branch:
                    # The pass-through and jaws are checked as fitted bores
                    # at both endpoints. Outside, include the exposed arcs.
                    clip=lambda y:y[y[:,0]>-337.]
                if x is plant and w is pe:
                    clip=lambda y:y[y[:,1]<66.5]
                save(w.key+' '+x.key,x.gap(w,clip))
        if p.title=='Pay':
            controls=[]
            for name in ('DCP','DCN'):
                a=feed.roll(name,p.t)
                controls.append(Stock(name,a.translated(-p.shift),feed.NOMINAL[10][1]))
            for i in (1,2):
                a=remote.loop(i,p.t)[0]
                controls.append(Stock('RC'+str(i),a.translated(-p.shift),remote.RC_OD))
            for a,b in combinations(controls,2):
                save(a.key+'/'+b.key,a.apart(b))
            for c in controls:
                for w in all_runs:save(c.key+'/'+w.key,c.apart(w))
    print('Family',stage,height)
    for k,v in log.items():
        print(k,[(j,round(r,4),s) for j,(r,s) in v.items() if r<.30 and r!=0.])
    for name,metrics in log.items():
        c=np.asarray(phase[name])
        space=np.asarray(extents[name])
        b=(*space[:,0].min(axis=0),*space[:,1].max(axis=0))
        pair=[metrics[k][0] for k in ('In/Out','In/PE','Out/PE')]
        key=min((k for k in metrics if k.startswith(('In ','Out ','PE ')) and
                 'desk' not in k and 'self' not in k),key=lambda k:metrics[k])
        rigid=-1.e-3*min(v[0] for k,v in metrics.items() if k=='ends' or
                        k.startswith('J') and k.split('/')[-1] in
                        ('Branch','Band','Folded','Foot','Appliance','Closed','Open',
                         'Hold','Rise','Desk','Tools','Dock'))
        yield (name,height,len(c),*vec(end[name]),*vec(b),*vec((min(c[:,0]),max(c[:,0]),
              min(c[:,1]),max(c[:,1]),*pair,metrics[key][0])),key,mm(rigid),HOLD)

if __name__=='__main__':
    args=sys.argv[1:]
    if '--sample' in args or '--explore' in args:
        list(survey(STAGE,HEIGHT,6 if '--sample' in args else 24,strict='--explore' not in args))
    else:
        rows=[(stage,*r) for stage,height,n in TRIALS for r in survey(stage,height,n)]
        schedule(HERE/'Motion.csv','Cradle_mm '+MOTION,rows,'--write' in args)
