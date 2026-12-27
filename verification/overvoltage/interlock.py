"""Check B1 pin functions and independent single-stop logic under faults."""
from itertools import product

from commerce import STATION, read
from records import row


def bind():
    # M1 promotes the four Kelvin taps together. Require either complete
    # namespace and exactly the same three linked terminals on each tap.
    source = read(STATION+'BridgePins.csv')
    contacts = {q['Ref']:dict(pair.split('=') for pair in q['Pin_order'].split())
                for q in source}
    assert len(contacts)==len(source)
    kelvin = {f'{s}{i}_K' for s in 'AB' for i in (1,2)}
    prefix = 'BR_' if contacts['R591']['2']=='BR_B1_K' else '/BridgeCore/'
    aliases = {prefix+k:k for k in kelvin}
    nets = [net for pins in contacts.values() for net in pins.values()]
    assert all(nets.count(key)==3 for key in aliases)
    assert all(net in aliases for net in nets if net.endswith(tuple(kelvin)))
    pins = {ref:{i:aliases.get(net,net.split('/')[-1]) for i,net in pins.items()}
            for ref,pins in contacts.items()}
    parts = {q['Ref']:q for q in read(STATION+'BridgeParts.csv')}
    ground = 'STN_RET_HIGH_CURRENT'
    checks = []

    def inspect(ref,mpn,nets):
        assert parts[ref]['Candidate_MPN']==mpn
        for i,n in enumerate(nets.split(),1):
            assert pins[ref][str(i)]==n, (ref,i,n)
        assert len(nets.split())==len(pins[ref])
        checks.append(row(ref=ref,stock=mpn,pin_order=nets))

    for ch,side in enumerate('AB'):
        n,m,d = 99000+100*ch,7800+10*ch,7820+10*ch
        # TI LM5170-Q1, Table 6-1. CSA faces the inductor, CSB the LV port.
        # On the original Q01 land pad 3 is alongside 4, and 2 alongside 1.
        # In boost X992x0.2 is the positive side for independent metrology.
        z = '2' if ch else ''
        k = ch+1
        a,b = (('1','2') if ch else ('36','35'))
        assert (pins['U501'][a],pins['U501'][b])==(f'CSA{z}_PROT',f'CSB{z}_PROT')
        inspect(f'R{591+ch}','CSS4J-4026K-5L00F',f'L_IN B{k}_K A{k}_K L{k}_IN')
        inspect(f'R{571+ch*100}','RT0603BRD071RL',f'A{k}_K CSA{z}_PROT')
        inspect(f'R{572+ch*100}','RT0603BRD071RL',f'B{k}_K CSB{z}_PROT')
        inspect(f'L{501+ch}','AGP2923-103KL',f'L{k}_IN SW{k}')
        inspect(f'X{99210+10*ch}','EXISTING',f'A{k}_K B{k}_K {ground} GL{z}')
        pg = 'OVP5_'+side
        veto = 'BR_BREAK_'+side
        result = 'BR_GO_'+side
        leg = str(ch+1)
        inspect(f'U{n}','TPS26601RHFR',
                f'NC NC NC NC NC NC NC F_{pg} F_{pg} UV NC HIGH NC NC RTN NC '
                f'{ground} NC ILIM RAMP NC EF_OK {pg} {pg} RTN')
        inspect(f'U{m+1}','TLV3201AIDBVR',f'FAST {ground} TAP REF VKEEP')
        inspect(f'U{m+2}','REF35300QDBVR',f'{ground} {ground} VKEEP VKEEP NC REF')
        inspect(f'U{m+3}','SN74HCS21PWR',
                f'LOG_UP LOG_DN NC DRV_UP DRV_DN BOTH {ground} SAFE BOTH GOOD NC PRESENT FRESH VKEEP')
        inspect(f'U{n+5}','SN74HCS21PWR',
                f'EF_OK SELF_OK NC AUX_UP AUX_DN GOOD {ground} PRESENT PK_OK BOTH NC WITNESS FRESH VKEEP')
        inspect(f'U{m+4}','SN74HCS74PWR',
                f'SAFE VKEEP EDGE VKEEP {result} NC {ground} NC FIRED VKEEP FAST VKEEP SELF_OK VKEEP')
        inspect(f'U{n+7}','SN74LVC1G02DCKR',f'FAST FIRED {ground} FRESH VKEEP')
        inspect(f'U{n+9}','SN74LVC2G00DCUR',f'BR_PK1 BR_PK2 PK_OK {ground} {veto} {veto} {veto} VKEEP')
        inspect(f'U{n+6}','LTC6993HS6-1#TRPBF',f'FIRED {ground} SET {ground} VKEEP PULSE')
        inspect(f'U{d+1}','UCC27511ADBVR',f'VDR G_H G_L {ground} {ground} PULSE')
        inspect(f'R{d+1}','RC0805FR-072R2L','G_H GATE')
        inspect(f'R{d+2}','CRCW080524R9FKEA','G_L GATE')
        inspect(f'D{n+2}','STPS5H100B-TR',f'NC HV_LOCAL DUMP_D_{side}')
        inspect(f'RD{7801+ch}','D2TO035C3R300JTE3',f'HV_LOCAL DUMP_D_{side}')
        inspect(f'Q{7801+ch}','BSC035N10NS5ATMA1',f'{ground} {ground} {ground} GATE DUMP_D_{side}')
        inspect(f'D{99310+10*ch}','BAT54C-7-F',f'BR_BREAK_A BR_BREAK_B BR_STOP_{leg}')
        inspect(f'U{99210+10*ch}','UCC27511ADBVR',
                f'BR_LOW_{leg} RISE{leg} FALL{leg} {ground} BR_STOP_{leg} LO{leg}')
        inspect(f'R{580+ch}','WSLP2512R0100FEA','HV_LOCAL CAP_P')
    inspect('D507','STTH8R04G-TR','NC HV_LOCAL LEG_H')
    inspect('K90007','AQY410EHAX','AN502 KA502 CAP_P CAN_BLEED')
    inspect('K90012','AQY410EHAX','AN504 KA504 HV_LOCAL LOCAL_BLEED')
    assert pins['U501']['17']=='LO2' and pins['U501']['20']=='LO1'
    return checks


def transitions():
    """Boolean steady states only. Include a stuck stored arm on either side."""
    checks = []
    on, trips = 0,0
    bits = ('held','fuse','window','witness','peak','was_GO','new_EDGE',
            'was_FIRED','fast_rise','fast_present')
    for values in product((0,1), repeat=len(bits)):
        held,fuse,both,witness,pk,ago,edge,latched,rise,fast = values
        fired = held & (latched|rise)
        ok = int(not (fired or fast))
        present = pk & both & witness & ok
        safe = both & (held & fuse) & present & ok
        go = safe & (ago | edge)
        shot = fired & (1-latched)
        assert not go or all((held,fuse,both,witness,pk,ago or edge,
                              not latched,not rise,not fast))
        assert shot==int(bool(held and rise and not latched))
        assert not go or not shot
        on += go
        trips += shot
        if held and fuse and both and witness and pk:
            checks.append(row(**dict(zip(bits,values)),fired=fired,safe=safe,go=go,shot=shot))
    assert on==3 and trips==128 and len(checks)==32
    return checks


def paired():
    # Fast diode-OR evaluates before the slower asynchronous clear. Either
    # NAND must be able to take down BOTH gates in the intervening interval.
    tests = []
    for p,q,a,b,open_a,open_b in product((0,1),repeat=6):
        stop = not (p and q)
        left = stop and not open_a
        right = stop and not open_b
        inhibit1 = int(left or right or not (a and b))
        inhibit2 = int(right or left or not (b and a))
        block = int(not (a and b))
        delayed = int(stop and not inhibit1)
        assert inhibit1==inhibit2 and delayed==int(stop and a and b and open_a and open_b)
        tests.append(row(PK1=p,PK2=q,GO_A=a,GO_B=b,break_open_A=open_a,
                         break_open_B=open_b,IN_minus_1=inhibit1,IN_minus_2=inhibit2,
                         BLOCK=block,screen='missed_fast' if delayed else 'logic_only'))
    return tests


def protection(events):
    test = [
        ('both',14,'A and B','isolate discharge and lock'),
        ('fuse_A',15,'B','F90010 open, prove F90011 and common return'),
        ('fuse_B',15,'A','F90011 open, prove F90010 and common return'),
        ('R580',9,'B','R581 single uninterrupted pair'),
        ('R581',9,'A','R580 single uninterrupted pair'),
        ('posts',15,'B','no C502, both direct witnesses and terminal NC'),
        ('SYS5_absent',15,'held B','require prior charged VKEEP and valid edges'),
        ('SYS5_high',17,'none','common overvoltage may defeat both before eFuse'),
        ('RET10_lost',15,'held B','need independent VDR charge and shutdown'),
        ('V10_AUX_open',15,'held B','UVLO, high-side bias and Miller shutdown'),
        ('P2_open',17,'none','reference loss invalidates gates and measurements'),
        ('high_both',17,'none','no second pulse after stale latched FIRED'),
        ('stuck_gate',16,'one','compare delayed arrest with hot component stress'),
        ('X7R_L',275,'one','bound interconnect and switch overshoot'),
        ('isolated_G',19,'one','prove terminal drainage and no continued service'),
        ('all_G',31,'one','both direct hybrids missing'),
        ('D503',15,'one','D507 copper and body diodes need independent proof'),
        ('D503_and_D507',None,'none','SW clamp duty only. No credit at HV_LOCAL'),
        ('drain_open',None,'none','unbounded hidden residual after post opens'),
        ('dump_short',None,'none','isolate replenishment and prove series clearing'),
        ('OV_at_wake',None,'none','FAST high prevents edge, no fresh shot assumed'),
        ('common_GATE',None,'none','both stored-arm paths lost, open both barriers')]
    result = []
    for name,i,side,note in test:
        x = events[i] if i is not None else {}
        result.append(row(fault=name,case=i if i is not None else '',survivor=side,
                          peak_V=x.get('peak_V',''),final_current_us=x.get('last10mA_us',''),
                          condition='trace_only' if x else 'unbounded',action=note))
    return result


def pulses(events):
    # Independent extrema of both dump branches. A launch includes D2TO
    # inductance and complete loop. STPS flyback is a different short loop.
    rows = []
    for mode,selected in [
        ('main',events[:18]), ('late',events[15:16]),
        ('launch',[q for q in events if q['name']=='launch']),
        ('joint',[q for q in events if q['name']=='joint']),
        ('installed',[q for q in events if q['name']=='installed'])]:
        for temp in (25,85,100,125,150):
            scale = (175.-temp)/150.
            def peak(k):
                return max(a[k] for a in selected)
            maxd = peak('D_peak_A')
            maxq = peak('Q_peak_V')
            # Straight-line hot scaling of cold curve point, sensitivity
            # only. Peak current and voltage need not coincide.
            rows.append(row(sample=mode,T_initial_C=temp,Q_linear_us=peak('Q_linear_us'),
                            Q_linear_A=peak('Q_linear_A'),Q_max_V=maxq,Q_peak_W=peak('Q_peak_W'),
                            Q_energy_mJ=peak('Q_mJ'),SOA_est_A=40.*scale,
                            SOA_est_margin_A=40.*scale-peak('Q_linear_A'),
                            RD_W=peak('RD_peak_W'),RD_mJ=peak('RD_mJ'),
                            RD_rect_mJ=52.5**2/2.97*.014,RD_est_mJ=60.*scale,
                            fly_A=maxd,fly_mJ=peak('D_mJ'),
                            nH_for_60V_at_10ns=10.*(60.-maxq)/maxd,
                            nH_for_95V_at_10ns=10.*(95.-maxq)/maxd,
                            screen='cold_curve_only' if temp==25 else 'unproved_hot'))
    return rows


def reports(events):
    return {'Signals.csv':bind(), 'States.csv':transitions(),'Pair.csv':paired(),
            'Faults.csv':protection(events), 'Pulse.csv':pulses(events)}
