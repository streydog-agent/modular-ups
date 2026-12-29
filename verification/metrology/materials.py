"""Purchased shunt assignments and independent screen. All coordinates in millimetres."""
from itertools import product
from math import sqrt
from collections import defaultdict
from peer import data, original_rows

# ref, shunt mΩ, force high, force low, sense high, sense low,
# receiver high and low pads, independent hardware or readback branch.
PATHS={
 'R9670':(2,'DIR_P','PRE_P','AKP','AKN','R97000.1 U97000.8','R97001.1 U97000.1','S4 AI, aggregate comparator and diagnostic'),
 'R9672':(5,'PRESS_N','PORT_N','CKP','CKN','R97010.1 U97001.8','R97011.1 U97001.1','S4 CI, starter return and ARM proof'),
 'R8400':(2,'RAW_IN','BAT_RAW','POST_KP','POST_KN','TP8401.1 R8401.1 U8401.8','TP8402.1 R8402.1 U8401.1','POST_I, POST_AVG, U531 and U8211.B'),
 'R501':(5,'LV_FAST','L_IN','CSB1','CSA1','J566.1 R8210.1 U8210.8','J567.1 R8211.1 U8210.1','M1 R98050/54, U8211.A, U8403 average'),
 'R591':(5,'L_IN','L1_IN','BR_B1_K','BR_A1_K','X99210.2 R572.1 U501.35','X99210.1 R571.1 U501.36','M1 R98010/14, boost CSB1 minus CSA1'),
 'R592':(5,'L_IN','L2_IN','BR_B2_K','BR_A2_K','X99220.2 R672.1 U501.2','X99220.1 R671.1 U501.1','M1 R98030/34, boost CSB2 minus CSA2'),
 'R502':(2,'OUT_AN','OUT_K','OUT_KP','OUT_KN','TP1203.1 R530.1 U505.8','TP1202.1 R531.1 U505.1','BR_I, U530 crest, U536 RMS and U539 reverse')}
CSS=('R501','R591','R592')
MPNS={ref: ('CSS4J-4026K-5L00F' if ref in CSS else f'WSK2512{v[0]}L000DEA')
      for ref,v in PATHS.items()}
# The numeric M1 pad order follows the existing Front register. CHASSIS does
# not occur at these pins. The opposite sense lands face opposite long edges.
WSK={2:('WSK2512_2m_M1',3.30,1.65),5:('WSK2512_5m_M1',2.29,3.68)}


def pads(ohms):
    _,a,gap=WSK[ohms]
    b,c,d,e=3.30,.76,.51,1.70
    for side in (-1,1):
        n=1 if side==-1 else 3
        yield n,side*(a+gap)/2,side*(d+c)/2,a,b-c-d
        yield n+1,side*(2*a+gap-e)/2,-side*(b-c)/2,e,c


def footprint(ohms):
    name,a,gap=WSK[ohms]
    # Land and body envelope only. No stencil or paste aperture approval.
    out=[f'(footprint "{name}" (version 20241229) (generator "pcbnew") (layer "F.Cu")',
         f'  (descr "WSK2512 {ohms}m. Vishay 30108 page 2. 1/3 force 2/4 sense. HOLD")',
         '  (tags "four terminal Kelvin") (attr smd)',
         '  (property "Reference" "REF**" (at 0 -2.75) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))',
         f'  (property "Value" "{name}" (at 0 2.75) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))',
         '  (fp_rect (start -3.175 -1.59) (end 3.175 1.59) (stroke (width 0.1) (type default)) (fill none) (layer "F.Fab"))',
         '  (fp_rect (start -4.4 -2) (end 4.4 2) (stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd"))',
         '  (fp_line (start -4.1 -1.84) (end -3.3 -1.84) (stroke (width 0.12) (type default)) (layer "F.SilkS"))']
    for k,x,y,w,h in pads(ohms):
        out.extend((f'  (pad "{k}" smd rect (at {x:g} {y:g}) (size {w:g} {h:g})',
                    '    (layers "F.Cu" "F.Paste" "F.Mask"))'))
    return '\n'.join(out+[')',''])


def station():
    return {r['ref']+'.'+r['pin']:r['net'].split('/')[-1] for r in original_rows('distribution/Pins.csv')
            if r['project']=='SharedStation'}


def distributed():
    """Check the current measurement and veto paths separately from M1/K1."""
    def pins(board, opened):
        rows = data('../electronics/'+board+'/Netlist.csv')
        assert {r['Ref'] for r in rows if r['Population']=='DNP'} == set(opened.split())
        return {r['Ref']+'.'+pin: net for r in rows for pin,net in
                (p.split('=',1) for p in r['Pin_nets'].split())}, {r['Ref']:r['Value'] for r in rows}
    power, pv = pins('Power','JP401 R90188 R90190 R90198 R91701 R97700 R97701 R97702')
    ctrl, cv = pins('Control','JP602 R31319 R535 R546 R8619 R91501 R91601')
    assert pv['R9670']=='WSK25122L000DEA' and pv['R502']=='WSK25125L000DEA'
    assert pv['R591']==pv['R592']=='CSS4J-4026R-1L00F'
    assert cv['U8401']=='INA241A3IDDFR' and cv['U505']=='INA241A2IDDFR'
    assert {'U90108','U98300','U8402'}.isdisjoint(cv)
    for net, terms in (
            ('PORT_P','J7840.1 R9670.1'), ('BAT_F','R9670.3 K402.3 K402.6 F9671.1'),
            ('P1','F9673.1'), ('OUT_AN','K501.2 R502.1'), ('OUT_F','R502.3 J7842.1'),
            ('B1_K','R591.2 R572.1'), ('A1_K','R591.3 R571.1'),
            ('B2_K','R592.2 R672.1'), ('A2_K','R592.3 R671.1'),
            ('CSB_PROT','R572.2 U501.35'), ('CSA_PROT','R571.2 U501.36'),
            ('CSB2_PROT','R672.2 U501.2'), ('CSA2_PROT','R671.2 U501.1')):
        assert all(power[pin]==net for pin in terms.split()), (net,terms)
    cuts=data('../physical/Harness/Cuts.csv')
    for net, sense, pad, test, resistor, input_net, amp in (
            ('SNS_HI','R9670.2','J7819','TP8401','R8401','MAIN_P','U8401.8'),
            ('SNS_LO','R9670.4','J7820','TP8402','R8402','MAIN_N','U8401.1'),
            ('OUT_KP','R502.2','J7821','TP1203','R530','BR_IN_P','U505.8'),
            ('OUT_KN','R502.4','J7822','TP1202','R531','BR_IN_N','U505.1')):
        assert power[sense]==power[pad+'.1']==ctrl[test+'.1']==ctrl[resistor+'.1']==net
        assert ctrl[resistor+'.2']==ctrl[amp]==input_net
        assert [(r['A'],r['B']) for r in cuts if r['Group']=='BR_'+net] == [
            ('Power.'+pad+'.1','Control.'+test+'.1')]
    for net, terms in (
            ('POST_I','U8401.5 U530.7 U530.10 U531.3 R721.1'),
            ('BR_I','U505.5 U530.5 U530.8'), ('POST_ADC','R721.2 C721.1 U701.10'),
            ('PACK_DAC','U701.18 R8403.1 R541.1'), ('PACK_SET','R541.2 C537.1 R722.1 U531.4'),
            ('SET_ADC','R722.2 C722.1 U701.17'), ('WD_KICK','U701.43 U1802.29'),
            ('MAIN_PEAK','U530.1 U1855.3'), ('MAIN_REVERSE','U530.13 U1856.1'),
            ('FAST_TRIP','U531.1 U1856.3'), ('STOP_N','U1855.5 U1856.2 U1856.5 U1802.15 U1880.6'),
            ('OUTPUT_DISABLE','U1880.8 U711.1 U711.19')):
        assert all(ctrl[pin]==net for pin in terms.split()), (net,terms)
    print('Distributed shunts, Kelvin pairs, DAC, readbacks and direct stops agree. HOLD.')


def paths():
    pins=station()
    # Control remap of R8210.1/R8211.1 is additionally verified on generated
    # PCB geometry by lands.py. Explicitly reject the archived force connection.
    control={r['reference']+'.'+r['pin']:r['net'] for r in data('../electronics/Pins.csv') if r['board']=='Control'}
    assert control['R8210.1']=='LV_FAST' and control['R8211.1']=='L_IN'
    control.update({'R8210.1':'CSB1','R8211.1':'CSA1'})
    front={r['Ref']+'.'+r['Pin']:r['Net'] for r in original_rows('interfaces/Pins.csv')
           if r['Ref'] in ('R8400','R502')}
    for key,n in front.items():
        assert pins[key]==n
    positions={r['ref']:r for r in data('../mechanical/reports/StationPositions.csv')}
    for ref,(m,p,n,h,l,a,b,consumers) in PATHS.items():
        css=ref in CSS
        if not css:
            assert positions[ref]['part']==MPNS[ref]
        neg,low=(4,3) if css else (3,4)
        for k,node in ((1,p),(neg,n),(2,h),(low,l)):
            assert pins[ref+'.'+str(k)]==node,(ref,k,node)
        for route,node,k in ((a,h,0),(b,l,1)):
            prev=route.split()[:-1]
            for t in prev:
                assert pins.get(t,control.get(t))==node,(t,node)
            end=route.split()[-1]
            at=prev[-1].split('.')[0]+'.2'
            assert pins.get(at,control.get(at))==pins.get(end,control.get(end)) is not None,(ref,end)
        for sign in (1,-1):
            land='WireHands:CSS4J_4026_K_Q01' if css else 'Metrology:'+WSK[m][0]
            yield ref,MPNS[ref],3,land,sign,1,p,neg,n,2,h,low,l,m*sign,a,b,consumers


def branches():
    # Coefficients in signed A/A. Independent test currents demonstrate each
    # contribution and the upstream blind draws without unintended cancellation.
    # Branches with a separate energy store are not inferred from another sensor.
    #                                 post 9670 9672 8400 501 591 592 502
    cases={'battery-side TVS or bias': (1,0,0,0,0,0,0,0),
           'BREF F9673':               (1,1,0,0,0,0,0,0),
           'Q9674 POST bias':          (1,1,0,0,0,0,0,0),
           'starter or ARM load':      (1,1,1,0,0,0,0,0),
           'PROT or BOOST_IN storage': (1,1,0,1,0,0,0,0),
           'L_IN floating bias':       (1,1,0,1,1,0,0,0),
           'phase 1 source':           (1,1,0,1,1,1,0,0),
           'phase 2 source':           (1,1,0,1,1,0,1,0),
           'input capacitor to PH1':   (0,0,0,0,1,1,0,0),
           'interphase circulation':   (0,0,0,0,0,1,-1,0),
           'D504 output only':         (0,0,0,0,0,0,0,1),
           'local dump or HV store':   (0,0,0,0,0,0,0,0)}
    for title,d in cases.items():
        for direction in (1,-1):
            yield title,direction,*(direction*t for t in d),('positive_test' if direction>0 else 'fault_only')


def vectors():
    cases=['battery-side TVS or bias','BREF F9673','Q9674 POST bias','starter or ARM load',
           'PROT or BOOST_IN storage','L_IN floating bias','phase 1 source','phase 2 source','D504 output only']
    rows={a:t[:-1] for a,k,*t in branches() if k==1}
    for label,amps in [('pilot',(.002,.045,.010,3.45,.02,0,1.,1.,0)),
                       ('run',(.002,.045,.010,0,.015,.033,5.7,5.752,5.1)),
                       ('sinking_starter',(.002,.045,.010,-1.,.005,.033,1.,1.,2.)),
                       ('reversed_pack',(-.002,.045,.010,-2.,-.01,.033,-3.,-4.,-1.))]:
        v=[sum(a*rows[c][i] for a,c in zip(amps,cases)) for i in range(8)]
        total,common,start,main,total_lv,p1,p2,out=v
        assert abs(total-common-amps[0])<1.e-10
        assert abs(common-start-main-amps[1]-amps[2])<1.e-10
        assert abs(total_lv-p1-p2-amps[5])<1.e-10
        yield label,*v,total+start,abs(start),'wrong_sum' if start else 'starter_open'


def shunts():
    # Fresh hot, then life excursions as separate rejection sensitivities.
    rms={'R9670':12.26,'R9672':11.1,'R8400':12.26,'R501':11.82,
         'R591':7.36,'R592':7.36,'R502':7.30}
    hard={'R9670':15.,'R9672':15.,'R8400':15.,'R501':17.,'R591':15.,'R592':15.,'R502':15.}
    for ref,(m,*_) in PATHS.items():
        css=ref in CSS
        rating=4 if css else 1
        tol=.01 if css else .005
        tcr=75 if css else (250 if m==2 else 35)
        life=.01 if css else .01+.5/m
        for t,end,load in product((70,85,105,125,130,150),(0,life),('rms','ceiling')):
            dt=abs(t-25)
            upper=m*(1+tol)*(1+dt*tcr*1.e-6)*(1+end)
            lower=m*(1-tol)*(1-dt*tcr*1.e-6)*(1-end)
            amp=(hard if load=='ceiling' else rms)[ref]
            maxw=rating*min(1.,(170-t)/100)
            watts=upper*amp**2/1000
            yield (ref,t,'terminal' if css else 'ambient',100*end,tcr,load,amp,lower,upper,
                   upper*amp,watts,maxw,sqrt(1000*maxw/upper),
                   'reject' if watts>maxw or end else 'curve_only')


def pulses():
    # Peak events replace, rather than add to, the nominal rms trial.
    for ref,(m,*_) in PATHS.items():
        css=ref in CSS
        r=m*(1.025 if css else 1.035)
        event=(('short',30.,5.),('short_delayed',30.,35.),('disconnect',20.,350.),
               ('fuse_melt_sensitivity',100.,20600.))
        if ref=='R501':
            event+= (('blind_SUM',29.66,.18),('both_arrest',17.,.18),('backup_unproven',29.66,8.))
        if ref in ('R591','R592'):
            event+=(('arrest',14.83,.18),)
        if ref=='R9672':
            event+=(('transfer',11.093074,850.),)
        for label,i,us in event:
            i2t=i*i*us*1.e-6
            yield ref,label,i,us,i2t,i*i*r*.001,i2t*r,('20W_5s_drift_test' if css else 'supplier_curve_required'),'no_credit'


def measurements():
    # INA241A electrical characteristics at 5 V and specified Vcm.
    # Additional installation terms are imposed as independent adverse tests.
    # Open references and clipping are checked separately from linear error.
    for ref,receiver,amp,offset,bias,vs,lead,amps in (
            ('R9670','U97000',50,10,1.5,4.90,4.7,15.),
            ('R9672','U97001',50,10,1.5,4.90,4.7,11.10),
            ('R8400','U8401',50,10,0.,3.15,1.,11.585),
            ('R501','U8210',20,15,0.,3.15,1.,17.),
            ('R502','U505',100,10,.25,4.75,.5,7.30)):
        m=PATHS[ref][0]
        k=amp*m*.001
        tcr=75 if ref=='R501' else 35 if m==5 else 250
        tol=.01 if ref=='R501' else .005
        for t in (25,85,125):
            dt=t-25
            g=(.00015+2.e-6*dt if amp==100 else .00010+1.e-6*dt)
            head=48./10**(150/20)*1.e6+1.5*5.+abs(vs-5.)*1.
            mismatch=lead*24 # microvolts. 23 and 47 uA test corners.
            fixed=(offset+dt*(.15 if amp==20 else .1)+head+mismatch+10.)/(m*1000)
            factor=(1+tol)*(1+tcr*dt*1e-6)*(1+g)-1
            for i in (-1.,-.004,.004,.040,amps):
                total=fixed+abs(i)*factor
                voltage=bias+k*i
                linear=.05<voltage-total*k and voltage+total*k<vs-.2
                yield ref,receiver,f'INA241A{ {20:2,50:3,100:4}[amp] }IDDFR',t,i,bias,k,voltage,fixed,factor,total,(
                    'clipped_or_outside_gain_spec' if not linear else 'pre_calibration')


def mean():
    # Independent adverse bounds to be demonstrated on the complete channel.
    for ref in ('R9670','R8400','R501','R502'):
        v=.05 if ref!='R502' else .2
        for interval in (5.,10.,25.,50.):
            gain_deg=250 if PATHS[ref][0]==2 else 75
            hot=interval*gain_deg*1e-6*(11.585 if ref!='R502' else 7.3)
            static=.005+.004+.004+.004
            extra=.009+.007+.006
            allowance=.05 if ref!='R502' else .2
            yield ref,interval,hot,static,.009,.007,.006,hot+static+extra,allowance,(
                'qualification_only' if hot+static+extra<=allowance else 'reject')


def restraints():
    # Simple inequalities exposed to the stimulus fixture, not operating grants.
    for ref in PATHS:
        css=ref in CSS
        m=PATHS[ref][0]
        source=31.5 if ref!='R502' else 52.5
        lead={'R9670':4.7,'R9672':4.7,'R8400':1.,'R501':1.,'R502':.5,'R591':1.,'R592':1.}[ref]
        for l in ((.1,1.,5.) if css else (.5,1.,5.)):
            for slope in (-4.68,.015,3.5,7.):
                influence=l*slope
                yield ref,l,slope,influence,influence/m,l*1000/m,lead,source,source**2/lead,'reject_lost_return'


def mounted():
    # 4 W CSS4J under the terminal-temperature curve. This independent
    # sensitivity uses 5.1375 mΩ over the mounted interval, including life.
    for ref in CSS:
        for ambient,i in product((55,70,85,105,125),(11.82,15.,17.,29.66)):
            w=.0051375*i*i
            tmax=170.-100*w/4.
            theta=(tmax-ambient)/w
            for theta_trial in (15,30,55):
                terminal=ambient+theta_trial*w
                yield ref,ambient,i,w,tmax,theta,theta_trial,terminal,(
                    'reject' if w>4 or theta_trial>theta else 'mounted_theta_required')
