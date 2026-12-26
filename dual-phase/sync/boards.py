"""KiCad bindings for the offline DP1 timing and analog-command fixtures."""
import csv
import os
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from firmware.kit import topology
from consolidation.phase import verify


def read(work, name):
    import pcbnew
    src = HERE.parent / 'kicad' / name / name
    pcb = pcbnew.LoadBoard(str(src.with_suffix('.kicad_pcb')))
    xml = work / (name+'.xml')
    if not xml.exists():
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


def audit(work):
    # Recheck the earlier Control MCU, all 33 U1802 pads, five DNP barriers,
    # A/B geometry, through-line and front-entry head against the native files.
    topology.audit(work,'ClockHead',ROOT/'consolidation/head')
    topology.audit(work,'Control',HERE.parent/'kicad/Control')
    c, cv = read(work,'Control')
    p, pv = read(work,'Power')
    verify.actual = {b+'.'+k:n for b,t in [('Control',c), ('Power',p)] for k,n in t.items()}
    verify.validate(True)
    for k,v in verify.C.items():
        assert c[k] == v, (k,v,c[k])
    # Generate the discrete logic model from actual pads, including U631..634.
    verify.C = c
    (work/'hard.svh').write_text(verify.interlock())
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
    """)
    bind(p,pv,"""
    U501 LM5170QPHPRQ1 CSA2_PROT CSB2_PROT - VINX - HV_LOCAL - RAMP2 OVPA UVLO_D COMP2 SS_D SW2 HB2 HO2 - LO2 PGND V10_AUX LO1 - HO1 HB1 SW1 OVPB COMP1 NFAULT_D RAMP1 VCCA_D IPK VCCA_D - BRKS BRKG CSB_PROT CSA_PROT IOUT1 IOUT2 EN_PWM SYNCIN SYNCOUT AGND EN_PWM AGND ISETA AGND OSC_D DT_D PGND
    R510 24R9 V10_AUX VCCA_D
    R516 40k2 OSC_D AGND
    R521 10k SYNCOUT AGND
    R607 10k EN_PWM PGND
    R610 10k ISETA AGND
    R611 9k53 CMD_A ISETA
    C601 220p ISETA AGND
    R591 CSS4J-4026K-5L00F L_IN B1_K A1_K L1_IN
    R592 CSS4J-4026K-5L00F L_IN B2_K A2_K L2_IN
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
