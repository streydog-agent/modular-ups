"""Bind to board exports and screen propagation at the trial sample point."""
import csv
from math import ceil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def read(file):
    with (ROOT/file).open(newline='') as stream:
        return list(csv.DictReader(stream))


def bindings():
    # Verify actual endpoint pairs rather than searching for net names.
    def group(name,rows,ref,pin,net,pairs):
        values = {}
        for row in rows:
            key = f'{row[ref]}.{row[pin]}'
            values.setdefault(key,[]).append(row[net])
        for expected,keys in pairs.items():
            for key in keys.split():
                assert values.get(key)==[expected],(name,key,expected,values.get(key))
                yield dict(target=name,terminal=key,net=expected,status='HOLD')

    base = 'electronics/'
    archived_mcu = read('firmware/mcu/Pins.csv')
    control_mcu = read(base+'Control/MCU.csv')
    for chip,mcu in (('U701',control_mcu),('U701',archived_mcu),('U2202',archived_mcu)):
        for i,j in ((45,'RX'),(46,'TX')):
            row, = [r for r in mcu if r['device']==chip and r['pin']==str(i)]
            assert (row['pad'],row['allocation'],row['firmware_writes'])==(
                'PA'+str(i-34),'AF9 FDCAN1 '+j,'0')
    h = read(base+'Supervisor/Pins.csv')
    s = [r for r in read(base+'Pins.csv') if r['board']=='Control']
    yield from group('Supervisor',h,'reference','pin','net',{
        'HSE8':'U2202.5 R2209.2','XO8':'X2201.3 R2209.1',
        'H_RX':'U2202.45 U2201.5','H_TX':'U2202.46 U2201.3 R2217.1',
        'HEAD_3V3':'U2201.1 R2217.2','HEAD_RET':'U2201.2 U2201.8',
        'CAN_HEAD':'J2209.1 U2201.11 U2201.16','AUX_R':'J2209.4 U2201.9 U2201.10 U2201.15',
        'CANH':'J2209.2 U2201.13 R1201.1','CANL':'J2209.3 U2201.12 R1201.2',
        'LIMIT_CMD':'U2202.35','LIMIT_ECHO':'U2202.36','INV_PROOF':'U2202.55',
        'CS_N':'U2202.18 R2218.1 U2101.3','SCLK':'U2202.19 U2101.4',
        'ADC_DO':'U2202.20 U2101.6','ADC_DI':'U2202.21 U2101.5',
        'SEL_N':'U2101.14 U2103.8','CLK':'U2101.13 U2103.11',
        'DIN':'U2101.12 U2103.9','DOUT':'U2101.11 U2103.10'})
    # The routed board has a different SOIC and pinout. Keep the historical
    # fixture identifiable without asserting it is fitted to this candidate.
    yield from group('RoutedControlLegacy',s,'reference','pin','net',{
        'OSC_IN':'X701.3 U701.5','V3V3':'R725.2 U707.1','PGND':'U707.4',
        'FDCAN_RX':'U701.45 U707.3','FDCAN_TX':'U701.46 U707.2 R725.1',
        'CANH':'U707.7 J7403.1','CANL':'U707.6 J7402.1','CAN_5V':'J7404.1 U707.8',
        'AUX_R':'J7401.1 U707.5'})
    b = {r['Reference']:r['MPN'] for r in read(base+'Supervisor/Parts.csv')}
    c = {r['reference']:r['value'] for r in read(base+'Parts.csv') if r['board']=='Control'}
    assert (b['U2201'],b['R1201'],b['X2201'])==('ISO1042DWR','RC1206FR-07120RL','ASE-8.000MHZ-LC-T')
    assert (b['U2101'],b['U2103'])==('ISO7741DWR','MCP3204-BI/SL')
    assert (c['U707'],c['X701'])==('ISO1042DWVR','ASE-16.000MHZ-LC-T')
    # These assertions belong to the shared-supply TCAN harness only.
    # The following 163-row replay remains byte-identical to the legacy case.
    frozen = 'verification/fixtures/central/Control/'
    current = read(frozen+'Netlist.csv')
    bom = {r['Ref']:r for r in read(frozen+'BOM.csv')}
    devices = {r['Ref']:r for r in current}
    retired = {'J7401','J7404'}
    assert not retired.intersection(devices) and not retired.intersection(bom)
    for ref,mpn in (('U707','TCAN1042HGVDRQ1'),('X701','ASE-16.000MHZ-LC-T')):
        assert devices[ref]['Population']=='FIT'
        assert devices[ref]['Value']==bom[ref]['Candidate_MPN']==mpn
    assert devices['U707']['Footprint']==bom['U707']['Footprint']=='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm'
    pins = [dict(ref=r['Ref'],pin=pin,net=net) for r in current
            for pin,net in (item.split('=',1) for item in r['Pin_nets'].split())]
    yield from group('Control',pins,'ref','pin','net',{
        'OSC_IN':'X701.3 U701.5',
        'V3V3':'R725.2 U707.5 C732.1 J7453.1','V5':'U707.3 C733.1 J7451.1',
        'PGND':'U707.2 U707.8 C732.2 C733.2 J7452.1 J7454.1',
        'FDCAN_RX':'U701.45 U707.4','FDCAN_TX':'U701.46 U707.1 R725.1',
        'CANH':'U707.7 J7403.1','CANL':'U707.6 J7402.1'})
    mates = read(frozen+'Endpoints.csv')
    assert not retired.intersection(r['Control'].split('.')[0] for r in mates)
    for port,net,mate,remote in (
        ('J7403.1','CANH','Tee.J7403.1','CANH'),
        ('J7402.1','CANL','Tee.J7402.1','CANL'),
        ('J7451.1','V5','SharedStation.X9604.3','V5'),
        ('J7452.1','PGND','SharedStation.X9604.2','STN_RET_HIGH_CURRENT'),
        ('J7453.1','V3V3','SharedStation.X9605.3','V3V3'),
        ('J7454.1','PGND','SharedStation.X9605.2','STN_RET_HIGH_CURRENT')):
        row, = [r for r in mates if r['Control']==port]
        assert (row['Net'],row['Mate'],row['Remote_net'])==(net,mate,remote)
    interfaces = read(base+'interfaces/Pins.csv')
    yield from group('Tee',[r for r in interfaces if r['Assembly']=='Tee'],'Ref','Pin','Net',{
        'CANH':'J7403.1','CANL':'J7402.1'})
    paths = read(base+'distribution/Pins.csv')
    yield from group('SharedHead',[r for r in paths if r['project']=='SharedHead'],'ref','pin','net',{
        '/CAN_RX':'X98602.45 X98605.5 U93002.8 U93010.5',
        '/CAN_TX':'X98602.46 X98605.3 U93002.25 U93010.6',
        '/CAN_HEAD':'U93009.3 U93010.1','/HEAD_RET_SHARED':'U93010.2',
        '/CANH':'U93010.3 J93011.S1','/CANL':'U93010.4 J93011.S2',
        '/HeadIO/STATE':'X98602.4','/HeadIO/SNAP_N':'X98602.6','/HeadIO/SHIFT':'X98602.51',
        '/XFER_REQ':'X98602.42','/M1_CLEAR':'X98602.43','/H_CLEAR_RX':'X98602.44',
        '/HeadIO/FS0':'X98614.1','/HeadIO/FS2':'X98614.3','/HeadIO/REF3':'X98614.13',
        '/HeadIO/SEL_N':'X98614.8','/HeadIO/DIN':'X98614.9',
        '/HeadIO/DOUT':'X98614.10','/HeadIO/CLK':'X98614.11'})
    yield from group('SharedStation',[r for r in paths if r['project']=='SharedStation'],'ref','pin','net',{
        '/V5':'X9604.3','/V3V3':'X9605.3','/STN_RET_HIGH_CURRENT':'X9604.2 X9605.2'})
    host = {r['Pin']:(r['Pad'],r['Prior'],r['IO1']) for r in read(base+'head/Host.csv')}
    for i,new in zip((4,6,42,43,44,45,46,51),
        ('STATE','SNAP_N','XFER_REQ','M1_CLEAR','H_CLEAR_RX','CAN_RX','CAN_TX','SHIFT')):
        row, = [r for r in h if r['reference']=='U2202' and r['pin']==str(i)]
        assert host['U2202.'+str(i)]==(row['function'],row['net'],new)
    handoff = {(r['Net'],r['From'],r['To']) for r in read(base+'distribution/Assembly/Handoff.csv')}
    assert {('CAN_HEAD','U93009.3','Supervisor.J2209.1'),
            ('V5','X9604.3','Control.J7451.1'),('V3V3','X9605.3','Control.J7453.1'),
            ('CAN_RX','X98602.45','Supervisor.U2202.45'),('CAN_TX','X98602.46','Supervisor.U2202.46')}<=handoff
    assert not any(end in ('Control.J7401.1','Control.J7404.1')
                   for _,src,dst in handoff for end in (src,dst))
    inv = [r for r in interfaces if r['Assembly']=='Inverter']
    yield from group('Inverter',inv,'Ref','Pin','Net',{
        'INV_PROOF':'U90068.25','LIMIT_CMD':'U90068.23','LIMIT_ECHO':'U90068.24',
        'AC_PROOF_P':'J404.9 U90068.5 U98708.4','AC_PROOF_R':'J404.10 U90068.6 U98708.3',
        'LIMIT_OK_P':'J404.11 U90068.7','LIMIT_OK_R':'J404.12 U90068.8',
        'LIMIT_CMD_P':'J404.17 U90068.13 U98710.1','LIMIT_CMD_R':'J404.18 U90068.14 U98710.2',
        'LIMIT_ECHO_P':'J404.19 U90068.15 U98709.4','LIMIT_ECHO_R':'J404.20 U90068.16 U98709.3',
        'DEAD_OUTPUT_P':'J404.21 U90068.17','DEAD_OUTPUT_R':'J404.22 U90068.18',
        'CMD_N':'U90069.8 U98710.4','ECHO_LED':'U90069.16 U98709.2','FIELD_LED':'U90069.14 U98708.2'})
    for name in ('LIMIT_OK','DEAD_OUTPUT'):
        for suffix in ('_P','_R'):
            assert {r['Ref'] for r in inv if r['Net']==name+suffix}=={'J404','U90068'}
    tail = [r for r in read('verification/clock-interface/Pads.csv') if r['board']=='Tail']
    assert {r['value'] for r in tail if r['ref']=='R1301'}=={'120R 1% 0.5W'}
    yield from group('Tail',tail,'ref','pin','net',{
        'CANH':'J1301.1 R1301.1','CANL':'J1301.2 R1301.2'})
    contacts = {r['alias']:r for r in read('mechanical/reports/DockContacts.csv')}
    cuts = {r['part']:r for r in read('mechanical/reports/DockCuts.csv')}
    for i,net,mm in ((1,'CANH',53.18384),(2,'CANL',52.96376)):
        name = 'S'+str(i)
        joint,wire = contacts[name],cuts['Tail_'+name]
        assert (joint['function'],joint['left'],joint['right'],joint['tail'])==(
            net,'43020-1200','43025-1200','J1301.'+str(i))
        assert wire['start']=='J9107.'+name and wire['end']==joint['tail']
        assert (float(wire['y0']),float(wire['z0']))==(float(joint['Y']),float(joint['Z']))
        assert float(wire['centreline_mm'])==mm
        yield dict(target='Joint',terminal=name,net=net,status='HOLD')


def physical():
    # Preserve the former all-ISO1042 trial. Not mixed-TCAN bus qualification.
    # TI SLLSF09F §5.10–11, Fig 6-7. Mixed driver and receiver. A 200 ns
    # recessive bit spans 155..210 ns at the bus plus -45..15 ns at RXD.
    # Ideal successive falling edges are assumed phase-locked. Derive the
    # most delayed rise and earliest possible end of a preceding dominant bit.
    early,late = 155-45,210+15
    setup,hold = 200-early,400-late
    assert (setup,hold)==(90,175)
    for n in (3,4,6):
        path = .250+n*.160+.080+.120
        total = .250+n*(.160+.120)+.080
        propagation = path/.15
        # One transmitter and n remote receivers. Compare remote CID plus
        # cable and connector trial to the external test load, excluding TX.
        load = n*15+40*total+5*(n+1)
        resistance = 1/(2/118.8+(n+1)/30000)
        for side,rate in (('head',60),('station',80)):
            tq = 1000/rate
            # Reserve the full inter-node sample-point difference at
            # the nominal/data transition in addition to a receiver tq.
            uncertainty = tq+200*10*(2*103e-6)+15+abs(11*12.5-8*1000/60)
            nominal = 800-2*(120+130+propagation)-tq-15-1000*10*(2*103e-6)
            assert nominal>0 and load>100
            for sample in ((7,8,9,10) if side=='head' else (10,11,12,13)):
                first = sample*tq-setup-uncertainty
                last = hold-sample*tq-uncertainty
                assert (min(first,last)>0)==(sample in ((8,) if side=='head' else (10,11)))
                yield dict(count=n,receiver=side,kernel_MHz=rate,
                    path_m=round(path,3),all_wire_m=round(total,3),
                    one_way_ns=round(propagation,3),nominal_margin_ns=round(nominal,3),
                    external_trial_pF=round(load,2),R_min_ohm=round(resistance,4),
                    data_tq=sample,sample_ns=round(sample*tq,3),setup_margin_ns=round(first,3),
                    hold_margin_ns=round(last,3),SSP_trial_max_mtq=sample+ceil(215/tq),
                    limitation='load outside fixture' if min(first,last)>0 else 'timing and load',status='HOLD')


def routes():
    # The 100 pF test condition is a comparison point. Even a short
    # build would need propagation and common-mode measurements.
    for n in (3,4,6):
        for layout,head,pitch,stub,pf,launch_pf in (
            ('trial',250,160,120,40,5),('short',170,100,60,40,5),
            ('low capacitance',170,100,60,25,2)):
            total = head+80+n*(pitch+stub)
            external = n*15+pf*total/1000+(n+1)*launch_pf
            assert (external<=100)==((layout=='short' and n==3) or
                                     (layout=='low capacitance' and n<=4))
            yield dict(count=n,layout=layout,head_mm=head,per_pitch_mm=pitch,stub_mm=stub,
                       tail_mm=80,wire_pF_m=pf,launch_pF=launch_pf,wire_mm=total,
                       external_pF=round(external,3),headroom_to_fixture_pF=round(100-external,3),
                       authority_W=0,status='HOLD')


def distributed():
    """Station contacts, shared-return CAN and keyed differential clock."""
    nets = {(r['Ref'],r['Pin']):r['Net'] for r in read('electronics/Control/Pinout.csv')}
    bom = {r['Ref']:r for r in read('electronics/Control/BOM.csv')}
    rows = {r['Ref']:r for r in read('electronics/Control/Netlist.csv')}
    for ref,mpn in (('U707','TCAN1042HGVDRQ1'), ('U1801','THVD1452DR')):
        assert rows[ref]['Population']=='FIT'
        assert rows[ref]['Value']==bom[ref]['Candidate_MPN']==mpn
        assert rows[ref]['Footprint']==bom[ref]['Footprint']
    assert rows['U707']['Footprint']=='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm'
    assert rows['U1801']['Footprint']=='Package_SO:SOIC-14_3.9x8.7mm_P1.27mm'
    assert {'U1811','K1812','U1814','U1815','U1816'}.isdisjoint(rows)
    assert all({f"{r}.{p}" for (r,p),n in nets.items() if n==sig}=={f"J180{i}.{pin}" for i in (1,2)}
               for pin,sig in ((1,'REF_TEST'),(4,'CLK_R_ISO')))
    assert not {'J7451','J7452','J7453','J7454','K1840','K1841'} & rows.keys()
    endpoints = {r['Control']:r for r in read('electronics/Control/Endpoints.csv')}
    wires = {r['Pad']:r for r in read('electronics/Interconnect/Links.csv') if r['Board']=='C2'}
    pairs = {
        'V3V3_LOCAL':'U707.5 R725.2 C718.1 U1801.13 U1801.14 C1801.1',
        'V5_LOCAL':'U707.3 C8707.1 U740.6',
        'PGND':'U707.2 U707.8 C8707.2 C718.2 U1801.3 U1801.6 U1801.7 C1801.2',
        'REF_TEST':'J1801.1 J1802.1','CLK_R_ISO':'J1801.4 J1802.4',
        'FDCAN_RX':'U701.45 U707.4', 'FDCAN_TX':'U701.46 U707.1 R725.1',
        'CANH':'J7403.1 U707.7', 'CANL':'J7402.1 U707.6',
        'CLK_DE':'U1802.68 U1801.4 R1878.1', 'CLK_RX':'U1801.2 U1802.7',
        'CLK_D':'U1802.69 U1801.5', 'TX_Y':'U1801.9 J7411.1', 'TX_Z':'U1801.10 J7412.1',
        'CLK_A':'U1801.12 J1801.2 J1802.2', 'CLK_B':'U1801.11 J1801.3 J1802.3',
        'UVLO_D':'U711.9 U1802.28 J672.1', 'SYNC_GATE':'U1802.51 R1801.1',
        'SYNCIN':'R1801.2 J675.1', 'CLK_FB':'U1807.6 U1802.8',
    }
    for net,group in pairs.items():
        for name in group.split():
            ref,pin=name.split('.')
            assert nets[ref,pin]==net, name
            if ref.startswith('J'):
                assert endpoints[name]['Net']==wires[name]['Net']==net, name
            yield dict(target='Distributed',terminal=name,net=net,status='HOLD')
