"""Offline #59 HeadIO handoff replay. Use system Python with pcbnew for --cad."""
import argparse
from hashlib import sha256
from math import exp,log,pi,sqrt
from pathlib import Path
import subprocess
import tempfile

import fit
import head
from capture import read,rows,sync

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
D=HERE.parent/'distribution'
U=HERE.parent/'Supervisor'


def host():
    current={r['pin']:(r['function'],r['net']) for r in read(U/'Pins.csv')
             if r['reference']=='U2202'}
    places={r['pin']:r['net'].split('/')[-1] for r in read(D/'Pins.csv')
            if r['ref']=='X98602'}
    route={4:('PC15','-','STATE','input'),6:('PF1','-','SNAP_N','output'),
           42:('PA8','LED_A','XFER_REQ','output'),43:('PA9','LED_B','M1_CLEAR','output'),
           44:('PA10','LED_C','H_CLEAR_RX','USART1_RX AF7'),
           45:('PA11','H_RX','CAN_RX','FDCAN1_RX AF9'),
           46:('PA12','H_TX','CAN_TX','FDCAN1_TX AF9'),
           51:('PA15','-','SHIFT','output'),59:('PB6','UI_SCL','UI_SCL','I2C1_SCL AF4'),
           60:('PB7','UI_SDA','UI_SDA','I2C1_SDA AF4')}
    assert set(places)==set(map(str,route)) and len(current)==64
    for i,(pad,prior,net,use) in route.items():
        assert current[str(i)]==(pad,prior)
        assert places[str(i)]==net
        yield ('U2202.'+str(i),pad,prior,net,use,'HOLD')


def connectivity():
    p = {r['ref']+'.'+r['pin']:r['net'].split('/')[-1] for r in read(D/'Pins.csv')
         if r['project']=='SharedHead'}
    for j,net in enumerate('H_POST_RX COLD_READY COLD_OPEN N_PROOF LOCK_COLD RUN_VALID CLK_PROOF DC_VALID CUT_A_OK ARM_A EDM_A CUT_B_OK ARM_B EDM_B H_HEAD_TRAIN SEAT_CH'.split()):
        reg = 'U9860'+str(j//8)
        ix = [6,5,4,3,14,13,12,11][j%8]
        assert p[f'R986{j:02}.1']==net
        assert p[f'R986{j:02}.2']==p[f'R986{j+16}.1']==p[f'{reg}.{ix}']==f'IN{j:02}'
        assert p[f'R986{j+16}.2']=='HEAD_RET_SHARED'
    for group in ('CAN_RX U93002.8 U93010.5 X98602.45 X98605.5',
                  'CAN_TX U93002.25 U93010.6 X98602.46 X98605.3',
                  'H_CLEAR_RX U97325.3 X98602.44 U93002.10',
                  'STATE U98600.9 X98602.4 R98634.1','CASCADE U98601.9 U98600.10',
                  'SHIFT X98602.51 U98600.2 U98601.2 R98635.1',
                  'SNAP_N X98602.6 U98600.1 U98601.1',
                  'SEAT_D R98635.2 S98603.1','SEAT_CH S98603.2 R98615.1',
                  'METER_3V3 U98611.6 U98612.8 X98614.14',
                  'MON_5V U98613.2 U94005.5','METER_OK R98647.1 U92009.4',
                  'REF3 U98613.6 U98611.7 X98614.13 R98649.1',
                  'LOAD_KN X98610.3 U98611.1','LOAD_KP X98610.2 U98611.8',
                  'FS0 X98614.1 C98619.1 R98650.2','FS2 X98614.3 C98620.1 R98651.2',
                  'DIV_B R98641.2 R98642.1 R98643.1 C98613.1',
                  'CH0 R98650.1 U98612.1 U98612.2 C98613.2',
                  'CH2 R98651.1 U98612.7 U98612.6 C98615.2',
                  'HEAD_RET_SHARED U98611.2 U98611.3 U98611.4 U98612.4 U98613.4'):
        signal,*names=group.split()
        assert all(p[ref]==signal for ref in names),group
    src = {r['reference']+'.'+r['pin']:r['net'] for r in read(U/'Pins.csv')}
    assert src['U2120.7']==src['U2122.7']=='BUS_3V3'
    assert src['U2120.5']==src['U2104.6']==src['U2103.2']=='I_SRC'
    assert src['J2121.2']=='LOAD_KP' and src['J2121.1']=='LOAD_KN'
    pop={r['Ref'] for r in read(D/'Assembly/Population.csv') if r['Project']=='Supervisor'
         and r['Compact_new']=='0'}
    assert fit.REPLACED<=pop and not {'U2120','C2121','U2104','U2103'}&pop
    assert set(x['Ref'] for x in read(head.P/'HeadPins.csv') if x['Kind']=='ALIAS')==set(
        'X98602 X98605 X98606 X98610 X98614 X98615'.split())
    code = (ROOT/'verification/tap/controller.c').read_text()
    assert '(FUSE.OSCCFG & FUSE_FREQSEL_gm) != FREQSEL_20MHZ_gc' in code
    assert '11 << ADC_TIMEBASE_gp' in code and 'USART0.BAUD = 1042' in code


def limits():
    def row(case,value,unit,test):
        return case,f'{value:.9f}',unit,test,'HOLD'
    for ch,a in [('CH0',1./(1./190600.+1./10000.)),('CH2',1./(1./9530.+1./3160000.))]:
        b,fb,c = 9530.,12e-9,5.6e-9
        tau=sqrt(a*b*fb*c)
        q=tau/((a+b)*c)
        assert .72<q<.74 and 2035<1./(2*pi*tau)<2045
        for what,x,u in [('R1',a,'ohm'),('f0',1./(2*pi*tau),'Hz'),('Q',q,'ratio'),
                         ('delay',(a+b)*c*1e6,'us')]:
            yield row(ch+' '+what,x,u,'nominal only')
    yield row('CH0 input step',3.*20.06/4096.*1e3,'mV','exclude all errors')
    yield row('CH2 input step',3./.04/4096.*1e3,'mA','exclude all errors')
    yield row('SUM unsafe shared REF1 shift',(.5*3.345-1.5)/.01,'A','reject')
    yield row('reference discharge 3 V to 0.4 V',3300*1.03*4.7e-6*1.38*log(3./.4)*1000,'ms','no replenishment only')
    yield row('reference at 1 ms rail loss',3.*exp(-.001/(3300*1.03*4.7e-6*1.38)),'V','reject backfeed until proven')
    for e in (-.05,-.035,.035,.05):
        rate=4.*1e7*(1+e)/1042.
        yield row(f'S4 {e:+g} baud',rate,'baud','measure end-to-end')
        yield row(f'S4 {e:+g} ADC base',11./(10.*(1+e)),'us','at least one')
        for host_error in (-.001,.001):
            mismatch=rate/(38400.*(1+host_error))
            assert (.9536<=mismatch<=1.0458)==(abs(e)<.04)
            yield row(f'S4 {e:+g} host {host_error:+g}',mismatch,'ratio',
                      'AVR screen only' if abs(e)<.04 else 'outside AVR screen')
    for v in (5.25,46.,52.5):
        i = v/990.
        yield row(f'PX {v} V clamp current',i*1e3,'mA','forced short stress')
        yield row(f'PX {v} V arm',v*i,'W','reject at open P2' if v>6 else 'forced short stress')
    yield row('serial frame slot use',24.*4*8000./1e6,'ratio','verify chip select and DMA')
    yield row('seat contact upper',3.43/(.99*24000.)*1e6,'uA','exclude leakage')
    yield row('input high margin',2.8*(.99*22000)/(.99*22000+1010)-5e-6*1010-3.43*.7,'V','2.8 V driven trial')
    yield row('seat high margin',2.8*(.99*22000)/(.99*22000+2020)-5e-6*2020-3.43*.7,'V','2.8 V driven trial')
    yield row('input low margin',.3*3.231-.55-5e-6*1010,'V','0.55 V driven trial')


def run(write=False,cad=False):
    assert __debug__
    head.update(False)
    sync(HERE/'Host.csv',rows('Pin Pad Prior IO1 Use Status'.split(),host()),write)
    sync(HERE/'Limits.csv',rows('Case Value Unit Condition Status'.split(),limits()),write)
    connectivity()
    pos=fit.check(write,cad)
    with tempfile.TemporaryDirectory() as t:
        out=Path(t)/'trials'
        subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-pedantic','-O2',
                        'challenge.c','readback.c','../../verification/transfer/handoff.c',
                        '../../verification/tap/sequence.c','-o',str(out)],cwd=HERE,check=True)
        subprocess.run([str(out)],check=True)
    inputs=[U/f for f in ('Supervisor.kicad_pcb','Pins.csv')]+[fit.REPORTS/f for f in
        ('Deployed.csv','Packed.csv','SelectionFit.csv')]+[HERE/'Pads.csv',head.P/'HeadPins.csv']
    sync(HERE/'Sources.csv',rows(['Input','SHA256'],[(p.relative_to(ROOT),sha256(p.read_bytes()).hexdigest())
        for p in inputs]),write)
    print('IO1 checked 64 controller pads, 15 readbacks and',pos,'positions. HOLD.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cad',action='store_true',help='also extract KiCad 9 PCB courtyards with pcbnew')
    p.add_argument('--write',action='store_true',help='refresh derived tables after engineering review')
    a=p.parse_args()
    run(a.write,a.cad)
