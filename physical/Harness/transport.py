"""Installed copper sensitivity at the Power demand points. No new control limits.

Units are mΩ, mm, A and W. Excludes contacts, PCB copper and converter losses.
The separate cold-link columns are sensitivities. Do not add those or the
battery cables again in a top-level budget that already includes them.
"""
import sys
from math import isclose, log, pi, exp
from itertools import batched
import numpy as np
from terminals import HERE, ROOT, C3, WIRE, read
from pieces import prepare
from shop import along, record

CASE = HERE.parent/'Case'
TEMP = 1.+.00393*(85.-20.)
LIN = .01724  # mΩ·mm²/mm, 20 °C
CASES = ('Aux','NTS_eta','P1_V','Split','Boost_eta','Loaded_V')


def m(v):
    return f'{v:.6f}'


def pair(rows, name):
    values = [r for r in rows if r['Piece']==name]
    assert len(values)==2 and {r['State'] for r in values}=={'Packed','Deployed'}
    assert len({r['EachCut'] for r in values}) == 1 and all(r['Sets']=='3' for r in values)
    return float(values[0]['EachCut'])


def external():
    data = read(CASE/'Cuts.csv')
    assert len(data)==12 and len({r['Piece'] for r in data})==6
    for key in {r['Piece'] for r in data}:
        pair(data,key)
    ext = pair(data,'W101_F')+pair(data,'W102_F')
    tails = read(CASE/'TailCuts.csv')
    assert [(r['Item'],r['Net'],r['From'],r['To']) for r in tails] == [
        ('01500603Z','FUSED_P','F101.2','19164-0077.A'),
        ('01500603Z','TOOTH_P','F101.1','JAW1.2')]
    assert abs(float(tails[1]['CutFromOuterFace'])-40.264085)<1.e-6
    copper = [r for r in read(C3/'Copper.csv') if 'fitted' in r['Case']]
    legs = sum(float(r['CutFromOuterFace']) for r in tails)
    cable = WIRE[10].resistance*ext/1000.
    vinyl = LIN*legs/2.08
    assert len(copper)==4
    for r,t in zip(copper,(cable,vinyl,cable*TEMP,vinyl*TEMP),strict=True):
        assert abs(float(r['R_mohm'])-t)<1.e-5
    kit = {r['Item']:r for r in read(C3/'Kit.csv')}
    for key in ('01500603Z','19164-0077','0314020.MXP','BU-111-2','BU-111-0'):
        assert int(kit[key]['Quantity'])==3
    assert int(kit['0314010.MXP']['Quantity'])==6
    return cable,vinyl


def paths(items):
    def r(key):
        p=items[key]
        assert p.stock.resistance
        return p.stock.resistance*p.cut/1000.
    boot = r('BATP')+r('BATN')
    branch = sum(r(k) for k in ('OUT_F','W9515','W9516','TEE_F'))
    link = LIN*25./(.54*4.24)
    spur = r('TAP1')+r('W9603')
    # Approximating the 3.70 mm axis gap by a uniform narrow column.
    # This is a comparative scale, not an effective solder/junction limit.
    saddles = 2.*LIN*3.70/(6.95*2.)
    trunk = r('BUS1')+r('BUS2')
    assert abs(r('BUS1')-r('BUS2'))<.00001
    lengths = {k:items[k].cut for k in ('BUS1','BUS2')}
    for k,L in lengths.items():
        w = items[k].window
        assert w.width==10.5
        assert abs(items[k].a.debit+w.start+.5*w.width - .5*L)<1.e-6
    assert len(set(lengths.values()))==1
    L = lengths['BUS1']
    def share(x):
        return trunk*(.5+(x-63.)/L)
    cable,tails = external()
    # Midpoint of H-TEE x60.90...67.85. Bound a change to either saddle end.
    return dict(Boot=boot,CaseMain=cable,CaseTails=tails,Export=branch,TestLink=link,
                Spur=spur,Saddles=saddles,Near=share(64.375),Far=trunk-share(64.375),
                TrunkLow=share(60.90),TrunkHigh=share(67.85),F101cold=3.55,BranchCold=21.)


def flow(z):
    data = read(HERE.parent/'Power'/'Demand.csv')
    assert len(data)==432
    failed12 = failed15 = 0
    for trio in batched(data,3):
        assert [r['Station'] for r in trio]==['S01','S02','S03']
        assert len({tuple(r[k] for k in CASES) for r in trio})==1
        for i,r in enumerate(trio):
            assert r['State']=='HOLD' and float(r['NTS_AC_W'])==450.
            pack,gross,net,a = [float(r[k]) for k in
                ('J7840_K402_A','K501_F501_F1101_A','J7844_J554_A','Trunk_to_NTS_A')]
            b = float(trio[i+1]['Trunk_to_NTS_A']) if i<2 else 0.
            assert abs((a-b)-net)<2.e-6
            assert abs((gross-net)-float(r['P1_bias_A']))<2.e-6
            assert abs(float(trio[0]['Trunk_to_NTS_A'])-float(r['NTS_DC_A']))<2.e-6
            def losses(amps,*names):
                return amps**2/1000.*sum(z[n] for n in names)
            lead = losses(pack,'CaseMain','CaseTails')
            boot = losses(pack,'Boot')
            export = losses(gross,'Export','TestLink')
            tee = losses(net,'Spur','Saddles')
            trunk = losses(a,'Near')+losses(b,'Far')
            spread = (z['TrunkHigh']-z['TrunkLow'])*(a*a-b*b)*TEMP/1000.
            installed = boot+export+tee+trunk
            assert gross < 7.5 and installed>0. and spread>0.
            failed12 += pack>12.
            failed15 += pack>15.
            yield [*[r[k] for k in CASES], r['Station'], *map(m,(
                pack,gross,net,a,b,12.-pack,15.-pack,7.5-gross,boot*TEMP,export*TEMP,
                tee*TEMP,trunk*TEMP,spread,installed,installed*TEMP,lead*TEMP,
                pack*(z['Boot']+z['CaseMain']+z['CaseTails'])*TEMP,
                losses(pack,'F101cold'),losses(gross,'BranchCold'),
                pack**2/1000.,gross**2/1000.)), 'HOLD']
    assert 0 < failed15 <= failed12 < len(data)
    print('Mean demand above 12 A holder and 15 A link guidance:',failed12,failed15,'of',len(data))


def curve(p, plans, step):
    # All metal, recessed insulation and exposed soldered ends.
    path=[e for _,e,_ in along(p,plans)]
    return np.vstack([e.chords(sag=step/10.,step=step)[:-1] for e in path]
                     +[path[-1].at(path[-1].l)[None,:]])


def close(a,b,step,dip=0.):
    """Linear return. A midpoint offset probes sensitivity to closure choice."""
    def leg(p,q):
        return np.linspace(p,q,int(np.ceil(np.linalg.norm(p-q)/step))+1)[1:-1]
    offset=(b[-1]+a[0])/2.-np.array([0.,0.,dip])
    return np.vstack([a,leg(a[-1],b[0]),b,leg(b[-1],offset),offset[None,:],leg(offset,a[0]),a[0]])


def inductance(vertices, radius):
    # Neumann midpoint quadrature with conductor-radius regularisation, free air.
    # μ0/4π times mm gives 0.1 nH. Finite radii make the self terms integrable.
    assert np.linalg.norm(vertices[-1]-vertices[0])<1.e-6
    d=np.diff(vertices,axis=0)
    assert np.min(np.linalg.norm(d,axis=1))>1.e-6
    mid=vertices[:-1]+.5*d
    total=0.
    for i in range(0,len(d),64):
        v=mid[i:i+64,None,:]-mid[None,:,:]
        dist=np.sqrt(np.einsum('ijk,ijk->ij',v,v)+radius**2)
        total += np.sum((d[i:i+64]@d.T)/dist)
    return total*.1


def pulse(items,plans):
    theta=np.linspace(0.,2.*pi,1001)
    circle=np.column_stack([25.*np.sin(theta),25.*np.cos(theta),0.*theta])
    check=inductance(circle,.60)
    analytic=4.*pi*.1*25.*(log(8.*25./.60)-2.)
    assert isclose(check,analytic,rel_tol=.005)
    print('Circular-filament check nH',round(check,4),round(analytic,4))
    timeline,=[r for r in read(ROOT/'electronics'/'Control'/'Timers.csv') if r['Trigger']=='D1']
    seconds=float(timeline['Nominal_us'])/1.e6
    source={r['Screen']:r for r in read(ROOT/'electronics'/'Power'/'Pulse.csv')}
    p,q=items['RH_R415_1'],items['RH_R415_2']
    assert p.stock==q.stock==WIRE[18]
    rp=(p.cut+q.cut)*p.stock.resistance*TEMP/1.e6
    last={}
    for step in (.4,.2,.1):
        a,b=curve(p,plans,step)[::-1],curve(q,plans,step)
        for dip in (0.,10.):
            v=close(a,b,step,dip)
            area=np.linalg.norm(np.cross(v[:-1],v[1:]).sum(axis=0))/2.
            for exponent in (0.,-.25):
                radius=.5*p.stock.metal*exp(exponent)
                L=inductance(v,radius)
                key=(dip,exponent)
                if key in last:
                    assert abs(L-last[key])/L < .01
                last[key]=L
                for volts in (12,24,26.8):
                    i=volts/(5.6*.99+rp)
                    assert abs(volts/(5.6*.99)-float(source[str(volts)+' V current']['High']))<1.e-5
                    yield [volts, step,dip,*map(m,(radius,area,L,rp*1000.,i,
                          i**2*rp*seconds*1000.,.5*L*i**2/1000.,L*i/20.,L*i/100.)),'HOLD']


def main(write):
    plans,items,_=prepare()
    z=paths(items)
    record('PathsR','Path mOhm20 mOhm85 State',
           ([n,m(r),'' if n.endswith(('Cold','cold')) else m(r*TEMP),'HOLD'] for n,r in z.items()),write)
    record('Transport',' '.join(CASES)+' Station Pack_A Fuse_A Spur_A Near_A Far_A FH101Room_A '
           'F101Room_A BranchRoom_A Boot85_W Export85_W Tee85_W Trunk85_W TrunkSpan85_W '
           'Fixed20_W Fixed85_W Case85_W BatteryPair85_mV F101Cold_W BranchCold_W '
           'BatteryPer_mOhm_W BranchPer_mOhm_W State',flow(z),write)
    record('Pulse','V Step_mm ReturnDip_mm Radius_mm VectorArea_mm2 Air_nH Pair85_mOhm '
           'Pulse_A Wire_mJ Air_uJ V20ns V100ns State',pulse(items,plans),write)


if __name__=='__main__':
    assert sys.argv[1:] in ([], ['--write'])
    main(bool(sys.argv[1:]))
