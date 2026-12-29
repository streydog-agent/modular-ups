"""Event tests on the flattened native gate and flip-flop pins. No target or hardware I/O."""
from copy import deepcopy
from collections import defaultdict
from dataclasses import dataclass
from circuit import G, V, S, X


def ohms(value):
    token=value.split()[0]
    for unit,scale in (("R",1),("K",1e3),("M",1e6)):
        if unit in token:
            return float(token.replace(unit,"."))*scale
    raise ValueError(token)


@dataclass
class Timer:
    ref:str
    trigger:str
    output:str
    us:float
    once:bool
    last:bool=False
    end:float=0


def timers(board):
    items=[]
    for ref,mpn in board.models.items():
        if not mpn.startswith("LTC6993IS6-"):
            continue
        a,b,c=[f"R{ref[1:]}{i}" for i in range(3)]
        p=board.wires[ref]
        assert board.wires[a]=={1:p[3],2:G}
        assert board.wires[b]=={1:V,2:p[4]} and board.wires[c]=={1:p[4],2:G}
        assert (p[2],p[5])==(G,V)
        r,hi,lo=[ohms(board.values[i]) for i in (a,b,c)]
        code=int(16*lo/(lo+hi))
        # Bias error, SET current, oscillator and temperature still need measurement.
        for u,l in ((hi*.99,lo*1.01),(hi*1.01,lo*.99)):
            assert abs(16*l/(l+u)-code-.5)<.35
        assert 0<code<8
        items.append(Timer(ref,p[1],p[6],r/50000*8**code,"IS6-1" in mpn))
    return items


def parse_logic(board, include_field=False):
    # Keep the original C2 replay at its external witness boundary. The C3 replay
    # also extracts the field gates, clocks and DNP proof from the live export.
    gates,ff,stops=[],[],[]
    def comb(kind,*nums):
        a=[pins[i] for i in nums]
        if a[-1]!=X:
            gates.append((kind,tuple(a[:-1]),a[-1]))
    for r,pins in board.wires.items():
        if not include_field and board.sheets[r] in ("ClipP","ClipN","Consent","Challenge","Reference","Return") and r not in ("U31206","U31207","U31208","U31209"):
            # One spare inverter on the field challenge package also guards cold load idle.
            if r=="U31201":
                assert board.models[r]=="SN74LVC14APWR"
                comb("not",5,6)
            continue
        x=board.models[r]
        if x=="SN74HCS11PWR":
            for group in ((1,2,13,12),(3,4,5,6),(9,10,11,8)):
                comb("and",*group)
        elif x=="SN74HCS30PWR":
            comb("nand",1,2,3,4,5,6,11,12,8)
        elif x in ("SN74LVC08APWR","SN74LVC32APWR"):
            for group in ((1,2,3),(4,5,6),(9,10,8),(12,13,11)):
                comb("or" if "32" in x else "and",*group)
        elif x=="SN74LVC14APWR":
            for group in ((1,2),(3,4),(5,6),(9,8),(11,10),(13,12)):
                comb("not",*group)
        elif x=="SN74LVC1G86DCKR":
            comb("xor",1,2,4)
        elif x=="SN74LVC1G11DCKR":
            comb("and",1,3,6,4)
        elif x=="SN74LVC2G17DCKR":
            comb("and",1,6)
            comb("and",3,4)
        elif x=="SN74LVC1G17DCKR":
            comb("and",2,4)
        elif x=="SN74AHCT1G125DBVR":
            assert pins[1]==G
            comb("and",5,2,4)
        elif x=="SN74AHCT125PWR":
            for oe,i,o in ((1,2,3),(4,5,6),(10,9,8)):
                assert pins[oe]==G
                comb("and",14,i,o)
        elif x=="SN74LVC3G06DCUR":
            for i,o in ((1,7),(3,5),(6,2)):
                assert pins[o]=="STOP_N"
                stops.append(pins[i])
        elif x=="SN74LVC74APWR":
            for group in ((1,2,3,4,5,6),(13,12,11,10,9,8)):
                ff.append(tuple(pins[i] for i in group))
        elif x=="SN74LVC1G74DCUR":
            ff.append(tuple(pins[i] for i in (6,2,1,7,5,3)))
        elif r=="R8223":
            comb("and",1,2)
        elif r in ("R1801","R1405","R1962"):
            comb("and",1,2)
    gates.append(("nor",tuple(stops),"STOP_N"))
    assert all(pre==V for _,_,_,pre,_,_ in ff)
    assert len(stops)==6 and len(ff)==(28 if include_field else 16)
    assert len({out for _,_,out in gates})==len(gates)
    return gates,ff


class Trial:
    """Boolean settled-state model. Integrated timers only. Analog and controller results are stimuli."""
    def __init__(self,board,leader,*,bridge,field=False,proof=False,pilot=False,run=False):
        self.pilot=pilot
        self.stuck_en=False
        self.gates,self.ff=parse_logic(board,include_field=field)
        a=board.wires["R8619"]
        self.gates.append(("and",(a[1],V if run else G),a[2]))
        if field:
            a=board.wires["R31319"]
            assert board.assembly["R31319"]=="DNP"
            self.gates.append(("and",(a[1],V if proof else G),a[2]))
        self.inputs=defaultdict(bool)
        self.timer=timers(board)
        self.last=[False]*len(self.ff)
        self.q=[False]*len(self.ff)
        self.now=0
        self.leader=leader
        self.bridge=bridge
        self.controls=board.wires["JP602"]
        self.receipt=board.wires["U1803"][2]
        self.inputs[V]=True
        self.inputs[S]=True
        self.inputs[G]=False
        self.inputs["K1_NO5"]=self.inputs["K2_NO5"]=leader
        self.inputs["K1_NC5"]=self.inputs["K2_NC5"]=not leader
        self.step()
        self.step(CLK_RST_N=True)

    def __getitem__(self,k):
        return self.inputs[k]

    def check(self,high="",low=""):
        bad={k:v for s,v in ((high,True),(low,False)) for k in s.split() if self[k]!=v}
        assert not bad,(self.now,bad)

    def step(self,dt=0,**stim):
        assert dt>=0
        self.now+=dt
        n=self.inputs
        n.update(stim)
        # The A3 RC width is an independent trial. Its precise minimum is unproved.
        if self.receipt in stim:
            n["CK_WD_OK"]=stim[self.receipt]
        def logic(kind,ins):
            if kind=="not":
                return not n[ins[0]]
            if kind=="and":
                return all(n[i] for i in ins)
            if kind=="xor":
                return n[ins[0]]!=n[ins[1]]
            if kind=="nand":
                return not all(n[i] for i in ins)
            if kind=="nor":
                return not any(n[i] for i in ins)
            assert kind=="or"
            return any(n[i] for i in ins)
        for _ in range(16):
            for t in self.timer:
                n[t.output]=self.now<t.end
            for i,(_,_,_,_,q,qn) in enumerate(self.ff):
                if q!=X:
                    n[q]=self.q[i]
                if qn!=X:
                    n[qn]=not self.q[i]
            for _ in range(30):
                change=False
                for kind,ins,out in self.gates:
                    next_level=logic(kind,ins)
                    if n[out]!=next_level:
                        n[out]=next_level
                        change=True
                out=self.controls[2]
                level=self.stuck_en or (self.bridge and n[self.controls[1]])
                if n[out]!=level:
                    n[out]=level
                    change=True
                if not change:
                    break
            else:
                raise AssertionError("Combinational cycle")
            change=False
            for t in self.timer:
                if n[t.trigger] and not t.last and (not t.once or self.now>=t.end):
                    t.end=self.now+t.us
                    change=True
                t.last=n[t.trigger]
            for i,(clr,d,clk,_,_,_) in enumerate(self.ff):
                q=False if not n[clr] else n[d] if n[clk] and not self.last[i] else self.q[i]
                if self.q[i]!=q:
                    self.q[i]=q
                    change=True
                self.last[i]=n[clk]
            if not change:
                return self
        raise AssertionError("No sequential settling")

    def early(self):
        signals="""NRST CK_PROGRAM_N CK_DONE CK_INIT_N RAILS_OK LEG_OK FAN_TACH FLOW_OK
                   FAULT_N PORT_LOCKED PROOF_OK RET_OK EXT_OK AUX_HOLD
                   SEQUENCE_OK WD_KICK FPGA_SAFE_KICK PROBE_NOK FDCAN_TX"""
        self.step(PILOT_OK=self.pilot,MEMBER_OK=not self.pilot,**dict.fromkeys(signals.split(),True))
        self.step(BR_CLEAR=True)
        self.check("PROGRESS_OK FAN_ALIVE EARLY_HW ROLE_HELD_2", "CLR_OK ARMED")
        self.step(COMP_OK=True)
        return self

    def cold(self):
        self.early().step(AUX_ARM=True)
        self.check("ARMED LIVE MR_OK", "PERMIT PWM_DRV LOAD_DRIVE")
        self.step(BIAS_OK=True,BR_CLEAR=False,LINK_OK=True)
        if self.leader:
            self.check("KEY_HW","INTERLOCK_OK ENDS_VALID")
            self.step(INTERLOCK_OK=True)
            self.check("END_CODE ENDS_VALID")
            self.step(PROBE_CAN=True)
            self.check("KEY_HW TEST0 TX_SAFE","CLK_DE TEST1")
            self.step(PROBE_CLOCK=True)
            self.check("TX_SAFE","TEST0 TEST1")
            self.step(PROBE_CAN=False)
            self.check("TEST1 TX_SAFE","CLK_DE TEST0")
            self.step(PROBE_CLOCK=False)
        self.step(POWER_OK=True,ENROLLED=True,DE_REQ=True)
        self.check("COMM_OPEN CHAIN_HW","UVLO_D PWM_DRV PERMIT TEST0 TEST1")
        assert self["CLK_DE"]==self.leader
        return self

    def phase(self):
        self.cold().step(CLOCK_ARM=True,RX_VALID=True,UVLO_CMD=True,CLK_TX_S=True)
        self.check("RX_TIME RX_STAGE UVLO_D SYNCIN","CLOCK_READY PERMIT")
        self.step(NFAULT_D=True,SYNCOUT=True,CLK_FB=True,CLK_OK=True)
        self.check("CLOCK_LOCK CLOCK_READY DRIVE_OK","PERMIT")
        return self

    def pair(self):
        # CMD_OK is produced by the FPGA timed contract, exercised in history_tb.
        self.phase().step(CMD_FRESH=True,HARD_OK=True)
        self.check("CLOCK_READY","COMMAND_GOOD PERMIT LOAD_DRIVE")
        self.step(CMD_FRESH=False,CMD_OK=True)
        self.check("PERMIT COMMAND_GOOD","PRE_REQ MAIN_REQ JOIN_REQ K_OUT_REQ LOAD_DRIVE")
        return self

    def local_pickup(self,test=False):
        self.pair().step(TEST_MODE=test)
        if self.pilot:
            self.step(K_OUT_CMD=True).check(low="K_OUT_REQ")
            self.step(OUT_MATCH=True).check("K_OUT_REQ","MAIN_REQ PRE_REQ JOIN_REQ")
        self.step(PRE_CMD=True).check("PRE_REQ","JOIN_REQ")
        if self.pilot:
            self.check("K_OUT_REQ","MAIN_REQ OUT_VERIFIED")
            self.step(OUT_VERIFIED=True)
        self.step(MAIN_CMD=True).check(low="MAIN_REQ")
        self.step(LV_MATCH=True).check("MAIN_REQ PRE_REQ","BOTH_READY")
        self.step(MAIN_VERIFIED=True).step(PRE_CMD=False)
        self.check("MAIN_READY","PRE_REQ")
        assert self["K_OUT_REQ"]==self.pilot
        return self

    def contact(self):
        return self.local_pickup().finish()

    def finish(self):
        if not self.pilot:
            self.step(JOIN_CMD=True).check("JOIN_REQ","K_OUT_REQ")
            self.step(K_OUT_CMD=True).check(low="K_OUT_REQ")
            self.step(OUT_MATCH=True).check("K_OUT_REQ JOIN_REQ","RUN_RAW")
            self.step(OUT_VERIFIED=True).check("BOTH_READY JOIN_REQ","RUN_RAW")
            self.step(JOIN_CMD=False)
        self.check("BOTH_READY RUN_RAW","PRE_REQ JOIN_REQ PWM_DRV EN_PWM CMD_DIG")
        return self

    def ready(self):
        self.contact().step(PWM_REQ=True).step(PWM_GATE=True)
        self.check("PWM_DRV PRIOR_LOW PERMIT","CMD_DIG")
        assert self["EN_PWM"]==self.bridge
        return self


off="ARMED LIVE MR_OK KEY_HW CLK_DE UVLO_D LOAD_DRIVE PERMIT " \
    "PRE_REQ MAIN_REQ JOIN_REQ K_OUT_REQ PWM_DRV EN_PWM CMD_DIG TEST_REQ"


def exercise(board):
    count=0
    dry=lambda key=True,link=True,pilot=False,run=True: Trial(board,key,bridge=link,pilot=pilot,run=run)
    for key,pilot in [(a,b) for a in (True,False) for b in (True,False)]:
        trial=dry(key,pilot=pilot).ready()
        trial.step(CMD_PWM=True).check("CMD_DIG EN_PWM PWM_DRV MAIN_REQ K_OUT_REQ","PRE_REQ JOIN_REQ")
        trial.step(CMD_PWM=False).check("EN_PWM","CMD_DIG")
        trial.step(MEMBER_OK=False,PILOT_OK=False).check(low=off)
        count+=1
    dry(run=False).contact().step(PWM_REQ=True,PWM_GATE=True,LOAD_REQUEST=True).check(low="PWM_DRV EN_PWM LOAD_DRIVE")
    dry(True,False).ready().step(CMD_PWM=True).check(low=off)
    count+=2
    for attr in ("JOIN_CMD","PRE_CMD","CMD_PWM","PWM_GATE","LOAD_REQUEST","PWM_REQ"):
        dry().early().step(**{attr:True}).step(AUX_ARM=True).check(low=off)
        count+=1
    for attr in ("RET_OK","AUX_HOLD","MEMBER_OK","BR_CLEAR"):
        dry().early().step(**{attr:False}).step(AUX_ARM=True).check(low=off)
        count+=1
    active=dry().ready().step(CMD_PWM=True,LOAD_REQUEST=True,DE_REQ=True)
    active.check("LOAD_DRIVE CLK_DE CMD_DIG")
    adverse="""COMP_OK RAILS_OK BIAS_OK LEG_OK FAULT_N PORT_LOCKED FLOW_OK PROOF_OK EXT_OK RET_OK
               CK_DONE CK_INIT_N CK_PROGRAM_N CLK_RST_N NRST SEQUENCE_OK AUX_ARM AUX_HOLD
               MEMBER_OK LINK_OK CMD_OK NFAULT_D CLK_OK CLOCK_ARM RX_VALID ENROLLED K1_NO5 K2_NO5
               POWER_OK INTERLOCK_OK""".split()
    trips="FAST_TRIP BR_REVERSE BR_PEAK MAIN_PEAK MAIN_REVERSE INPUT_LOSS".split()
    for signal in adverse+trips:
        f=deepcopy(active)
        f.step(**{signal:signal in trips})
        f.check(low=off)
        f.step(**{signal:signal not in trips})
        f.check(low=off)
        f.step(AUX_ARM=False).step(AUX_ARM=True)
        f.check(low=off)
        count+=1
    # No comparator state is credited with 5 V missing. U704 runs on 3V3.
    # Exercise both false-high and low, in operation and before cold capture.
    for code in (True,False):
        f=deepcopy(active).step(V5_LOCAL=False,RAILS_OK=False,INTERLOCK_OK=code)
        f.check("BIAS_OK",off)
        f.step(V5_LOCAL=True,RAILS_OK=True,INTERLOCK_OK=True).check(low=off)
        f=dry().early().step(V5_LOCAL=False,RAILS_OK=False,INTERLOCK_OK=code)
        f.step(AUX_ARM=True).check(low=off)
        count+=2
    f=deepcopy(active).step(CLK_FB=False,SYNCOUT=False)
    f.check(low=off)
    f=deepcopy(active).step(257)
    f.check(low=off)
    f=deepcopy(active)
    f.step(CMD_OK=False)
    for i in range(9):
        f.step(100,FPGA_SAFE_KICK=False).step(100,FPGA_SAFE_KICK=True)
    f.check("PROGRESS_OK",off)
    count+=3
    for sig in ("MAIN_VERIFIED","LV_MATCH","OUT_VERIFIED","OUT_MATCH","PWM_REQ"):
        deepcopy(active).step(**{sig:False}).check(low="PWM_DRV CMD_DIG EN_PWM")
        count+=1
    dry().phase().step(CMD_PWM=True).step(CMD_PWM=False).check(low=off)
    f=dry().pair().step(PRE_CMD=True,JOIN_CMD=True)
    f.check(low="PRE_REQ JOIN_REQ MAIN_REQ")
    f.step(PRE_CMD=False,JOIN_CMD=False,MAIN_CMD=True,K_OUT_CMD=True)
    f.check(low="MAIN_REQ K_OUT_REQ")
    dry(pilot=True).contact().step(JOIN_CMD=True).check(low="JOIN_REQ")
    f=dry().contact().step(K_OUT_CMD=False,OUT_VERIFIED=False,OUT_MATCH=False)
    for signal in ("PWM_REQ","PWM_GATE"):
        deepcopy(f).step(JOIN_CMD=True,**{signal:True}).check(low="JOIN_REQ")
    f.stuck_en=True
    f.step(JOIN_CMD=True).check("EN_PWM","JOIN_REQ")
    f.stuck_en=False
    f.step().check("JOIN_REQ")
    f.stuck_en=True
    f.step().check("EN_PWM","JOIN_REQ")
    count+=8
    # A request cannot energize either pole on a follower, before K501 or
    # without local authority. Local trips still remove export on every role.
    f=dry(False).ready().step(LOAD_REQUEST=True,INTERLOCK_OK=True)
    f.check("PERMIT BOTH_READY","KEY_HW LOAD_DRIVE")
    for loss in ("CMD_OK","COMP_OK","CLOCK_ARM","ENROLLED"):
        deepcopy(f).step(**{loss:False}).check(low=off)
        count+=1
    dry().pair().step(LOAD_REQUEST=True).check("KEY_HW PERMIT","LOAD_DRIVE")
    deepcopy(active).step(OUT_VERIFIED=False).check(low="LOAD_DRIVE")
    deepcopy(active).step(LOAD_REQUEST=False).check("PERMIT BOTH_READY","LOAD_DRIVE")
    count+=3
    # Hold the command grant and progress high to isolate tach expiry.
    f=deepcopy(active)
    for j in range(64):
        f.step(100,FPGA_SAFE_KICK=False).step(100,FPGA_SAFE_KICK=True)
    f.check("PROGRESS_OK CMD_OK",off)
    count+=1
    f=dry().cold().step(CLOCK_ARM=True)
    for j in range(249):
        f.step(100,FPGA_SAFE_KICK=False,FAN_TACH=False)
        f.step(100,FPGA_SAFE_KICK=True,FAN_TACH=True)
    f.check("PROGRESS_OK FAN_ALIVE",off)
    count+=1
    print(f"{count} settled-state and expiry cases passed on native logic")


def pulse_trials(board):
    count=0
    timer=next(t for t in timers(board) if t.output=="TEST_WINDOW")
    assert timer.ref=="U1961" and timer.once and abs(timer.us-100925.44)<.001
    def trial(pilot=False,key=False):
        return Trial(board,key,bridge=True,run=True,pilot=pilot)
    def progress(f,dt):
        # Positive witnesses only, no asserted permission is injected here.
        f.step(dt,FPGA_SAFE_KICK=False,FAN_TACH=False)
        f.step(FPGA_SAFE_KICK=True,FAN_TACH=True)
    def until(f,end):
        while end>f.now:
            progress(f,min(200,end-f.now))
            f.check("MAIN_REQ MR_OK","JOIN_REQ PRE_REQ PWM_DRV EN_PWM LOAD_DRIVE")
            assert f["K_OUT_REQ"]==f.pilot
    for key,pilot in ((True,False),(False,True),(False,False),(True,True)):
        f=trial(pilot,key).local_pickup(True)
        f.check("MAIN_READY TEST_STROKE TEST_SAFE","NORMAL_PERMIT TEST_REQ")
        f.step(TEST_FIRE=True)
        f.check("FIRED TEST_CAPTURE TEST_REQ","JOIN_REQ PRE_REQ EN_PWM PULSE_DONE")
        until(f,timer.us-1)
        f.check("TEST_REQ MAIN_REQ","PULSE_DONE")
        until(f,timer.us+1)
        f.check("MAIN_READY PULSE_DONE","TEST_REQ NORMAL_PERMIT TEST_WINDOW")
        # Physical expiry keeps K402 and pilot K501 closed. Even a request
        # during recovery cannot start the inverter or either ramp.
        deepcopy(f).step(PWM_REQ=True,PWM_GATE=True,LOAD_REQUEST=True,JOIN_CMD=True,PRE_CMD=True).check(
            "MAIN_READY","LOAD_DRIVE EN_PWM PRE_REQ JOIN_REQ TEST_REQ")
        deepcopy(f).step(TEST_FIRE=False).step(TEST_FIRE=True).check(low="TEST_REQ TEST_WINDOW")
        f.step(TEST_FIRE=False,TEST_MODE=False).check("NORMAL_PERMIT","TEST_REQ")
        f.finish().step(PWM_REQ=True).step(PWM_GATE=True).step(CMD_PWM=True)
        f.check("MAIN_REQ K_OUT_REQ EN_PWM CMD_DIG","TEST_REQ PRE_REQ JOIN_REQ")
        count+=1

    for key in ("TEST_FIRE","TEST_MODE"):
        trial().early().step(**{key:True}).step(AUX_ARM=True).check(low=off)
        count+=1
    for pilot in (True,False):
        base=trial(pilot).local_pickup(True)
        if not pilot:
            deepcopy(base).step(JOIN_CMD=True,OUT_MATCH=True,K_OUT_CMD=True).check(low="JOIN_REQ K_OUT_REQ")
        bad_high="PRE_CMD JOIN_CMD PWM_GATE PWM_REQ LOAD_REQUEST FAST_TRIP BR_PEAK MAIN_PEAK INPUT_LOSS BR_REVERSE MAIN_REVERSE"
        bad_low="TEST_MODE LV_MATCH MAIN_VERIFIED COMP_OK RET_OK SEQUENCE_OK NRST EXT_OK RAILS_OK CK_DONE CMD_OK LEG_OK"
        if pilot:
            bad_low+=" OUT_MATCH OUT_VERIFIED K_OUT_CMD PILOT_OK"
        else:
            bad_low+=" MEMBER_OK"
        for name in (bad_low+" "+bad_high).split():
            bad=name in bad_high.split()
            for started in (False,True):
                f=deepcopy(base)
                if started:
                    f.step(TEST_FIRE=True).check("TEST_REQ")
                f.step(**{name:bad}).step(TEST_FIRE=True)
                f.check(low="TEST_REQ JOIN_REQ PRE_REQ PWM_DRV LOAD_DRIVE")
                f.step(**{name:not bad}).step(TEST_FIRE=False).step(TEST_FIRE=True)
                f.check(low="PULSE_DONE TEST_REQ NORMAL_PERMIT")
                count+=1
        f=deepcopy(base).step(TEST_FIRE=True)
        f.stuck_en=True
        f.step().check("EN_PWM","TEST_REQ")
        f.stuck_en=False
        f.step().check(low="TEST_REQ")
        f=deepcopy(base).step(TEST_FIRE=True)
        f.step(TEST_FIRE=False).step(TEST_FIRE=True).check(low="TEST_REQ")
        until(f,timer.us+1)
        f.step(TEST_FIRE=False,TEST_MODE=False).check(low="TEST_REQ NORMAL_PERMIT PULSE_DONE")
        count+=2
    print(f"{count} enrollment cases passed on native logic")
