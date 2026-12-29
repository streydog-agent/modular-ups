"""Settled logic on exported enable, watchdog and buffer pins. No target I/O."""
from dataclasses import dataclass
import re
from circuit import G, V, S, HERE


def ohms(value):
    token=value.split()[0]
    for unit,scale in (("R",1),("K",1e3),("M",1e6)):
        if unit in token:
            return float(token.replace(unit,"."))*scale
    raise ValueError(token)


@dataclass(frozen=True)
class Timer:
    ref:str
    trigger:str
    output:str
    us:float
    once:bool


def timers(board):
    """Keep the external watchdog and counter in U1802 distinct."""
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
    rtl=(HERE/"history.v").read_text()
    def parameter(name):
        return int(re.search(r"\b"+name+r"\s*=\s*(\d+)",rtl)[1])
    cycles=parameter("PULSE_UNITS") << parameter("TEST_UNIT")
    assert board["U1802.83"]=="TEST_FIRE"
    assert board.models["X1801"]=="ASE-100.000MHZ-LC-T"
    items.append(Timer("U1802","D1","TEST_FIRE",cycles/100,True))
    return items


# Positive proofs on the physical NAND, and six open-drain assertions.
proofs="CLK_RST_N NRST CK_PROGRAM_N CK_DONE CK_INIT_N COMP_OK".split()
trips="MAIN_PEAK BR_PEAK BR_REVERSE MAIN_REVERSE FAST_TRIP INPUT_LOSS".split()
commands="PRE_CMD MAIN_CMD JOIN_CMD K_OUT_CMD UVLO_CMD PWM_GATE LOAD_REQUEST TEST_FIRE".split()
outputs="PRE_REQ MAIN_REQ JOIN_REQ K_OUT_REQ UVLO_D PWM_DRV LOAD_RAW TEST_DRIVE".split()


class Trial:
    """Frozen FPGA pins. Externally driven links can close in this fixture only."""
    def __init__(self,board,dog,*,pwm=False,load=False):
        self.board=board
        self.dog=dog
        self.now=self.end=0
        self.pwm=pwm
        self.load=load
        self.level={V:True,S:True,G:False,dog.trigger:False}
        self.level.update(dict.fromkeys(trips+proofs+commands+["LIVE"],False))
        self.step()

    def step(self,dt=0,**stim):
        assert dt>=0
        n=self.level
        b=self.board.wires
        self.now+=dt
        old=n[self.dog.trigger]
        n.update(stim)
        if not n[V]:
            self.end=0
        elif n[self.dog.trigger] and not old:
            self.end=self.now+self.dog.us
        n[self.dog.output]=self.now<self.end
        n["STOP_N"]=not any(n[b[ref][i]] for ref in ("U1855","U1856") for i in (1,3,6))
        p=b["U1880"]
        n[p[8]]=not all(n[p[i]] for i in (1,2,3,4,5,6,11,12,14))
        p=b["U711"]
        # With OE high the following low levels depend on real pull-downs.
        for oe,src,dst in ((1,2,18),(1,4,16),(1,6,14),(1,8,12),
                           (19,11,9),(19,13,7),(19,15,5),(19,17,3)):
            n[p[dst]]=n[p[20]] and not n[p[oe]] and n[p[src]]
        for ref,closed in (("R1962",True),("JP602",self.pwm),("R8619",self.load)):
            p=b[ref]
            n[p[2]]=closed and n[p[1]]
        p=b["U1850"]
        n[p[4]]=n[p[5]] and n[p[1]] and n[p[2]]
        return self

    def check(self,high=(),low=()):
        bad=[net for net in high if not self.level[net]]+[net for net in low if self.level[net]]
        assert not bad,(self.now,bad)


def exercise(board):
    dog,=[t for t in timers(board) if not t.once]
    assert dog==Timer("U1859","FPGA_SAFE_KICK","PROGRESS_OK",256,False)
    # R1962 and R1963 together pull down the disabled U711 test output.
    pulls={"R1920":"PRE_REQ","R1921":"MAIN_REQ","R1922":"K_OUT_REQ","R1923":"JOIN_REQ",
           "R8322":"UVLO_D","R8323":"PWM_DRV","R8620":"LOAD_RAW","R1963":"TEST_REQ",
           "R8309":"EN_PWM","R2603":"LOAD_DRIVE","R8201":"LIVE","R1851":"PROGRESS_OK"}
    for ref,net in pulls.items():
        assert board.wires[ref]=={1:net,2:G} and board.assembly[ref]=="FIT"
        assert 0<ohms(board.values[ref])<=10000
    assert board.wires["R1881"]=={1:V,2:"OUTPUT_DISABLE"}
    assert board.assembly["R1881"]=="FIT"
    assert board.assembly["JP602"]==board.assembly["R8619"]=="DNP"
    all_on=dict.fromkeys(proofs+commands+["LIVE"],True)
    cut=outputs+["EN_PWM","LOAD_DRIVE","TEST_REQ"]
    # Every combination exposes crossed, tied or missing buffer channels.
    # A bad FPGA can assert conflicting channels during a valid heartbeat.
    f=Trial(board,dog,pwm=True,load=True)
    f.step(**all_on).check(["OUTPUT_DISABLE"],cut+["MR_OK"])
    f.step(FPGA_SAFE_KICK=True)
    for mask in range(256):
        levels=[bool(mask & (1<<i)) for i in range(8)]
        f.step(**dict(zip(commands,levels)))
        assert [f.level[out] for out in outputs]==levels,mask
    for net in proofs+trips:
        f.step(**{net:net in trips}).check(["OUTPUT_DISABLE"],cut)
        # This deliberately freezes even the arm pin. A transient restored
        # before timeout needs the asynchronous FPGA latch in history.v.
        f.step(**{net:net not in trips}).check(cut)
    f.step(255).check(cut+["MR_OK"])
    f.step(1).check(["OUTPUT_DISABLE"],cut+["MR_OK"])
    # Collapse 3V3 from a live state with 5 V still present. At zero
    # supply the model assumes the verified LIVE pull and high-Z outputs.
    f.step(FPGA_SAFE_KICK=False).step(FPGA_SAFE_KICK=True).check(cut+["MR_OK"])
    f.step(**{V:False,"LIVE":False}).check(low=cut+["MR_OK"])
    for pwm in (False,True):
        for load in (False,True):
            f=Trial(board,dog,pwm=pwm,load=load)
            f.step(**all_on,FPGA_SAFE_KICK=True).check(outputs)
            assert f.level["EN_PWM"]==pwm and f.level["LOAD_DRIVE"]==load
    print("256 buffer patterns, 12 direct vetoes, both open links, dark 3V3 and stalled outputs checked")


def pulse_trials(board):
    dog,pulse=timers(board)
    assert pulse==Timer("U1802","D1","TEST_FIRE",99614.72,True)
    f=Trial(board,dog)
    f.step(**dict.fromkeys(proofs+["LIVE","TEST_FIRE","FPGA_SAFE_KICK"],True))
    f.check(["TEST_REQ","MR_OK"])
    # A healthy edge train can outlast the interval. This is a deliberate
    # counterexample to treating U1859 as independent pulse supervision.
    while f.now<=pulse.us:
        f.step(200,FPGA_SAFE_KICK=False).check(["TEST_REQ"])
        f.step(FPGA_SAFE_KICK=True)
    f.step(255).check(["TEST_REQ"])
    f.step(1).check(low=["TEST_REQ","MR_OK"])
    print("Frozen test pin plus advancing kicks can exceed D1. Lost edges cut it in 256 us nominal.")
