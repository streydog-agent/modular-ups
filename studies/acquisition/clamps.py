"""Dual SPI emulation. Time is integral 10 ns ticks. No I/O."""
from dataclasses import dataclass, replace
from math import ceil,floor
from host import Calibration, Monitor, Shot, U8, U32

REG = dict(C='0a800000',B='01810000',T='a180c000',Z='ea800000')
# Conservative full sequence even if mode did not change. A stale data
# conversion and its capture are retired before the explicit START.
BEFORE = (40,40,24,8)  # WREG, RREG, drain, START
AFTER = (24,40)        # read with DIN low, RREG
SLOT = 500000
DIV = 256              # 100 MHz / 256, not a fictional divide by 200
GUARD = 2000           # 20 us total CS and service gaps in each group
assert (sum(BEFORE+AFTER)*DIV+2*GUARD+345000)<SLOT

@dataclass(frozen=True)
class Record:
    serial:int
    offset:int
    gain:int
    bias:int
    boost_gain:int
    valid_from:int=10
    valid_until:int=100
    low_dC:int=50
    high_dC:int=450
    zero_uv:int=15
    version:int=1
    measured_series:int=9980
    measured_pullup:int=20000

    def bind(self):
        return Calibration(self.serial,self.version,self.offset,self.bias,self.gain,
                           self.boost_gain,self.measured_series,self.measured_pullup)

def simulated(lib,station=1,which=0,fault='',stamp=50,record_temp=250,base=0):
    ids=(U32*2)(10000+2*station,10001+2*station)
    cal=[Record(ids[0],32,120,-130,400),Record(ids[1],-25,-80,76,-200)]
    modifications=dict(serial=dict(serial=99),expired=dict(valid_until=stamp),
                       temp=dict(low_dC=record_temp+1),offset=dict(offset=501),
                       gain=dict(boost_gain=5001),version=dict(version=2),
                       external_zero=dict(zero_uv=101))
    cal[which]=replace(cal[which],**modifications.get(fault,{}))
    traces=[]
    m=Monitor()
    # A fixture issues START on only one port at a time before the paired
    # schedule. Simultaneous handshakes alone cannot identify a crossed DRDY.
    observed=[6,7] if fault!='swapped_DRDY' else [7,6]
    verified=observed==[6,7] and all(
        r.valid_from<=stamp<r.valid_until and r.low_dC<=record_temp<=r.high_dC
        and abs(r.zero_uv)<=100 for r in cal)
    for token,mode in enumerate('Z'+'CCBBCCTT'*2):
        slot_start=token*SLOT
        shots=(Shot*2)()
        for j,k in enumerate(cal):
            bad=fault if which==j and token>=9 else ''
            launch=slot_start+sum(BEFORE)*DIV+GUARD+j*20
            # Different ADC clocks/DRDY times. Every token has a capture.
            us=3100+(-38 if not j else 63)+(token%5)
            if bad in ('early','late','first','last'):
                us=dict(early=2799,late=3451,first=2800,last=3450)[bad]
            falling=launch+100*us
            complete=falling+sum(AFTER)*DIV+GUARD+(SLOT if bad=='overrun' else 0)
            state=bytes.fromhex(REG[mode])
            if bad=='stuck_DOUT':
                state=bytes(4)
            uv=(1100,1500)[j]
            code=dict(Z=round(k.offset*8388608/64000), C=round((uv+k.offset)*8388608/64000),
                      B=round((197600+uv+k.bias)*8388608/2048000), T=4192206+200*j)[mode]
            if mode=='T' and bad in ('open_NTC','short_NTC'):
                code=8388606 if bad=='open_NTC' else 2792499
            if mode=='B' and bad in ('open_K','open_J','short_KJ'):
                code=1500000 if bad!='short_KJ' else 500
            if bad=='frozen_data':
                code=1234
            # Model a 24-bit MSB-first data register, including sign extension.
            word=(code & 0xffffff).to_bytes(3,'big')
            raw=int.from_bytes(word,'big',signed=True)
            shots[j]=Shot((base+slot_start//100)&0xffffffff,token-int(bad=='stale'),raw,us,
                0 if bad=='no_DRDY' else 2 if bad=='duplicate' else 1,(U8*4)(*state),
                bad not in ('loss_VISO','loss_V5','reference','lost_TEMP_OK'),
                bad!='stale_capture',bad!='stuck_low',bad!='no_return',bad!='rewrite',complete<slot_start+SLOT)
            traces.append(dict(token=token,side='PN'[j],mode=mode,retained=int(token%2==0),
                slot_us=slot_start//100,reg=state.hex(),start_us=launch/100,fall_us=falling/100,
                complete_us=complete/100,spare_us=(slot_start+SLOT-complete)/100,
                raw=raw,cal_serial=k.serial,frames=0,report_drop_uV='',ntc_ohm='',watts=lib.authorized_w()))
        if token==0:
            ok=lib.begin(m,(Calibration*2)(*[r.bind() for r in cal]),ids,shots,verified)
        else:
            ok=lib.acquire(m,shots)
        if not ok:
            assert m.latched and not lib.acquire(m,shots)
            return m,traces
        for j,row in enumerate(traces[-2:]):
            row['frames']=m.frames
            if token in (8,16):
                row.update(report_drop_uV=m.drop_uv[j],ntc_ohm=m.ntc_ohm[j])
        assert lib.check_age(m,(base+complete//100+1)&0xffffffff)==(token==16)
    return m,traces

def uncertainty():
    # Fixture allocations after correction. Worst signs include a complete
    # 1 nA imbalance, 500 ppm gain residual and integer conversion truncation.
    rows=[]
    for kind,value,offset,noise,vfs in [('C',1000,20,10,64000),
              ('C',54000,20,10,64000),('B',197600,100,50,2048000)]:
        error=ceil(offset+noise+1e-3*9980+.0005*value+2+vfs/8388608)
        rows.append(dict(mode=kind,nominal=value,low=value-error,high=value+error,unit='uV',
                         inside=error+value<55000 if kind=='C' else 145000<value-error<value+error<250000))
    for ohm in (3020,4158,10000,27348):
        q=(ohm+9980)/(ohm+9980+20000)
        lo,hi=q-.0005,q+.0005
        low=floor(19980*lo/(1-lo)-9990)
        high=ceil(20020*hi/(1-hi)-9970)
        rows.append(dict(mode='T',nominal=ohm,low=low,high=high,unit='ohm',inside=3020<=low<=high<=27348))
    assert not rows[-1]['inside'] and not rows[3]['inside']
    return rows

def test(lib,save):
    save('acquisition/Uncertainty.csv',uncertainty())
    m,rows=simulated(lib)
    assert m.frames==2 and tuple(m.drop_uv)[0]<tuple(m.drop_uv)[1]
    save('acquisition/Slots.csv',rows)
    faults=[]
    for side in range(2):
        for fault in ('serial expired temp offset gain version external_zero swapped_DRDY early late first last '
                      'overrun stuck_DOUT open_NTC short_NTC open_K open_J short_KJ frozen_data stale '
                      'no_DRDY duplicate loss_VISO loss_V5 reference lost_TEMP_OK stale_capture stuck_low '
                      'no_return rewrite').split():
            m,rows=simulated(lib,which=side,fault=fault)
            assert bool(m.latched)==(fault not in ('first','last')),fault
            faults.append(dict(channel='PN'[side],incident=fault,token=rows[-1]['token'],
                               frames=m.frames,latched=int(m.latched),authorized_W=lib.authorized_w()))
    for base in (0,0xffff0000):
        m,_=simulated(lib,base=base)
        assert lib.check_age(m,(m.last_us+49999)&0xffffffff)
        assert not lib.check_age(m,(m.last_us+50000)&0xffffffff) and m.latched
    save('acquisition/Incidents.csv',faults)
    # At each point in the frame let a persistent open first corrupt the
    # next retained B. Allow one final renewal if B was already taken.
    timers=[]
    for opened in range(0,40000,100):
        previous_finish=-5000+3990
        final_finish=35000+3990
        last_good=previous_finish
        # If B was sampled, even a later opening *before* frame completion may
        # allow that frame to refresh the independent timer.
        if opened>=15000:
            last_good=final_finish
        for expiry in (50000,60000):
            late=last_good+expiry-opened
            assert 0<late<100000
            timers.append(dict(open_us=opened,last_possible_refresh_us=last_good,
                               timer_us=expiry,expire_after_open_us=late,gate_budget_us=100000-late))
    save('acquisition/Expiry.csv',[max((r for r in timers if r['timer_us']==e),
            key=lambda r:r['expire_after_open_us']) for e in (50000,60000)])
