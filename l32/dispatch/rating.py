"""Offline L3.2. Positive projections are unqualified arithmetic only."""
from dataclasses import dataclass
import math

RMS_A = 6.
PEAK_A = 8.
WATTS = 240.
HEAD_AUX_W = 103. # 100 W existing plus 3 W clock allowance at head
def flow(currents, loops, head):
    """Returns signed segment A, cumulative tee voltage relative to head, and W.

    Positive current goes toward the head. Include head resistance once.
    """
    if len(currents)!=len(loops) or not loops or min(loops+[head])<0:
        raise ValueError('one nonnegative loop resistance per segment required')
    segment = [sum(currents[k:]) for k in range(len(currents))]
    delta = []
    v = segment[0]*head
    loss = segment[0]**2*head
    for i,r in zip(segment,loops):
        v += i*r
        loss += i*i*r
        delta.append(v)
    return segment,delta,loss


@dataclass(frozen=True)
class Source:
    lo: float
    hi: float
    ceiling: float = 10
    other: float = .8
    error: float = .10
    eff_low: float = .88
    eff_high: float = 1.
    margin: float = 24

    @property
    def cap(self):
        # Illustrative loaded intervals only. An absent profile earns zero.
        if not (10.4 <= self.lo <= self.hi <= 31.5 and
                0 < self.eff_low <= self.eff_high <= 1 and
                min(self.other,self.error,self.margin)>=0):
            return 0.
        # Hardware rating is simultaneous with the independent mean power ceiling.
        # RMS and peak proofs are also required. Tighter cap for untested profiles.
        limit = 216. if self.hi<=24.4 else 208.
        b = min(limit,min(WATTS,RMS_A*46.)-self.margin)
        return max(0, min(9.,min(min(10,self.ceiling)-self.other,
                                  b/(self.eff_high*self.hi))-self.error))

    def power(self, command):
        if command == 0:   # Only credit zero high-side contribution if isolated.
            return 0.,0.
        if not (0 < command <= self.cap+1e-12):
            raise ValueError('outside example cap')
        return (self.lo*self.eff_low*max(0,command-self.error),
                self.hi*self.eff_high*(command+self.error))


high = Source(24.,24.4)
low = Source(12.,12.2)


def useful(p):
    floor = min(2944.,64*46,p)
    reserve = max(45.,.1*floor)
    before_cap = max(0.,.80*(floor-reserve-HEAD_AUX_W))
    return reserve,before_cap,min(1500.,before_cap)


