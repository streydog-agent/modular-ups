#!/usr/bin/env python3
"""Independent A1–B7 integration challenges. Host computation only."""
import argparse
from collections import Counter
import csv
import io
import math as m
import os
from pathlib import Path
import subprocess as sp
import sys
from tempfile import TemporaryDirectory
from time import monotonic

sys.dont_write_bytecode = True
os.environ['OPENBLAS_NUM_THREADS'] = '1'
HERE = Path(__file__).resolve().parent
B = HERE.parent
ROOT = B.parents[1]
sys.path.insert(0, str(B/'stability'))
from model import BUILT, TRIAL, Engine, replace
sys.path.insert(0, str(B/'startup'))
import run as b4

def rows(path):
    with (B/path).open() as src:
        return list(csv.DictReader(src))

def one(path, /, **keys):
    result, = [r for r in rows(path) if all(r[k]==v for k,v in keys.items())]
    return result

def close(a, b, err=1e-6):
    assert abs(float(a)-float(b)) < err, (a,b)

def compare(name, header, cases, write):
    stream=io.StringIO()
    writer=csv.writer(stream,lineterminator='\n')
    writer.writerow(header.split()+['authority'])
    for c in cases:
        assert len(c)==len(header.split())
        writer.writerow([f'{v:.6f}' if isinstance(v,float) else v for v in c]+['HOLD'])
    path=HERE/name
    data=stream.getvalue().encode()
    if write:
        path.write_bytes(data)
    assert data==path.read_bytes(), name
    print(f'{name}: {len(stream.getvalue().splitlines())-1} comparisons')

def receipt(tmp, prior, packet):
    """Use only the B6 step/age substitutions in a temporary second receiver."""
    wire=b4.wire
    wire.headers(tmp)
    p=packet
    assert len(p)==225 and p[0]==0
    ready=p[77:93]+(540).to_bytes(2,'little')+p[95:97]
    msg=dict(sample=p[1:25],offer=p[25:57],commit=p[57:77],
             ready=[wire.encode(wire.READY+j,ready) for j in (1,2)],
             stored=[p[125:145],p[145:165]],seen=[p[165:185],p[185:205],p[205:225]])
    init=wire.initializer
    content=('static const Fixture pickup={.cold={.session='+str(wire.SESSION)+'ULL,'
             '.epoch=11500,.roster='+str(b4.ROSTER)+'u,.prior='+init(prior)+','
             '.ceiling={540,540,540,0},.n=3,.leader=3,.pilot=2,.age=123},\n')
    (tmp/'appointment.h').write_text(content+''.join('.'+k+'='+init(v)+',\n' for k,v in msg.items())+'};\n')
    net=B/'network'
    src=(net/'round.c').read_text()
    cc=['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-fsanitize=undefined',
        '-fno-sanitize-recover','-I',tmp,'-I',net,HERE/'receipt.c']
    for stress in (False, True):
        if stress:
            assert src.count('r->prior[i]+STEP')==src.count('now+10>slot+137')==1
            src=src.replace('r->prior[i]+STEP',
                 'r->prior[i]+(r->n==3 && !r->origin && r->epoch>11498 ? 300u:STEP)')
            src=src.replace('now+10>slot+137','now+50>slot+177')
        (tmp/'round.c').write_text(src)
        sp.run([*cc, '-DLIVE_STRESS' if stress else '-UBASE', tmp/'round.c',
                '-o',tmp/'check'],check=True)
        sp.run([tmp/'check'],check=True)
    # B4 originally used 13.707 mΩ. Same 1 A report and 144 mV negative offset.
    frame=b4.observation(1992,47350,1000)
    assert b4.check_shadow(frame,1992,47206,196)
    close(b4.R_SENSE,.013707)
    assert abs(47206-47350-(2*.004+.002+.009307)*1000)>.160*1000

def phases(tmp):
    ivl=os.environ.get('IVL_PATH')
    flags=['-B',ivl] if ivl else []
    sp.run(['iverilog', *flags, '-g2012','-s','withdraw','-o',tmp/'test',
            HERE/'withdraw.sv', ROOT/'firmware/sync/station.v'],check=True)
    records=sp.check_output(['vvp',tmp/'test'],text=True)
    samples=sorted(tuple(map(int,s.split())) for s in records.splitlines()
                   if s.strip() and s.strip()[0].isdigit())
    assert [s[0] for s in samples]==list(range(16))
    assert max(s[2] for s in samples)==6331
    for case,opened,delay in samples:
        yield (case%8, int(case>=8), opened, delay, 120000-delay)

def pickups(engine, tmp):
    """Recover a natural live transition, avoiding the forced post-fault injection."""
    for label,c in [('B6',TRIAL),('B7',BUILT)]:
        d=engine.run(replace(c,event=60100,angle=m.pi/3,duration=70100))
        i=6900  # records are end-of-interval
        prior=list(map(int,d['q'][i-1]))
        next_cmd=list(map(int,d['q'][i]))
        assert d['us'][i]==69010 and prior[1]==72 and next_cmd[1]==372
        assert prior[::2]==next_cmd[::2]
        if label=='B7':
            receipt(tmp, prior, b4.packet(11500,0,d['vb'][i],d['isum'][i],d['io'][i],next_cmd))
        # S03 loss plus sink rejection, actual loaded state with two remaining.
        x=replace(c,fail=3,event=68880,early=8780,angle=m.pi/3,
                  release=68880,duration=74000,stale=120)
        for delay in [80,120,130,1940,1950,1960]:
            y=engine.run(replace(x,clear=delay))
            assert all(y["q"][6887]==prior)
            assert y['latch'][-1]==68880 and y['off'][-1]==7
            assert y['q'][-1].max()==0
            assert y['q'][i,1]==(372 if delay>120 else 0)
            last=max(t for t,j in zip(y['us'],y['leg']) if j.sum()>0)
            yield (label,delay,*prior,int(y['q'][i,1]),float(last-68880),
                   float(y['hv'][6888:].max()),max(0,delay-120)*26.8*300*1.01/64/1000)

def cold(engine):
    # Move the new shunt, timing and asymmetric B7 network into B6's
    # low-resistance cold stress. No extra diode drop on a skipped cycle.
    for gap in [.75,1.35,2.,2.255453,2.65]:
        for body in [0.,.85]:
            c=replace(BUILT,battery=25.9,gain=.99,resistance=0.,vstart=25.9-gap,
                      pilot=1,event=2998500,duration=50000,dt=1.,wire=.020,
                      branch=.080,tank=177.756,bulk=1324.55,fold=.75,drop=.25,body=body)
            a=engine.run(c)
            i=a['raw'][:,1].argmax()
            hi=a['raw'][i,1]
            branch=a['branch'][:,1].max()
            if gap==.75: assert hi<4 and branch<2
            if gap==2.255453 and not body:
                assert hi>16 and branch>8.7 and a['q'][i,1]==64
            yield (gap,body,int(a['us'][i]),int(a['q'][i,1]),float(hi),float(branch),
                   float(a['pk'][:,1].max()),float(12.658513-hi),float(7.330657-branch))

def loss(engine):
    # Missing sensor means we cannot use PA1 to shorten the simulated lease.
    # Actual S03 loss. Branch/coil separation is imposed by time, not predicted.
    for cap in [10000., 0.]:
        for loaded in [True, False]:
            for delay in [1940.,1960.,3322.906,30000.]:
                c=replace(BUILT,prime=1,probe=540,event=37500,duration=71500,hard=0.,
                          battery=25.9,resistance=0.,gain=.99,fail=3,cf=cap,clear=delay,
                          release=99999999 if loaded else 37500)
                a=engine.run(c)
                k=3750
                times=a['us'][k:]-c.event
                assert (a['q'][k:,:2]<=540).all() and a['latch'][-1]==37500
                last=max((t for t,j in zip(times,a['leg'][k:]) if j.sum()>0),default=0)
                warn=next((t for t,v in zip(times,a['pin'][k:]) if v<45),'') if loaded else ''
                cut=next((t for t,v in zip(times,a['pin'][k:]) if v<=41),'') if loaded else ''
                stopped=int(a['off'][-1]==7 and not a['leg'][-1].any())
                if delay<30000:
                    assert stopped and last<=delay+20 and (cut=='' or last<cut)
                yield (int(cap),int(loaded),delay,stopped,float(last),float(times[-1]),warn,cut,
                       float(a['hv'][k:].max()))

def escape():
    # Independently recompute through dE/Vmin. Winding and full launch-tail
    # work are additional to injection throughout this time.
    rf=max(float(r['HV_RF_max_mV']) for r in rows('stability/Ripple.csv')
           if r['profile']=='trial')*1e-3
    tail=float(rows('storage/Pending.csv')[-1]['tail_J'])
    watts=3*26.8*(540*1.01/64+.6)
    for name,n,late,adder,wire in [
            ('trimmed',6,0.,0.,.1),('plus 10us',6,10.,0.,.1),
            ('plus 100us',6,100.,0.,.1),('plus 110us',6,110.,0.,.1),
            ('one missing',5,0.,0.,.1),('2mV additional',6,0.,2.,.1),
            ('path change',6,0.,0.,.150),('lease only',6,1960-284.906,0.,.1)]:
        t=284.906+late
        trip=51.10+32.6*adder/1000
        work=watts*t*1e-6+tail
        rise=work/(.0064*n*47)
        end=trip+rf+wire+rise
        room=51.760183-end
        if name=='trimmed':
            close(1000*room,one('stability/Escape.csv',case='trimmed late')['OVPA_room_mV'])
        assert (room>0)==(name in ('trimmed','plus 10us','plus 100us'))
        yield name,n,t,trip,work,rise,rf,wire,end,room*1000,room*47*n*.0064*1e6/watts

def impedance():
    # Stiff 47.6 V source, line R,L, shunt series r,C and ideal CPL.
    # Solve for both poles analytically. This is a possible input, not OEM data.
    for wire,lead,c,esr in [(20,20,47,2),(70,.5,10,2),(70,5,10,2),
                            (70,5,22,2),(70,5,10000,20),(70,.5,10000,20)]:
        R,L,C,r=wire/1e3,lead/1e6,c/1e6,esr/1e3
        p=450/.91
        v=(47.6+m.sqrt(47.6**2-4*R*p))/2
        g=p/v**2
        critical=L*g/(R+r-R*r*g)
        a,b,d=L*C*(1-r*g),C*(R+r-R*r*g)-L*g,1-R*g
        pole=(-b+m.sqrt(max(b*b-4*a*d,0)))/(2*a)
        assert (pole>0)==(C<critical)
        if wire==20:
            close(pole,one('stability/Impedance.csv',case='low damping')['stiff_source_pole_per_s'])
        yield wire,lead,c,esr,v,-1/g,critical*1e6,pole

def delivery():
    from spectrum import bank
    ref=one('stability/Power.csv',case='B7 adverse')
    src=float(ref['source_low_W'])
    # Recheck 1+2+3 branch currents. 9.307 mΩ SUM path remains in bank.steady.
    trunk=(14*BUILT.pitch+9*BUILT.common)*float(ref['branch_RMS_upper_A'])**2
    close(trunk,ref['trunk_W'])
    r=.4+4/36+.0036+.030
    v=116.4
    need=v*(v-m.sqrt(v*v-4*r*450))/(2*r)+.1
    outlet=one('startup/Outlet.csv',path='guard catalog',source_V='116.400000')
    close(need,outlet['required_OEM_W'])
    dcl=bank.DCL
    try:
        bank.DCL=BUILT.leakage
        for eta in [.91,.88,.85]:
            for p in [450.,need]:
                q=bank.steady([(.0064/.0068,.4)]*6,.070,1.,eta,p)
                hot=q['P']-p/eta
                useful=(p-.1)*(1-r*(p-.1)/v**2)
                room=src-trunk-q['P']
                # Pessimistically charge out-of-study extra control load once
                # and wholly subtract clamp comparison leakage from delivery.
                extra=.084/.80+3*26.8*.0201
                if eta==.91 and p==450:
                    close(q['P'],ref['required_W'])
                    close(useful,outlet['useful_W'])
                else:
                    assert room<0.
                yield (eta,p,useful,q['P'],trunk,hot,q['path'],q['feed'],
                       m.sqrt((q['load']**2).mean()),room,room-extra)
    finally:
        bank.DCL=dcl

def faults():
    # Same six-can high-C, low-R witness. Deduct no reaction by contacts or
    # fusible links. Use 47.6 V and the independent high-voltage stress.
    for v in [47.6,51.10,66.]:
        for name,n,ext in [('collector short',6,0.),('P1 short',6,.00575),
                           ('internal can short',5,.012)]:
            path=(.005+.008+.004)/n+.0005+ext
            work=.5*n*.0144*v*v
            peak=v/path
            if v==66:
                ref=one('fit/Prospective.csv',bank='B6',fault=name,ESR_mohm='5.000000')
                close(peak,ref['peak_A'])
                close(work/path,ref['total_A2s'])
            yield name,v,n,path*1e3,peak,work,work/path,work/path/n**2

def packing():
    pack=[r for r in rows('fit/Gauges.csv') if r['pose']=='Packed']
    modules=Counter(r['module'] for r in pack)
    assert modules==dict(Case=33,S01=109,S02=109,S03=109,T01=5,T02=5,T03=5,
                         Key=13,OEM=7,DC=66,AC=23)
    item=lambda mod: Counter((r['item'],r['dx_mm'],r['dy_mm'],r['dz_mm'])
                            for r in pack if r['module']==mod)
    assert item('S01')==item('S02')==item('S03')
    required={('OEM','NTS-450-148GFCI'), ('AC','PE stud and permanent bond'),
              ('AC','guarded outlet')}
    for n in range(1,4):
        required.update(('S%02d'%n,name) for name in
                   ['Power','Control','F501 FEC and boot','F1101 FEC and boot',
                    'A P2','B P2','K502 G9EJH','P2 through and tee'])
        required.update(('T%02d'%n,s+' jaw and keeper') for s in ['positive','negative'])
        for fuse in ['F501','F1101']:
            one('fit/Service.csv',station='S%02d'%n,action=fuse+' isolated pull')
    for n in range(1,7):
        required.update([('DC',f'C210{n} LLS1K103'),('DC',f'F211{n}, bleed and test')])
    present={(r['module'],r['item']) for r in pack}
    assert required<=present
    for element in required:
        assert not required<=present-{element}
    for pose in ['Packed','Deployed']:
        harness=[r for r in rows('fit/Harness.csv') if r['pose']==pose]
        assert len(harness)==12 and all(r['min_R_mm']=='straight' or float(r['min_R_mm'])>=float(r['trial_R_mm']) for r in harness)
        assert {r['cable'] for r in harness}=={f'T0{i}{s}' for i in range(1,4) for s in '+-'} | {
            'DC+','DC-','PE','DC logic','AC L N PE','RC and optical'}
    # Span over actual absolute positions including hardware.
    def span(k):
        lo=min(float(r[k]) for r in pack)
        hi=max(float(r[k])+float(r['d'+k]) for r in pack)
        return hi-lo
    spans=tuple(span(k+'_mm') for k in 'xyz')
    assert spans==(394.,328.,266.)
    part=min(rows('fit/Partitions.csv'),key=lambda r:float(r['external_L']))
    thin=tuple(int(part['external_'+k]) for k in 'abc')
    solids=sum(int(r['count'])*m.prod(int(r[t]) for t in 'XYZ') for r in rows('fit/Reduction.csv'))
    assert solids==22915128
    tol=[2.1,1.9,1.8]
    # Hölder product inequality with 6 mm per side on the thin-rim screen.
    add=m.cbrt(m.prod(12*1.0028+u+1+.6+.2 for u in tol))
    minimum=(1.0028*m.cbrt(solids)+add)**3
    maximum=((m.cbrt(20e6)-add)/1.0028)**3
    assert minimum>27e6 and maximum<16.574e6
    for label,size,lip in [('B7 upper',spans,1.5),('mated drawers upper',thin,.6),
                  ('compressed upper',(344,250,228),.6),('new empty gauge',(344,250,221),.6)]:
        outer=[x*1.0028+u+1+lip+.2 for x,u in zip(size,tol)]
        volume=m.prod(outer)/1e6
        if label!='new empty gauge':
            close(volume,one('fit/Case.csv',configuration=label)['litre'])
        else:
            assert volume<20<solids/1e6
        yield (label,*size,*outer,volume,solids/1e6,minimum/1e6,maximum/1e6)

def weld():
    # Single shorted low switch plus independent front withdrawal. A dead
    # Kelvin channel cannot shorten either a watchdog or the B2 raw trip.
    sys.path.insert(0, str(B/'storage'))
    import surge
    blind=one('phase/Veto.csv',case='common pad blind')
    assert blind['demand_direct_stop']=='0' and float(blind['net_A'])==0.
    for lag in [9.,281.906,1600.+281.906]:
        for inductance in [8.1,6.5,3.0]:
            s=surge.welded(rw=.012,leg=inductance,lag=lag)
            if lag==9 and inductance==8.1:
                close(s['end_us'],one('phase/Weld.csv',case='1 mOhm')['end_us'])
            assert (s['end_us']>1960)==(lag>1600.)
            yield (lag,inductance,s['cut_us'],s['end_us'],s['peak_A'],s['winding_A2s'],
                   s['D501_pk_A'],s['pin_1_with_L_V']*1000,1960-s['end_us'])

def timing():
    slow,fast=1-103e-6,1+103e-6
    # Apertures are scheduled with reference to the same RF epoch.
    for signal in ['bank','SUM','LOAD','AUX','pilot_VBUS']:
        row=one('network/Ages.csv',input=signal,n='3')
        look=float(row['lookback_us'])
        yield signal,(1358+look-1)/fast,(1362+50+look+1)/slow
    # Distinguish completed pairs, actual command edges and earlier samples.
    yield 'paired receipt interval',(1500-4)/fast,(1500+4)/slow
    yield 'applied edge interval',(1500-4-50)/fast,(1500+4+50)/slow
    yield 'CPU progress interval',105/fast,145/slow
    yield 'full epoch',1500/fast,1500/slow
    yield 'paired receipt expiry',1600/fast,1600/slow
    yield 'old extended command age','',(125+1362+50+1500)/slow
    yield 'expiry with withdrawal and winding','',1600/slow+284.906+10.
    yield 'late 1640 detector allowance and winding','',1640+284.906+10.
    assert 1600/fast>(1500+4+50)/slow and 1600/slow<1640
    # A free-running external one-shot with 5.1% uncertainty cannot
    # satisfy both endpoints of this narrow detector interval.
    assert 1560/.949>1640/1.051
    assert m.ceil(540*100/160)==m.floor(541*100/160)==338
    assert 1e9/160e6*16==100.

def precharge():
    # Passive RC to maximum post. Charge draw is constant, no hidden timer
    # restarts. Test early, revised and leakage-sensitive launch times.
    high=one('phase/Timers.csv',case='revised bank')
    close(float(high['short_ms']),2**21*3*.97*.99*.989/1000)
    close(float(high['long_ms']),2**21*3*1.03*1.01*1.011/1000)
    for load in [.026,.02848261,.030,.033,.038]:
        for t in [3.6,5.4,float(high['short_ms'])/1000-.100]:
            r,c,v=8.49,.0866,26.8
            delta=r*load+(v-r*load)*m.exp(-t/(r*c))
            earliest=m.inf if r*load>=.24 else -r*c*m.log((.24-r*load)/(v-r*load))
            if load==.03 and t==5.4:
                close(delta,.27185)
                assert delta+.04>.280
            yield (load*1e3,t,delta,delta+.040,.280-delta-.040,
                   earliest if m.isfinite(earliest) else 'never',
                   .320/.080,.320/.050,.320/.020)


def options():
    # Positive bank match at a high-R 26.8 V post, independent of the
    # demagnetization test. Reuse dimensions of the two existing arms.
    cutoff=float(one('phase/Timers.csv',case='revised bank')['short_ms'])/1e3
    for name,arm,t,error in [('B6',3.9,5.4,.04),('C input',3.9,5.75,.01),('lower R',3.3,5.4,.04)]:
        r=2*arm*1.05+.30
        for high in [.0386,.0602,.0722,.0866]:
            for dark in [.030,.033]:
                f=m.exp(-t/(r*high))
                gap=r*dark*(1-f)+26.8*f
                allowable=(.28-error-26.8*f)/(r*(1-f))
                # Independent worst corners for the slope comparator.
                lo=(23.9-r*dark)*(1-m.exp(-.09/(r*high)))
                hi=26.8*(1-m.exp(-.09/(2*.95*arm*(high-.0002))))
                stress=26.8**2/(.95*arm)
                if name=='C input':
                    assert (gap+error<=.280)==(dark==.030)
                    assert 2.<lo<hi<14. and cutoff>t+.100
                yield (name,arm,t,high*1000,dark*1000,error*1000,gap*1000,
                       (.28-gap-error)*1e3,allowable*1000,(cutoff-t-.1)*1e3,lo,hi,stress)

def contacts():
    records=rows('fit/Return.csv')
    for loc in sorted({r['section'] for r in records}):
        observed={r['state']:r for r in records if r['section']==loc}
        for state in ['intact','open','open plus two grounds','open plus C4 bonds']:
            r=observed[state]
            low,high=[float(r[x]) for x in ('test_low_mV','test_high_mV')]
            resistance={'intact':.002,'open':None,'open plus two grounds':.002,
                        'open plus C4 bonds':.120}[state]
            expected=250 if resistance is None else resistance*100
            close(low,expected-.025)
            close(high,expected+.025)
            assert (low==.175)==(state in ('intact','open plus two grounds'))
            yield loc,state,low,high,15**2*resistance if resistance else '',r['outcome']


def contracts(native=None):
    routes=rows('review/Routes.csv')
    by_name={r['id']:r for r in routes}
    assert len(by_name)==len(routes)
    pairs=rows('review/Pairs.csv')
    assert len({r['power'] for r in pairs})==len({r['control'] for r in pairs})==len(pairs)==44
    assert all(r['authority']=='HOLD' and None not in r for r in routes+pairs)
    assert all(r['route'] in by_name for r in pairs)
    assert all((B/r['source']).is_file() for r in routes)
    # Compare independently allocated U1802 roles against A3, B4 and B5.
    pins={}
    for stage in ['timing','startup','network']:
        for r in rows(stage+'/Pins.csv'):
            if r['device']!='U1802':
                continue
            nums=(r.get('pin_order') or r['pins']).split()
            nets=(r.get('trial_nets') or r['nets']).split()
            for pin,name in zip(nums,nets,strict=True):
                assert int(pin) not in pins
                pins[int(pin)]=name
    for n,name in {1:'PRE_REQ',2:'MAIN_REQ',4:'K_OUT_REQ',32:'ALLOW_A',62:'ALLOW_B',
                   63:'LOCAL_PRE_OK',85:'RAW_SDA',86:'RAW_SCL',87:'CMD_DIG'}.items():
        assert n not in pins and any(r['signal']==name for r in pairs)
        if n==87:
            assert 'U1802.87 ' in by_name[name]['producer']
        if n<85:
            entry=by_name[name]
            assert 'U1802.'+str(n)+' ' in entry['producer']+' '+entry['consumer']
        pins[n]=name
    assert pins[27]=='BANK_PRE_REQ' and pins[31]=='BANK_PRE_OK' and pins[49]=='END_ACTIVE'
    # Optional C1 reconciliation, requiring the published native endpoint CSV.
    # Names in Pairs are on Control. Power aliases are explicit.
    if native:
        with Path(native).open() as f:
            peers=[r for r in csv.DictReader(f) if r['Mate'].startswith('Control.')]
        direct={r['Power']:r for r in peers}
        assert len(direct)==len(peers)==len(pairs)
        for r in pairs:
            q=direct[r['power']+'.1']
            assert q['Mate']=='Control.'+r['control']+'.1' and q['Remote_net']==r['signal'], (r,q)
            assert q['State']=='HOLD' and q['Net']=={
                'EN_PWM':'EN_REQ_IN','V5':'SYS5','PERMIT':'CONTACT_ARM'}.get(r['signal'],r['signal'])
    print(f'{len(pairs)} Power to Control pairs, {len(routes)} trial functions, no duplicate reservations.')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check',action='store_true')
    mode.add_argument('--write',action='store_true')
    p.add_argument('--ports',help='optionally check a C1 Power endpoint CSV')
    opt=p.parse_args()
    if not __debug__:
        p.error('Assertions required')
    def output(name,fields,cases):
        compare(name+'.csv',fields,cases,opt.write)
    start=monotonic()
    contracts(opt.ports)
    output('Occupancy','case a_mm b_mm c_mm upper_a_mm upper_b_mm upper_c_mm upper_L solid_L thin_lower_L max_solid_L',packing())
    output('Returns','section case test_low_mV test_high_mV at_15A_W indication',contacts())
    output('Delivery','eta OEM_W outlet_W need_W trunk_W endpoint_heat_W dock_W SUM_W F2401_RMS_A room_W with_extras_W',delivery())
    output('Short','case V n loop_mOhm peak_A stored_J A2s F211_source_A2s',faults())
    output('Impedance','R_mOhm L_uH C_uF ESR_mOhm Vpin negative_R lower_C_uF dominant_per_s',impedance())
    output('Escape','case n us trip_V work_J rise_V RF_V lead_V local_V room_mV room_us',escape())
    output('Weld','delay_us L_uH feed_cut_us winding_zero_us peak_A A2s D501_A Kelvin_mV room_us',weld())
    output('Match','dark_mA t_s true_V indicated_high_V room_V guaranteed_s at_80mOhm_A at_50mOhm_A at_20mOhm_A',precharge())
    output('Options','case arm_ohm t_s C_mF dark_mA error_mV true_mV room_mV max_dark_mA timer_room_ms slope_low_V slope_high_V single_fault_W',options())
    output('Timing','case earliest_us latest_us',timing())
    with TemporaryDirectory() as d:
        tmp=Path(d)
        engine=Engine(tmp)
        output('Vote','case withdrawal_us q1 q2 q3 next2 last_winding_us local_max_V extra_mJ',pickups(engine,tmp))
        output('Loss','appliance_uF live withdrawal_us stopped last_winding_us end_us below_45_us at_41_us local_max_V',loss(engine))
        output('Start','gap_V skip_drop_V post_peak_us actor_counts post_A export_A leg_A post_room_A export_room_A',cold(engine))
        output('Clock','case stuck_high phase_ns detection_ns to_boundary_ns',phases(tmp))
        ivl=os.environ.get('IVL_PATH')
        flags=['-B',ivl] if ivl else []
        sp.run(['iverilog',*flags,'-g2012','-s','age','-o',tmp/'age',
                HERE/'age.sv',B/'network/run_rx.v'],check=True)
        sp.run(['vvp',tmp/'age'],check=True)
    print(f'B8 host challenges completed in {monotonic()-start:.1f} s. HOLD.')

if __name__=='__main__':
    main()
