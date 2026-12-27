"""Power and station population reconciliation. No occupancy or supply credit."""
from collections import Counter
from math import ceil, sqrt
from peer import data
import burden, space
from circuit import G
from pack import PAGES


def readouts():
    return [r for r in data('../electronics/distribution/Assembly/SenseDelta.csv') if r['Sheet'] in PAGES]


def pins():
    expected={}
    for r in data('../electronics/distribution/SharedStation/SensePins.csv'):
        if r['Sheet'] in PAGES:
            for q in r['Pin_order'].split():
                pin,n=q.split('=')
                expected[r['Ref']+'.'+pin]=(r['Sheet']+'.kicad_sch',n,'0')
    actual={}
    for r in data('../electronics/distribution/Pins.csv'):
        if r['project']=='SharedStation' and r['sheet'].split('.')[0] in PAGES:
            k=r['ref']+'.'+r['pin']
            assert k not in actual
            actual[k]=(r['sheet'],'NC' if '+no_connect' in r['kind'] else r['net'],r['dnp'])
    def compare(nodes):
        assert nodes==expected
    assert len(actual)==280
    compare(actual)
    for k,(sheet,n,_) in actual.items():
        for bad in ('/PORT_N','/V5' if n!='/V5' else '/V3V3'):
            try:
                compare(actual | {k:(sheet,bad,'0')})
            except AssertionError:
                continue
            raise AssertionError(k)
    assert Counter(r['Action'] for r in readouts())==dict(ADD=65,SUPERSEDE=12,DNP=2,ALIAS=10)
    print('280 K1 native terminals, 560 substitutions rejected.')


def connections():
    archive={r['reference']+'.'+r['pin']:r['net'] for r in data('../electronics/Pins.csv') if r['board']=='Control'}
    i1={r['Ref']+'.'+r['Pin']:r['Net'] for r in data('../electronics/interfaces/Pins.csv')}
    new={r['ref']+'.'+r['pin']:r['net'].split('/')[-1] for r in data('../electronics/distribution/Pins.csv')
         if r['project']=='SharedStation'}
    for name,items,paths in (
        ('Control',archive,{
          'PACK_PWM':'U701.43 TP8403.1 R8403.1 U8402.6','CMD_PWM':'U701.42 U8221.6',
          'BR_REF':'U532.6 U8402.1','V5':'U532.1 U532.2','PACK_CHOP':'U8402.4 R541.1',
          'PACK_SET':'R541.2 C537.1 U531.4 TP8405.1 R722.1','SET_ADC':'R722.2 C722.1 U701.17',
          'POST_KP':'TP8401.1 R8401.1','POST_KN':'TP8402.1 R8402.1',
          'POST_P':'R8401.2 U8401.8','POST_N':'R8402.2 U8401.1',
          'POST_I':'U8401.5 R8404.1','POST_AVG':'R8404.2 C8404.1 U531.3 U8211.5 R721.1 TP8404.1',
          'POST_ADC':'R721.2 C721.1 U701.10','PACK_OC':'U531.1 TP1216.1 U634.12',
          'SUPPLY_TRIP':'U634.11 U537.4','BR_SET':'U537.8 U537.12 U538.6','BR_LATCH':'U537.13 U534.5',
          'BRANCH_TRIP':'U537.11 U634.2 J7615.1','EXT_OK':'J7613.1 U611.1',
          'PROOF_OK':'J7608.1 U712.4','PERMIT':'J7611.1 U712.8',
          'unconnected-(U701-PF1-Pad6)':'U701.6'}),
        ('I1',i1,{
          'PACK_OC':'U90103.2','PACK_OC_N':'U90103.4 U90111.1',
          'SOURCE_PASS':'U90111.4 U90114.3 U90120.3','ARM_PASS_A':'U90114.4 U90115.3',
          'ARM_PASS_B':'U90120.4 U90121.3','LATCH_OK_A':'U90115.4 U90116.6',
          'LATCH_OK_B':'U90121.4 U90122.6','PACK_VALID':'U90108.13 U90109.6',
          'PROOF_OK':'U90109.4 U90124.6','ALLOW_A':'U90124.4 U90126.1 U90127.1',
          'EXT_OK':'U90126.4 U90127.3 J7613.1 U90098.16','PERMIT':'U90127.4 U90133.7',
          'I_TRIP':'U308.3 U90147.22','LOCAL_ID_OK':'U309.4','LOCAL_PROFILE':'U90142.15 U90147.3',
          'EN_FRONT':'U409.2 U401.6 U401.7 R405.1','HG_DRV':'U401.14 R403.1',
          'HG':'Q401.1 U409.4','DG':'Q402.1 U401.1','BAT_RAW':'Q401.2 R8400.3',
          'MID':'Q401.3 Q402.3','SH_C':'Q402.2 U401.18 U401.24 R401.1',
          'SNS_HI':'R401.2 U307.8 R402.1','SNS_LO':'R401.4 U307.1 U401.19',
          'PROT':'R401.3 K401.1 K402.1','REF025':'U307.3 U307.7'}),
        ('K1',new,{
          'POST_KP':'R8400.2 R8401.1','POST_KN':'R8400.4 R8402.1',
          'PROT':'R401.4 K401.1 K402.1','SNS_HI':'R401.2 U307.8 X98203.2',
          'SNS_LO':'R401.3 U307.1 X98203.3','K_REF3':'U307.7 U98201.6 R98210.1 R98212.1 R98304.1',
          G:'U307.3 U98300.3 U98300.25 U8401.7 U8401.3 U8402.3 U98310.4',
          'IBAT_FAST':'U307.5 U98208.3 U98208.5 R98303.1','PROFILE_LIM':'U98205.4 U98208.2 R98306.1',
          'PACK_PWM':'X98202.1 R8403.1 U8402.6 R98314.1','K_SENSE':'R98314.2 U98300.19',
          'PACK_SET':'U531.4 R98300.1 R541.2','POST_AVG':'U531.3 R98301.1 R98200.2',
          'PACK_OC':'U531.1 X98303.1 U98300.13','I_TRIP':'U98208.1 U98306.2 U98300.14 X98204.2',
          'K_REV_OK':'U98208.7 U98307.3','K_WITHIN':'U98307.4 U98309.3',
          'K_ENABLE':'U98300.16 R98324.1 U98301.3','K_ALIVE':'U98302.5 U98309.1',
          'K_CLR_N':'U98309.4 U98310.6','PACK_VALID':'U98310.5 X98303.3 X98304.1 U98300.22',
          'PROBE':'X98302.1 R98317.2 R98318.1','K_CHAL':'U98300.21 R98317.1',
          'K_WATCH':'U98300.17 U98302.2 R98320.1','K_ARM':'U98300.18 U98310.1 R98321.1',
          'K_INJECT':'U98300.20 U98305.2 U98200.6 Q98200.1',
          'PRE_P':'R9670.3 Q9674.5 F9673.1','POST_P':'Q9674.1 F9671.1 X9630.1',
          'PRESS_N':'R9672.1 J9671.2','PORT_N':'J101.2 R9672.3 X9630.2'})):
        for node,terms in paths.items():
            for term in terms.split():
                assert items.get(term)==node,(name,term,node,items.get(term))
            state='reroute' if node.startswith('unconnected-') else 'retire' if name=='I1' and node in (
                'PACK_VALID','REF025','I_TRIP','SNS_LO','PROT') else 'verify'
            yield name,node,terms,state


def prices():
    refs={r['Ref']:r['MPN'] for r in readouts() if int(r['Compact_qty'])}
    groups={r['Ref']:('new_parts' if r['Action']=='ADD' else 'carried_and_remapped')
            for r in readouts() if r['Ref'] in refs}
    for quote in data('pack-limit/Offers.csv'):
        mpn=quote['MPN']
        if mpn.startswith(('INA','SN74','TPS','REF','TLV')):
            assert quote['Manufacturer']=='Texas Instruments'
    yield from burden.costs('pack-limit',refs,groups)
    yield from burden.costs('pack-limit',refs,{r:'all_ordered' for r in refs})


def seats():
    parts={r['Ref']:r['Package'] for r in data('../electronics/distribution/SharedStation/SenseParts.csv')}
    seats={r['ref']:r for r in data('../mechanical/reports/StationPositions.csv')}
    dims=space.BOX|{'DCT-8':(5.5,5.),'VQFN-24+EP':(5.5,5.5),'DDF-8':(4.,4.),'4026':(11.,8.)}
    for r in readouts():
        if not int(r['Compact_qty']):
            continue
        ref=r['Ref']
        pkg=parts[ref]
        w,h=dims[pkg]
        site={'U98208':'U308','U98300':'U90108'}.get(ref,ref)
        bounds=seats.get(site)
        alloc='new'
        x=y=z=None
        if bounds is not None:
            x,y,z=(float(bounds[k]) for k in ('dx','dy','dz'))
            alloc='envelope' if (x>=w and y>=h) or (y>=w and x>=h) else 'reject'
        elif r['Action']=='SUPERSEDE':
            alloc='retained_footprint'
        yield ref,pkg,w,h,w*h,site,x,y,z,alloc


def fit():
    rows=list(seats())
    new=[r for r in rows if r[-1]=='new']
    b=next(r for r in data('metrology/Area.csv') if r['board']=='Control' and r['through']=='M1')
    laminate=float(b['total_faces_mm2'])
    load=float(b['rectangles_mm2'])
    extra=sum(r[4] for r in new)
    before=sum(ceil(a*2)*ceil(b*2)/4 for board,tag,ref,pkg,a,b in space.lots() if board=='Control')
    for method in ('blocks','all_bounds'):
        _,_,fields=space.spaces('Control',method)
        available=sum(int(f.sum()) for f in fields)/4-before
        yield method,len(new),extra,load+extra,laminate,100*(load+extra)/laminate,available,available-extra,'unplaced'


def supply():
    # Conservative incremental accounting. Old U307/8401 maximum supply both
    # included in the gross row. No subtraction of #46 overlaps a second time.
    contributions=[
        ('retained U307 and U8401',6.40,'3.2 mA max apiece at zero differential'),
        ('retained U531 and switch',.25,'existing circuit allowance excluding U532 on V5'),
        ('U98300 active',10.,'CPU at 10 MHz ADC and dynamic IO screen'),
        ('three dividers and datum',.95,'REF35300 + 3 V into 10.787k,25k,19.76k plus bias'),
        ('logic',.50,'fault gates plus three analog switches over temperature'),
        ('U98208 and U98301',.25,'comparators and POR'),
        ('U98302',.45,'active state and retrigger loss'),
        ('eleven pull currents',11*3.43/9.9,'simultaneous high or loaded pulls'),
        ('challenge',5.,'additional injection pulse only')]
    for i,q in enumerate(contributions):
        yield (*q,'retained' if i<2 else 'test_only' if i==8 else 'new')


def capacity():
    head=sum(float(r['Delta49_W']) for r in data('../electronics/head/results/Rails.csv'))
    assert abs(head-.025)<1.e-6
    models={q['case']:q for q in data('outer-loop/Stack.csv')}
    draw=list(supply())
    for q in data('overvoltage/Concurrent.csv'):
        if q['method'] not in ('M1','M1_upper'):
            continue
        c=models[q['case']]
        for case,which in [('new',('new',)),('gross',('new','retained')),('cold',('new','retained','test_only'))]:
            ma=sum(t[1] for t in draw if t[-1] in which)
            cpu=3.43*ma*.001
            # #53 head minimum 41.85 mW vs 20 mW in the earlier reservation.
            extra=head+(.022+3*cpu)/.64
            watts=float(q['SYS12_W'])+extra
            bias=float(c['aux_floor'])
            aux=watts/bias+52.5**2/7275.+.000576*52.5+.014
            pin=(46+sqrt(46**2-4*float(c['path_mohm'])*.001*aux))/2
            inv=float(c['AC_W'])/float(c['inv_floor'])
            need=46*aux/pin+20+inv+1.5*float(c['wire_mohm'])*.001*(inv/45.)**2
            spare=float(q['capacity_W'])-need
            yield (q['case'],q['method'],case,ma,cpu,extra,watts,need,spare,
                   'stress_only' if case=='cold' else 'capacity_only' if spare>=0 else 'reject')
