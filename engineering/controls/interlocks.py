"""Reference requirements for external stop chains. No I/O or permission."""
from pathlib import Path
from itertools import product
import csv,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'l32/dispatch'))
from evaluate import kit,image,solve
from screening import STEPS,Replay,replace,trial

class Stop:
    """Proposed fail-closed reset handshake. Rails and pilots are physical proof inputs."""
    def __init__(self):
        self.latch=True
        self.seen_low=False
    def step(self,a,b,poles,rails,endcodes,clock,source,stimulus,reset,opened,dead):
        good=all(value is True for value in (a,b,*poles,rails,endcodes,clock,source,stimulus)) and len(poles)==4
        if not good:
            self.latch=True
            self.seen_low=False
        elif reset is False:self.seen_low=True
        elif reset is True and self.seen_low and opened is True and dead is True:
            self.latch=False
            self.seen_low=False
        else:self.seen_low=False
        return self.latch
def stop_tests():
    good=[True,True,(True,)*4,True,True,True,True,True]
    failed=0
    for bits in product((False,True),repeat=11):
        signal=[bits[0],bits[1],bits[2:6],*bits[6:]]
        f=Stop()
        assert f.step(*good,True,True,True)
        assert f.step(*good,False,True,True)
        assert not f.step(*good,True,True,True)
        if all(bits):continue
        assert f.step(*signal,True,False,False)
        assert f.step(*good,True,True,True) # held-high reset
        for opened,dead in ((False,False),(True,False),(False,True)):
            assert f.step(*good,False,opened,dead)
            assert f.step(*good,True,opened,dead)
        failed+=1
    print(f'PASS {failed} nonhealthy stop combinations, held reset, charge and contact blocks')

def load_tests():
    count=0
    for order in ('HML','HHH','H'*12+'LL','HHML'*4):
        m=kit(order, .4,10)
        for inv in (450,1500):
            for w in STEPS:
                p=image(m,w,inv)
                r=Replay()
                ok=0<w<=solve(m).step(inv)
                assert (r.commission(9,65535,m,p)=='STUDY ONLY')==ok
                assert not r.authorized_W
                if ok:
                    assert r.next(9,0,m,p)=='STUDY ONLY'
                    assert r.next(9,1,m,replace(p,installed=1950-inv))=='LOCKED'
                    assert r.commission(9,2,m,p)=='LOCKED'
                    assert r.commission(10,2,m,replace(p,manual_reset=False))=='LOCKED'
                    assert r.commission(11,2,m,replace(p,loss_latched=True))=='LOCKED'
                    assert trial(m,replace(p,approved_VA=w-1))=='EXTERNAL LIMIT'
                    assert trial(m,replace(p,approved_line_A=w/120-.01))=='EXTERNAL LIMIT'
                count+=1
    print(f'PASS {count} step and inverter combinations, wrong identity, latch, VA and current ceilings')
if __name__=='__main__':
    stop_tests()
    load_tests()
