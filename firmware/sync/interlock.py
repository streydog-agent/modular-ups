"""Check the clock pin contract and derive the discrete logic from the active board."""
import csv
import json
import re
from pathlib import Path

D = Path(__file__).resolve().parent
PINS = json.loads((D/'InterlockPins.json').read_text())


def validate(control, power):
    actual = {name+'.'+key: signal for name, board in [('Control',control),('Power',power)]
              for key,signal in board.items()}
    C = {f"{ref}.{n}":net for ref,signals in PINS.items()
         for n,net in enumerate(signals,1) if net}
    def expect(table, pairs):
        for pair in pairs.split():
            pin,s = pair.split('=')
            assert table.get(pin)==s, (pin, table.get(pin), s)
    expect(actual,'''Control.U1801.3=CLK_RX Power.U501.40=SYNCIN Power.U501.41=SYNCOUT
    Power.U501.39=EN_PWM Power.U501.10=UVLO_D Power.U501.27=NFAULT_D
    Power.R521.1=SYNCOUT Power.R521.2=AGND Power.R526.1=UVLO_D Power.R526.2=AGND
    Power.R607.1=EN_PWM Power.R607.2=PGND Power.R1802.1=SYNCIN Power.R1802.2=AGND''')
    expect(C,'''U1803.1=PGND U1803.2=SYNCIN U1803.3=CLK_RST_N U1803.4=PGND
    U1803.5=CK_WD_OK U1803.6=WD_C U1803.7=WD_RC U1803.8=V3V3
    R1804.1=V3V3 R1804.2=WD_RC C1807.1=WD_RC C1807.2=WD_C
    X1801.1=V3V3 X1801.2=PGND X1801.3=XO_100M X1801.4=V3V3
    U1806.1=PGND U1806.2=CLK_RST_N U1806.3=V3V3
    R8310.1=POWER_OK R8310.2=PGND R8311.1=V3V3 R8311.2=INPUT_LOSS
    R706.1=ENROLLED R706.2=PGND R704.1=PWM_REQ R704.2=PGND
    R8306.1=HARD_OK R8306.2=PGND R8307.1=AUX_ARM R8307.2=PGND
    R8308.1=RUN_ARM R8308.2=PGND R1805.1=CK_PHASE_OK R1805.2=PGND
    R1801.1=CLK_TX_S R1801.2=SYNCIN R8305.1=NFAULT_D R8305.2=PGND
    JP602.1=PWM_DRV JP602.2=EN_PWM R8309.1=EN_PWM R8309.2=PGND
    U1802.1=CK_TDO U1802.29=CK_TMS U1802.30=CK_TCK U1802.32=CK_TDI
    U1802.16=CK_SN_N U1802.23=CK_DONE U1802.25=CK_PROGRAM_N U1802.26=CK_JTAGEN''')
    for ref in ('U507','U617','U612','U631','U632','U634'):
        expect(C,ref+'.7=PGND '+ref+'.14=V3V3')
    for ref in ('U1807','U1805'):
        expect(C,ref+'.2=PGND '+ref+'.5=V3V3')
    expect(C,'U633.3=PGND U633.5=V3V3')
    # QFN32 column of Lattice file 39442 Rev 1.44, then package exposed pad.
    sites = ('PT10C VCC GND PL9A PL9B VCCIO3 VCCIO2 PB4C PB6C PB6D PB9A PB9B PB11A PB11B '
             'VCCIO2 PB20C PB20D VCC VCCIO1 PR5D PR5C GND PT17D VCCIO0 PT15D PT15C '
             'PT12D PT12C PT11D PT11C VCCIO0 PT10D EP').split()
    with (D.parents[1]/'electronics/Pins.csv').open() as f:
        names = {int(r['pin']):r['function'] for r in csv.DictReader(f)
                 if r['board']=='Control' and r['reference']=='U1802'}
    assert [names[i].split('/')[0] for i in range(1,34)] == sites
    lpf = (D/'station.lpf').read_text()
    loc = dict(re.findall(r'LOCATE COMP "(\w+)" SITE "(\d+)";',lpf))
    assert loc==dict(XO_100M='4',CLK_RX='5',CLK_FB='11',CLK_TX_S='12',
                     CK_PHASE_OK='13',UVLO_D='14',CLK_RST_N='20')
    for net,pin in loc.items():
        expect(C,'U1802.'+pin+'='+net)
        assert f'IOBUF PORT "{net}" IO_TYPE=LVCMOS33' in lpf
    for pin,name in enumerate(sites,1):
        if name.startswith('VCC') or name in ('GND','EP'):
            expect(C,'U1802.'+str(pin)+'='+('PGND' if name in ('GND','EP') else 'V3V3'))
    for pin,net in C.items():
        expect(actual,'Control.'+pin+'='+net)
    for n,s in [(672,'UVLO_D'),(673,'EN_PWM'),(674,'NFAULT_D'),(675,'SYNCIN'),
                    (681,'SYNCOUT'),(682,'FAST_TRIP')]:
        expect(actual,f'Control.J{n}.1={s}')
    print('PASS clock pin mapping and interlock signals')

def interlock(C):
    """Extract combinational gates and positive-edge registers by package pin."""
    lines = ["wire V3V3=1, PGND=0;"]
    def gate(ref,out,op,*ins):
        names = [C[f'{ref}.{i}'] for i in ins]
        equation = ('~'+names[0]) if op=='~' else op.join(names)
        lines.append(f'wire {C[f"{ref}.{out}"]} = {equation};')
    for ref in ('U1805','U1807'):
        op='~' if ref=='U1805' else ''
        gate(ref,6,op,1)
        gate(ref,4,op,3)
    gate('U633',4,'~',2)
    for ref,op in [('U632','&'),('U634','|')]:
        for pin,a,b in [(3,1,2),(6,4,5),(8,9,10)]:
            gate(ref,pin,op,a,b)
    gate('U507',6,'&',1,2,4,5)
    gate('U507',8,'&',9,10,12,13)
    gate('U617',12,'&',1,2,13)
    gate('U617',6,'&',3,4,5)
    gate('U617',8,'&',9,10,11)
    for ref,pins in [('U631',(1,2,3,4,5)),('U612',(1,2,3,4,5)),('U612',(13,12,11,10,9))]:
        clr,d,ck,pre,q = [C[f'{ref}.{i}'] for i in pins]
        assert pre=='V3V3'
        lines.append(f'reg {q}; initial begin #0; if (!{clr}) {q} <= 0; end always @(posedge {ck} or negedge {clr}) {q} <= {clr} && {d};')
    return '\n'.join(lines)+'\n'
