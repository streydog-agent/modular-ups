"""Physical singles. Reconcile each continuous piece with the C4 harness ledger."""
from small import *
from remote import rc,loop

RESISTANCE={24:25.,20:10.6,12:1.75,10:1.15}  # nominal ohms / kft
J_MM=304800.
STOCK_FIELDS=('Piece Net From To AWG Series Colour ODmax_mm StrandGauge_mm '
              'StartStrip_mm EndStrip_mm Centreline_mm TrialBlank_mm RminJacket_mm '
              'Nominal_mohm FrozenAWG Budget_mm Mark State')
RUN_FIELDS='Group Piece Reach StartXYZ EndXYZ CentreXYZ R_mm Arc_deg UnitTangent Length_mm'
LEDG={(p['From'],p['To']):p for p in LEDGER if p['AWG'] in ('24','20','10')}

def fixed_control():
    return Model('Controls').merge(fixed_feed()).merge(switches()).merge(data()).merge(joints())

def variable(t):
    return Model('Travel').merge(pairs(t)).merge(rc(t))

def rmin(a):
    b,e=a.cut[5:7]
    station=0.
    numbers=[]
    for r in a.reaches:
        at=station+.5*r.length
        if r.rad and b<at<a.length-e:
            numbers.append(r.rad)
        station+=r.length
    return min(numbers)

def cuts(m):
    residual=LEDG.copy()
    lookup={}
    for name,item in m.items.items():
        a=item.native
        if not isinstance(a,Run):
            continue
        net,start,end,awg,colour,b,e,note=a.cut
        trial=residual.pop((start,end))
        assert (name,net,awg)==(trial['Piece'],trial['Net'],int(trial['AWG']))
        assert abs(float(trial['Fitted_mm'])-a.length)<=.00005
        assert int(trial['TrialBlank_mm'])==ceil(a.length+12.)
        series,d,metal=NOMINAL[awg]
        assert rmin(a)>=6.*d,(name,rmin(a),d)
        if name=='P2':
            note='Terminate start in DCN window. Do not add a wire inside the PP barrel.'
        ohms=RESISTANCE[awg]*a.length/J_MM
        lookup[name]=(ohms,a.length)
        yield (name,net,start,end,awg,series,colour,mm(d),mm(metal),mm(b),mm(e),
               mm(a.length),ceil(a.length+12.),mm(rmin(a)),mm(1000*ohms),
               trial['FrozenAWG'],trial['Allowance_mm'],note,HOLD)
    assert not residual,residual
    for names in [('P1','INV48_P','DCN'),('INTERLOCK','SEAT','LOCK','STOP')]:
        ohms=sum(lookup[n][0] for n in names)
        metres=sum(lookup[n][1] for n in names)*.001
        print(' + '.join(names),mm(metres),'m',mm(ohms*1e3),'mΩ nominal')

def table(write):
    m=fixed_control()
    m.name='Fixed'
    a=variable(0.)
    a.name='Packed'
    b=variable(-OEM_MOVE.x)
    b.name='Deployed'
    for k,p in a.items.items():
        q=b.items[k]
        assert abs(p.native.length-q.native.length)<.00001
        assert q.native.cut==p.native.cut
    c=Model('Stock').merge(m).merge(a)
    schedule(HERE/'ControlStock.csv',STOCK_FIELDS,cuts(c),write)
    schedule(HERE/'ControlRuns.csv',RUN_FIELDS,
             (r for j in (m,a,b) for r in line_table(j)),write)
    assert len(list(line_table(c)))>=132
    return c

if __name__=='__main__':
    c=table('--write' in sys.argv)
    if '--fit' in sys.argv:
        from dock import populated
        from earth import earth
        from remote import guide,xh_lock
        from appliance_base import bed
        a=populated().merge(station(True)).merge(bed()).merge(oem())
        a.merge(earth()).merge(guide()).merge(xh_lock()).merge(rings())
        assert c.check()==([],[]),c.name
        assert not deep(c)[1]
        bad=list(c.collisions(a))
        assert not bad,bad
        print('Control interferences',bad)
