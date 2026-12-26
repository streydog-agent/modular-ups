"""Cross-check actual KiCad exports, physical pad nets, omitted links and probe coordinates."""
import argparse,csv,io,json,os,subprocess,tempfile
from pathlib import Path
import xml.etree.ElementTree as ET

D=Path(__file__).resolve().parent
ROOT=D.parents[1]
C=ROOT/'consolidation'

def norm(s):
    if not s or s.startswith('unconnected-') or s in ('NC','-'):
        return '-'
    return s.lstrip('/')

def audit(tmp,name,source):
    import pcbnew
    xml=tmp/(name+'.xml')
    subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',xml,
                   source/(name+'.kicad_sch')],check=True)
    doc=ET.parse(xml)
    parts={r.get('ref'):r for r in doc.findall('./components/comp')}
    nets={(p.get('ref'),p.get('pin')):norm(net.get('name')) for net in doc.findall('./nets/net') for p in net}
    pcb=pcbnew.LoadBoard(str(source/(name+'.kicad_pcb')))
    loc={}
    physical={}
    for fp in pcb.GetFootprints():
        ref=fp.GetReference()
        for pad in fp.Pads():
            k=(ref,pad.GetNumber())
            if not k[1]:
                continue
            signal=norm(pad.GetNetname())
            assert physical.setdefault(k,signal)==signal,k
            pos=pad.GetPosition()
            loc[k]=(pcb.GetLayerName(fp.GetLayer()),round(pcbnew.ToMM(pos.x),3),round(pcbnew.ToMM(pos.y),3))
    expected={'Power':(137,324),'Control':(374,1037),'Supervisor':(224,809),'ClockHead':(15,63)}[name]
    assert (len(pcb.GetFootprints()),len(physical))==expected,(name,len(pcb.GetFootprints()),len(physical))
    seen=set()
    def check(ref,pin,signal):
        key=ref,str(pin)
        assert norm(signal)==nets[key]==physical[key],(name,key,signal,nets.get(key),physical.get(key))
        seen.add(key)
    def sequence(ref,wires):
        for i,v in enumerate(wires,1):
            check(ref,i,v)
    def open_part(ref):
        assert parts[ref].find('./property[@name="dnp"]') is not None,ref
        assert pcb.FindFootprintByReference(ref).IsDNP(),ref
    if name in ('Control','Supervisor'):
        ref='U701' if name=='Control' else 'U2202'
        assert parts[ref].findtext('value')=='STM32G474RET6'
        with (D/'Pins.csv').open() as f:
            seq=[r['net'] for r in csv.DictReader(f) if r['device']==ref]
        assert len(seq)==64
        sequence(ref,seq)
    probes=[]
    if name=='Control':
        # Reuse the front S18 line model only with the same Control A/B paths.
        old=next(b for b in json.loads((C/'review/geometry.json').read_text()) if b['id']=='Control')
        expected=sorted(tuple(t) for t in old['tracks'] if t[1] in ('CLK_A','CLK_B'))
        def mm(v):
            return round(pcbnew.ToMM(v),5)
        actual=[]
        for t in pcb.GetTracks():
            net=norm(t.GetNetname())
            if net in ('CLK_A','CLK_B'):
                a,b=t.GetStart(),t.GetEnd()
                actual.append((pcb.GetLayerName(t.GetLayer()),net,
                     round(mm(a.x)-100,5),round(mm(a.y)-50,5),round(mm(b.x)-100,5),
                     round(mm(b.y)-50,5),mm(t.GetWidth())))
        assert len(expected)==20 and sorted(actual)==expected,'line path changed'
        for ref in ('JP602','R535','R546','R8405','R8408'):
            open_part(ref)
        fpga=next(x for x in json.loads((C/'phase/parts.json').read_text()) if x['ref']=='U1802')
        assert parts['U1802'].findtext('value')==fpga['value']
        sequence('U1802',fpga['pins'])
        sequence('U611','EXT_OK WD_ALIVE - CMD_ALIVE POWER_OK HARD_OK PGND POWER_OK RAILS_OK CLK_RST_N - RET_OK RAILS_OK V3V3'.split())
        sequence('U604','PGND WD_KICK CLK_RST_N PGND WD_ALIVE WD_EXT WD_TIM V3V3'.split())
        sequence('U605','PGND CMD_FRESH CLK_RST_N PGND CMD_ALIVE CMD_EXT CMD_TIM V3V3'.split())
        for part,value,wires in [('C771','100n stable','WD_EXT WD_TIM'),('R771','30k1 0.1%','WD_TIM V3V3'),
             ('C774','100n stable','CMD_EXT CMD_TIM'),('R774','18k2 0.1%','CMD_TIM V3V3')]:
            assert parts[part].findtext('value')==value
            sequence(part,wires.split())
        sequence('R701',['BOOT0','PGND'])
        sequence('U531','PACK_OC PGND POST_AVG PACK_SET V3V3'.split())
        sequence('JP602',['PWM_DRV','EN_PWM'])
        sequence('R721',['POST_AVG','POST_ADC'])
        sequence('R722',['PACK_SET','SET_ADC'])
        sequence('R723',['BR_I','BR_ADC'])
        sequence('R724',['BR_ADC','PGND'])
        sequence('R501','LV_FAST CSB1 CSA1 L_IN'.split())
        for base,signals in ((7301,'SWDIO SWCLK NRST V3V3 PGND'),(8310,'CK_TMS CK_TCK CK_TDI CK_TDO'),
                             (8403,'PACK_PWM POST_AVG PACK_SET')):
            for i,s in enumerate(signals.split()):
                ref='TP'+str(base+i)
                check(ref,1,s)
                probes.append((ref,'1'))
        for j,side in enumerate('PN'):
            for i,k in enumerate(('SCLK','DOUT','DIN','CS_N','DRDY','DIAG','PULSE','PGND')):
                check('J'+str(7501+j*10+i),1,k+'_'+side if k!='PGND' else k)
        for ref,i,x in [('U1803',2,'SYNCIN'),('U1807',1,'SYNCOUT'),('U1807',6,'CLK_FB'),
          ('TP1805',1,'CLK_RX'),('J675',1,'SYNCIN'),('J681',1,'SYNCOUT'),('J7613',1,'EXT_OK'),
          ('J7614',1,'RET_OK'),('J7608',1,'PROOF_OK'),('U707',2,'FDCAN_TX'),('U707',3,'FDCAN_RX')]:
            check(ref,i,x)
    elif name=='ClockHead':
        sequence('U3801','CLK3_H HEAD_RET - CLK3_H CLK3_H CLK_TX - HEAD_RET CLK_R_ISO - - CLK_A CLK_B - CLK_R_ISO CLK5_ISO'.split())
        sequence('J3801','CLK5_ISO CLK_A CLK_B CLK_R_ISO'.split())
        sequence('J3804','CLK3_H HEAD_RET CLK_RST'.split())
        sequence('J3805',['CLK5_ISO','CLK_R_ISO'])
    elif name=='Supervisor':
        sequence('J2205','HEAD_3V3 HEAD_RET CLK_RST'.split())
        sequence('J2401','LIMIT_CMD LIMIT_ECHO INV_PROOF HEAD_RET'.split())
        sequence('J2201','HEAD_3V3 SWDIO HEAD_RET SWCLK NRST HEAD_RET'.split())
        probes=[('J2201',str(j)) for j in range(1,7)]
        for ref in ('R2627','R2628','R3120','R3121','R3122','R3123','R3220','R3221','R3222','R3223'):
            open_part(ref)
        for ref,i,s in [('U2103',1,'V_BUS'),('U2103',2,'I_SRC'),('U2103',3,'I_LOAD'),('U2103',4,'I_AUX')]:
            check(ref,i,s)
    else:
        sequence('Q502','GL SW1 PGND'.split())
        sequence('Q503','GH LEG_H SW1'.split())
        sequence('R512',['LO1','GL'])
        for ref,i,s in [('U501',40,'SYNCIN'),('U501',41,'SYNCOUT'),('U501',20,'LO1'),('U501',39,'EN_PWM'),
                        ('J575',1,'SYNCIN'),('J581',1,'SYNCOUT'),('R607',1,'EN_PWM')]:
            check(ref,i,s)
        assert 'TP1801' not in parts
    print(name,len(seen),'matched pins')
    return [dict(board=name,ref=k[0],pin=k[1],net=nets[k],face=loc[k][0],KiCad_X_mm=loc[k][1],
                 KiCad_Y_mm=loc[k][2],stage='HOLD') for k in probes]

if __name__=='__main__':
    if not __debug__:
        raise SystemExit('assertions required')
    ap=argparse.ArgumentParser()
    ap.add_argument('--write',action='store_true')
    args=ap.parse_args()
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for k in ('HOME','XDG_CONFIG_HOME','XDG_CACHE_HOME','XDG_DATA_HOME'):
            os.environ[k]=str(tmp/k)
            (tmp/k).mkdir()
        report=audit(tmp,'Supervisor',C/'controller')
        report+=audit(tmp,'ClockHead',C/'head')
        for name in ('Control','Power'):
            report+=audit(tmp,name,C/'source-integration'/name)
    buffer=io.StringIO()
    w=csv.DictWriter(buffer,fieldnames=list(report[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(report)
    target=D/'Access.csv'
    if args.write:
        target.write_bytes(buffer.getvalue().encode())
    else:
        assert target.read_bytes()==buffer.getvalue().encode(),'probe locations changed'
