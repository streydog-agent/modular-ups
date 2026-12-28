"""Compare the two Control variants, the simplified Power draft and the B1/M1 proposal."""
from collections import Counter
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
EL = HERE.parents[2] / 'electronics'
ASM = EL / 'distribution/Assembly'
STATION = ASM.parent / 'SharedStation'
sys.path.insert(0, str(ASM))
import build
import native


def netlist(project, destination):
    sheet = project / (project.name + '.kicad_sch')
    subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '--format', 'kicadxml',
                    '-o', destination, sheet], check=True)
    tree = ET.parse(destination)
    nets = {n.get('name').lstrip('/'): {f"{p.get('ref')}.{p.get('pin')}" for p in n}
            for n in tree.findall('.//net')}
    return nets, {c.get('ref'): c.findtext('value') for c in tree.findall('.//comp')}


def require(nets, net, pins):
    assert nets[net] == set(pins.split()), (net, pins, nets[net])
    print(net, ' '.join(sorted(nets[net])))


def check_sheets():
    omitted = build.changes({(a,b): (c,d,e) for a,b,c,d,e in build.inventory()})
    with TemporaryDirectory() as tmp:
        out = Path(tmp)
        corrected = native.generate('Control', set(omitted['Control']), out)
        for name, source in [('input', EL/'Control'), ('Q01', corrected)]:
            control, _ = netlist(source, out/(name+'.xml'))
            print(name)
            for shunt, series, jack, sense, force in [
                    (2, 'R8210.1', 'J566.1', 'CSB1', 'LV_FAST'),
                    (3, 'R8211.1', 'J567.1', 'CSA1', 'L_IN')]:
                require(control, sense, f'R501.{shunt} {jack}' +
                        (' ' + series if name == 'Q01' else ''))
                assert (series in control[force]) == (name == 'input')
            require(control, 'TRIP_P', 'R8210.2 C8211.1 U8210.8')
            require(control, 'TRIP_N', 'R8211.2 C8211.2 U8210.1')
            require(control, 'IOUT1', 'J678.1 R8224.1')
            require(control, 'IOUT_PROBE', 'R8224.2 TP8201.1')
            # #14 / #98: a real nFAULT clears U612B in both Control drawings.
            require(control, 'NFAULT_D', 'J674.1 U1807.3 R8305.1')
            require(control, 'DRIVE_OK', 'U1807.4 U617.5')
            require(control, 'RUN_OK', 'U617.6 U612.13 U712.6')
            require(control, 'MON_RUN_OK', 'U712.14 U701.58')
            require(control, 'ENROLLED', 'U701.55 R706.1 TP8314.1 U507.12')
            require(control, 'PRE_OK', 'U507.8 U612.1')
            require(control, 'AUX_ARM', 'U701.52 R8307.1 TP8315.1 U612.3')
            require(control, 'HELD_CLR_N', 'U632.3 U631.1 TP1316.1')
            require(control, 'CK_READY', 'U632.6 U631.2 TP1315.1')
            require(control, 'RUN_ARM', 'U612.11 U701.53 R8308.1 TP8316.1')
            require(control, 'PWM_PERMIT', 'U612.9 U617.9')
            require(control, 'PWM_REQ', 'U701.54 U617.11 U631.3 TP1351.1 R704.1')
            require(control, 'PWM_DRV', 'U617.8 JP602.1')
            require(control, 'EN_PWM', 'JP602.2 J673.1 U619.6 R8309.1')
            require(control, 'BR_ADC', 'R723.2 R724.1 C723.1 U701.22')
            assert {'U701.42','U8221.6'} <= control['CMD_PWM']
            assert {'U617.4','U632.4'} <= control['CLK_OK']
            assert {'U612.2','U612.4','U612.10','U612.12','U631.4'} <= control['V3V3']
            assert {'U617.3', 'U612.5', 'J672.1'} <= control['UVLO_D']
            assert {'U617.10', 'U631.5'} <= control['CLK_HELD']
            assert {'R723.1', 'U505.5'} <= control['BR_I']
        power, values = netlist(EL/'Power', out/'draft.xml')
        print('Power draft')
        assert not set(values).intersection('J578 J579 J580 U99210 U99220 U99009 U99109'.split())
        assert values['R8224'] == '100k'
        require(power, 'IOUT1', 'U501.37 R527.1 C515.1 R8224.1')
        require(power, 'IOUT_PROBE', 'R8224.2 TP8201.1')
        require(power, 'IOUT2', 'U501.38 R627.1 C615.1 TP638.1')
        assert not {'U7801','U7802','R7801','R7802','R7803'} & values.keys()
        require(power, 'OVPA', 'U501.9 R519.1 C525.1')
        require(power, 'SS_D', 'U501.12 C514.1')
        require(power, 'PERMIT', 'U7803.1 R7804.2 R7805.1 Q7803.1')
        require(power, 'SYS5', 'J7801.1 R7804.1 R7810.1 C7807.1 U7803.3 U7803.5 U7803.6')
        require(power, 'EN_REQ_IN', 'J573.1 R7807.1')
        require(power, 'BLOCK', 'R7806.2 Q7803.3 Q7804.1 Q7805.1')
        require(power, 'NFAULT_D', 'Q570.3 Q7804.3 J574.1 U501.27')
        require(power, 'EN_PWM', 'Q7805.3 R607.1 R7807.2 U501.39 U501.43')
        for phase, side, lo, csb, csa in ((1,5,20,35,36), (2,6,17,2,1)):
            require(power, f'LO{phase}', f'U501.{lo} R{side}12.1')
            require(power, f'B{phase}_K', f'R59{phase}.2 R{side}72.1')
            require(power, f'A{phase}_K', f'R59{phase}.3 R{side}71.1')
            for prefix, arm, pin in [('CSB',2,csb), ('CSA',1,csa)]:
                net = prefix + ('2' if phase == 2 else '') + '_PROT'
                assert {f'R{side}7{arm}.2', f'U501.{pin}'} <= power[net]


def check_permits():
    m1 = [r for r in build.read(ASM/'SenseDelta.csv')
          if r['Sheet'] in ('SensePeak', 'SenseHalt') and r['Action'] == 'ADD']
    assert Counter(r['Board'] for r in m1) == {'Power': 100, 'Control': 2}
    assert {r['Ref'] for r in m1 if r['Board'] == 'Control'} == {'R98050', 'R98054'}
    nets = {}
    for table in ('BridgePins.csv', 'SensePins.csv'):
        for r in build.read(STATION/table):
            for token in r['Pin_order'].split():
                pin, net = token.split('=')
                nets.setdefault(net, set()).add(r['Ref']+'.'+pin)
    print('SharedStation reference')
    for n in (1, 2):
        require(nets, f'BR_PK{n}', f'U981{n}2.4 X99300.{n} R9930{n}.1 U99009.{n} U99109.{n}')
        require(nets, f'BR_STOP_{n}', f'D993{n}0.3 R993{n}0.2 R993{n}1.1 U992{n}0.5 X99307.{n}')
    for n, arm, pin in ((0,'A',1), (1,'B',2)):
        require(nets, f'BR_BREAK_{arm}',
                f'U99{n}09.5 U99{n}09.6 U99{n}09.7 D99310.{pin} D99320.{pin}')
        require(nets, f'/BridgeGuard{arm}/PK_OK', f'U99{n}09.3 U99{n}05.9')


def restart():
    """Settled logic only, with Control powered, healthy clock and nonzero demand.

    Model U612 A/B, U631 A and U617 after the pin checks. 'drive' is the
    actual nFAULT level received, not a guess about a short dip or OVPA.
    No timing simulation. A true result means a possible start after SS.
    """
    aux = run = held = False
    previous = (False, False, False)

    def step(*, enrolled=True, drive=True, ovpa=False, block=False, aux_arm=False,
             run_arm=False, request=True, linked=True):
        nonlocal aux, run, held, previous
        a, r, q = previous
        previous = aux_arm, run_arm, request
        aux = enrolled and (aux or (aux_arm and not a))  # PRE_OK clears U612A
        run = aux and drive and (run or (run_arm and not r))  # RUN_OK clears B
        # Assume POWER_OK and CLOCK_CLEAR_N stay high, CK_READY valid.
        if request and not q:
            held = True
        pwm_drv = run and held and request
        return linked and pwm_drv and not block and not ovpa

    # Every trace except the explicit open link assumes future JP602 fitted.
    assert not step(request=False, aux_arm=True)
    assert not step(request=False, run_arm=True)
    assert not step(linked=False) and step()
    # Open export with stale request. No nFAULT pulse on native OVPA.
    for _ in range(2):
        assert not step(ovpa=True) and run and step()
    # A brief block that never registers on Control leaves the same hazard.
    assert not step(block=True) and step()
    # A captured low asynchronously clears RUN even if RUN_ARM stays high.
    assert not step(drive=False, run_arm=True) and not run
    assert not step(run_arm=True)
    assert not step() and step(run_arm=True)
    # PWM_REQ alone is reversible. Withdrawal of enrollment clears BOTH
    # permits but can leave CLK_HELD set, so don't re-arm into a stale request.
    assert not step(request=False) and step()
    assert not step(enrolled=False) and not aux and not run and held
    assert not step() and not step(aux_arm=True)
    assert step(run_arm=True)  # adverse: no fresh PWM_REQ edge required
    assert not step(enrolled=False, request=False)
    assert not step(request=False, aux_arm=True)
    assert not step(request=False, run_arm=True)
    assert step()
    print('Restart: captured fault needs RUN_ARM. OVPA alone permits retry. JP602 open inhibits.')


def adverse():
    print('A per phase, A sum before bias, mV on Q01 pads 2-3 under injected fault')
    for case, a, b, sign in [('cancel', 12., -12., 1), ('aggregate', 9., 9., 1),
                            ('blind sum', 14.83, 14.83, 0), ('swapped', 1., 0., -1)]:
        total = a+b
        measured = sign*5*total
        print(case, a, b, round(total, 3), round(measured, 3))
        assert ((b < 0 and total == 0) or (total > 17 and max(a,b) < 15)
                or (total > 0 and measured < 0))
    assert round(17**2 * .00508976875, 3) == 1.471
    assert 29.66**2 * .0051375 > 4


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    check_sheets()
    check_permits()
    restart()
    adverse()
    print('HOLD | no credited fast signed or sum protection')
