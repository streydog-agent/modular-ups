"""B6 host plant adapter and inputs. Calls the same U501 per-cycle solver as #50."""
from dataclasses import dataclass, fields, replace
from pathlib import Path
from ctypes import CDLL, c_int, c_double, POINTER
import subprocess
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
LO=30.63/31.25*19.7/20/1.0275
HI=31.88/31.25*20.3/20/.9725

@dataclass
class Case:
    n: int=3
    cap: float=26112.
    rb: float=.0005+(.025+.4/(2*np.pi*120*.004352))/6
    branch: float=.0970575
    pitch: float=.002
    common: float=.0004
    line: float=.09
    lb: float=.31
    dock: float=.033
    lc: float=1.
    cf: float=0.
    rf: float=.020
    tau: float=180.
    sense: float=1.
    scale: float=1.
    part: float=1.
    cc: float=1.
    gm: float=1.
    gain: float=0.
    resistance: float=1.
    wire: float=.080
    tank: float=63.72
    bulk: float=626.33
    eta: float=.91
    mod: float=1.
    freq: float=120.
    bias: float=27.923746
    offset: float=0.
    sample: float=1441.148438
    kp: float=32.
    ki: float=220.
    step: int=600
    spare: float=1.10
    setpoint: float=47.6
    demand: float=450.
    angle: float=0.
    epoch: int=1500
    event: int=300100
    duration: int=600000
    release: int=99999999
    fail: int=0
    clear: float=3282.906
    stale: int=-1
    pilot: int=0
    weak: int=0
    small: int=0
    lag: float=1.
    battery: float=0.
    fold: float=1.
    lead: float=.83
    prime: int=0
    body: float=0.
    probe: int=0
    dt: float=10.
    bad: int=0
    slew: float=0.
    hard: float=0.
    vstart: float=0.
    optical: float=284.906
    leakage: float=.00221269
    limit: float=600.
    trim: float=1.
    early: int=0
    hold: int=0
    drop: float=.50
    approach: float=0.

    def config(self):
        assert self.epoch%10==self.event%10==0 and self.dt in (1,2,5,10)
        return (c_double*len(fields(self)))(*vars(self).values())

AGED=Case()
FRESH=replace(AGED,cap=40800,rb=.0005+(.025+.2/(2*np.pi*120*.0068))/6)
LARGE=replace(AGED,cap=58752,rb=.0005+(.025+.4/(2*np.pi*120*.009792))/6)
HOT=replace(AGED,eta=.85,battery=25.6,resistance=0.,gain=LO)
B7=replace(AGED,branch=.110,pitch=.004,common=.001,line=.150,lb=.5,dock=.060)
RESCALE=dict(tau=910.,scale=5.,sense=.2,sample=1481.16,clear=3322.906)
PROPOSED=replace(FRESH,step=300,spare=1.25)
EOL=replace(PROPOSED,cap=38400,rb=.0005+(.025+.4/(2*np.pi*120*.0064))/6,leakage=.002683282)
UPPER=replace(EOL,cap=86400,rb=.0005+(.025+.40/(2*np.pi*120*.0144))/6)
TRIAL=replace(EOL,**RESCALE,branch=.110,lb=.5,pitch=.004,line=.15,common=.001,
              dock=.060,cf=10000.,lc=5.,limit=540.,trim=.30)
BUILT=replace(TRIAL,common=.002,approach=.08,dock=.070,lc=.5)
FOUR=replace(AGED,n=4,limit=400,epoch=2000,sample=1741.179341,step=16,clear=4082.906)

class Engine:
    def __init__(self,tmp):
        obj=Path(tmp)/'pulse.o'
        lib=Path(tmp)/'plant.so'
        opts=['-O3','-Wall','-Wextra','-Werror','-fPIC','-ffp-contract=off']
        subprocess.run(['gcc','-std=c11',*opts,'-c',HERE/'launch.c','-o',obj],check=True)
        subprocess.run(['g++','-std=c++17',*opts,'-shared',HERE/'replay.cpp',HERE/'local.cpp',obj,'-o',lib],check=True)
        self.lib=CDLL(str(lib))
        self.lib.run.argtypes=[POINTER(c_double),POINTER(c_double),c_int,c_int]
        self.lib.run.restype=c_int
        self.cols=self.lib.columns()

    def run(self,c,stride=1):
        steps=int(c.duration//10)
        raw=np.zeros((steps//stride+2,self.cols))
        k=self.lib.run(c.config(),raw.ctypes.data_as(POINTER(c_double)),steps,stride)
        d=dict(zip('us v pin source load aux cap ref feed integral saturate target off latch pair err trip vb io isum vl pre'.split(),raw[:k].T))
        start=len(d)
        for name in ('q','branch','main','post','raw','hv','pk','leg','rms','peak'):
            two=name in ('leg','rms','peak')
            end=start+(8 if two else 4)
            x=raw[:k,start:end]
            d[name]=x.reshape((k,4,2))[:,:c.n] if two else x[:,:c.n]
            start=end
        assert self.cols==start and k and np.isfinite(raw[:k]).all()
        return d
