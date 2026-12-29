"""Event tests on the extended native Control gate graph, conditional analog stimuli."""
from render import EL
from behavior import Trial,parse_logic
from native import parse

ROWS=[]


class Wired(Trial):
    def __init__(self,b,pilot=True,leader=False,proof=True,case=""):
        self.pilot=pilot
        self.case=case or ("pilot" if pilot else "key" if leader else "member")
        super().__init__(b,leader,bridge=False,field=True,proof=proof)

    def witness(self,name,high="",low=""):
        self.check(high,low)
        ROWS.append([self.case,name,round(self.now,3),high,low,"HOLD"])
        return self

    def advance(self,microseconds):
        # This compresses unrelated recurring healthy edges during a local
        # dwell. It never prolongs a single-shot or a dwell. Not a CDC proof.
        for t in self.timer:
            if self[t.output] and not t.once and t.trigger not in ("L_CHECK","B_CHECK"):
                t.end+=microseconds
        return self.step(microseconds)

    def impulse(self,loss="",stuck=""):
        senses={p+"_"+s:False for p in ("AP2","ARF","BOND") for s in ("UP","DN")}
        if stuck:
            senses[stuck+"_UP"]=True
        self.step(OSC_C=False,**senses)
        for prefix in ("AP2","ARF","BOND"):
            senses[prefix+"_UP"]=prefix!=loss
            senses[prefix+"_DN"]=prefix==loss
        self.step(**senses)
        self.step(PICK_DLY=True)
        self.step(RESET_DLY=True)
        self.step(OSC_C=True)
        self.step(PICK_DLY=False,RESET_DLY=False)
        return self

    def diagnostic(self,trip=True):
        wires="""NRST CK_PROGRAM_N CK_DONE CK_INIT_N RAILS_OK LEG_OK FAN_TACH FLOW_OK
                 FAULT_N PORT_LOCKED EXT_OK ISO_POST_OK SEQUENCE_OK WD_KICK FPGA_SAFE_KICK
                 PROBE_NOK FDCAN_TX STORES_LOW PADS_LOW BOTH_COLD CHECK_SEAT
                 L_BIAS B_BIAS OSC_C DRDY_P DRDY_N PULSE_P PULSE_N"""
        self.step(PILOT_OK=self.pilot,MEMBER_OK=not self.pilot,**dict.fromkeys(wires.split(),True))
        self.witness("cold feedback","FRONT_OPEN MAIN_OPEN PRE_OPEN BANK_OPEN K_OUT_OPEN SAFE_OFF","RET_OK PROOF_OK ARMED")
        self.step(DIAG_P=True,P_BAD=True)
        self.step(DIAG_P=False,P_BAD=False)
        self.step(DIAG_N=True,N_BAD=True)
        self.step(PRE_TRIP=trip)
        self.step(DIAG_N=False,N_BAD=False)
        self.step(PRE_TRIP=False)
        return self

    def early(self):
        self.diagnostic().impulse()
        self.witness("positive return","RET_OK RAW_CHECK TEST_START","PRE_LIMIT ARMED")
        self.step(BR_CLEAR=True)
        self.witness("valid cold stroke","PROGRESS_OK FAN_ALIVE POST_VALID EARLY_HW PRE_LIMIT PROOF_OK","LOCAL_PERMIT CLR_OK ARMED")
        return self.step(COMP_OK=True)

    def front(self):
        self.pair().step(FRONT_CMD=True)
        self.witness("pair test before front","FRONT_REQ","FRONT_GO")
        self.step(BOTH_COLD=False,PADS_LOW=False,BOTH_MADE=True,FRONT_OK=True,PRE_CMD=True)
        self.witness("energized pair","FRONT_GO PRE_REQ","MAIN_REQ PRE_FB FRONT_OPEN")
        return self

    def wind(self,hold=False):
        self.front().step(L_PLUS=True)
        self.step(L_PLUS=False,L_BIAS=False,LOCAL_PRE_OK=True)
        self.step(MAIN_CMD=True)
        self.witness("local matched","MAIN_REQ L_LOAD PRE_FB","MAIN_FB BOTH_PAIRS")
        self.step(PRE_CMD=False)
        if hold:
            return self
        self.step(L_MINUS=True)
        self.advance(40959)
        self.witness("short local dwell","L_CHECK","MAIN_FB BOTH_PAIRS")
        self.advance(2)
        self.witness("released arm","MAIN_REQ MAIN_FB PRE_OPEN","PRE_FB L_LOAD")
        self.step(L_MINUS=False,ALLOW_A_CMD=True,ALLOW_B_CMD=True)
        self.witness("opposed barriers","BOTH_PAIRS","K_OUT_REQ BANK_PRE_REQ")
        return self

    def join(self,failed=""):
        self.wind()
        if self.pilot:
            self.step(BANK_PRE_CMD=True)
            self.witness("pilot only","BANK_PRE_REQ","K_OUT_REQ EQ_REQ BANK_FB")
            self.step(B_PLUS=failed!="no positive")
            self.step(B_PLUS=False,B_BIAS=False,STORES_LOW=False)
        else:
            self.step(EQ_V=True,B_BIAS=False,B_REVERSE=failed!="no reverse gap",STORES_LOW=False)
            if failed!="no reverse gap":
                self.witness("measured follower gap","EQ_REQ","BANK_PRE_REQ BANK_FB D504_OK")
            self.step(D_REVERSE=failed!="short D504",B_REVERSE=False)
        self.step(BANK_PRE_OK=failed!="missing A",GAP_B_OK=failed!="missing B")
        self.step(K_OUT_CMD=True)
        if failed:
            return self.witness("blocked "+failed,low="K_OUT_REQ EXPORT_MADE PWM_DRV")
        self.witness("both matches","K_OUT_REQ B_LOAD","K_OUT_FB EXPORT_MADE")
        self.step(BANK_PRE_CMD=False)
        if not self.pilot:
            self.advance(49481)
            self.witness("pulse spent","K_OUT_REQ EQ_IDLE","EQ_REQ D504_OK B_CHECK")
        return self

    def release(self):
        self.join().step(B_MINUS=True)
        elapsed=3460301 if self.pilot else 16466
        self.advance(elapsed-1)
        self.witness("short bank dwell","B_CHECK","K_OUT_FB EXPORT_MADE")
        self.advance(2)
        self.witness("handover","K_OUT_FB EXPORT_MADE BANK_OPEN","B_LOAD EQ_REQ BANK_FB PWM_DRV EN_PWM")
        self.step(B_MINUS=False)
        self.witness("loads removed","EXPORT_MADE MAIN_FB K_OUT_FB","L_LOAD B_LOAD")
        self.step(PRE_TRIP=True)
        self.witness("run threshold handover","PRE_LIMIT EXPORT_MADE","PWM_DRV")
        self.step(GAP_B_OK=False)
        self.witness("lost match",low="K_OUT_REQ EXPORT_MADE K_OUT_FB PROOF_OK PWM_DRV")
        return self


def exercise(doc,out):
    b=parse(doc)
    assert len(parse_logic(b,True)[1])==37
    for pilot,leader in [(True,False),(False,False),(False,True)]:
        Wired(b,pilot,leader).release()
    t=Wired(b,proof=False,case="as drawn").diagnostic().impulse()
    t.step(BR_CLEAR=True,COMP_OK=True).step(AUX_ARM=True)
    t.witness("R31319 open","RAW_CHECK","PROBE_OK PROOF_OK LOCAL_PERMIT PERMIT ARMED")
    for sig in ("AP2","BOND","ARF"):
        Wired(b,case="open "+sig).diagnostic().impulse(loss=sig).witness("opposite sign",sig+"_N","RET_OK RAW_CHECK PROOF_OK")
        Wired(b,case="stuck "+sig).diagnostic().impulse(stuck=sig).witness("idle not quiet",low="RET_OK RAW_CHECK PROOF_OK")
    t=Wired(b,case="expiry").diagnostic().impulse().step(502)
    t.witness("stopped clock",low="CH_ACTIVE RET_OK RAW_CHECK PROOF_OK")
    t=Wired(b,case="no trip").diagnostic(trip=False).impulse().step(BR_CLEAR=True)
    t.witness("absent DIAG edge",low="TEST_START PRE_LIMIT PROOF_OK")
    for key in ("L_BIAS","B_BIAS","CHECK_SEAT","FAULT_N","FLOW_OK","BOTH_COLD","PADS_LOW","MEMBER_OK"):
        t=Wired(b,case="reject "+key).early()
        t.step(**{key:key=="MEMBER_OK"})
        t.step(AUX_ARM=True)
        t.witness("cold denial",low="LOCAL_PERMIT ARMED PERMIT")
    for stage in ("armed","front","bank"):
        t=Wired(b,case="arm short "+stage)
        {"armed":t.pair,"front":t.front,"bank":t.join}[stage]()
        t.step(PRE_TRIP=True)
        t.witness("direct inhibit",low="PRE_LIMIT PROOF_OK LOCAL_PERMIT ARMED BANK_PRE_REQ BOTH_PAIRS EN_PWM")
        t.step(PRE_TRIP=False,BR_CLEAR=True)
        t.witness("trip retained",low="PRE_LIMIT ARMED PERMIT BOTH_PAIRS")
    t=Wired(b,case="positive stuck").pair().step(L_PLUS=True)
    t.step(FRONT_CMD=True).step(BOTH_COLD=False,PADS_LOW=False,BOTH_MADE=True,FRONT_OK=True,PRE_CMD=True)
    t.step(LOCAL_PRE_OK=True,MAIN_CMD=True)
    t.witness("early step denied",low="MAIN_REQ PRE_FB BOTH_PAIRS")
    t=Wired(b,case="K401 weld").wind(hold=True).advance(45000)
    t.witness("no negative step",low="MAIN_FB ALLOW_A ALLOW_B")
    for gap in ("L","B"):
        t=Wired(b,case=gap+" break")
        if gap=="L":
            t.wind(hold=True).step(L_MINUS=True)
        else:
            t.join().step(B_MINUS=True)
        t.advance(8000)
        t.step(**{gap+"_MINUS":False})
        t.advance(12000)
        t.step(**{gap+"_MINUS":True})
        t.advance(40300 if gap=="L" else 3460000)
        t.witness("step interrupted",low="MAIN_FB BOTH_PAIRS" if gap=="L" else "K_OUT_FB EXPORT_MADE")
    for pilot,faults in [(True,["missing A","missing B","no positive"]),(False,["no reverse gap","short D504","missing B"])]:
        for case in faults:
            Wired(b,pilot,case=case).join(case)
    for signal in ("L_MINUS","B_MINUS"):
        t=Wired(b,case=signal+" stuck")
        t.step(**{signal:True})
        if signal=="L_MINUS":
            t.wind(hold=True).advance(50000)
            t.witness("pilot load has no edge",low="MAIN_FB BOTH_PAIRS")
        else:
            t.join().advance(3500000)
            t.witness("bank load has no edge",low="K_OUT_FB EXPORT_MADE")
    for signal in ("D_REVERSE","B_REVERSE"):
        t=Wired(b,False,case=signal+" stuck")
        t.step(**{signal:True})
        t.wind().step(EQ_V=True,B_BIAS=False,B_REVERSE=True)
        t.step(D_REVERSE=True,BANK_PRE_OK=True,GAP_B_OK=True).step(K_OUT_CMD=True)
        t.witness("no fresh reverse edge",low="D504_OK K_OUT_REQ")
    t=Wired(b,False,case="eq expired").join().step(EQ_V=False).step(EQ_V=True)
    t.witness("restored bus cannot repeat the pulse",low="EQ_PULSE EQ_REQ")
    t=Wired(b,case="K502 weld").join().advance(3500000)
    t.witness("missing negative",low="K_OUT_FB EXPORT_MADE")
    out("Stroke","Trial Observation Elapsed_us Asserted Denied State",ROWS)
    return len(ROWS)
