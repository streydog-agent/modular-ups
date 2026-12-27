"""Deterministic, offline AC1 design screens. Never a procedure for live work."""
import argparse
from itertools import product
from math import atan, degrees, exp, log, pi, sqrt
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

from capture_ac import generate, HERE, IF, EL, PAIR, read, rows, sync
import guard
import veto  # SharedHead OV1 timing and state replay
from guard import challenges


def interface(write,cad,tmp):
    a,m=generate(write)
    nets={r:tuple(t[2] for t in i.pin) for r,i in a.items.items()}
    expect=lambda r,s: nets[r]==tuple(s.split())
    assert expect('INV90001','INV48_P INV48_N RC1 RC2 OEM_L OEM_N FG')
    assert expect('J90002','OEM_L OEM_N FG') and a.items['J90002'].count==0
    assert set(nets['INV90001']).isdisjoint(nets['INV90002'])
    assert nets['J404']==tuple(PAIR)
    assert expect('U90072','FG CASE_FG PE_LOCAL')
    for net in ('OEM_L','OEM_N'):
        assert {r for r,w in nets.items() if net in w}=={'INV90001','J90002'}
    assert {r for r,w in nets.items() if 'FG' in w}=={'INV90001','J90002','U90072'}
    for net in PAIR[10:12]+PAIR[20:22]:
        assert {r for r,w in nets.items() if net in w}=={'J404','U90068'}
    for k,side in enumerate(('A','B')):
        f='F'+side
        opt='RC_OPTO_'+side
        channel='AC_PERMIT_'+side
        drv='RC_FUSED_'+side
        rtn='COIL_RTN_'+side
        assert expect('Q'+str(98701+2*k),opt+'_C '+drv+' '+channel+'_P')
        assert expect('Q'+str(98702+2*k),opt+'_E '+rtn+' '+channel+'_R')
        assert expect('F'+str(98701+k),'COIL12_SW '+drv)
        valve=nets['K'+str(90002+2*k)]
        assert valve[:4]==(channel+'_P',channel+'_R','RC1','RC2')
        assert valve[4]==valve[6]=='AC_K_FB'+str(k+1)+'_P'
        assert valve[5]=='NC_'+side and valve[7]=='NO_'+side and valve[8:]==('-','-')
        assert nets['U'+str(98712+k)][2:]==('INV48_N','DRAIN_'+side+'_R')
        assert nets['R'+str(98742+k)]==('INV48_P','DRAIN_'+side+'_R')
        for j in range(4):
            idx=k*4+j
            d=('INV_A','INV_B','INV_B','INV_C')[idx//2]
            gate=f+'_G'+str(j+1)
            assert nets['Q'+str(98705+idx)]==(gate,)+(f+'SS',)*7+(d,)
            assert nets['R'+str(98744+idx)]==(f+'G',gate)
    assert expect('U98701','HEAD_3V3 HEAD_RET OBS_EN - MON_RAW MON_RAW')
    assert expect('U98702','XFER_OK HEAD_RET METER_OK OBS_EN HEAD_3V3 MON_OK')
    assert expect('U98707','FIELD_UV FIELD_OV - - MON_PLUS FIELD_3V3 FIELD_DV MON_RET FIELD_ILIM -')
    assert expect('U98706','FIELD_3V3 MON_RET AIN_VP AIN_VN AIN_IN AIN_IP - - - - OBS_RST_N OBS_CS_N OBS_RDY_N OBS_SCK OBS_DO OBS_DI OBS_CLK OBS_CAP MON_RET FIELD_3V3')
    assert expect('U90069','OBS_DO OBS_SCK MON_RET FIELD_3V3 OBS_CS_N OBS_RDY_N OBS_RST_N CMD_N - - OBS_CLK - - FIELD_LED DRAIN_B_EN ECHO_LED - - - - - - - OBS_DI MON_RET')
    assert all(not ({'RAW_IN','PGND','PORT_N','BUS_RET','AUX_R','P2'} & set(v)) for v in nets.values())
    # Match the actual partially assembled pair, independently of the generator.
    pins={(r['Ref'],r['Pin']):r['Net'] for r in read(IF/'Pins.csv')}
    for r,net in [('U90045','A'),('U90063','B')]:
        assert pins[r,'4']=='RC_OPTO_'+net+'_C' and pins[r,'3']=='RC_OPTO_'+net+'_E'
    for part,expected in [('W2401','LOAD_N INV48_N'),
              ('K2101','LOAD_BUS LOAD_P BUS_RET LOAD_N LOAD_DRIVE LOAD_P_FB LOAD_N_FB')]:
        assert [pins[part,str(j)] for j in range(1,len(expected.split())+1)]==expected.split()
    assert pins['R2401','1']=='INV_R'  and pins['R2404','2']=='INV48_P'
    assert pins['R2401','2']==pins['R2404','1']=='INV_PRE_MID'
    assert pins['F90007','1']=='MON_RAW' and pins['F90007','2']==pins['J405','1']=='MON_PLUS'
    status={r['Ref']:r['Kind'] for r in read(IF/'Parts.csv')}
    for r in 'R90001 R90006 R90086 R90087 R90100 R90101 U90067'.split():
        assert status[r]=='DNP'
    pop={r['Ref']:r['Compact_new'] for r in read(EL/'distribution/Assembly/Population.csv')}
    for r in ('U90071','Q90001','Q90002','Q90003','Q90004','U90012','U90075'):
        assert pop[r]=='0'
    ports={(r['ref'],r['pin']):r['net'].lstrip('/') for r in read(EL/'distribution/Pins.csv')}
    for j in range(3):
        assert ports['J94009',str(j+1)]==nets['U90068'][27+j]==ports['T94010',str(j+1)]
    assert ports['U94006','6']==ports['U95004','3']=='STAGE_SAFE'
    assert nets['U90068'][30]==ports['U95004','5']=='COIL_FB'
    assert ports['U94007','4']==nets['F98701'][0]==nets['F98702'][0]
    for sig in read(IF/'Signals.csv'):
        entries=sig['Endpoints'].split()
        if not any(x.split('.')[0] in nets for x in entries): continue
        assert len(entries)==len(set(entries))==int(sig['Pin_count'])
        for key in entries: assert pins[tuple(key.split('.'))]==sig['Signal']
    assert len(a.items)==132
    if cad:
        for page in ('Inverter','Guardian','Collector'):
            sch=IF/page/(page+'.kicad_sch')
            xml=tmp/(page+'.xml')
            subprocess.run(['kicad-cli','sch','erc','--severity-all','--exit-code-violations',
                            '-o',str(tmp/(page+'.txt')),str(sch)],check=True,stdout=subprocess.DEVNULL)
            subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml',
                            '-o',str(xml),str(sch)],check=True,stdout=subprocess.DEVNULL)
            tree=ET.parse(xml)
            seen={(node.get('ref'),node.get('pin')):net.get('name').lstrip('/')
                  for net in tree.findall('nets/net') if not net.get('name').startswith('unconnected-')
                  for node in net.findall('node')}
            audit=next(r for r in read(IF/'Audit.csv') if r['Page']==page)
            assert int(audit['Connected_pins'])==len(seen),(page,len(seen))
            assert int(audit['Symbols'])==len(tree.findall('components/comp'))
            physical={k:v for k,v in seen.items() if not k[0].startswith('X98')}
            expected={(r['Ref'],r['Pin']):r['Net'] for r in read(IF/'Pins.csv')
                      if r['Assembly']==page and r['Net']!='-'}
            assert physical==expected,(page,list(physical.items()^expected.items())[:4])
    return a,m


def host(tmp,avr):
    opts=['-Wall','-Wextra','-Werror','-std=c11']
    binary=tmp/'tests'
    subprocess.run(['cc',*opts,'-O2','-fsanitize=undefined','-fno-sanitize-recover=all',
                    'challenge.c','witness.c','-lm','-o',binary],check=True,cwd=HERE)
    subprocess.run([binary],check=True)
    if avr:
        assert shutil.which('avr-gcc'),'avr-gcc with ATtiny1627 device support required'
        elf=tmp/'observer.elf'
        subprocess.run(['avr-gcc','-mmcu=attiny1627','-Os',*opts,'observer.c','witness.c','-o',elf],
                       check=True,cwd=HERE)
        out=subprocess.check_output(['avr-size',elf],text=True)
        code,data,bss=map(int,out.splitlines()[-1].split()[:3])
        assert code+data<16384 and data+bss<2048
        print(f'AVR review link {code+data} B flash, {data+bss} B static. No stack or elapsed-time proof.')


def outlet():
    # RMS upstream source regulation trial. Series elements see load current.
    for upstream,pf,r,aux in product((116.4,120.,123.6),(1.,.8),(0.,.43),(0.,.12)):
        # U^2 = (V + R I cos phi)^2 + (R I sin phi)^2. P = VI cos phi.
        p=450.
        z=upstream**2-2*r*p
        v=sqrt((z+sqrt(z*z-4*(r*p/pf)**2))/2)
        i=p/(v*pf)
        lost=i*i*r
        total=p+lost+aux
        assert total>=450 and (total>450)==bool(r or aux)
        reason=('exceeds_continuous_W' if total>450 else 'exceeds_VA' if pf<1 else
                'exceeds_nominal_current' if i>3.75+1e-9 else 'zero_headroom')
        yield upstream,pf,r,aux,v,i,lost,total,p/pf,pf*i*v,reason


def delivery():
    for bus,r,ac,eff in product((45.9,46.,48.75,52.5),(.02,.022,.039),(450.,900.,1000.),(.88,.895,.91,1.)):
        dc=ac/eff
        v=(bus+sqrt(bus*bus-4*r*dc))/2
        i=dc/v
        assert abs(bus-v-i*r)<1e-8
        yield bus,1000*r,ac,eff,dc,v,i,i*i*r,v-45.,'below_alarm_bound' if v<=45 else 'demand_trial'


def charging():
    for uf,ima,(lo,hi),v in product((0,300,1000,2000,3000,5000,10000),
            (0,1,1.5,2,25,52.5),((95,105),(38,42),(19,21)),(45.9,52.5)):
        c=uf/1e6
        a=ima/1e3*hi
        sec=hi*c*log((v-a)/(.078-a))+.1 if a<.078 else None
        mode={95:'prior',38:'AC1',19:'one_shorted'}[lo]
        out='no_convergence' if sec is None else (
            'abnormal' if mode=='one_shorted' or not uf or sec>3.5 else 'screen_only')
        yield mode,uf,v,ima,lo,hi,v/lo,v*v/lo,v*v*c/2,a*1000,sec,out


def deadlines():
    # One comparator or timer may fail. Both independent channels must permit.
    # Tolerance is a total installed bound and each timer can expire early.
    for cap,err,deadline in product((3.,8.,9.,10.),(.0,.004,.010),(3.5,4.)):
        level=.078-err
        needed=level-err
        a=.0015*42
        seconds=.1+42*cap/1000*log((52.5-a)/(needed-a)) if needed>a else None
        early=deadline*.99-.050   # opening interlock and logic allocation
        cmax=(early-.1)/42/log((52.5-a)/(needed-a))*1000 if needed>a else None
        status='no_convergence' if seconds is None else 'late' if seconds>early else 'timing_trial_only'
        yield cap,err*1e3,level*1e3,needed*1e3,deadline,early,seconds,cmax,status


def storage():
    for uf,ua,n in product((300,1000,3000,5000,10000,12000),(0,100,200,400,1000),(0,1,2)):
        c=uf*1e-6
        v0=52.5
        available=c*(v0*v0-39**2)/2
        # 20 ms is a trial allowance including missing challenge and channel closure.
        if n:
            r=(910*1.05+50)/n
            a=ua*1e-6*r
            v=a+(v0-a)*exp(-(60-.020)/(r*c))
            t=r*c*log((v0-a)/(.4-a))+.020 if a<.4 else None
        else:
            v,t=None,None
        yield uf,ua,n,v0*v0*c/2,1e3*available/450,v,t,'refuse' if t is None or t>60 else 'DC_screen_only'


def cut():
    for current,l,v,fall in product((12.,25.),(1.,10.),(0.,52.5),(1,4,8,20,150)):
        inductance=l/1e6
        slope=current/fall
        kick=l*slope
        # v = maintained source less load-side potential (0 for matched rails).
        need=v+kick
        passive=1e6*inductance*current/(60-v)
        energy=inductance*current**2/2
        # Assuming a flat clamp at 60 V. A replenishing source can contribute
        # most of the energy under a hard fault. This is not an SOA proof.
        tvs=energy*60/(60-v)
        yield current,l,v,fall,slope,need,passive,1000*energy,1000*tvs,'above_100V' if need>=100 else 'not_a_slew_proof'


def coils():
    # The denominator includes an installed 6 ohm fuse + copper screen.
    for temp,supply in product((-25.,20.,60.,85.),(11.45,12.,12.49)):
        k=1+.00393*(temp-20)
        rc=360*k
        amps=supply/(rc+6+2*(10+3))
        applied=amps*rc
        # 20 C data only. Winding copper correction is a sensitivity.
        worst2=2*supply**2/rc
        gate=(supply-6*supply/rc-.4)*.495-.1
        pull=9*k
        yield temp,supply,rc,amps*1000,applied,pull,gate,worst2,'pickup_risk' if applied<pull else 'conditional_only'


def observation():
    for cf,f,d in product((0,.025,.05,.1,.15,.2),(59.94,60.,60.06),(2.,5.,10.)):
        x=2*pi*f*1e9*20e-12
        vrms=120*cf/20*x/sqrt(1+x*x)
        # Ideal single straight conductor. One sensor only. No external field.
        bmt=.2*3.75/d
        hall=.066*bmt
        result='blind' if not cf or sqrt(2)*vrms<.15 else (
            'ADC_clip' if sqrt(2)*vrms>=1.2 else 'uncalibrated')
        yield cf,f,d,vrms,degrees(atan(1/x)),bmt,hall,result


def links():
    # Each item includes its installation tolerance. Challenge pairs need
    # independent stimuli. This scalar screen does not qualify an isolator.
    for label,r in [('RC released',2210),('RC pulled',1000),('ID OEM',3320),('ID AC1',6810),
                    ('manual',1500),('NC and NO',2210*1000/3210)]:
        low=6.0*(r*.98)/(1020+r*.98)
        high=6.0*(r*1.02+5)/(980+r*1.02+5)
        yield label,r,low,high,1000*6/(1020+r*1.02+5),'DC_challenge_only'


def joint():
    """The oracle's synthetic trajectory must also obey OV1's two timers."""
    assert guard.MIN_WINDOW_MS<veto.MIN_MS<guard.MIN_WINDOW_MS+1
    assert guard.MAX_WINDOW_MS-1<veto.MAX_MS<guard.MAX_WINDOW_MS
    assert guard.RESIDUAL_MV<=veto.WINDOW_MV<guard.RESIDUAL_MV+.001
    assert veto.Lane().delay==guard.DWELL_MS
    assert guard.RESIDUAL_MV+guard.ERROR_MV<78.
    for dwell,end,side in product((180,420),(veto.MIN_MS,veto.MAX_MS),('a','b')):
        lane=veto.Lane(delay=dwell,end=end)
        review=guard.Review(True)
        for s in guard.attempt():
            state=review.step(s)
            run=s.ms>=guard.START-1
            pre=guard.START<=s.ms<guard.ACQUIRE
            main=s.ms>=guard.MAIN
            sample=veto.Sample(s.ms,power=s.power,reset=s.reset,arm=run,host=run,guardian=run,
                               pre=pre,main=main,pre_fb=s.pre_fb,main_fb=s.main_fb,
                               residual_mV=getattr(s,'residual_'+side+'_mV'))
            cross,charge,pick=lane.step(sample)
            assert (cross,charge,pick)==(run,pre and not s.main_fb,main),(s.ms,state,lane)
            assert state!=guard.State.TRIPPED
        assert state==guard.State.RUN
        yield 'OV1 '+side+' '+str(dwell)+' ms '+('min' if end==veto.MIN_MS else 'max'),len(list(guard.attempt())),'joint_synthetic_only'


def effective():
    # Favorable schedule assumes no unobserved tick latency. Deduct a
    # separate sample allowance at entry, end of dwell and pickup as trials.
    for leak,margin in product((1.,1.5,1.75),(0,1,3)):
        threshold=(guard.RESIDUAL_MV-guard.ERROR_MV)/1000.
        delta=leak*42./1000.
        available=guard.MIN_WINDOW_MS-guard.DWELL_MS-guard.PICK_MS-guard.CLOSE_MS-margin
        tau=42.*log((52.5-delta)/(threshold-delta)) if delta<threshold else None
        cap=available/tau if tau else 0.
        assert cap<10.
        yield leak,margin,available,threshold*1e3,cap,tau*10 if tau else None,(
            'late_10mF' if tau else 'no_convergence')


def table_inputs():
    yield 'Outlet','Vsource PF series_ohm tap_W Vsocket Iload_A series_W Winverter VAload Wload result',outlet()
    yield 'Delivery','bus_V hot_mohm Wac eff Wdc terminal_V Adc path_W margin_to_45V result',delivery()
    yield 'Precharge','mode Cin_uF bus_V draw_mA min_ohm max_ohm peak_A stalled_W capacitor_J residual_mV to_78mV_incl_dwell_s result',charging()
    yield 'Deadline','Cin_mF total_error_mV indicated_max_mV true_target_mV timer_s min_available_s needed_s cap_limit_mF result',deadlines()
    yield 'Decay','Cin_uF replenishment_uA survivors Jat52V5 support_ms_to_39V_ideal450 V60 t04_s result',storage()
    yield 'Cut','I0_A L_uH drive_V requested_fall_us slope_A_per_us Vrequired ideal_60V_fall_us L_mJ 60V_mJ result',cut()
    yield 'Pickup','winding_C SYS12 min_coil_ohm drive_mA trial_voltage_V pickup_est_V gate_min_est_V cold_pair_upper_W result',coils()
    yield 'Probe','common_gain_pF f_Hz radius_mm E_rms_V phase_lead_deg Hall_mT Hall_rms_V result',observation()
    yield 'Codes','item ohm min_V max_V min_mA result',links()
    yield 'GuardLimit','leak_mA reserve_ms available_ms residual_mV Cmax_mF need_10mF_ms result',effective()
    yield 'Challenges','trial count_or_expiry_ms result',list(challenges())+list(joint())


def render(v):
    if v is None: return ''
    if isinstance(v,float): return f'{v:.9f}'.rstrip('0').rstrip('.')
    return v


def main():
    if not __debug__: raise SystemExit('Keep assertions active')
    arg=argparse.ArgumentParser()
    arg.add_argument('--write',action='store_true')
    arg.add_argument('--cad',action='store_true')
    arg.add_argument('--avr',action='store_true')
    args=arg.parse_args()
    with TemporaryDirectory() as root:
        tmp=Path(root)
        a,m=interface(args.write,args.cad,tmp)
        host(tmp,args.avr)
    assert any(x[-1]=='below_alarm_bound' for x in delivery())
    assert any(x[-1]=='no_convergence' and x[0]=='prior' and x[3]==1 for x in charging())
    assert any(x[-1]=='DC_screen_only' and x[:3]==(10000,200,1) for x in storage())
    assert any(x[-1]=='refuse' and x[:3]==(10000,400,1) for x in storage())
    assert any(x[-1]=='pickup_risk' for x in coils())
    assert [x[-1] for x in deadlines() if x[0:2]==(10.,4.)]==['late','timing_trial_only']
    assert all(x[-1]=='no_convergence' for x in deadlines() if x[1]==10.)
    assert {r['ID'] for r in read(HERE/'Sources.csv')} >= {'F2401','SFS2-DC12V','ads131m02','NTS-450'}
    assert all(len(r['SHA256'])==64 and r['URL'].startswith('https://') for r in read(HERE/'Sources.csv'))
    assert {x[-1] for x in observation()}=={'blind','ADC_clip','uncalibrated'}
    assert all(i.count==0 for i in a.items.values() if i.kind in ('PORT','ALIAS'))
    count=0
    for title,head,data in table_inputs():
        raw=[list(map(render,line))+[0,'HOLD'] for line in data]
        count+=len(raw)
        sync(HERE/(title+'.csv'),rows(head.split()+['authorized_J','status'],raw),args.write)
    print(f'Checked {len(a.items)} AC1 symbols and {count} screens. No positive profiles. HOLD.')


if __name__=='__main__':
    main()
