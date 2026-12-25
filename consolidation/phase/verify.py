#!/usr/bin/env python3
"""Pin-based discrete model, integrated incident tests and MachXO2 logic sizing."""
from pathlib import Path
from collections import Counter
import argparse, csv, json, os, re, subprocess, tempfile

D = Path(__file__).resolve().parent
CORE = D.parents[1] / 'l32' / 'clock' / 'phase.v'
P = {v['ref']:v for v in json.loads((D/'parts.json').read_text())}
C = {f"{ref}.{n}":net for ref,v in P.items()
     for n,net in enumerate(v['pins'],1) if net}
# Use the pre-existing logic from the actual board export, not the phase dictionary.
with (D.parent/'review'/'Nets.csv').open() as f:
    actual = {r['PCB']+'.'+pin:r['Signal'].lstrip('/') for r in csv.DictReader(f)
              for pin in r['Pins'].split()}
for key,signal in actual.items():
    if key.startswith('Control.U63'):
        C[key.split('.',1)[1]] = signal

def validate(require_board=False):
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
    assert [name.split('/')[0] for name in P['U1802']['names']] == sites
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
    if require_board:
        for pin,net in C.items():
            if pin.split('.')[0] in P:
                expect(actual,'Control.'+pin+'='+net)
        for n,s in [(672,'UVLO_D'),(673,'EN_PWM'),(674,'NFAULT_D'),(675,'SYNCIN'),
                    (681,'SYNCOUT'),(682,'FAST_TRIP')]:
            expect(actual,f'Control.J{n}.1={s}')
    print('Pin mapping PASS. Native board comparison', 'included' if require_board else 'skipped')

def interlock():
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

def simulate(work):
    (work/'hard.svh').write_text(interlock())
    iv = ['iverilog']
    if os.getenv('IVL_PATH'):
        iv += ['-B'+os.environ['IVL_PATH']]
    subprocess.run(iv+['-Wall','-g2012','-s','station_tb','-o','sim',CORE,
                       D/'station.v',D/'station_tb.sv'],check=True,cwd=work)
    subprocess.run(['vvp','sim'],cwd=work,check=True)
    (D/'Incidents.csv').write_bytes((work/'Incidents.csv').read_bytes())

def synth(work):
    version = subprocess.check_output(['yosys','-V'],text=True).strip()
    out = [['tool','profile','count','position','FB_proxy','TRELLIS_FF','LUT4','CCU2D',
            'LUT4_plus_2xCCU2D','other_cells']]
    for n,p in [(0,0),(3,1),(3,2),(3,3),(14,4),(16,16)]:
        fb,profile=(333,1) if n else (0,0)
        script = (f'read_verilog "{CORE}" "{D}/station.v"; '
                  f'chparam -set COUNT {n} -set POS {p} -set FB {fb} -set PROFILE {profile} station; '
                  'synth_lattice -family xo2 -top station -json design.json; check -assert')
        subprocess.run(['yosys','-Q','-T','-q','-p',script],cwd=work,check=True)
        module=json.loads((work/'design.json').read_text())['modules']['station']
        cells=Counter(c['type'] for c in module['cells'].values())
        if not n:
            for name in ['CLK_TX_S','CK_PHASE_OK']:
                assert module['ports'][name]['bits']==['0'],module['ports'][name]
        ff,lut,carry=[cells.pop(name,0) for name in ('TRELLIS_FF','LUT4','CCU2D')]
        used=lut+2*carry
        assert used<=1280 and ff<=1280 and (not profile or min(ff,used)>0)
        out.append([version,profile,n,p,fb,ff,lut,carry,used,
                    ' '.join(k+'='+str(cells[k]) for k in sorted(cells))])
        print('XO2 sizing',n,p,ff,lut,carry)
    with (D/'Synthesis.csv').open('w') as f:
        csv.writer(f, lineterminator='\n').writerows(out)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--board',action='store_true',help='check phase pins on exported Control board too')
    parser.add_argument('--pins-only',action='store_true')
    args=parser.parse_args()
    validate(args.board)
    if not args.pins_only:
        with tempfile.TemporaryDirectory() as td:
            synth(Path(td))
            simulate(Path(td))
