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
        power, values = netlist(EL/'Power', out/'draft.xml')
        print('Power draft')
        assert not set(values).intersection('J578 J579 J580 U99210 U99220 U99009 U99109'.split())
        assert values['R8224'] == '100k'
        require(power, 'IOUT1', 'U501.37 R527.1 C515.1 R8224.1')
        require(power, 'IOUT_PROBE', 'R8224.2 TP8201.1')
        require(power, 'IOUT2', 'U501.38 R627.1 C615.1 TP638.1')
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
    adverse()
    print('HOLD | no credited fast signed or sum protection')
