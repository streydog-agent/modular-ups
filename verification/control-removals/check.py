"""Control deletion tests. SI units internally. No command, rating or power authority."""
import argparse
import csv
import io
from math import atan, cos, exp, isclose, pi, sin, sqrt
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
EL = HERE.parents[1] / 'electronics'
sys.path.insert(0, str(EL/'distribution/Assembly'))
from native import CENTRAL, SNAPSHOT, central_file, central_project


def rows(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def export(sheet, tmp):
    dest = Path(tmp) / 'net.xml'
    subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '--format', 'kicadxml',
                    '-o', dest, sheet], env=dict(os.environ, HOME=tmp), check=True)
    return ET.parse(dest)


def central():
    # These calculations used the central starter and R401. Keep their pin
    # assertions on the same inputs as the central assembly replay.
    with tempfile.TemporaryDirectory() as tmp:
        central_project('Control', Path(tmp)/'Control')
        doc = export(Path(tmp)/'Control/Control.kicad_sch', tmp)
        front = export(EL/'interfaces/Front/Front.kicad_sch', tmp)
    for name in ('Control', 'Power'):
        assert (CENTRAL/name/'Netlist.csv').read_bytes()==central_file(name,'Netlist.csv'), name
    values = {c.get('ref'):c.findtext('value') for c in doc.findall('components/comp')}
    nets = {n.get('name').lstrip('/'): {i.get('ref')+'.'+i.get('pin') for i in n}
            for n in doc.findall('nets/net')}
    removed = 'Q561 Q562 R501 U8210 U8211 U8403 R8405 R8408 U8402'.split()
    assert set(removed).isdisjoint(values)
    for net, pins in {
        'L_IN':'J560.1 J562.1 D501.1 C551.1 C552.1 C553.1',
        'PGND':'D501.2 C551.2 C552.2 C553.2 U8401.3 U8401.7',
        'SNS_HI':'TP8401.1 R8401.1','SNS_LO':'TP8402.1 R8402.1',
        'POST_P':'R8401.2 U8401.8','POST_N':'R8402.2 U8401.1',
        'POST_I':'U8401.5 R8404.1','POST_AVG':'R8404.2 U531.3 C8404.1',
        'PACK_SET':'R541.2 C537.1 U531.4','FAST_TRIP':'U531.1 J682.1 U1802.15',
        'BR_PEAK':'U530.1 U1802.42','BR_REVERSE':'U539.1 U1802.43',
        'BR_HOT':'U536.1 U1802.41','BR_RMS':'U535.5 U536.3',
        'BR_FAST_IN':'R550.2 U530.3 U539.4',
    }.items():
        assert set(pins.split()) <= nets[net], (net,nets[net])
    for ref, value in {'C551':'2u2','C552':'56u','C553':'56u','U8401':'INA241A4',
                       'U505':'INA241A4','R8404':'10k','C8404':'100n','R537':'24k',
                       'R538':'1k','R533':'9k','R534':'1k'}.items():
        assert values[ref].startswith(value), ref
    locks = {c.get('ref') for c in doc.findall('components/comp')
             if c.find("property[@name='dnp']") is not None}
    assert {'R535','R546','JP602'} <= locks
    power = {r['Ref']:r for r in rows(CENTRAL/'Power/Netlist.csv')}
    assert power['D504']['Pin_nets']=='1=HV_LOCAL 2=OUT_AN 3=HV_LOCAL'
    assert power['J589']['Pin_nets']=='1=L_IN'
    assert all(power['L'+k]['Value'].endswith('10uH') for k in ('501','502'))
    assert power['C502']['Value'].startswith('820u')
    assert all(power[k]['Value'].startswith('56u') for k in ('C554','C555'))
    assert all(power[k]['Value'].endswith('5L00F') for k in ('R591','R592'))
    assert power['R518']['Value'].startswith('76k8')
    assert '42=ISETD' in power['U501']['Pin_nets']
    assert all(r['Ref']!='R8400' for r in rows(CENTRAL/'Control/Netlist.csv'))
    assert front.find("components/comp[@ref='R8400']") is None
    assert front.findtext("components/comp[@ref='R401']/fields/field[@name='MPN']")=='CSS4J-4026R-1L00F'
    fnet={n.get('name').lstrip('/'): {i.get('ref')+'.'+i.get('pin') for i in n}
            for n in front.findall('nets/net')}
    for sig,terminals in {'SH_C':'R401.1 U401.18 Q402.2', 'SNS_HI':'R401.2 TP403.1 TP8401.1 R402.1',
                          'SNS_LO':'R401.3 TP403.2 TP8402.1 U401.19','PROT':'R401.4 K401.1 K402.1'}.items():
        assert set(terminals.split())<=fnet[sig], (sig,fnet[sig])
    bind={r['ID']:r for r in rows(EL/'interfaces/Bindings.csv')}
    for name,contact,mate,net in [('B0023','Front.R401.2','Control TP8401','SNS_HI'),
                                  ('B0024','Front.R401.3','Control TP8402','SNS_LO')]:
        r=bind[name]
        assert (r['From'],r['To'],r['Net'])==(contact,mate,net)
    assert 'R8400' not in values and 'POST_KP' not in nets and 'POST_KN' not in nets
    legacy = {r['reference']:r for r in rows(EL/'Parts.csv') if r['board']=='Control'}
    assert legacy['R501']['value'].startswith('CSS4J-4026K-5L00F')
    assert legacy['R8405']['dnp']==legacy['R8408']['dnp']=='1'
    assert legacy['U8401']['value'].startswith('INA241A3')
    assert legacy['R8212']['value'].startswith('11k') and legacy['R8213']['value'].startswith('10k')


def distributed():
    """Trace both live Kelvin pairs across the ordered station loom to the veto."""
    def nets(board, tmp):
        doc = export(EL/board/(board+'.kicad_sch'), tmp)
        return {n.get('name').lstrip('/'): {p.get('ref')+'.'+p.get('pin') for p in n}
                for n in doc.findall('nets/net')}
    with tempfile.TemporaryDirectory() as tmp:
        power, control = nets('Power', tmp), nets('Control', tmp)
    cuts = rows(EL.parent/'physical/Harness/Cuts.csv')
    for node, shunt, pad, test, resistor, after, amp in (
            ('SNS_HI', 'R9670.2', 'J7819.1', 'TP8401.1', 'R8401', 'MAIN_P', 'U8401.8'),
            ('SNS_LO', 'R9670.4', 'J7820.1', 'TP8402.1', 'R8402', 'MAIN_N', 'U8401.1'),
            ('OUT_KP', 'R502.2', 'J7821.1', 'TP1203.1', 'R530', 'BR_IN_P', 'U505.8'),
            ('OUT_KN', 'R502.4', 'J7822.1', 'TP1202.1', 'R531', 'BR_IN_N', 'U505.1')):
        sheet = 'Auxiliary/' if shunt.startswith('R9670.') else 'Export/'
        assert power[sheet+node] == {shunt,pad}
        assert [(r['A'],r['B']) for r in cuts if r['Group']=='BR_'+node] == [
            ('Power.'+pad, 'Control.'+test)]
        assert control['Shunts/'+node] == {test,resistor+'.1'}
        assert {resistor+'.2',amp} <= control['Shunts/'+after]
    assert {'D501.2','C551.1','C552.1','C553.1'} <= power['L_IN']
    assert {'D501.1','D501.3','C551.2','C552.2','C553.2'} <= power['PGND']
    assert {'U8401.5','U530.7','U530.10','U531.3'} <= control['POST_I']
    assert {'U505.5','U530.5','U530.8'} <= control['BR_I']
    assert {'U531.1','U1856.3'} <= control['FAST_TRIP']
    assert {'U1855.2','U1856.5','U1802.15','U1880.6'} <= control['STOP_N']
    print('Distributed input bank, four Kelvin wires, shunt outputs and stop pins agree.')


def tank(c, v, i, resistance, inductance=10e-6):
    # One conducting leg. The source opened, no active clamps, ideal series RLC.
    # v is the bank's internal capacitor voltage, ESR is folded into resistance.
    alpha = resistance/(2*inductance)
    w = sqrt(1/(inductance*c)-alpha**2)
    b = (v/inductance-alpha*i)/w
    def current(t):
        return exp(-alpha*t)*(i*cos(w*t)+b*sin(w*t))
    tpeak = atan((w*b-alpha*i)/(alpha*b+w*i))/w
    tzero = (pi-atan(i/b))/w
    negative = exp(-alpha*tzero)*(v*cos(w*tzero)+(alpha*v-i/c)/w*sin(w*tzero))
    initial_energy = .5*c*v*v + .5*inductance*i*i
    assert .5*c*negative**2 <= initial_energy*(1+1e-10)
    peak = current(tpeak)
    assert peak>i and negative<0 and abs(current(tzero))<1e-8
    if not resistance:
        assert isclose(peak**2, i*i + c/inductance*v*v)
        assert isclose(negative**2, v*v + inductance/c*i*i)
    # Beyond the end of the older shifted L(I) curve the fixed-L continuation
    # only flags an evidence gap. Never treat that current as a part rating.
    crossing = None
    if peak >= 29.6:
        left, right = 0., tpeak
        for _ in range(60):
            mid = (left+right)/2
            if current(mid) < 29.6:
                left = mid
            else:
                right = mid
        crossing = right*1e6
    return peak, negative, crossing


def cases():
    for tag,c,v,i,r in [
        ('nameplate',114.2e-6,29.2,10.,0.),
        ('damped',114.2e-6,29.2,10.,.04),
        ('low_C',63.72e-6,24.,10.,.08),
        ('residual',114.2e-6,5.,8.,.04),
        ('one_ceramic',1e-6,24.,0.,.04)]:
        peak, negative, crossing = tank(c,v,i,r)
        if tag=='residual':
            assert peak < 29.6 and negative < -4 and crossing is None
        if tag=='damped':
            assert 7 < crossing < 7.1
        yield 'C01_'+tag, .5*c*v*v*1000, 'mJ', 'Initial capacitor energy only'
        yield 'C01_peak_'+tag, peak,'A','Fixed L extrapolation, one stuck low, source open'
        if crossing is not None:
            yield 'C01_model_exit_'+tag,crossing,'us','Time to 29.6 A under fixed L only'
        yield 'C02_reversal_'+tag,negative,'V','Unclamped internal minimum, no parallel conduction'
    # Same stored voltage during a delay in disconnecting a stiff source.
    yield 'C01_fed_rise',29.2/10,'A/us','At zero resistive drop, one low short'
    yield 'C01_precharge',29.2/22,'A','22 ohm trial, ideal start, no bypass'
    yield 'C01_continuing_feed',29.2*10*.001*1000,'mJ','1 ms at 10 A imposed, excludes stored charge'
    trip = 3.3*10/21/(20*.005)
    old_peak = next(float(r['peak_A']) for r in rows(HERE.parent/'outer-loop/Peak.csv')
                    if float(r['R_ohm'])==76800 and r['corner']=='-1')
    assert 2*9 > trip and 9 < old_peak
    yield 'C20A_previous',trip,'A','Legacy nominal aggregate comparator'
    yield 'C20A_both',2*9,'A','Each phase below nominal IPK, sum above legacy trip'
    yield 'C20A_opposing',12-12,'A','Opposing currents cancel at sum sensor'
    yield 'C31_after_10us',18*(1-exp(-.01)),'A','18 A step at R401 from zero, 1 ms post filter'
    yield 'C31_local',0,'A','Source opened, bank discharges locally, R401 reads zero'
    yield 'C02_loss',10**2*.005,'W','Removed R501 at 10 A RMS'
    yield 'C30_loss',10**2*.002,'W','Removed R8400 at 10 A RMS'
    assert .002*50==.001*100
    startup = next(r for r in rows(HERE.parent/'pack-limit/Overlap.csv')
                   if r['case']=='pilot' and r['module']=='Cincon' and float(r['post_V'])==24
                   and float(r['efficiency'])==.75 and float(r['demand_A'])==0)
    assert float(startup['main_A'])==0 and float(startup['total_A'])>3.7
    yield 'C30_starter',float(startup['total_A']),'A','Prior 24 V pilot, main path reads zero'
    yield 'C30_gain',.001*100,'V/A','1 milliohm R401 with A4, main only'
    yield 'C30_blind',0,'V','Shared Kelvin short hides nonzero current, zero offsets assumed'
    yield 'C30_pin_error',10*.002*100,'V','10 A with old 2 milliohm shunt and new A4'
    yield 'C30_wrong_sign',-10*.001*100,'V','Ideal result for reversed pair, grounded amplifier clips'
    yield 'C20B_stuck_DAC',3.1/.1,'A','3.1 V held at PACK_SET, no independent DAC ceiling'
    yield 'C07_reverse',(2.5/25-2.5/10)/.2,'A','Signed pickup with 2 milliohm R502'
    # Instantaneous reverse recharge after shorted D504 with a 0.1 V step.
    assert -.1/.1 < (2.5/25-2.5/10)/.2
    yield 'C07_reverse_signal',.25-.2,'V','1 A reverse, compare with 0.10 V'
    c = (820 + 112 + 6*2.2 + .01)*1e-6
    current = 3/.1
    i2t = current**2*c*.1/2
    yield 'C07_forward',current,'A','3 V net forward step after diode, 100 milliohm path'
    yield 'C07_forward_i2t',i2t,'A2 s','Ideal isolated bank RC pulse'
    yield 'C07_shunt_energy',i2t*.002*1000,'mJ','R502 energy in that pulse'
    yield 'C09_mean',5,'A','0 and 10 A for equal intervals'
    yield 'C09_rms',sqrt(50),'A','Same mean as constant 5 A, double resistive heat'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check',action='store_true')
    mode.add_argument('--write',action='store_true')
    args = parser.parse_args()
    central()
    distributed()
    f=io.StringIO()
    out=csv.writer(f,lineterminator='\n')
    out.writerow(['Case','Value','Unit','Assumption','State'])
    tests=list(cases())
    for k,v,unit,note in tests:
        out.writerow([k,f'{v:.7f}',unit,note,'HOLD'])
    path=HERE/'Cases.csv'
    if args.write:
        path.write_text(f.getvalue())
    else:
        assert path.read_text()==f.getvalue()
    print(f'Central Control and Power at {SNAPSHOT[:7]}, Front XML, {len(tests)} comparative calculations. HOLD.')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    main()
