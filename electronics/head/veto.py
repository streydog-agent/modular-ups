"""Negative-authority controller tests for OV1. No hardware output APIs.

The Boolean replay uses the KiCad-exported gates, including the simultaneous
states that are forbidden in an orderly transaction. A separate ideal-edge
model then checks a timed sequence. Neither models physical contact motion.
"""
from dataclasses import dataclass, replace
from functools import reduce
from itertools import product
from operator import and_, or_
from capture import read
from over import P,G,V

PINS=P.parent/'Pins.csv'
ONE_SHOT_S=2**21*1.e-6*78700/50000
MIN_MS=ONE_SHOT_S*.97*.995*1000
MAX_MS=ONE_SHOT_S*1.03*1.005*1000
RATIO=380./404.8
WINDOW_MV=(1.25-2.5*5.76/(20+5.76))*1000/(10*RATIO)


def readpins():
    return {(r['ref'],int(r['pin'])):('-' if r['kind'].endswith('+no_connect')
                                     else r['net'].split('/')[-1])
            for r in read(PINS) if r['project']=='SharedHead'
            and r['pin'].isdigit()}


def connection(p):
    for j,ch in enumerate('AB'):
        base=98800+50*j
        def check(idx,names,letter='U'):
            ref=letter+str(base+idx)
            a=[p[ref,n] for n in range(1,len(names.split())+1)]
            assert a==names.replace('*',ch).split(),(ref,a)
        check(0,'OV_ERR_* HEAD_RET_SHARED TAP_* OV_FB_* CUT5_*')
        check(1,'BELOW_* HEAD_RET_SHARED REF_* OV_ERR_* CUT5_*')
        check(2,'CUT5_* CUT5_* - HEAD_RET_SHARED - REF_* - -')
        check(3,'PG_* HEAD_RET_SHARED CUT_*_OK - S5_* CTRL_3V3')
        check(4,'PG_* HEAD_RET_SHARED CUT_*_OK - S12_* CTRL_3V3')
        check(42,'PG_* HEAD_RET_SHARED CTRL_3V3 - CTRL_3V3 CTRL_3V3')
        check(6,'RESET_EDGE BUSY_* OV_FREE_* HEAD_RET_SHARED OV_TRIP_* CTRL_3V3 TRIP_N_* CTRL_3V3')
        check(8,'BUF_* V_L_* V_H_* HEAD_RET_SHARED BUF_* DIFF_* CUT12_* -')
        check(9,'BUF_* HEAD_RET_SHARED BR_* BUF_* CUT12_*')
        check(10,'AMP_* HEAD_RET_SHARED IN_POS_* IN_NEG_* CUT5_*')
        check(11,'LO_OK_* HEAD_RET_SHARED AMP_* LO_* CUT5_*')
        check(12,'HI_OK_* HEAD_RET_SHARED HI_* AMP_* CUT5_*')
        check(14,'DWELL_* HEAD_RET_SHARED BAND_* TIME_* CTRL_3V3 CTRL_3V3')
        check(15,'INV_PRE HEAD_RET_SHARED SET_* DIV_* CTRL_3V3 WINDOW_*')
        check(16,'OV_FREE_* CTRL_3V3 USE_CLK_* CTRL_3V3 USED_* UNUSED_* HEAD_RET_SHARED '
                 'IDLE_* ASKED_* CTRL_3V3 ASK_CLK_* CTRL_3V3 OV_FREE_* CTRL_3V3 -')
        check(18,'INV_MAIN_FB PICK_K_* UNSEALED_* HEAD_RET_SHARED SEALED_* OV_FREE_* CTRL_3V3 CTRL_3V3')
        check(38,'SH_* LOAD_KN HEAD_RET_SHARED PG_*')
        check(39,'LOAD_KN SH_* HEAD_RET_SHARED PG_*')
        check(43,'USE_CLK_RC_* HEAD_RET_SHARED ASK_CLK_RC_* ASK_CLK_* CTRL_3V3 USE_CLK_*')
        check(47,'CROSS_* CTRL_3V3 NO_RUN_* HEAD_RET_SHARED - OV_FREE_* CTRL_3V3 CTRL_3V3')
        check(0,'GATE_* HEAD_RET_SHARED F*EN_*','Q')
        check(0,'SYS12 ACT_F_*','F')
        check(1,'ACT12_* ACT_F_*','D')
        for k,wire in enumerate(['BANK_* TOP1_*','TOP1_* TOP2_*','TOP2_* TAP_*',
                'TAP_* HEAD_RET_SHARED','OV_ERR_* OV_FB_*','OV_FB_* REF_*',
                'REF_* HEAD_RET_SHARED','CUT5_* HEAD_RET_SHARED']):
            check(k,wire,'R')
        for i,net in enumerate(('PRE_H_* MID_H_*','MID_H_* V_H_*','PRE_L_* MID_L_*',
                'MID_L_* V_L_*','REF_* BR_*','DIFF_* IN_NEG_*','AMP_* IN_NEG_*',
                'REF_* IN_POS_*','IN_POS_* HEAD_RET_SHARED','REF_* LO_*',
                'LO_* HEAD_RET_SHARED','REF_* HI_*','HI_* HEAD_RET_SHARED')):
            check(20+i,net,'R')
        check(35,'SET_* HEAD_RET_SHARED','R')
        check(36,'CTRL_3V3 DIV_*','R')
        check(37,'DIV_* HEAD_RET_SHARED','R')
        check(103,'CUT12_* HEAD_RET_SHARED','R')
        for r,k in [('U9200'+str(6+j*2),4),('U9300'+str(6+j*2),3),
                    ('U94008',3+j),('U95004',1+j)]:
            assert p[r,k]=='SAFE_ARM_'+ch
        assert p['U95003',9+j]==p['U93002',20+j]=='ARM_'+ch
        assert p['U95003',5]==p['U93002',4]=='RESET_EDGE'
    assert p['D98800',1]==p['U98611',8]=='LOAD_KP'
    assert p['D98800',2]==p['U98611',1]=='LOAD_KN'
    for ref in ('U98806','U98856'):
        assert p[ref,7].startswith('TRIP_N')
    # Do not accidentally route positive authority through a fitted link.
    pop={(r['Project'],r['Ref']):r['Compact_new'] for r in read(P.parent/'Assembly/Population.csv')}
    for project,refs in [('Supervisor',[2627,2628,3120,3121,3122,3123,3220,3221,3222,3223]),
                         ('Guardian',[90086,90087,90100,90101]),('Collector',[90001,90006])]:
        assert all(pop[project,'R'+str(i)]=='0' for i in refs)
    h={(r['From'],r['To']):r['Net'] for r in read(P.parent/'Assembly/Handoff.csv')}
    for i,side in enumerate('AB'):
        assert h['X98802.'+str(i+3),f'Guardian.U90065.{14+i}']==('PRE_TO_H','MAIN_TO_H')[i]
        assert h[f'X{98803+i*50}.3','Guardian.U9006'+('5.3','6.5')[i]]=='ACT12_'+side
        for part in (f'R{2627+i}.1',f'U{3109+100*i}.1',f'U{3118+100*i}.2'):
            assert h[f'U{98807+50*i}.4','Supervisor.'+part]=='SAFE_ARM_'+side
        for k in (1,2):
            assert h['Collector.K2403.'+str(k),f'X{98800+i*50}.'+str(k+1)]=='PRE_'+('H','L')[k-1]+'_'+side


def truth(p):
    # Each integer bit holds a different input vector. Include an independent
    # partner output to test the actual final AND for both channels.
    names=('ARM HOST GUARDIAN PG BELOW OV_FREE WINDOW NO_RUN ASKED USED SEALED '
           'DWELL LO_OK HI_OK INV_PRE INV_MAIN INV_PRE_FB INV_MAIN_FB PARTNER').split()
    N=1<<len(names)
    m=(1<<N)-1
    row=[m//((1<<(1<<i))+1) for i in range(len(names))]
    for lane,side in enumerate('AB'):
        suffix='_'+side
        net={k if k.startswith('INV_') else k+suffix:v for k,v in zip(names,row)}
        net[V],net[G]=m,0
        for n,k in (('IDLE','ASKED'),('UNUSED','USED'),('UNSEALED','SEALED')):
            net[n+suffix]=m^net[k+suffix]
        common=('PRE','MAIN')[lane]
        net[common+'_'+'BA'[lane]]=net['PARTNER'+suffix]
        queue=[]
        for r in read(P/'OverPins.csv'):
            ref=r['Ref']
            if ref[0]!='U' or int(ref[1:])%100//50!=lane:continue
            part=r['MPN']
            def logic(f,y,*x):
                q=p[ref,y]
                if q!='-':queue.append((f,q,tuple(p[ref,n] for n in x)))
            if part=='SN74LVC1G11DCKR': logic(and_,4,1,3,6)
            if part=='SN74LVC11ABQAR':
                for instr in [(12,1,2,13),(6,3,4,5),(8,9,10,11)]:logic(and_,*instr)
            if part=='SN74LVC32ABQAR':
                for instr in [(3,1,2),(6,4,5),(8,9,10),(11,12,13)]:logic(or_,*instr)
            if part=='SN74LVC2G04DCKR':
                for y,x in [(6,1),(4,3)]:net[p[ref,y]]=m^net[p[ref,x]]
        while queue:
            before=len(queue)
            for f,q,x in queue[:]:
                if all(k in net for k in x):
                    assert q not in net
                    net[q]=reduce(f,(net[k] for k in x))
                    queue.remove((f,q,x))
            assert len(queue)<before,queue
        # A separately expressed specification for the same gates.
        a,h,g,pg,v,free,w,n,z,u,s,d,lo,hi,pr,mr,pf,mf,other=row
        cross=a&h&g
        band=lo&hi&pf
        early=pr&w&cross
        entry=early&d&band&mr&u
        keep=s&mr&mf&cross
        order=(m^z)|entry
        pre=order&early
        valid=((m^pf)|u)&((m^mf)|z)&((m^s)|(mr&mf&cross))
        session=((m^u)|pre|keep)&(order|keep)&valid&(n|cross)
        fault_n=pg&v&session
        arm=cross&fault_n&free
        pick=entry&arm&z
        spec={'SAFE_ARM':arm,'TRIP_N':fault_n,'PICK_K':pick,
              'PRE':pre&arm&u&(m^s),'MAIN':(pick|keep)&arm&z,
              'SESSION':session,'BUSY':a|h|g|pr|mr|pf|mf,'BAND':band}
        for k,val in spec.items():
            assert net[k+suffix]==val,(k,side)
        assert net[common+'_TO_H']==spec[common]&other
        assert not (spec['PRE']&s) and not (spec['MAIN']&(m^keep)&(m^entry))
    return 2*N


@dataclass(frozen=True)
class Sample:
    ms:int
    power:bool=True
    reset:bool=False
    arm:bool=False
    host:bool=False
    guardian:bool=False
    pg:bool=True
    below:bool=True
    pre:bool=False
    main:bool=False
    pre_fb:bool=False
    main_fb:bool=False
    residual_mV:float=0.


@dataclass
class Lane:
    # Model valid logic levels after skew and settling, never sub-clock pulses.
    delay:int=420
    end:float=MIN_MS
    free:bool=False
    ran:bool=False
    used:bool=False
    asked:bool=False
    held:bool=False
    last:Sample=Sample(-1,False)
    began:int=-10000
    band_start:int=-1
    good_start:int=-1

    def revoke(self):
        self.free=self.ran=self.used=self.asked=self.held=False
        return False,False,False

    def step(self,x):
        prev=self.last
        assert x.ms>prev.ms
        self.last=x
        if not x.power:
            self.began=-10000
            self.good_start=self.band_start=-1
            return self.revoke()
        if not x.pg:self.good_start=-1
        elif self.good_start<0:self.good_start=x.ms
        new_window=x.pre and not prev.pre and x.ms-self.began>=self.end
        if new_window:self.began=x.ms
        window=x.ms-self.began<self.end
        band=abs(x.residual_mV)<=WINDOW_MV and x.pre_fb
        if not band:self.band_start=-1
        elif self.band_start<0:self.band_start=x.ms
        dwell=band and x.ms-self.band_start>=self.delay
        if not x.pg or x.ms-self.good_start<28 or not x.below:
            return self.revoke()
        if x.reset and not prev.reset:
            self.free=not any((x.pre,x.main,x.pre_fb,x.main_fb,x.arm,x.host,x.guardian))
        if not self.free:return self.revoke()
        cross=x.host and x.arm and x.guardian
        self.ran|=cross
        self.used|=new_window
        self.asked|=x.main and not prev.main
        early=x.pre and window and cross
        entry=early and dwell and x.main and self.used
        pick=entry and self.asked
        if x.main_fb and not prev.main_fb:
            # A simultaneous command and witness edge is not a proved pickup.
            self.held=pick and prev.main and prev.pre and prev.pre_fb
        keep=self.held and x.main and x.main_fb and cross
        order=(not self.asked) or entry
        pending=order and early
        if (self.ran and not cross or x.pre_fb and not self.used or x.main_fb and not self.asked
                or self.held and not keep or self.used and not (pending or keep)
                or not (order or keep)):
            return self.revoke()
        return cross, pending and self.used and not self.held, (pick or keep) and self.asked and cross


def replay():
    # Ideal post-transfer state for syntax testing only. No command driver.
    base=Sample(0)
    a=replace(base,arm=True,host=True,guardian=True)
    charge=replace(a,pre=True)
    contact=replace(charge,pre_fb=True)
    main=replace(contact,main=True)
    sealed=replace(main,main_fb=True)
    run=replace(a,main=True,main_fb=True)
    cycle=[replace(base,power=False),replace(base,ms=1),replace(base,ms=29,reset=True),
           replace(base,ms=30),replace(a,ms=40),replace(charge,ms=50),
           replace(contact,ms=80,residual_mV=82),replace(contact,ms=400),
           replace(main,ms=820),replace(sealed,ms=835),replace(run,ms=840),replace(run,ms=5100)]
    def play(lane,seq):
        return [lane.step(x) for x in seq]
    count=0
    off=False,False,False
    for delay,deadline in product((180,420),(MIN_MS,MAX_MS)):
        make=lambda:Lane(delay=delay,end=deadline)
        trace=play(make(),cycle)
        assert trace[:4]==[off]*4
        assert trace[4:8]==[(True,False,False)]+[(True,True,False)]*3
        assert trace[8]==(True,True,True)  # overlap only after dwell
        assert trace[9:]==[(True,False,True)]*3
        for i in (4,5,7,8,9,10,11):
            for attr,value in [('pg',False),('power',False),('below',False),
                               ('arm',False),('host',False),('guardian',False)]:
                lane=make()
                play(lane,cycle[:i+1])
                cut=replace(cycle[i],ms=cycle[i].ms+1,**{attr:value})
                assert lane.step(cut)==off,(i,attr)
                assert lane.step(replace(cycle[i],ms=cut.ms+35))==off,(i,attr)
                assert lane.step(replace(run,ms=cut.ms+40))==off
                count+=1
        for attr in ('arm','host','guardian','pre','main','main_fb','pre_fb'):
            bad=cycle[:2]+[replace(cycle[2],**{attr:True})]+cycle[3:]
            assert all(x==off for x in play(make(),bad)),attr
            count+=1
        for sign in (-1,1):
            for mV in (74.,78.,106.,52499.):
                bad=cycle[:7]+[replace(cycle[7],residual_mV=sign*mV)]+cycle[8:]
                assert play(make(),bad)[8:]==[off]*4
                count+=1
        for phase in (-1,0,1):
            main_time=400+delay+phase
            trial=play(make(),cycle[:8]+[replace(main,ms=main_time)])
            assert trial[-1][2]==(phase>=0)
            count+=1
        # One millisecond outside expiry cannot be recovered by another request.
        expiry=int(50+deadline)+1
        for bounce in (False,True):
            trial=cycle[:8]+[replace(contact,ms=expiry,pre=not bounce),
                            replace(contact,ms=expiry+20),replace(main,ms=expiry+500)]
            assert play(make(),trial)[-3:]==[off]*3
            count+=1
        for loss in [('pre',False,7),('pre_fb',False,8),('main',False,8),
                     ('main',False,10),('main_fb',False,10)]:
            k,v,i=loss
            seq=cycle[:i+1]+[replace(cycle[i],ms=cycle[i].ms+1,**{k:v}),
                             replace(cycle[i],ms=cycle[i].ms+2)]
            assert play(make(),seq)[-2:]==[off,off]
            count+=1
        # Held reset across PG loss cannot be a new edge. Explicit re-arm can.
        lane=make()
        later=cycle+[replace(base,ms=5300,pg=False,reset=True),replace(base,ms=5400,reset=True),
                     replace(a,ms=5500),replace(base,ms=5600),replace(base,ms=5700,reset=True),
                     replace(base,ms=5800),replace(a,ms=5900)]
        assert play(lane,later)[-7:]==[off]*6+[(True,False,False)]
        count+=1
    # Test single branches at all phases. An AND on one driver input is not
    # proof against that driver pin shorted high. Keep the case explicitly.
    for i in range(5,len(cycle)):
        for side in range(2):
            lanes=[Lane(delay=180),Lane(delay=420)]
            for lane in lanes: play(lane,cycle[:i+1])
            q=[lane.step(replace(cycle[i],ms=cycle[i].ms+1,below=j!=side))
               for j,lane in enumerate(lanes)]
            assert tuple(x and y for x,y in zip(*q))==off
            count+=1
    return count


def test():
    p=readpins()
    connection(p)
    return truth(p),replay()


def adversarial():
    """Challenge safety connections, including a swapped polarity and dead STOP."""
    p=readpins()
    count=0
    for ch,base in enumerate((98800,98850)):
        for idx,pin,net in [(0,2,V),(1,3,G),(2,6,G),(6,7,V),(7,3,V),
                             (8,2,'V_H_A'),(12,4,'HI_A'),(14,3,V),
                             (15,1,'INV_MAIN'),(16,3,'WINDOW_A'),(18,2,V),
                             (37,3,V),(46,3,V),(47,6,V)]:
            q=p.copy()
            q['U'+str(base+idx),pin]=net
            try:
                connection(q)
                truth(q)
            except (AssertionError,KeyError):
                count+=1
            else:raise AssertionError((idx,pin,'mutation escaped'))
    return count


# A transaction checks fresh *physical* evidence covering both channels at the
# previous step. The request edge is explicit even after the evidence is good.
# Tokens are test labels. No time or current proof comes from this model.
STEPS=('logic','fan1','coil1','transfer','fan2','coil2','fan3','coil3','run')
WITNESS=('cold isolation and bias, valid profiles, S4 and T4 live',
         'all secondary windows, master clock and fixed slots',
         'S01 tach, flow and pickup current settled',
         'S01 poles, convergence and 48.2–48.4 V transfer window',
         'two-pole cold break, both RUN claims, transfer complete',
         'S02 tach, flow and pickup current settled',
         'S02 poles, command agreement and current settled',
         'S03 tach, flow and pickup current settled',
         'S03 poles, command agreement and current settled')


@dataclass
class Appointment:
    index:int=0
    locked:bool=False

    def edge(self,request,a,b,valid=True):
        if self.locked:return False
        if not valid or self.index>=len(STEPS):
            self.locked=True
            return False
        target=STEPS[self.index]
        # Both previous acknowledgments have to belong to this appointment.
        if request!=target or a!=self.index or b!=self.index:
            self.locked=True
            return False
        self.index+=1
        return True


def staging():
    for j,step in enumerate(STEPS):
        for case,req,a,b,good in [('fresh',step,j,j,True),('missing_A',step,None,j,True),
                ('missing_B',step,j,None,True),('stale_A',step,j-1,j,True),
                ('stale_B',step,j,j-1,True),('automatic',None,j,j,True),
                ('overlap','all_pickup',j,j,True),('skip',STEPS[(j+1)%len(STEPS)],j,j,True),
                ('loss_of_prior',step,j,j,False)]:
            state=Appointment()
            assert all(state.edge(name,i,i) for i,name in enumerate(STEPS[:j]))
            entered=state.edge(req,a,b,good)
            assert entered==(case=='fresh')
            if not entered:
                assert state.locked and not state.edge(step,j,j) and state.index==j
            else:
                assert state.index==j+1
                if j==len(STEPS)-1:assert not state.edge('AC',j+1,j+1)
            yield step,WITNESS[j],case,'model_only' if entered else 'lockout'
