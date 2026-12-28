"""Replay the KiCad pin graph. Analog witnesses are external events, never fabricated by the CPU."""
from collections import defaultdict
from copy import deepcopy
from dataclasses import dataclass
from itertools import product
from circuit import G,V,S,X
from schedule import csvfile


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
    mode:str
    last:bool=False
    end:float=0


def timers(b):
    result=[]
    for ref,x in sorted(b.models.items()):
        pins=b.wires[ref]
        if x.startswith("LTC6993IS6-"):
            a,u,l=[f"R{ref[1:]}{i}" for i in range(3)]
            assert b.wires[a]=={"1":pins["3"],"2":G} and pins["2"]==G and pins["5"]==V
            r=ohms(b.values[a])
            code=0
            if pins["4"]!=G:
                assert b.wires[u]=={"1":V,"2":pins["4"]} and b.wires[l]=={"1":pins["4"],"2":G}
                hi,lo=[ohms(b.values[i]) for i in (u,l)]
                code=int(16*lo/(lo+hi))
                for top,btm in ((hi*.99,lo*1.01),(hi*1.01,lo*.99)):
                    assert abs(16*btm/(btm+top)-code-.5)<.35
                assert 0<code<8
            assert 50e3<=r<=1e6
            mode="single" if "-1#" in x else "retrigger"
            result.append(Timer(ref,pins["1"],pins["6"],r/50000*8**code,mode))
        elif x=="TPS3808G33DBVR":
            assert (pins["2"],pins["5"],pins["6"])==(G,V,V)
            ct=pins["4"]
            if ct==X:
                us=20000
            elif ct=="RST_CT":
                assert b["C2553.1"]==ct and b.values["C2553"].startswith("10n ")
                us=500+10e6/175
            else:
                r,=[a.split(".")[0] for a in b.points(ct) if a.startswith("R")]
                assert b[r+".1"]==V and ohms(b.values[r])==100000
                us=300000
            result.append(Timer(ref,pins["3"],pins["1"],us,"dwell"))
    return result


def logic(board):
    gates,ff=[],[]
    for r,x in sorted(board.models.items()):
        pins=board.wires[r]
        def comb(kind,*nums):
            paths=tuple(pins[str(i)] for i in nums)
            if paths[-1]!=X:
                gates.append((kind,paths[:-1],paths[-1]))
        def edge(*nums):
            ff.append(tuple(pins[str(i)] for i in nums))
        if x=="SN74HCS11PWR":
            for group in ((1,2,13,12),(3,4,5,6),(9,10,11,8)):
                comb("and",*group)
        elif x=="SN74HCS30PWR":
            comb("nand",1,2,3,4,5,6,11,12,8)
        elif x in ("SN74LVC08APWR","SN74LVC32APWR","SN74LVC00APWR"):
            for group in ((1,2,3),(4,5,6),(9,10,8),(12,13,11)):
                comb("nand" if "00" in x else "or" if "32" in x else "and",*group)
        elif x=="SN74LVC14APWR":
            for group in ((1,2),(3,4),(5,6),(9,8),(11,10),(13,12)):
                comb("not",*group)
        elif x=="SN74LVC1G11DCKR":
            comb("and",1,3,6,4)
        elif x=="SN74LVC1G17DCKR":
            comb("and",2,4)
        elif x=="SN74LVC2G14DCKR":
            comb("not",1,6)
            comb("not",3,4)
        elif x=="SN74LVC1G02DCKR":
            comb("nor",1,2,4)
        elif x=="SN74LVC1G14DCKR":
            comb("not",2,4)
        elif x in ("SN74LVC1G08DCKR","SN74LVC1G32DCKR"):
            comb("or" if "32" in x else "and",1,2,4)
        elif x=="SN74LVC74APWR":
            edge(1,2,3,4,5,6)
            edge(13,12,11,10,9,8)
        elif x=="SN74LVC1G74DCUR":
            edge(6,2,1,7,5,3)
        elif x.startswith("SN74"):
            raise AssertionError(x)
        elif board.assembly[r]=="DNP" and r.startswith("R90"):
            comb("link",1,2)
    assert all(pre==V for _,_,_,pre,_,_ in ff)
    assert len({out for _,_,out in gates})==len(gates)
    return gates,ff


OUTPUTS="END_A END_B ARMED_A ARMED_B LOAD_REQ DC_DEMAND NEG_GO POS_GO FEED_GO A_EN B_EN PRE_GO MAIN_GO DC_READY OFF_ONLY ON_ONLY ON_LIVE"
DANGER="A_EN B_EN NEG_GO POS_GO FEED_GO PRE_GO MAIN_GO DC_DEMAND DC_READY ON_LIVE"
WITNESSES="""B0_PG B1_PG LOCAL_OK REF_OK V_OK I_OK FUSES_OK BANK_RANGE FAN_GUARD FLOW_OK HOT_OK STOP_N_W
SEAT_OK_W LOCK_OK_W PROFILE_OK KEY_RAW GAP_DIAG COILS_OK Y_OFF POS_OPEN FEED_OPEN C_LOW N_ISOLATED PIN_DEAD
PULSE_A PULSE_B BLEED_DARK RESIDUAL_OK"""


class Trial:
    """Event-boundary logic with exact edge capture and nominal external timer equations.

    Slow steps preserve only already-observed recurring witnesses. The time
    between steps is assumed continuously valid for those streams. A stopped
    stream is given one full final timer interval before the trial expires it.
    """
    def __init__(self,b,*,future=True):
        self.gates,self.ff=logic(b)
        self.nodes={net for w in b.wires.values() for net in w.values()}
        self.timers=timers(b)
        self.now=0
        self.n=defaultdict(bool)
        self.last=[False]*len(self.ff)
        self.q=[False]*len(self.ff)
        self.stream=set()
        self.future=future
        self.permit="waiting"
        self.driven={out for _,_,out in self.gates}|{t.output for t in self.timers}
        self.driven|={i for block in self.ff for i in block[-2:]}
        self.trace=[]
        self.n.update({x:True for x in WITNESSES.split()})
        assert not (set(self.n)&self.driven) and set(self.n)<=self.nodes
        self.n[V]=self.n[S]=True
        self.step()

    def check(self,high="",low=""):
        assert set(high.split()+low.split())<=self.nodes,(high,low)
        wrong={k:v for s,v in ((high,True),(low,False)) for k in s.split() if self.n[k]!=v}
        assert not wrong,(self.now,wrong,[x for x in self.trace[-2:]])

    def record(self,label):
        self.trace.append([f"{self.now/1000:.3f}",label,*[int(self.n[k]) for k in OUTPUTS.split()]])

    def renew(self,*outputs):
        for out in outputs:
            t,=[t for t in self.timers if t.output==out]
            assert t.mode=="retrigger" and self.n[out],out
            self.stream.add(out)

    def step(self,dt=0,**events):
        assert dt>=0 and not set(events)&self.driven and set(events)<=self.nodes,events
        self.now+=dt
        n=self.n
        n.update(events)
        for _ in range(32):
            for t in self.timers:
                if t.output in self.stream:
                    t.end=self.now+t.us
                if t.mode=="dwell":
                    n[t.output]=t.last and self.now>=t.end
                    if t.output=="NRST" and n["RESET_REQ"]:
                        n[t.output]=False
                else:
                    n[t.output]=self.now<t.end
            for i,(_,_,_,_,q,qb) in enumerate(self.ff):
                if q!=X:
                    n[q]=self.q[i]
                if qb!=X:
                    n[qb]=not self.q[i]
            for _ in range(32):
                change=False
                for kind,inputs,out in self.gates:
                    if kind=="not":
                        level=not n[inputs[0]]
                    elif kind=="and":
                        level=all(n[k] for k in inputs)
                    elif kind=="nand":
                        level=not all(n[k] for k in inputs)
                    elif kind=="or":
                        level=any(n[k] for k in inputs)
                    elif kind=="nor":
                        level=not any(n[k] for k in inputs)
                    else:
                        level=self.future and n[inputs[0]]
                    if n[out]!=level:
                        n[out]=level
                        change=True
                if n["RESET_REQ"] and n["NRST"]:
                    n["NRST"]=False
                    change=True
                if not change:
                    break
            else:
                raise AssertionError("combinational cycle")
            change=False
            for t in self.timers:
                trigger=n[t.trigger]
                if t.mode=="dwell" and trigger!=t.last:
                    t.end=self.now+t.us if trigger else 0
                    change=True
                elif trigger and not t.last and (t.mode=="retrigger" or self.now>=t.end):
                    t.end=self.now+t.us
                    change=True
                t.last=trigger
            for i,(clr,d,clk,_,_,_) in enumerate(self.ff):
                q=False if not n[clr] else n[d] if n[clk] and not self.last[i] else self.q[i]
                if self.q[i]!=q:
                    self.q[i]=q
                    change=True
                self.last[i]=n[clk]
            if not change:
                return
        raise AssertionError("state cycle")

    def cold(self):
        self.step(20000)
        self.step(40000)
        self.check("POR_A POR_B NRST WAS_LOW_A WAS_LOW_B",DANGER)
        self.step(241000)
        self.check("OFF_ONLY COLD_OK",DANGER)
        self.record("Manual OFF and passive state only")
        self.step(100,TACH_IN=True)
        self.step(2,TACH_IN=False)
        self.renew("RECENT_RPM")
        self.pair()
        self.renew("RECENT_A","RECENT_B")
        self.step(10,WATCH_A=True,WATCH_B=True)
        self.step(2,WATCH_A=False,WATCH_B=False)
        self.renew("PROGRESS_A","PROGRESS_B")
        self.record("Raw RUN edges and assumed valid execution")

    def pair(self,width=10,second=12,gap=20):
        self.step(1,PULSE_A=False)
        self.step(width,PULSE_A=True)
        self.step(gap,PULSE_B=False)
        self.step(second,PULSE_B=True)
        self.step(3)

    def end(self):
        self.check("COLD_OK HEALTH_OK LINE_OK DOCK_OK CLEAR_A CLEAR_B ENTRY_A ENTRY_B",DANGER)
        self.step(20,END_REQ=True)
        self.check("END_A END_B",DANGER)
        self.record("One powered receipt before epoch 1988")

    def attend(self):
        self.step(100000,START_REQ_KEY=True)
        self.check("ARMED_A ARMED_B",DANGER)
        self.step(20000,START_REQ_KEY=False)
        self.record("START arms local path only. Wait for S03")

    def offer(self,byte24,*,current=True,exchanged=True,telemetry=True,timing=True):
        """Host-only receiver for one evaluated epoch. No CAN parsing or target firmware.

        Caller provides S03 session, roster and epoch validation, complete exchange
        including commit, fresh measurements and ordered RUN. Absence or timeout
        must be presented as an explicit failed epoch. Long event steps in replay
        assume continuous renewal in the same way as recurring timer witnesses.
        """
        qualified=(byte24==0x83 and current and exchanged and telemetry and timing)
        local=all(self.n[k] for k in ("ARMED_A","ARMED_B","HEALTH_OK","DOCK_OK","LINE_OK","V_OK"))
        if self.permit=="waiting":
            # The unloaded window is an entry test only. Charging removes COLD_OK.
            if local and qualified and self.n["COLD_OK"] and self.n["OFF_ONLY"]:
                self.permit="active"
        elif self.permit=="active" and not (qualified and local):
            self.permit="lost"
        self.step(1,LOAD_REQ=self.permit=="active")
        if self.permit=="lost":
            self.stream.difference_update(("PROGRESS_A","PROGRESS_B"))
        return self.n["DC_DEMAND"]

    def start(self):
        self.attend()
        assert not self.offer(0x03)
        self.check("ARMED_A ARMED_B","LOAD_REQ "+DANGER)
        self.step(1500)
        assert self.offer(0x83)
        self.check("DC_DEMAND NEG_GO","PRE_GO MAIN_GO DC_READY")
        self.record("Fresh S03 permission. Negative command only")

    def poles(self):
        self.check("NEG_GO N_INSERT_1 N_INSERT_2","POS_GO")
        self.step(20000,N_ISOLATED=False,N_CLOSED=True)
        self.step(21000)
        self.check("NEG_TESTED","POS_GO N_INSERT_1 N_INSERT_2")
        self.step(2000,N_ISOLATED=True,N_CLOSED=False)
        self.check("POS_GO","FEED_GO")
        self.step(20000,POS_OPEN=False,POS_HIGH=True)
        self.check("PRE_PROBE","FEED_GO")
        self.step(1000,C_ABOVE=True,C_LOW=False)
        self.step(21000)
        self.check("C_TESTED","PRE_PROBE")
        self.step(5000,C_ABOVE=False,C_LOW=True)
        self.check("GAPS_VALID","PAIR_PROOF")
        self.record("Probe withdrawn and decayed")
        self.step(500,FEED_REQ=True)
        self.check("GAPS_HELD FEED_GO","Q_ARM_A")
        self.step(40000,FEED_WINDOW=True,FEED_OPEN=False)
        self.check("FEED_OK A_EN B_EN","PRE_GO")
        self.step(2500,PAIR_PROOF=True,C_LOW=False,C_ABOVE=True)
        self.check("PRE_D","PRE_GO")
        self.record("Both electronic barriers energized")

    def charge(self):
        self.step(1000,PRE_REQ=True)
        self.check("PRE_GO DRAIN_OFF_A DRAIN_OFF_B","MAIN_GO")
        self.record("Temporary resistance only")
        self.step(20000,PIN_DEAD=False,RESIDUAL_OK=False)
        self.step(1600000,PIN_LIVE=True)
        self.check("SENSE_A SENSE_B","MAIN_GO")
        self.step(1200000,MATCH_A=True,MATCH_B=True,RESIDUAL_OK=True)
        self.check("DWELL_A DWELL_B","TRANSFER_D")
        self.step(301000)
        self.check("TRANSFER_D","MAIN_GO")
        self.record("Two residual dwells")

    def transfer(self):
        self.step(1000,MAIN_REQ=True)
        self.check("MAIN_GO PRE_GO","DC_READY")
        self.step(40000,MATCH_A=False,MATCH_B=False)
        self.step(1000,PRE_REQ=False)
        self.check("MAIN_GO DRAIN_OFF_B","PRE_GO DRAIN_OFF_A")
        self.step(20000,BLEED_DARK=False)
        self.step(301000)
        self.check("BYPASS_OK DC_READY DRAIN_OFF_A DRAIN_OFF_B OFF_ONLY","ON_LIVE")
        self.step(2000,BLEED_DARK=True)
        self.record("Loaded bypass accepted, OEM switch off")

    def manual(self):
        self.check("DC_READY OFF_ONLY")
        self.step(1000000,Y_OFF=False)
        self.check("DC_READY NO_CONTACT","ON_LIVE")
        self.step(5000,Y_ON=True)
        self.check("END_A END_B DC_READY ON_LIVE","OFF_ONLY")
        self.record("Manual ON after a 5 ms break. No AC or load proof")


def switch_logic(b):
    """Clamp only the external boundaries for a static truth-table test."""
    def compare(inputs,outputs,oracle):
        inputs,outputs=inputs.split(),outputs.split()
        t=Trial(b)
        t.timers,t.ff=[],[]
        t.gates=[g for g in t.gates if g[2] in outputs]
        t.driven={g[2] for g in t.gates}
        assert t.driven==set(outputs)
        assert all(set(nodes)<=set(inputs+outputs) for _,nodes,_ in t.gates)
        for values in product((False,True),repeat=len(inputs)):
            t.step(**dict(zip(inputs,values)))
            assert tuple(t.n[k] for k in outputs)==oracle(*values),(outputs,values)

    def switch(off,on,ready):
        return (not off,not on,off,on,on and not off,off and not on,not (off or on),
                on and not off and ready,not (on and off),ready or (off and not on))
    compare("Y_OFF Y_ON DC_READY",
            "NOT_OFF NOT_ON OEM_OFF OEM_ON ON_ONLY OFF_ONLY NO_CONTACT ON_LIVE NO_OVERLAP CAN_MOVE",switch)
    compare("DC_ARM_A DC_ARM_B LOAD_REQ","DC_DEMAND",lambda a,b,r:(a and b and r,))
    compare("OFF_ONLY MATCHED BLEED_LIT","LOAD_TEST",lambda r,m,d:(m and d and r,))


def captures():
    """Host acceptance examples only. No embedded implementation or timing credit."""
    cases=[]
    for label,a,aw,b,bw,age,expected in [
            ("Nominal",960,10,990,12,1500,True),("Short A",960,6,990,12,1500,False),
            ("Long A",960,16,990,12,1500,False),("Short B",960,10,990,6,1500,False),
            ("Long B",960,10,990,16,1500,False),("Early B",960,10,974,12,1500,False),
            ("Late B",960,10,1010,12,1500,False),("Overlap",960,10,965,12,1500,False),
            ("Reversed",990,10,960,12,1500,False),("Stale",960,10,990,12,1601,False)]:
        accept=(abs(a-960)<=1 and abs(aw-10)<=.7 and abs(b-990)<=1 and abs(bw-12)<=.7
                and a+aw<b and b+bw<1013 and 0<=age<1600)
        assert accept==expected
        cases.append([label,a,aw,b,bw,age,"eligible" if accept else "withhold watches","HOLD"])
    return csvfile("Host_trial,A_start_us,A_width_us,B_start_us,B_width_us,Age_us,Proposed_action,Decision",cases)


def replay(b):
    switch_logic(b)
    scores=[]
    def outcome(case,stage,signal,response="Drop both commands",residual="Contact parting, arc and stored energy unknown"):
        scores.append([case,stage,signal,response,residual,"HOLD"])
    t=Trial(b,future=False)
    t.cold()
    t.step(10,END_REQ=True)
    t.step(1000,START_REQ_KEY=True)
    t.step(1000,LOAD_REQ=True)
    t.check("PROGRESS_A PROGRESS_B","EXEC_A EXEC_B END_A END_B ARMED_A ARMED_B "+DANGER)
    outcome("As built, external valid bias deliberately forced","start","R90086 R90100 R90087 R90101 R90001 R90006",
            "Actuator and FET enables stay low","Three additional open supply links normally prevent logic power")
    t=Trial(b)
    snapshots={}
    for step in "cold end start poles charge transfer manual".split():
        getattr(t,step)()
        snapshots[step]=deepcopy(t)
    outcome("Rising DC alone","cold","No DC start","No load request","No load or service permission")
    # Each adverse event starts from a separately captured history, including all timer states.
    for signal,label in [("Y_OFF","OEM switch not off"),("PROFILE_OK","Wrong coded appliance"),
                         ("KEY_RAW","Missing appliance tongue"),("N_ISOLATED","Negative pole welded"),
                         ("POS_OPEN","Positive pole welded"),("FEED_OPEN","Feed welded"),("PIN_DEAD","Prior charge")]:
        trial=deepcopy(snapshots["cold"])
        trial.step(**{signal:False})
        trial.step(10,END_REQ=True)
        trial.step(10,START_REQ_KEY=True)
        trial.step(10,LOAD_REQ=True)
        trial.check(low="END_A END_B "+DANGER)
        outcome(label,"cold",signal,"Reject powered S7","Miswiring and false proof still require challenge")
    for signal,label in [("START_REQ_KEY","Held start"),("Y_ON","Both switch witnesses active"),
                         ("MAIN_REQ","Early bypass"),("PRE_REQ","Early precharge"),("FEED_REQ","Early feed"),
                         ("LOAD_REQ","Early load"),("RST","Prior biased END_REQ")]:
        trial=deepcopy(snapshots["cold"])
        if signal=="RST":
            trial=Trial(b)
            trial.step(1,END_REQ=True)
            trial.step(21000)
            trial.step(40000)
            trial.check(low="WAS_LOW_A WAS_LOW_B "+DANGER)
        else:
            trial.step(**{signal:True})
            trial.step(10,END_REQ=True)
            trial.step(10,LOAD_REQ=True)
            trial.check(low="END_A END_B "+DANGER)
        outcome(label,"cold",signal,"No cold grant")
    trial=deepcopy(snapshots["start"])
    trial.step(600000,N_CLOSED=False)
    trial.check(low="END_A END_B "+DANGER)
    outcome("Negative or contact probe never settles","start","POLE_START expiry")
    trial=deepcopy(snapshots["start"])
    trial.step(20000,N_ISOLATED=False,N_CLOSED=True)
    trial.step(21000)
    trial.step(2000,N_ISOLATED=True,N_CLOSED=False)
    trial.step(20000,POS_OPEN=False,POS_HIGH=True)
    trial.check("PRE_PROBE")
    trial.step(50000,C_ABOVE=False,C_LOW=True)
    trial.step(100,FEED_REQ=True)
    trial.check(low="FEED_GO A_EN B_EN")
    trial.step(600000)
    trial.check(low="END_A END_B "+DANGER)
    outcome("K2402 or K2403 welded","start","Cold probe clamped by a drain","No FEED then timeout",
            "Assumes actual path, negative contact, at least one drain and adequate sensitivity")
    trial=deepcopy(snapshots["poles"])
    trial.step(1,PRE_REQ=True)
    trial.step(3800000)
    trial.check(low="END_A END_B "+DANGER)
    outcome("Late charge","poles","No match before timer")
    for key in "AB":
        trial=deepcopy(snapshots["charge"])
        trial.step(**{"MATCH_"+key:False})
        trial.step(1,MAIN_REQ=True)
        trial.check(low="MAIN_GO DC_READY")
        trial.step(1000000)
        trial.check(low="END_A END_B "+DANGER)
        outcome("Missing residual "+key,"charge","MATCH_"+key,"No bypass then expiry")
    trial=deepcopy(snapshots["charge"])
    trial.step(1,MAIN_REQ=True)
    trial.step(20000,MATCH_A=False,MATCH_B=False,PRE_REQ=False)
    trial.step(700000)
    trial.check(low="END_A END_B "+DANGER)
    outcome("Open K2403 or missing drain current","charge","BLEED_DARK high")
    # PB10 follows an evaluated OFFER, never raw voltage alone. The master
    # owns bank history and pack admission. Here 0x03 denotes an explicit wait.
    trial=deepcopy(snapshots["end"])
    assert not trial.offer(0x83)
    trial.check(low="LOAD_REQ "+DANGER)
    outcome("Valid grant without manual start","end","0x83","No DC command")
    waiting=deepcopy(snapshots["end"])
    waiting.attend()
    for label,byte,args in [
            ("Bank rising",0x03,{}),("Bank flat but below target",0x03,{}),("No live ramp capacity",0x03,{}),
            ("Wrong roster byte",0x84,{}),("Stale grant",0x83,{"current":False}),
            ("Invalid telemetry",0x83,{"telemetry":False}),("Missing commit",0x83,{"exchanged":False}),
            ("Bad RUN timing",0x83,{"timing":False})]:
        trial=deepcopy(waiting)
        assert not trial.offer(byte,**args)
        trial.check("ARMED_A ARMED_B","LOAD_REQ "+DANGER)
        outcome(label,"attended",hex(byte),"Wait without DC demand","Conditional S03 and C5 contract")
    for state in ("start","charge","transfer","manual"):
        for label,byte,args in [
                ("Grant withdrawn",0x03,{}),("Epoch expired",None,{"current":False}),
                ("Measurement invalid",0x83,{"telemetry":False}),("Bad pair",0x83,{"timing":False})]:
            trial=deepcopy(snapshots[state])
            assert trial.offer(0x83)  # COLD_OK need not remain true in operation.
            assert not trial.offer(byte,**args)
            trial.check(low="LOAD_REQ "+DANGER)
            trial.step(257)
            assert not trial.offer(0x83)
            trial.check(low="END_A END_B LOAD_REQ "+DANGER)
            outcome(label,state,str(byte),"Drop PB10 and inhibit re-entry",
                    "Conditional host policy. Hardware backs up with progress expiry")
    for state in ("end","start","poles","charge"):
        trial=deepcopy(snapshots[state])
        trial.step(100,Y_OFF=False,Y_ON=True)
        trial.check(low="END_A END_B "+DANGER)
        outcome("Manual ON before verified DC",state,"OFF witness lost before DC_READY")
    for name,off,on,dt in [("Contact overlap",True,True,10),("Travel timeout",False,False,20001)]:
        trial=deepcopy(snapshots["transfer"])
        trial.step(1,Y_OFF=off,Y_ON=on)
        trial.step(dt)
        trial.check(low="END_A END_B "+DANGER)
        outcome(name,"transfer","Manual switch follower invalid")
    live=snapshots["manual"]
    for name,off,on in [("Manual OFF",True,False),("Overlap during run",True,True),("Broken yoke lead",False,False)]:
        trial=deepcopy(live)
        trial.step(1,Y_OFF=off,Y_ON=on)
        trial.check(low="END_A END_B "+DANGER)
        trial.step(50,Y_OFF=False,Y_ON=True)
        trial.check(low="END_A END_B "+DANGER)
        outcome(name,"manual","Switch moved after ON","Withdraw DC and require cold start","Residual AC unknown")
    for signal,trigger,case in [
            ("RECENT_RPM",12616,"Stalled fan"),("PROGRESS_A",257,"No telemetry, execution A withheld"),
            ("PROGRESS_B",257,"No telemetry, execution B withheld"),("RECENT_A",1731,"Lost RUN A"),
            ("RECENT_B",1731,"Lost RUN B")]:
        trial=deepcopy(live)
        trial.stream.remove(signal)
        trial.step(trigger)
        trial.check(low="END_A END_B "+DANGER)
        outcome(case,"manual",signal+" expired nominal +"+str(trigger)+" us")
    for key in "AB":
        for stuck in (True,False):
            for expired,signal,us in [("PROGRESS_","WATCH_",257),("RECENT_","PULSE_",1731)]:
                trial=deepcopy(live)
                trial.stream.remove(expired+key)
                trial.step(1,**{signal+key:stuck})
                trial.step(us)
                trial.check(low="END_A END_B "+DANGER)
                outcome("Stuck input","manual",f"{signal+key} held {int(stuck)} for {us} us")
    trial=deepcopy(live)
    trial.step(1,B0_PG=False)
    trial.step(1000,B0_PG=True,LOAD_REQ=False,END_REQ=False)
    trial.step(1,END_REQ=True)
    trial.step(1,START_REQ_KEY=True)
    trial.step(1,LOAD_REQ=True)
    trial.check(low="END_A END_B "+DANGER)
    outcome("Bias recovered with switch ON","manual","B0_PG loss then start sequence",
            "No DC re-entry","Full loss also requires physical OFF and fresh START")
    for signal in ("STOP_N_W","LOCK_OK_W","SEAT_OK_W","HOT_OK","PROFILE_OK","V_OK","I_OK",
                   "B0_PG","B1_PG","LOCAL_OK","REF_OK","FUSES_OK","BANK_RANGE","GAP_DIAG","FLOW_OK",
                   "FAN_GUARD","COILS_OK","RESIDUAL_OK","PIN_LIVE","PAIR_PROOF","FEED_WINDOW","POS_HIGH",
                   "END_REQ","LOAD_REQ","MAIN_REQ","FEED_REQ","KEY_RAW"):
        trial=deepcopy(live)
        trial.step(1,**{signal:False})
        trial.check(low="END_A END_B "+DANGER)
        trial.step(100,**{signal:True})
        trial.check(low="END_A END_B "+DANGER)
        outcome("Loss then restoration","manual",signal)
    for signal in ("FIELD_FAIL","RESET_REQ_KEY"):
        trial=deepcopy(live)
        trial.step(1,**{signal:True})
        trial.check(low="END_A END_B "+DANGER)
        outcome("Lost CAN power or physical reset","manual",signal)
    for width,gap in [(6,20),(16,20),(10,4),(10,40)]:
        trial=deepcopy(live)
        trial.stream.difference_update(("RECENT_A","RECENT_B"))
        trial.pair(width=width,gap=gap)
        trial.step(1500-1-width-gap-12-3)
        trial.pair(width=width,gap=gap)
        trial.check("RECENT_A RECENT_B END_A END_B DC_READY ON_LIVE")
        trial.stream.difference_update(("PROGRESS_A","PROGRESS_B"))
        trial.step(257)
        trial.check(low="END_A END_B "+DANGER)
        outcome("Malformed recurring RUN","manual",f"A width {width} us, gap {gap} us",
                "No raw shape rejection. DC drops only after modeled watch withdrawal",
                "U2202 must reject malformed pairs and stop refreshing. Firmware unimplemented")
    # Stuck valid observations are explicitly unresolved.
    trial=deepcopy(live)
    trial.step(1000000)
    trial.check("END_A END_B DC_READY ON_LIVE")
    for problem,effect in [("Valid pulses despite stale telemetry","Firmware proof generation must stop"),
                           ("Coded bracket transplanted onto wrong inverter","Inspection, serial and waveform checks"),
                           ("Open can link with trapped matching voltage","Cold impedance and in-service branch proof"),
                           ("False S7 shunt after receipt","Station deadlines and independent local cuts"),
                           ("False PB10 and renewed watches","U2670 does not independently decode S03"),
                           ("OEM switch differs from yoke","Check mechanics and actual electrical behavior"),
                           ("AC remains after DC disconnect","Verify independently, no dead indication"),
                           ("GFCI or protective earth unavailable","Installation and pre-use checks required")]:
        outcome(problem,"manual","All observed inputs remain valid","No direct detection",effect)
    return {"Sequence.csv":csvfile("Time_ms,Event,"+OUTPUTS.replace(" ",","),t.trace),
            "Adverse.csv":csvfile("Case,Stage,Stimulus,Electrical_response,Qualification,Decision",scores),
            "Capture.csv":captures(),
            "Timers.csv":csvfile("Ref,Trigger,Output,Mode,Nominal_us,Decision",
                [[v.ref,v.trigger,v.output,v.mode,f"{v.us:.3f}","HOLD"] for v in t.timers])}
