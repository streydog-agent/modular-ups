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
    # All retained field logic is included. R31319 is modeled separately.
    gates,ff,stops=[],[],[]
    def comb(kind,*nums):
        a=[pins[i] for i in nums]
        if a[-1]!=X:
            gates.append((kind,tuple(a[:-1]),a[-1]))
    for r,pins in board.wires.items():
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
        elif r in ("R1801","R1962"):
            comb("and",1,2)
    gates.append(("nor",tuple(stops),"STOP_N"))
    assert all(pre==V for _,_,_,pre,_,_ in ff)
    assert len(stops)==6 and len(ff)==3
    assert len({out for _,_,out in gates})==len(gates)
    return gates,ff


class Trial:
    """Boolean settled-state model. Integrated timers only. Analog and controller results are stimuli."""
    def __init__(self,board,leader,*,bridge,field=True,proof=True,pilot=False,run=False):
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
        signals="""NRST CK_PROGRAM_N CK_DONE CK_INIT_N RAILS_OK LEG_OK
                   FAULT_N PORT_LOCKED EXT_OK CHECK_SEAT P_WINDOW_OK N_WINDOW_OK
                   AUX_HOLD COMP_OK SEQUENCE_OK"""
        self.step(**dict.fromkeys(signals.split(),True),
                  LEADER_CMD=self.leader, PILOT_OK=self.pilot, MEMBER_OK=not self.pilot)
        self.check(low="LIVE MR_OK TEST_REQ PRE_REQ JOIN_REQ KEY_HW")
        self.step(BR_CLEAR=True,FPGA_SAFE_KICK=True)
        self.step(AUX_ARM=True)
        self.step(BR_CLEAR=False,FPGA_SAFE_KICK=False)
        return self

    def pair(self):
        self.early()
        self.check("ARMED LIVE MR_OK","UVLO_D PRE_REQ JOIN_REQ MAIN_REQ K_OUT_REQ")
        assert self["KEY_HW"]==self.leader
        self.step(BIAS_OK=True,LINK_OK=True,INTERLOCK_OK=self.leader,
                  ENROLLED=True,DE_REQ=self.leader)
        self.check("CHAIN_HW","TIMING_OK")
        assert self["CLK_DE"]==self.leader
        self.step(UVLO_CMD=True).check("UVLO_D","PERMIT")
        self.step(NFAULT_D=True,CK_WD_OK=True).check("TIMING_OK","PERMIT")
        self.step(CMD_OK=True)
        self.check("PERMIT","PWM_DRV TEST_REQ")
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

    def finish(self):
        if not self.pilot:
            self.step(JOIN_CMD=True).check("JOIN_REQ","K_OUT_REQ")
            self.step(K_OUT_CMD=True).check(low="K_OUT_REQ")
            self.step(OUT_MATCH=True).check("K_OUT_REQ JOIN_REQ","RUN_RAW")
            self.step(OUT_VERIFIED=True).check("BOTH_READY JOIN_REQ","RUN_RAW")
            self.step(JOIN_CMD=False)
        self.check("BOTH_READY RUN_RAW","PRE_REQ JOIN_REQ PWM_DRV EN_PWM CMD_DIG TEST_REQ")
        return self

    def ready(self):
        self.local_pickup().finish().step(PWM_REQ=True).step(PWM_GATE=True)
        assert self["PWM_DRV"]==self["FIRST_OK"]
        assert self["EN_PWM"]==(self.bridge and self["FIRST_OK"])
        return self


off="LIVE MR_OK KEY_HW CLK_DE UVLO_D LOAD_DRIVE PERMIT " \
    "PRE_REQ MAIN_REQ JOIN_REQ K_OUT_REQ PWM_DRV EN_PWM CMD_DIG TEST_REQ"

# For these tests, only isolated Boolean fixtures override absent links and
# grant stimuli. No path to change the actual schematic population exists.
withdraw="""NRST CK_PROGRAM_N CK_DONE CK_INIT_N RAILS_OK LEG_OK COMP_OK
            FAULT_N PORT_LOCKED EXT_OK CHECK_SEAT P_WINDOW_OK N_WINDOW_OK
            AUX_HOLD SEQUENCE_OK CLK_RST_N""".split()
trip="MAIN_PEAK BR_PEAK BR_REVERSE MAIN_REVERSE FAST_TRIP INPUT_LOSS".split()


def exercise(board):
    assert {t.ref for t in timers(board)}=={"U1859","U1961"}
    def station(**opts):
        return Trial(board,key,pilot=pilot,**dict({"bridge":True,"run":True},**opts))
    count=0
    for key in (False,True):
        for pilot in (False,True):
            f=station(proof=False).early()
            f.check(low=off)
            f=station(bridge=False).ready().step(CMD_PWM=True)
            f.check("PWM_DRV","EN_PWM CMD_DIG")
            f=station(run=False).ready().step(LOAD_REQUEST=True)
            f.check("RUN_RAW","LOAD_DRIVE PWM_DRV EN_PWM")
            f=station().ready().step(CMD_PWM=True,LOAD_REQUEST=True)
            f.check("CMD_DIG LIVE")
            assert f["LOAD_DRIVE"]==key
            count+=4
            for net in withdraw+trip+["AUX_ARM"]:
                bad=deepcopy(f)
                bad.step(**{net:net in trip}).check(low=off)
                # Restoring the fault alone must never clock the arm latch.
                bad.step(**{net:net not in trip}).check(low=off)
                count+=1
            for net in ("BIAS_OK","CK_WD_OK","LINK_OK","NFAULT_D","ENROLLED","CMD_OK"):
                deepcopy(f).step(**{net:False}).check(low="PERMIT PWM_DRV EN_PWM CMD_DIG LOAD_DRIVE MAIN_REQ K_OUT_REQ")
                count+=1
            if key:
                for net in ("K1_NO5","K2_NO5","INTERLOCK_OK"):
                    deepcopy(f).step(**{net:False}).check(low="LOAD_DRIVE")
                    count+=1
            f.step(FPGA_SAFE_KICK=True)
            f.step(255).check("LIVE")
            f.step(1).check(low=off)
            f=station().pair().step(PRE_CMD=True,JOIN_CMD=True)
            f.check(low="PRE_REQ JOIN_REQ")
            f=station().pair().step(PRE_CMD=True,PWM_GATE=True)
            f.check(low="PRE_REQ PWM_DRV")
            count+=3
    print(f"{count} hardware inhibition and loss cases passed on native gates")


def pulse_trials(board):
    window=next(t for t in timers(board) if t.ref=="U1961")
    assert window.once and window.trigger=="FIRED"
    assert abs(window.us-100925.44)<.01
    count=0
    for pilot in (False,True):
        for key in (False,True):
            f=Trial(board,key,bridge=True,pilot=pilot,run=True).local_pickup(True)
            f.check("MAIN_READY TEST_SAFE","TEST_REQ TEST_WINDOW")
            f.step(TEST_FIRE=True).check("FIRED TEST_CAPTURE TEST_REQ","JOIN_REQ PRE_REQ PWM_DRV LOAD_DRIVE")
            assert f["K_OUT_REQ"]==pilot
            for net in withdraw+trip+"PRE_CMD JOIN_CMD PWM_GATE PWM_REQ CMD_PWM LOAD_REQUEST CK_WD_OK NFAULT_D TEST_MODE CMD_OK LV_MATCH MAIN_VERIFIED".split():
                bad=deepcopy(f)
                bad.step(**{net:not f[net]}).check(low="TEST_REQ")
                bad.step(**{net:f[net]}).check(low="TEST_REQ")
                count+=1
            # Keep progress alive during a long pulse. Never replace a missing
            # clock edge with a constant power-good signal.
            def until(stop):
                while f.now<stop:
                    f.step(min(stop-f.now,200),FPGA_SAFE_KICK=True)
                    f.step(FPGA_SAFE_KICK=False)
            until(window.us-1)
            f.check("TEST_REQ")
            until(window.us)
            f.check("FIRED TEST_CAPTURE","TEST_REQ TEST_WINDOW")
            f.step(TEST_FIRE=False).step(TEST_FIRE=True).check(low="TEST_REQ TEST_WINDOW")
            f.step(TEST_FIRE=False,TEST_MODE=False).finish()
            count+=4
    print(f"{count} enrollment, test exclusion and interrupted-pulse cases passed on native gates")
