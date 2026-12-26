"""Independent DP2 native pad and layer check. KiCad 9 and system SciPy."""
import hashlib
import json
import math
import re
from collections import Counter,defaultdict
import numpy as np
import pcbnew as pcb
from scipy.spatial import cKDTree
from common import KICAD, rows, table


mm = pcb.ToMM


def iu(x):
    return round(1.e6*x)


F,B = pcb.F_Cu,pcb.B_Cu
layers = [F,pcb.In1_Cu,pcb.In2_Cu,pcb.In3_Cu,pcb.In4_Cu,B]
power = KICAD/'Power/Power.kicad_pcb'
assert hashlib.sha256(power.read_bytes()).hexdigest()=='e02b111236849a518fd77b127a8f6100601d5dbbad18554f80b0305d0c11cfe6'
boards = {b:pcb.LoadBoard(str(KICAD/b/(b+'.kicad_pcb'))) for b in ('Control','Power')}
P = boards['Power']
fp = {f.GetReference():f for b in boards.values() for f in b.GetFootprints()}
assert len(fp)==sum(len(b.GetFootprints()) for b in boards.values())==540
project = json.loads(power.with_suffix('.kicad_pro').read_text())
settings = project['board']['design_settings']
cl, = project['net_settings']['classes']
assert cl['clearance']==.2 and not project['net_settings']['netclass_patterns']
assert settings['rules']['min_copper_edge_clearance']==.5
assert not settings['drc_exclusions'] and 'ignore' not in settings['rule_severities'].values()
stack = power.read_text().split('(stackup',1)[1].split('(copper_finish',1)[0]
thickness = [float(t) for t in re.findall(r'\(thickness ([.\d]+)\)',stack)]
assert thickness==[.01,.07,.2,.07,.18,.07,.4,.07,.18,.07,.2,.07,.01]
assert math.isclose(sum(thickness),mm(P.GetDesignSettings().GetBoardThickness()))
z = dict(zip(layers,[sum(thickness[:j])+.035 for j in range(1,12,2)]))


def contract(pins,dnp):
    def expect(ref,nets,value=''):
        assert fp[ref].GetValue().startswith(value),ref
        expected = dict(enumerate(nets.split(),1))
        assert pins[ref]==expected,(ref,pins[ref],expected)
    def bus(net,refs):
        assert {r for r,p in pins.items() if net in p.values()}==set(refs.split()),net
    assert dnp=={'JP602','R535','R546','R8405','R8408'}
    assert not set(pins)&{'J551','J590','J591','J592'}
    expect('Q561','ISO_GATE ISO_SRC ISO_SRC ISO_SRC BOOST_IN','SQJQ112E')
    expect('Q562','ISO_GATE ISO_SRC ISO_SRC ISO_SRC LV_FAST','SQJQ112E')
    expect('R561','ISO_GATE ISO_SRC','10k')
    expect('D501','LV_FAST PGND')
    expect('R501','LV_FAST CSB1 CSA1 L_IN','CSS4J-4026K-5L00F')
    expect('R8210','LV_FAST TRIP_P')
    expect('R8211','L_IN TRIP_N')
    expect('U8210','TRIP_N PGND PGND PGND TRIP_I V3V3 PGND TRIP_P')
    expect('U8211','FAST_TRIP TRIP_REF TRIP_I PGND POST_AVG POST_REF POST_OC V3V3')
    expect('Q570','TRIP_G AGND NFAULT_D')
    expect('R573','FAST_TRIP TRIP_G')
    bus('FAST_TRIP','U8211 J682 J582 R573 TP1309 U634')
    bus('L_IN','R501 R8211 J562 J589 R591 R592')
    bus('LEG_H','Q503 Q603 D503')
    bus('CAP_P','C502 R580 J7825 J7827')
    expect('C502','CAP_P PGND','APL90A821LH080')
    expect('R580','HV_LOCAL - - CAP_P','WSK2512R0100DEA')
    expect('D503','LEG_H HV_LOCAL LEG_H','STPS30100ST')
    expect('D504','HV_LOCAL OUT_AN HV_LOCAL','STPS30100ST')
    expect('R529','AGND PGND','0R')
    assert {r for r,p in pins.items() if r[0] in 'RCLDJ' and {'AGND','PGND'}<=set(p.values())}=={'R529'}
    expect('U501','CSA2_PROT CSB2_PROT - VINX - HV_LOCAL - RAMP2 OVPA UVLO_D COMP2 SS_D '
                  'SW2 HB2 HO2 - LO2 PGND V10_AUX LO1 - HO1 HB1 SW1 OVPB COMP1 NFAULT_D '
                  'RAMP1 VCCA_D IPK VCCA_D - BRKS BRKG CSB_PROT CSA_PROT IOUT1 IOUT2 EN_PWM '
                  'SYNCIN SYNCOUT AGND EN_PWM AGND ISETA AGND OSC_D DT_D PGND','LM5170QPHPRQ1')
    expect('U1807','SYNCOUT PGND NFAULT_D DRIVE_OK V3V3 CLK_FB')
    expect('JP602','PWM_DRV EN_PWM')
    expect('R1801','CLK_TX_S SYNCIN','33R')
    for j in ('J571','J671','J552','J563'):
        expect(j,'PGND')
    for n,d,g in [(1,'5',''),(2,'6','2')]:
        sw = 'SW'+str(n)
        feed = f'L{n}_IN'
        expect(f'R59{n}',f'L_IN B{n}_K A{n}_K {feed}','CSS4J-4026K-5L00F')
        expect(f'L50{n}',feed+' '+sw,'AGP2923-103KL 10uH')
        bus(feed,f'R59{n} L50{n}')
        bus(sw,f'L50{n} D{d}02 C{d}12 U501 Q{d}02 Q{d}03 R{d}15')
        expect(f'Q{d}02',f'PGND PGND PGND GL{g} {sw}','BSC035N10')
        expect(f'Q{d}03',f'{sw} {sw} {sw} GH{g} LEG_H','BSC035N10')
        expect(f'R{d}12',f'LO{n} GL{g}','2R2')
        expect(f'R{d}13',f'HO{n} GH{g}','2R2')
        expect(f'C{d}12',f'HB{n} {sw}','470n')
        expect(f'D{d}11',f'HB{n} BOOT_R{g}')
        expect(f'R{d}71',f'A{n}_K CSA{g}_PROT')
        expect(f'R{d}72',f'B{n}_K CSB{g}_PROT')
    for row in rows(KICAD.parents[1]/'dual-phase/sync/Pairs.csv'):
        for side in ('Control','Power'):
            expect(row[side],row['net'])


def mutation_trials():
    pins = defaultdict(dict)
    dnp = {r for r,f in fp.items() if f.IsDNP()}
    for ref,f in fp.items():
        for pad in f.Pads():
            if pad.GetNumber():
                net = pad.GetNetname().lstrip('/')
                if net.startswith('unconnected-'):
                    net = '-'
                assert net and pins[ref].setdefault(int(pad.GetNumber()),net)==net
    contract(pins,dnp)
    for ref,pin,wrong in [('L501',1,'L_IN'),('L501',2,'SW2'),('L502',1,'L1_IN'),
            ('L502',2,'SW1'),('U501',29,'AGND'),('U501',43,'AGND'),('U501',1,'CSA_PROT'),
            ('U501',38,'AGND'),('U501',15,'HO1'),('R592',2,'A2_K'),('R571',1,'B1_K'),
            ('Q603',4,'GH'),('Q602',5,'SW1'),('Q562',1,'ISO_SRC'),('Q561',5,'LV_FAST'),
            ('C612',2,'PGND'),('D503',2,'LEG_H'),('R580',4,'HV_LOCAL'),('C502',1,'PGND'),
            ('R8211',1,'LV_FAST'),('Q570',3,'EN_PWM'),('R529',2,'AGND'),('J575',1,'SYNCOUT'),
            ('J581',1,'SYNCIN'),('J682',1,'NFAULT_D'),('J589',1,'PGND')]:
        bad = {**pins,ref:{**pins[ref],pin:wrong}}
        try:
            contract(bad,dnp)
        except AssertionError:
            yield ref,pin,wrong,'rejected'
        else:
            raise AssertionError((ref,pin,wrong))
    for ref in sorted(dnp):
        try:
            contract(pins,dnp-{ref})
        except AssertionError:
            yield ref,'','populate','rejected'
        else:
            raise AssertionError(ref)


def routing():
    tracks = defaultdict(list)
    vias = Counter()
    for t in P.GetTracks():
        net = t.GetNetname().lstrip('/')
        if t.GetClass()=='PCB_VIA':
            vias[net]+=1
        else:
            tracks[net].append(t)
    def points(group):
        return np.vstack([np.linspace((*mm(t.GetStart()),z[t.GetLayer()]),
                                       (*mm(t.GetEnd()),z[t.GetLayer()]),
                                       math.ceil(mm(t.GetLength())/.05)+1)
                          for n in group for t in tracks[n]])
    for i,s in [(1,''),(2,'2')]:
        cs = [[f'{a}{i}_K',f'CS{a}{s}_PROT'] for a in 'AB']
        gates = [[f'{a}O{i}',f'G{a}'+s] for a in 'LH']
        for j,nets in enumerate(cs+gates):
            segs = [t for n in nets for t in tracks[n]]
            gap = '' if j>1 else float(cKDTree(points(cs[1-j])).query(points(nets))[0].max())
            yield (' '.join(nets),' '.join(sorted({P.GetLayerName(t.GetLayer()) for t in segs})),
                   sum(mm(t.GetLength()) for t in segs),sum(vias[n] for n in nets),gap,'')
    for a,b in [('U501.18','R529.2'),('U501.35','C523.1'),('U501.2','C623.1'),
                ('U501.24','Q503.3'),('U501.13','Q603.3')]:
        def xy(key):
            r,n = key.split('.')
            return mm(next(p for p in fp[r].Pads() if p.GetNumber()==n).GetPosition())
        yield a+' '+b,'','','','',math.dist(xy(a),xy(b))


if __name__=='__main__':
    table('Faults','ref pin wrong verdict',mutation_trials())
    table('Routing','group layers track_mm vias max_mate_mm pad_xy_mm',routing())
