"""Independently trace the frozen mean command and crest detectors.

This reads two fresh KiCad exports. No firmware, ADC, command limit or
condition of operation is inferred from timer arithmetic.
"""
import argparse
import csv
from io import StringIO
from pathlib import Path
from math import isclose
import subprocess
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as XML
from demand import HERE, E, rows

ROOT=E.parent
SHUNT=.001
GAIN=.0625/SHUNT    # SNVSAQ6D §8.3.5.3 Eq 10, one channel
TIMER=8000
PROFILE=540


def native(name,work):
    path=work/(name+'.xml')
    subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml',
                    '-o',str(path),name+'.kicad_sch'],cwd=E/name,check=True)
    root=XML.parse(path)
    nets={f"{p.get('ref')}.{p.get('pin')}":n.get('name').split('/')[-1]
          for n in root.findall('nets/net') for p in n.findall('node')}
    parts={p.get('ref'):p.findtext('value') for p in root.findall('components/comp')}
    dnp={p.get('ref') for p in root.findall('components/comp')
         if p.find("property[@name='dnp']") is not None}
    return nets,parts,dnp


def require(nets,parts,dnp,groups,values):
    for net,pads in groups.items():
        for pin in pads.split():
            assert nets[pin]==net,(pin,nets[pin],net)
    for ref,value in values.items():
        assert parts[ref]==value and ref not in dnp,(ref,parts[ref])


def trace():
    with TemporaryDirectory() as tmp:
        power,parts,dnp=native('Power',Path(tmp))
        c,cp,absent=native('Control',Path(tmp))
    require(c,cp,absent,
        dict(CMD_PWM='U701.42 U1802.87 R8220.1', PWM_AND='U1802.84 R8223.1 R8224.1',
             CMD_DIG='R8223.2 J676.1 U1802.67', PGND='R8220.2 R8224.2'),
        dict(U701='STM32G474RET6',U1802='LCMXO2-1200HC-6TG100I',R8223='33R 1%'))
    assert 'J576.1,CMD_DIG,J676.1,CMD_DIG,in' in (ROOT/'docs/relay-pairs.csv').read_text().splitlines()
    assert any(r.startswith('U701,42,PA8,CMD_PWM,AF6 TIM1_CH1') for r in
               (E/'Control/MCU.csv').read_text().splitlines())
    require(power,parts,dnp,
        dict(CMD_DIG='J576.1 R611.1', ISETD='R611.2 U501.42 R610.1',
             ISETA='C601.1 U501.45',IPK='U501.30 R518.1',
             AGND='R610.2 C601.2 U501.44 U501.46 R518.2 R520.2',
             EN_PWM='U501.39 U501.43',OVPB='U501.25 R520.1',
             LEG_2V5='U5801.7 U5802.7 U5805.6 R5830.1 R5832.1',
             LEG_HI='R5830.2 R5831.1 U5803.5 U5803.9',
             LEG_LO='R5832.2 R5833.1 U5803.6 U5803.10',
             PGND='U5801.3 U5802.3 R5831.2 R5833.2',
             LEG1_I='U5801.5 U5803.4 U5803.7',LEG2_I='U5802.5 U5803.8 U5803.11',
             LEG_OK='U5803.1 U5803.2 U5803.13 U5803.14 U5804.2',
             NFAULT_D='U5804.4 U501.27'),
        dict(R611='100R',R610='10k',C601='9n1 C0G',R518='15k 0.1%',R520='34k8 0.1%',
             U5801='INA241A3IDDFR',U5802='INA241A3IDDFR',
             R5830='2k05 0.1%',R5831='10k 0.1%',R5832='12k7 0.1%',R5833='10k 0.1%'))
    assert {p for p,n in power.items() if n=='ISETA'}=={'C601.1','U501.45','TP602.1'}
    assert {p for p,n in power.items() if n=='ISETD'}=={'R610.1','R611.2','U501.42','TP601.1'}
    assert {'JP401','R91701','R97700','R97701','R97702','R90188','R90190','R90198'}==dnp
    for i,a,b in [(1,'36','35'),(2,'1','2')]:
        r='R59'+str(i)
        t='R58'+str(i)
        stem=str(i+4)
        u='U580'+str(i)
        f='C'+stem+'21'
        g='C58'+str(i)+'0'
        x='R'+stem+'71'
        y='R'+stem+'72'
        suffix='' if i==1 else '2'
        require(power,parts,dnp,{
            'L_IN':r+'.1',f'L{i}_IN':r+f'.4 L50{i}.1',
            f'B{i}_K':f'{r}.2 {t}0.1 {y}.1',f'A{i}_K':f'{r}.3 {t}1.1 {x}.1',
            f'CSA{suffix}_PROT':f'{x}.2 {f}.1 U501.{a}',
            f'CSB{suffix}_PROT':f'{y}.2 {f}.2 U501.{b}',
            f'LEG{i}_P':f'{t}0.2 {g}.1 {u}.8',f'LEG{i}_N':f'{t}1.2 {g}.2 {u}.1'},
            {r:'CSS4J-4026R-1L00F',t+'0':'1R',t+'1':'1R',x:'1R 1%',y:'1R 1%',
             f:'470n 25V',g:'470n 25V'})


def detectors():
    # Distinguish equation 13 from the table tested with RIPK=40 kohm.
    ripk=15000.
    eq=ripk*1.1e-6/SHUNT
    typ=ripk*25e-6*.048/SHUNT
    early=ripk*.999*24.375e-6*.0385/(SHUNT*1.0275)
    late=ripk*1.001*25.625e-6*.06225/(SHUNT*.9725)
    b2=ROOT/'verification/distributed/phase/IPK.csv'
    trial=next(r for r in csv.DictReader(b2.read_text().splitlines())
               if r['case']=='E96' and r['path']=='native')
    for field,calc in [('equation_13_A',eq),('typical_extrap_A',typ),
                       ('early_extrap_A',early),('late_extrap_A',late)]:
        assert isclose(float(trial[field]),calc,abs_tol=.000001)
    hi=(2.5*10000/12050-1.25)/(.001*50)
    lo=(2.5*10000/22700-1.25)/(.001*50)
    leak=26.8/(1.e6+34800.) # Typical internal CSB1 to OVPB, SNVSAQ6D
    print(f'Eq13 {eq:.3f} A, table extrapolation {typ:.3f} A [{early:.4f}, {late:.4f}]')
    print(f'Nominal voltage window expressed as leg A [{lo:.4f}, {hi:.4f}]')
    print(f'OVPB loading only, 26.8 V applied to CSB1, 1 ohm arm {leak*1e6:.2f} uV')


def equivalent():
    # These are continuous signal equivalents. Never create timer values
    # or firmware from them. The inhibited board supplies zero output.
    for q in rows():
        if q['P1_V']!=48 or q['Station']!='S03' or q['Split']=='near240':
            continue
        amps=q['J7840_K402_A']
        duty=amps/(2*GAIN)
        trial=2*GAIN*PROFILE/TIMER
        yield dict(Aux=q['Aux'],NTS_eta=q['NTS_eta'],Split=q['Split'],
            Boost_eta=q['Boost_eta'],Board_V=q['Loaded_V'],
            Gross_W=q['Gross_branch_W'],Input_mean_A=amps,Leg_sense_mV=amps*SHUNT*500.,
            Ideal_ISETD_pct=100*duty,Ideal_ISETA_V=3.125*duty,
            Equivalent_540_ratio=amps/trial,
            Loaded_V_at_540=q['Gross_branch_W']/q['Boost_eta']/trial,
            Loaded_V_at_K402_carry=q['Min_loaded_V_at_K402_carry'],State='HOLD')


def report():
    out=StringIO()
    records=list(equivalent())
    w=csv.DictWriter(out,fieldnames=list(records[0]),lineterminator='\n')
    w.writeheader()
    for row in records:
        w.writerow({k:f'{v:.6f}' if isinstance(v,float) else v for k,v in row.items()})
    return out.getvalue()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    trace()
    detectors()
    target=HERE/'Transfer.csv'
    if args.write:
        target.write_text(report())
    assert target.read_text()==report()
