"""KiCad bindings for the offline timing and analog-command fixtures."""
import csv
import os
from pathlib import Path
import subprocess
import shutil
import sys
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
import interlock
import topology

PCB = ROOT/'electronics'


def read(work, name):
    import pcbnew
    src = work / name / name
    pcb = pcbnew.LoadBoard(str(src.with_suffix('.kicad_pcb')))
    xml = work / (name+'.xml')
    if name == "Power":  # topology.audit already exported the routed Control capture
        subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',xml,
                        src.with_suffix('.kicad_sch')], check=True)
    doc = ET.parse(xml)
    parts = {x.get('ref'):x.findtext('value') for x in doc.findall('./components/comp')}
    schematic = {p.get('ref')+'.'+p.get('pin'):topology.norm(net.get('name'))
                 for net in doc.findall('./nets/net') for p in net}
    pads = {}
    for fp in pcb.GetFootprints():
        ref = fp.GetReference()
        assert parts[ref] == fp.GetValue(), (ref, parts[ref], fp.GetValue())
        for pad in fp.Pads():
            if not pad.GetNumber():
                continue
            key = ref+'.'+pad.GetNumber()
            actual = topology.norm(pad.GetNetname())
            assert pads.setdefault(key,actual) == actual == schematic[key], (name,key,actual,schematic.get(key))
    print(name, len(pads), 'numbered pad identities agree with native capture')
    return pads, parts


def capture(work, project, name):
    xml = work / (name + '.xml')
    subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '--format', 'kicadxml',
                    '-o', xml, project], check=True)
    doc = ET.parse(xml)
    return doc, {p.get('ref')+'.'+p.get('pin'):topology.norm(net.get('name'))
                 for net in doc.findall('./nets/net') for p in net}


def audit(work):
    sys.path.insert(0, str(PCB))
    import routed
    for name in ('Control', 'Power'):
        routed.layout_input(shutil.copytree(PCB/name, work/name))
    # Verify the MCU, all 33 U1802 pads, five DNP barriers, A/B geometry and clock head.
    probes = topology.audit(work,'Supervisor',PCB/'Supervisor')
    topology.audit(work,'ClockHead',PCB/'ClockHead')
    probes += topology.audit(work,'Control',work/'Control')
    with (HERE.parent/'mcu/Access.csv').open() as f:
        assert [{k:str(v) for k,v in row.items()} for row in probes] == list(csv.DictReader(f))
    control = read(work, 'Control')
    check(work, control, read(work, 'Power'))
    # The DP2 receiver was paired with the flat Power candidate. Preserve that
    # test independently of the current distributed, hierarchical sheets.
    sys.path.insert(0, str(PCB/'distribution/Assembly'))
    from native import central_project, SNAPSHOT
    central_project('Power', work/'central')
    _, central = capture(work, work/'central/Power.kicad_sch', 'CentralPower')
    interlock.validate(control[0], central)
    assert central['J573.1'] == central['R7807.1'] == 'EN_REQ_IN'
    assert central['R7807.2'] == central['Q7805.3'] == central['U501.43'] == 'EN_PWM'
    print('Central Power split enable at', SNAPSHOT[:7])

    _, live = capture(work, PCB/'Power/Power.kicad_sch', 'DistributedPower')
    doc, ctrl = capture(work, PCB/'Control/Control.kicad_sch', 'DistributedControl')
    assert doc.find("components/comp[@ref='JP602']/property[@name='dnp']") is not None
    distributed(ctrl, live)


def distributed(ctrl, live):
    """Check full hierarchical names including each side of the actual loom."""
    assert ctrl['JP602.1'] == ctrl['U711.7'] == 'PWM_DRV'
    assert ctrl['JP602.2'] == ctrl['U1802.60'] == 'EN_PWM'
    assert ctrl['U1802.39'] == ctrl['U1859.1'] == 'FPGA_SAFE_KICK'
    assert ctrl['U1859.6'] == ctrl['U1880.11'] == 'PROGRESS_OK'
    assert ctrl['U1880.8'] == ctrl['U711.1'] == ctrl['U711.19'] == ctrl['U1802.10'] == 'OUTPUT_DISABLE'
    assert ctrl['U1801.4'] == ctrl['U1802.68'] == 'CLK_DE'
    assert ctrl['U1801.5'] == ctrl['U1802.69'] == 'CLK_D'
    assert ctrl['U1801.2'] == ctrl['U1802.7'] == 'CLK_RX'
    assert ctrl['U1802.51'] == ctrl['R1801.1'] == 'SYNC_GATE'
    assert ctrl['U711.9'] == ctrl['U1802.28'] == 'UVLO_D'
    assert ctrl['U1802.84'] == ctrl['R8223.1'] == 'PWM_AND'
    assert ctrl['U1802.67'] == ctrl['R8223.2'] == 'CMD_DIG'
    assert ctrl['R1801.2'] == 'Drive/SYNCIN'
    assert ctrl['U1807.1'] == 'Drive/SYNCOUT'
    assert ctrl['U1807.3'] == 'Drive/NFAULT_D'
    assert ctrl['U1807.6'] == ctrl['U1802.8'] == 'CLK_FB'
    assert ctrl['U1802.36'] == live['R8206.2'] == 'BIAS_OK'
    assert live['R7807.1'] == 'Boost/EN_REQ_IN'
    assert live['R7807.2'] == live['Q7805.3'] == live['U501.43'] == live['U501.39'] == 'EN_PWM'
    assert live['R607.1'] == 'EN_PWM' and live['R607.2'] == 'PGND'
    assert live['U501.27'] == 'NFAULT_D'
    assert live['U501.10'] == live['R526.1'] == 'Boost/UVLO_D'
    assert live['U501.40'] == live['R1802.1'] == 'Boost/SYNCIN'
    assert live['U501.41'] == live['R521.1'] == 'Boost/SYNCOUT'
    assert live['R1802.2'] == live['R521.2'] == live['R526.2'] == 'Boost/AGND'
    with (ROOT/'physical/Harness/Cuts.csv').open() as stream:
        cuts = list(csv.DictReader(stream))
    for jack, power, control in [
            (570,'BIAS_OK','BIAS_OK'), (571,'PGND','PGND'),
            (572,'Boost/UVLO_D','UVLO_D'), (573,'Boost/EN_REQ_IN','EN_PWM'),
            (574,'NFAULT_D','Drive/NFAULT_D'), (575,'Boost/SYNCIN','Drive/SYNCIN'),
            (576,'CMD_DIG','CMD_DIG'), (577,'Boost/AGND','Drive/AGND'),
            (581,'Boost/SYNCOUT','Drive/SYNCOUT'), (582,'Boost/FAST_TRIP','FAST_TRIP')]:
        p, c = f'J{jack}.1', f'J{jack+100}.1'
        assert (live[p], ctrl[c]) == (power, control), (p, live[p], c, ctrl[c])
        a, b = 'Power.'+p, 'Control.'+c
        assert [(r['A'],r['B']) for r in cuts if a in (r['A'],r['B']) or b in (r['A'],r['B'])] == [(a,b)], (a,b)
    print('Distributed clock, common watchdog disable, open PWM link and ten loom pairs agree. HOLD.')


def exported(name):
    """Use the checked-in pin and component tables for the host check only."""
    pads = {}
    with (PCB/'Pins.csv').open() as f:
        for row in csv.DictReader(f):
            if row['board'] == name:
                key = row['reference']+'.'+row['pin']
                net = topology.norm(row['net'])
                assert pads.setdefault(key,net) == net, key
    with (PCB/'Parts.csv').open() as f:
        parts = {row['reference']:row['value'] for row in csv.DictReader(f) if row['board']==name}
    return pads, parts


def check(work, control, power):
    c, cv = control
    p, pv = power
    assert (len(c), len(p)) == (1037, 393)
    interlock.validate(c, p)
    (work/'hard.svh').write_text(interlock.interlock(c))
    rows = []
    def bind(table, values, spec):
        for line in spec.strip().splitlines():
            ref, value, *signals = line.split()
            assert values[ref].startswith(value), (ref,values[ref])
            for i,signal in enumerate(signals,1):
                key = ref+'.'+str(i)
                assert table[key] == signal, (key,table[key],signal)
    bind(c,cv,"""
    J1801 From CLK5_ISO CLK_A CLK_B CLK_R_ISO
    J1802 To CLK5_ISO CLK_A CLK_B CLK_R_ISO
    U1801 ISO1450DW V3V3 PGND CLK_RX PGND PGND PGND - PGND CLK_R_ISO - - CLK_A CLK_B - CLK_R_ISO CLK5_ISO
    R1801 33R CLK_TX_S SYNCIN
    R8309 47k EN_PWM PGND
    U8220 REF35250 AGND AGND V3V3 V3V3 - CMD_REF
    U8221 SN74LVC1G3157 CMD_REF AGND AGND CMD_CHOP V3V3 CMD_PWM
    R8220 10k CMD_PWM AGND
    R8221 3k92 CMD_CHOP CMD_F
    C8223 470n CMD_F AGND
    R8222 10k0 CMD_FB AGND
    R8420 1k80 CMD_DRV CMD_FB
    U618 TLV9001 CMD_DRV AGND CMD_F CMD_FB V3V3
    U619 SN74LVC1G3157 CMD_DRV AGND AGND CMD_BUF V3V3 EN_PWM
    R609 100R CMD_BUF CMD_A
    R501 CSS4J-4026K-5L00F LV_FAST CSB1 CSA1 L_IN
    J566 CSB1 CSB1
    J567 CSA1 CSA1
    R8210 1R LV_FAST TRIP_P
    R8211 1R L_IN TRIP_N
    """)
    bind(p,pv,"""
    U501 LM5170QPHPRQ1 CSA2_PROT CSB2_PROT - VINX - HV_LOCAL - RAMP2 OVPA UVLO_D COMP2 SS_D SW2 HB2 HO2 - LO2 PGND V10_AUX LO1 - HO1 HB1 SW1 OVPB COMP1 NFAULT_D RAMP1 VCCA_D IPK VCCA_D - BRKS BRKG CSB_PROT CSA_PROT IOUT1 IOUT2 EN_PWM SYNCIN SYNCOUT AGND EN_PWM AGND ISETA AGND OSC_D DT_D PGND
    R510 24R9 V10_AUX VCCA_D
    R516 40k2 OSC_D AGND
    R517 39k2 DT_D AGND
    R521 10k SYNCOUT AGND
    R607 10k EN_PWM PGND
    R610 10k ISETA AGND
    R611 9k53 CMD_A ISETA
    C601 220p ISETA AGND
    R591 CSS4J-4026K-5L00F L_IN B1_K A1_K L1_IN
    R592 CSS4J-4026K-5L00F L_IN B2_K A2_K L2_IN
    L501 AGP2923-103KL L1_IN SW1
    L502 AGP2923-103KL L2_IN SW2
    R571 1R A1_K CSA_PROT
    R572 1R B1_K CSB_PROT
    R671 1R A2_K CSA2_PROT
    R672 1R B2_K CSB2_PROT
    TP638 IOUT2 IOUT2
    Q502 BSC035N10 PGND PGND PGND GL SW1
    Q503 BSC035N10 SW1 SW1 SW1 GH LEG_H
    Q602 BSC035N10 PGND PGND PGND GL2 SW2
    Q603 BSC035N10 SW2 SW2 SW2 GH2 LEG_H
    R512 2R2 LO1 GL
    R513 2R2 HO1 GH
    R612 2R2 LO2 GL2
    R613 2R2 HO2 GH2
    """)
    assert c['U701.42']=='CMD_PWM' and 'R523' not in pv
    assert (c['U8210.8'],c['U8210.1'])==('TRIP_P','TRIP_N')
    for suffix,net in enumerate('V10_AUX PGND UVLO_D EN_PWM NFAULT_D SYNCIN CMD_A AGND IOUT1'.split(),70):
        rows.append(('J6'+str(suffix),'J5'+str(suffix),net))
    rows += [('J681','J581','SYNCOUT'),('J682','J582','FAST_TRIP'),
             ('J566','J580','CSB1'),('J567','J579','CSA1'),('J562','J589','L_IN')]
    for a,b,signal in rows:
        assert c[a+'.1']==p[b+'.1']==signal, (a,b,signal)
    with (work/'Pairs.csv').open('w') as stream:
        csv.writer(stream,lineterminator='\n').writerows([('Control','Power','net'),*rows])


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('assertions required')
    work=Path(sys.argv[1]).resolve()
    for k in ('HOME','XDG_CONFIG_HOME','XDG_CACHE_HOME','XDG_DATA_HOME'):
        os.environ[k]=str(work/k)
        (work/k).mkdir(exist_ok=True)
    audit(work)
