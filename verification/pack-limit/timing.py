"""Independent K1 clock, aperture and fail-closed timing sensitivities."""
import sys
from functools import lru_cache
from itertools import product
from math import ceil
import re
from limits import PROFILES,DELTA,TICKS


def costs(code):
    """Conservative AVR cycle counts over every compiled branch, including
    mutually inconsistent ones. Supports only the inspected GCC target."""
    sys.setrecursionlimit(max(sys.getrecursionlimit(),4096))
    ops={}
    sym={}
    for line in code.splitlines():
        m=re.match(r'^([0-9a-f]+) <([^>]+)>:',line)
        if m:
            sym[m[2]]=int(m[1],16)
            continue
        if not re.match(r'^\s*[0-9a-f]+:',line):
            continue
        where,hx,op,*_=line.split('\t')
        pc=int(where[:-1],16)
        dest=re.search(r'0x([0-9a-f]+)',line)
        ops[pc]=(pc+len(bytes.fromhex(hx)),op,int(dest[1],16) if dest else None)

    @lru_cache(None)
    def walk(addr,left,choice):
        nxt,op,dst=ops[addr]
        if op in ('ret','reti'):
            return 4
        if op in ('rcall','call'):
            return 4+walk(dst,left,choice)+walk(nxt,left,choice)
        if op in ('rjmp','jmp'):
            return (2 if op=='rjmp' else 3)+walk(dst,left,choice)
        if op.startswith('br'):
            opt=[1+walk(nxt,left,choice)]
            # Lowered shifts. Count 0..7 repeats for session and a fixed
            # four-bit shift on the 32-bit voltage conversion.
            if op=='brpl':
                assert ops[dst][1]=='asr' and nxt-dst==8
                return opt[0]+7*5
            elif op=='brne' and nxt-dst==12 and ops[dst][1]=='lsr':
                return opt[0]+3*7
            elif choice=='regular' and op=='brne' and ops[dst][1]=='out':
                return 2+walk(dst,left,choice)
            else:
                opt.append(2+walk(dst,left,choice))
            return max(opt)
        if op in ('cpse','sbrc','sbrs'):
            return max(1+walk(nxt,left,choice),3+walk(ops[nxt][0],left,choice))
        if op in ('pop','push','cbi','sbi','adiw','sbiw','mul','ld','ldd','st','std','lds','sts'):
            return 2+walk(nxt,left,choice)
        assert op in ('in','out','cpi','inc','dec','add','adc','sub','subi','sbc','sbci','and','andi','or',
                      'cp','cpc','ldi','mov','movw','ror','lsr','asr','eor','neg','ori','com'),(op,addr)
        return 1+walk(nxt,left,choice)

    return [walk(sym[name],7,opt) for name,opt in (('__vector_13','regular'),('__vector_13','publish'),('review','all'))]


def capture():
    # A rigid periodic waveform sampled by an asynchronous 10 MHz timebase.
    # Adverse propagation mismatch includes the switch, PC2 and analog trace.
    for p,scenario,rate,hz,skew in product(PROFILES,('correct','center','frozen_low','ground','high'),
            (9.50,9.80,10.),(99497.,100000.,100508.),(-30.,-5.,0.,5.,30.)):
        one=rate*1e6/hz
        trials=[]
        for phase in range(16):
            edges=[ceil(j*one+phase/16) for j in range(91)]
            passed=0
            for j,sign in enumerate((-1,1)):
                start=45*j
                num=edges[start+45]-edges[start]
                target=p.word+sign*DELTA
                word={'correct':target,'center':p.word,'frozen_low':p.word-DELTA,
                      'ground':0,'high':TICKS}[scenario]
                on=one*word/TICKS+skew*rate/1000
                measured=sum(ceil(k*one+phase/16+on)-edges[k] for k in range(start,start+45))
                passed+=abs(measured*TICKS-num*target)<=19*num and 4210<=num<=4550 and word not in (0,TICKS)
            trials.append(passed==2)
        yield (p.name,scenario,rate,hz,skew,sum(trials),len(trials),
              'alias_needs_analog' if scenario!='correct' and any(trials) else
              'accept' if all(trials) else 'some_refused' if any(trials) else 'all_refused')


def schedule(cost):
    ordinary,publish,policy=cost
    # Includes four cycles of instruction residual and seven for vector and
    # dispatch. For bounding conservatism, charge all ADC wait against work.
    for freq,latency,adc,packing in product((9.50,9.8,10.,10.5),(11,15),(50,60),(16,45)):
        ticks=int(45*freq*1e6/100508.)
        service=44*(ordinary+latency)+publish+latency
        guard=policy+8*(adc+packing)
        margin=ticks-service-guard
        yield freq,latency,adc,packing,ticks,ordinary,publish,service,policy,margin,(
            'clock_reject' if freq>10. else 'timing_reject' if margin<=0 else 'remaining_before_scaling')


def deadline():
    for issue,first,delay,cause in (
        ('S4_or_Hardware',0.,0.,'separate_actual_post_timing'),
        ('real_K1_comparator',1.5,.05,'slew_to_OD_then_logic'),
        ('missing_identity',0.,0.,'async_contact'),
        ('wrong_period',10.06,7.,'edge_ISR'),
        ('missing_edge',516.,5.,'TCB1_foreground'),
        ('missing_ADC',453.,453.,'sample_to_decision'),
        ('wrong_duty',2*453.,453.,'first_frame_transition'),
        ('halted_host',5*453.,453.,'last_matching_dwell'),
        ('halted_guard',0.,1550.,'unconditional_pulse_expiry'),
        ('stuck_average',19*453.,453.,'filter_disagreement'),
        ('characterization_expired',3000.,0.,'external_timed_seal'),
        ('manual_reset',0.,1.,'MR_to_RESET_installed'),
        ('undervoltage',0.,30.,'SENSE_to_RESET_installed')):
        # Asynchronous 80 ns at comparator output to latch pin and 1 us
        # manual reset are qualification targets. No timing credit for cuts.
        us=first+delay+.08+(1 if cause in ('edge_ISR','TCB1_foreground','sample_to_decision',
                                            'last_matching_dwell','first_frame_transition','filter_disagreement') else 0)
        yield issue,first,delay,us,us+10.,.015*(us+10.),cause


def watchdog():
    # SN74LVC1G123 table values with nominal 10k/0.1 uF test fixture are
    # anchors only. This is a first-order RC sensitivity and acceptance test.
    for cap,r,k,frame in product((45.,65.,80.,100.,135.,160.),(9.8,10.2),(1.,1.1),
                                 (453.,515.,1550.)):
        pulse=cap*r*k
        yield cap,r,k,frame,pulse,('verify' if 600<=pulse<=1550 and frame<pulse else 'reject')
