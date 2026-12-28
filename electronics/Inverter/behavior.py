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


OUTPUTS="END_A END_B ARMED_A ARMED_B NEG_GO POS_GO FEED_GO A_EN B_EN PRE_GO MAIN_GO DC_READY INV_OK AC_ARM_A AC_ARM_B AC_A_BOT AC_B_BOT LOAD_FIELD"
DANGER="A_EN B_EN NEG_GO POS_GO FEED_GO PRE_GO MAIN_GO RC_A_TOP RC_A_BOT RC_B_TOP RC_B_BOT AC_A_TOP AC_A_BOT AC_B_TOP AC_B_BOT"
WITNESSES="""B0_PG B1_PG LOCAL_OK REF_OK V_OK I_OK FUSES_OK BANK_RANGE FAN_GUARD FLOW_OK HOT_OK STOP_N_W
SEAT_OK_W LOCK_OK_W PROFILE_OK EARTH_OK KEY_RAW GAP_DIAG COILS_OK CLIP_OK AC_DIAG HALL_A_OC HALL_A_ALERT HALL_B_OC HALL_B_ALERT
BALANCED LIMIT_A LIMIT_B OUTPUT_QUIET SOURCE_QUIET Y_OFF POS_OPEN FEED_OPEN C_LOW N_ISOLATED PIN_DEAD
RC_A_N RC_B_N PULSE_A PULSE_B OUTLET_RAW VR_HIGH_OK BLEED_DARK RESIDUAL_OK"""


class Trial:
    """Event-boundary logic with exact edge capture and nominal external timer equations.

    Slow steps preserve only already-observed recurring witnesses. The time
    between steps is assumed continuously valid for those streams. A stopped
    stream is given one full final timer interval before the trial expires it.
    """
    def __init__(self,b,*,future=True):
        self.gates,self.ff=logic(b)
        self.timers=timers(b)
        self.now=0
        self.n=defaultdict(bool)
        self.last=[False]*len(self.ff)
        self.q=[False]*len(self.ff)
        self.stream=set()
        self.future=future
        self.driven={out for _,_,out in self.gates}|{t.output for t in self.timers}
        self.driven|={i for block in self.ff for i in block[-2:]}
        self.trace=[]
        self.n.update({x:True for x in WITNESSES.split()})
        assert not (set(self.n)&self.driven)
        self.n[V]=self.n[S]=True
        self.step()

    def check(self,high="",low=""):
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
        assert dt>=0 and not set(events)&self.driven,events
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
        self.check("FIELD_DEAD",DANGER)
        self.record("Power and quiet input only")
        self.step(1,LIMIT_CMD=True)
        self.step(1,LIMIT_A=False,LIMIT_B=False)
        self.check("W_PROVED","LIMIT_ECHO")
        self.step(1,LIMIT_CMD=False)
        self.step(1,LIMIT_A=True,LIMIT_B=True)
        self.step(100,TACH_IN=True,WATCH_A=True,WATCH_B=True)
        self.step(2,TACH_IN=False,WATCH_A=False,WATCH_B=False)
        self.renew("RECENT_RPM","PROGRESS_A","PROGRESS_B")
        self.pair()
        self.renew("RECENT_A","RECENT_B")
        self.record("Monitor challenge and ordered pair")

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

    def start(self):
        self.step(100000,START_REQ_KEY=True)
        self.check("ARMED_A ARMED_B",DANGER)
        self.step(20000,START_REQ_KEY=False)
        self.step(1000,LOAD_REQ=True)
        self.record("Attended negative command")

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
        self.check("BYPASS_OK DC_READY DRAIN_OFF_A DRAIN_OFF_B","INV_D")
        self.step(2000,BLEED_DARK=True)
        self.record("Loaded bypass accepted, OEM switch off")

    def source(self):
        self.step(1000000,Y_OFF=False,Y_ON=True)
        self.check("INV_D","INV_OK")
        self.step(1000,INV_REQ=True)
        self.check("RC_A_TOP RC_B_TOP RC_A_BOT RC_B_BOT SRC_EXPECT","AC_VALID")
        self.step(21000,RC_A_N=False,RC_B_N=False)
        self.check("INV_OK","AC_VALID")
        self.step(8000000,SOURCE_QUIET=False)
        self.step(1000,VS_A_UP=True)
        self.step(8333,VS_A_UP=False,VS_B_DN=True)
        self.renew("SOURCE_A","SOURCE_B")
        self.step(8333,VS_B_DN=False,VS_A_UP=True)
        self.step(8333,VS_A_UP=False,VS_B_DN=True)
        self.step(500000,VS_B_DN=False,VR_LOW_OK=True)
        self.check("AC_VALID AC_D","AC_ARM_A AC_ARM_B")
        self.record("Isolated source and mirrors, no outlet")

    def stage_a(self):
        self.step(10000,AC_CONSENT_KEY=True)
        self.check("AC_ARM_A AC_ARM_B","STAGE_A STAGE_B")
        self.step(20000,AC_CONSENT_KEY=False)
        self.step(1000,AC_REQ_A=True)
        self.check("AC_A_TOP AC_A_BOT","AC_B_BOT")
        self.step(21000,AC_A_N=True)
        self.step(21000)
        self.check("A_PROVED B_D OUT_DEAD","AC_B_BOT")
        self.record("First mirror released, outlet quiet")

    def stage_b(self):
        self.step(1000,AC_REQ_B=True)
        self.check("AC_B_TOP AC_B_BOT OUT_EXPECT","LOAD_FIELD")
        self.step(21000,AC_B_N=True,OUTPUT_QUIET=False)
        self.step(1000,VO_A_UP=True)
        self.step(8333,VO_A_UP=False,VO_B_DN=True)
        self.renew("OUTPUT_A","OUTPUT_B")
        self.step(100000,VO_B_DN=False)
        self.check("LOAD_FIELD CONTACT_OK AC_ARM_A AC_ARM_B END_A END_B")
        self.record("Hypothetical admitted resistive load")


def folded_logic(b):
    """Exhaust the changed logic cones with the old equations as the oracle.

    Clamp the boundaries for this static test only. The system replays below
    use the full extracted network, including all delays and state witnesses.
    """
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

    for key in "AB":
        compare(f"PULSE_{key} MIN_{key}",f"FALL_{key} LONG_{key}",lambda a,b:(not a,not b))
        compare(f"AC_{key}_N RC_{key}_N",f"OPEN_{key} REMOTE_{key}",lambda a,b:(not a,not b))
    compare("INV_REQ MATCHED BLEED_LIT","NO_INV LOAD_TEST",lambda r,m,d:(not r,m and d and not r))
    compare("LIMIT_A LIMIT_B","TEST_BOTH",lambda a,b:(not (a or b),))
    def reverse(a,b,c,d):
        rejected=(a and b) or (c and d)
        return not (a and b),not (c and d),rejected,not rejected
    compare("VO_A_UP LOAD_MINUS VO_B_DN LOAD_PLUS","REV_POS_N REV_NEG_N BACKFEED POLARITY_OK",reverse)


def replay(b):
    folded_logic(b)
    scores=[]
    def outcome(case,stage,signal,response="Drop both commands",residual="Contact parting, arc and stored energy unknown"):
        scores.append([case,stage,signal,response,residual,"HOLD"])
    t=Trial(b,future=False)
    t.cold()
    t.end()
    t.start()
    t.check("ARMED_A ARMED_B",DANGER)
    outcome("As built, external valid bias deliberately forced","start","R90086 R90100 R90087 R90101 R90001 R90006",
            "Actuator and FET enables stay low","Three additional open supply links normally prevent logic power")
    t=Trial(b)
    snapshots={}
    for step in "cold end start poles charge transfer source stage_a stage_b".split():
        getattr(t,step)()
        snapshots[step]=deepcopy(t)
    outcome("Rising DC alone","cold","Both consent contacts open","No demand or outlet","No load or service permission")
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
    for signal,label in [("START_REQ_KEY","Held start"),("AC_CONSENT_KEY","Held AC request"),
                         ("AC_A_N","K90005 welded or mirror lost"),("AC_B_N","K90006 welded or mirror lost"),
                         ("Y_ON","Both switch witnesses active"),("MAIN_REQ","Early bypass"),
                         ("INV_REQ","Remote software high at startup"),("RST","Prior biased END_REQ")]:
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
    trial=deepcopy(snapshots["transfer"])
    trial.step(1000,Y_OFF=False,Y_ON=True)
    trial.step(1,SOURCE_QUIET=False)
    trial.check(low="END_A END_B "+DANGER)
    outcome("Open common J402 lead starts guarded OEM","transfer","Source field before INV_REQ",
            "Withdraw DC, outlet stays separated","OEM receptacles can be live, RC continuity unproven")
    trial=deepcopy(snapshots["source"])
    trial.step(100,AC_REQ_B=True)
    trial.check(low="STAGE_B AC_B_BOT")
    outcome("Second AC stage requested first","source","No prior AC edge or mirror release","No B drive")
    trial=deepcopy(snapshots["source"])
    trial.step(10,AC_CONSENT_KEY=True)
    trial.step(1000,AC_REQ_A=True)
    trial.step(110000)
    trial.check(low="END_A END_B "+DANGER)
    outcome("K90005 failed to pick","source","A_SETTLE expired with mirror closed")
    trial=deepcopy(snapshots["stage_a"])
    trial.step(10,OUTPUT_QUIET=False)
    trial.check(low="END_A END_B "+DANGER)
    outcome("Second cut already conducting or backfeed","stage_a","Field before B")
    live=snapshots["stage_b"]
    for signal,trigger,case in [
            ("RECENT_RPM",12616,"Stalled fan"),("PROGRESS_A",257,"No telemetry, execution A withheld"),
            ("PROGRESS_B",257,"No telemetry, execution B withheld"),("RECENT_A",1731,"Lost RUN A"),
            ("RECENT_B",1731,"Lost RUN B"),("SOURCE_A",19006,"Upstream AC disappears"),
            ("OUTPUT_B",19006,"Lost outlet voltage")]:
        trial=deepcopy(live)
        trial.stream.remove(signal)
        trial.step(trigger)
        trial.check(low="END_A END_B "+DANGER)
        outcome(case,"load",signal+" expired nominal +"+str(trigger)+" us")
    for signal in ("STOP_N_W","LOCK_OK_W","SEAT_OK_W","HOT_OK","PROFILE_OK","EARTH_OK","V_OK","I_OK",
                   "OUTLET_RAW","B0_PG","LOCAL_OK","FUSES_OK","BANK_RANGE","AC_DIAG","GAP_DIAG","FLOW_OK",
                   "FAN_GUARD","HALL_A_OC","HALL_B_ALERT","LIMIT_A","LIMIT_B","BALANCED","COILS_OK",
                   "RESIDUAL_OK","PIN_LIVE","PAIR_PROOF","FEED_WINDOW","POS_HIGH","END_REQ",
                   "LOAD_REQ","MAIN_REQ","FEED_REQ","INV_REQ","AC_REQ_A","AC_REQ_B","Y_ON"):
        trial=deepcopy(live)
        trial.step(1,**{signal:False})
        trial.check(low="END_A END_B "+DANGER)
        trial.step(100,**{signal:True})
        trial.check(low="END_A END_B "+DANGER)
        outcome("Loss then restoration","load",signal)
    for signal in ("FIELD_FAIL","RESET_REQ_KEY","AC_A_N","AC_B_N","RC_A_N","RC_B_N"):
        trial=deepcopy(live)
        # A and B AC mirrors indicate an energized contact with logic high.
        trial.step(1,**{signal:False if signal.startswith("AC_") else True})
        trial.check(low="END_A END_B "+DANGER)
        outcome("Unexpected contact or reset","load",signal)
    for width,gap in [(6,20),(16,20),(10,4),(10,40)]:
        trial=deepcopy(live)
        trial.pair(width=width,gap=gap)
        trial.check(low="END_A END_B "+DANGER)
        outcome("Malformed RUN","load",f"A width {width} us, gap {gap} us")
    # Explicit non-detectable cases prevent confusing status checks with physical proof.
    trial=deepcopy(live)
    trial.step(1000000)
    trial.check("AC_B_TOP AC_B_BOT END_A END_B")
    for problem,effect in [("Valid pulses despite stale telemetry","Firmware proof generation must stop"),
                           ("Coded bracket transplanted onto wrong inverter","Inspection, serial and waveform checks"),
                           ("Open can link with trapped matching voltage","Cold impedance and in-service branch proof"),
                           ("False S7 shunt after receipt","Station deadlines and independent local cuts")]:
        outcome(problem,"load","All observed electrical levels and streams unchanged",
                "Cannot distinguish, commands persist",effect)
    cuts=[]
    for cable in (0,1):
        for stuck in range(4):
            for welded in range(4):
                # RC1/RC2 common lead may request normal operation regardless of all local logic.
                remote=bool(cable or stuck==3)
                # A welded pair corresponds to both conductors of that entire stage being closed.
                conduct=bool(remote and welded==3)
                cuts.append([cable,stuck,welded,int(remote),int(conduct),"HOLD"])
                if welded!=3:
                    assert not conduct
    assert any(r[4] for r in cuts)
    return {"Sequence.csv":csvfile("Time_ms,Event,"+OUTPUTS.replace(" ",","),t.trace),
            "Adverse.csv":csvfile("Case,Stage,Stimulus,Electrical_response,Qualification,Decision",scores),
            "Cuts.csv":csvfile("RC_common_open,RC_stuck_mask,AC_stuck_mask,OEM_can_run,Outlet_can_be_live,Decision",cuts),
            "Timers.csv":csvfile("Ref,Trigger,Output,Mode,Nominal_us,Decision",
                [[v.ref,v.trigger,v.output,v.mode,f"{v.us:.3f}","HOLD"] for v in t.timers])}
