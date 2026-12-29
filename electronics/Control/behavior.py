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
        if not include_field and board.sheets[r] in ("ClipP","ClipN","Limit","Consent","Challenge","TestWinding","TestExport","Reference","Return","Source"):
            # One spare inverter on the field challenge package also guards cold load idle.
            if r=="U31713":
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
        elif r in ("R1801","R1405"):
            comb("and",1,2)
    gates.append(("nor",tuple(stops),"STOP_N"))
    assert all(pre==V for _,_,_,pre,_,_ in ff)
    assert len(stops)==6 and len(ff)==(37 if include_field else 13)
    assert len({out for _,_,out in gates})==len(gates)
    return gates,ff


class Trial:
    """Boolean settled-state model. Integrated timers only. Analog and controller results are stimuli."""
    def __init__(self,board,leader,*,bridge,field=False,proof=False):
        self.gates,self.ff=parse_logic(board,include_field=field)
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
                level=self.bridge and n[self.controls[1]]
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
                   FAULT_N PORT_LOCKED PROOF_OK RET_OK EXT_OK SAFE_OFF BR_CLEAR
                   FRONT_OPEN MAIN_OPEN PRE_OPEN BANK_OPEN K_OUT_OPEN ISO_POST_OK
                   SEQUENCE_OK WD_KICK FPGA_SAFE_KICK PROBE_NOK FDCAN_TX"""
        self.step(**dict.fromkeys(signals.split(),True))
        self.check("PROGRESS_OK FAN_ALIVE POST_VALID EARLY_HW", "LOCAL_PERMIT CLR_OK ARMED")
        self.step(COMP_OK=True)
        return self

    def cold(self):
        self.early().step(AUX_ARM=True)
        self.check("FRESH_D LOCAL_PERMIT CLR_OK EDGE_KEEP","ARMED MR_OK PWM_DRV UVLO_D PERMIT")
        self.step(WAKE_PROVED=True)
        self.check("ARMED LIVE MR_OK LOCAL_PERMIT", "PERMIT PWM_DRV FRESH_D LOAD_DRIVE")
        self.step(BIAS_OK=True,BR_CLEAR=False,LINK_OK=True,SAFE_OFF=False)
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
        self.check("PERMIT COMMAND_GOOD","FRONT_REQ PRE_REQ MAIN_REQ BANK_PRE_REQ K_OUT_REQ LOAD_DRIVE")
        return self

    def contact(self,pilot,*,failed=None):
        self.pair().step(FRONT_CMD=True)
        self.check("FRONT_REQ","FRONT_GO")
        self.step(FRONT_OPEN=False,FRONT_OK=True,FRONT_FB=True,PRE_CMD=True)
        self.check("FRONT_GO PRE_REQ","MAIN_REQ")
        self.step(PRE_OPEN=False,PRE_FB=True,LOCAL_PRE_OK=True)
        if failed in ("PRE_FB","LOCAL_PRE_OK","MAIN_OPEN"):
            self.step(**{failed:False})
            self.step(MAIN_CMD=True)
            self.check(low="MAIN_REQ ALLOW_A ALLOW_B K_OUT_REQ")
            self.step(**{failed:True})
            self.check(low="MAIN_REQ ALLOW_A ALLOW_B K_OUT_REQ")
            return self
        self.step(MAIN_CMD=True)
        self.check("MAIN_REQ","ALLOW_A ALLOW_B")
        self.step(MAIN_FB=True,MAIN_OPEN=False,LOCAL_PRE_OK=False,PRE_CMD=False)
        self.step(PRE_FB=False,PRE_OPEN=True,ALLOW_A_CMD=True,ALLOW_B_CMD=True)
        self.check("MAIN_REQ ALLOW_A ALLOW_B","PRE_REQ K_OUT_REQ")
        self.step(PILOT_OK=pilot,D504_OK=not pilot,BANK_PRE_CMD=pilot)
        assert self["BANK_PRE_REQ"]==pilot
        if pilot:
            self.step(BANK_FB=True,BANK_OPEN=False)
        self.step(BANK_PRE_OK=True,GAP_B_OK=True)
        if failed:
            self.step(**{failed:False}).step(K_OUT_CMD=True)
            self.check(low="K_OUT_REQ EXPORT_MADE")
            self.step(**{failed:True})
            self.check(low="K_OUT_REQ EXPORT_MADE")
            return self
        self.step(K_OUT_CMD=True)
        self.check("K_OUT_REQ","EXPORT_MADE")
        self.step(K_OUT_OPEN=False,K_OUT_FB=True,BANK_PRE_OK=False,GAP_B_OK=False)
        self.step(BANK_PRE_CMD=False,BANK_OPEN=True,BANK_FB=False)
        self.check("EXPORT_MADE","PWM_DRV EN_PWM CMD_DIG")
        return self

    def ready(self,pilot=False):
        self.contact(pilot)
        self.step(FIRST_OK=True,PWM_REQ=True)
        self.step(PWM_GATE=True)
        self.check("PWM_DRV PRIOR_LOW PERMIT","CMD_DIG")
        assert self["EN_PWM"]==self.bridge
        return self


off="LOCAL_PERMIT ARMED LIVE MR_OK KEY_HW CLK_DE UVLO_D LOAD_DRIVE PERMIT " \
    "PRE_REQ MAIN_REQ FRONT_REQ K_OUT_REQ BANK_PRE_REQ ALLOW_A ALLOW_B PWM_DRV EN_PWM CMD_DIG"


def exercise(board):
    count=0
    dry=lambda key=True,link=True: Trial(board,key,bridge=link)
    for key,pilot in [(True,False),(False,False),(False,True)]:
        trial=dry(key).ready(pilot)
        trial.step(CMD_PWM=True)
        trial.check("CMD_DIG EN_PWM PWM_DRV")
        trial.step(CMD_PWM=False)
        trial.check("EN_PWM","CMD_DIG")
        count+=1
    # A placed circuit has further physical cuts. For this test only the native JP602
    # remains open and every other successful observation is an explicit forcing input.
    s=dry(True,False).ready()
    s.step(CMD_PWM=True)
    s.check(low=off)
    count+=1
    for attr in ("WAKE_PROVED","CMD_PWM","PWM_GATE","LOAD_REQUEST"):
        s=dry().early().step(**{attr:True})
        s.step(AUX_ARM=True).step(WAKE_PROVED=True)
        s.check(low=off)
        count+=1
    for attr in ("RET_OK","SAFE_OFF","MAIN_OPEN","BANK_OPEN","K_OUT_OPEN","FRONT_OPEN","PRE_OPEN","BR_CLEAR"):
        s=dry().early().step(**{attr:False}).step(AUX_ARM=True).step(WAKE_PROVED=True)
        s.check(low=off)
        count+=1
    active=dry().ready().step(CMD_PWM=True,LOAD_REQUEST=True,DE_REQ=True)
    active.check("LOAD_DRIVE CLK_DE CMD_DIG")
    adverse="""COMP_OK RAILS_OK BIAS_OK LEG_OK FAULT_N PORT_LOCKED FLOW_OK PROOF_OK EXT_OK RET_OK
               CK_DONE CK_INIT_N CK_PROGRAM_N CLK_RST_N NRST SEQUENCE_OK AUX_ARM WAKE_PROVED
               ISO_POST_OK LINK_OK CMD_OK NFAULT_D CLK_OK CLOCK_ARM RX_VALID ENROLLED K1_NO5 K2_NO5
               POWER_OK INTERLOCK_OK""".split()
    trips="FAST_TRIP BR_REVERSE BR_PEAK BR_HOT MAIN_REVERSE INPUT_LOSS".split()
    for signal in adverse+trips:
        f=deepcopy(active)
        f.step(**{signal:signal in trips})
        f.check(low=off)
        f.step(**{signal:signal not in trips})
        f.check(low=off)
        f.step(WAKE_PROVED=False).step(WAKE_PROVED=True)
        f.check(low=off)
        count+=1
    # No comparator state is credited with 5 V missing. U704 runs on 3V3.
    # Exercise both false-high and low, in operation and before cold capture.
    for code in (True,False):
        f=deepcopy(active).step(V5_LOCAL=False,RAILS_OK=False,INTERLOCK_OK=code)
        f.check("BIAS_OK",off)
        f.step(V5_LOCAL=True,RAILS_OK=True,INTERLOCK_OK=True).check(low=off)
        f=dry().early().step(V5_LOCAL=False,RAILS_OK=False,INTERLOCK_OK=code)
        f.step(AUX_ARM=True).step(WAKE_PROVED=True).check(low=off)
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
    for sig in ("MAIN_FB","FRONT_FB","K_OUT_FB","FRONT_OK","FIRST_OK","PWM_REQ"):
        f=deepcopy(active).step(**{sig:False})
        f.check(low="PWM_DRV CMD_DIG EN_PWM")
        count+=1
    # Combined withdrawal. Restore every wire with PA8 held and try the two
    # configuration-sensitive outputs. No second stroke may appear.
    f=deepcopy(active).step(V5_LOCAL=False,RAILS_OK=False,CK_DONE=False,RET_OK=False,
                            BANK_PRE_CMD=True,ALLOW_A_CMD=True)
    f.check("BIAS_OK CMD_PWM",off)
    f.step(V5_LOCAL=True,RAILS_OK=True,CK_DONE=True,RET_OK=True)
    f.check("CMD_PWM",off)
    count+=1
    # Test a physical low POST independently of the assumed firmware veto.
    f=dry().early().step(ISO_POST_OK=False).step(AUX_ARM=True).step(WAKE_PROVED=True)
    f.check(low=off)
    count+=1
    for pilot,missing in ((True,"PRE_FB"),(True,"LOCAL_PRE_OK"),(True,"MAIN_OPEN"),
                          (True,"BANK_FB"),(False,"D504_OK"),(False,"BANK_OPEN"),
                          (True,"BANK_PRE_OK"),(False,"GAP_B_OK"),(False,"K_OUT_OPEN")):
        dry().contact(pilot,failed=missing)
        count+=1
    s=dry().phase()
    s.step(CMD_PWM=True)
    s.check(low=off)
    s.step(CMD_PWM=False)
    s.check(low=off)
    f=dry().pair()
    f.step(FRONT_CMD=True,FRONT_OPEN=False,FRONT_OK=True,FRONT_FB=True,PRE_CMD=True,BANK_PRE_CMD=True)
    f.check(low="PRE_REQ BANK_PRE_REQ MAIN_REQ")
    f.step(PRE_CMD=False,BANK_PRE_CMD=False,MAIN_CMD=True,ALLOW_A_CMD=True,ALLOW_B_CMD=True)
    f.check(low="MAIN_REQ K_OUT_REQ ALLOW_A ALLOW_B")
    count+=2
    # A request cannot energize either pole on a follower, before K501 or
    # without local authority. Local trips still remove export on every role.
    f=dry(False).ready().step(LOAD_REQUEST=True,INTERLOCK_OK=True)
    f.check("PERMIT EXPORT_MADE","KEY_HW LOAD_DRIVE")
    for loss in ("CMD_OK","COMP_OK","CLOCK_ARM","ENROLLED"):
        deepcopy(f).step(**{loss:False}).check(low=off)
        count+=1
    dry().pair().step(LOAD_REQUEST=True).check("KEY_HW PERMIT","LOAD_DRIVE")
    deepcopy(active).step(K_OUT_FB=False).check(low="LOAD_DRIVE")
    deepcopy(active).step(LOAD_REQUEST=False).check("PERMIT EXPORT_MADE","LOAD_DRIVE")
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
