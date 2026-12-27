"""#13 AC1 integration. Replay the independent observer without driving hardware."""
from collections import Counter
from copy import copy
from dataclasses import replace
from itertools import product
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'electronics/dock'))
from guard import (ACQUIRE, BAND, DWELL_MS, LIVE, MAIN, MIN_WINDOW_MS, RUN, START,
                   Review, State, attempt)
sys.path.pop(0)


def faults():
    assert (MIN_WINDOW_MS, DWELL_MS, START, BAND, MAIN, ACQUIRE, LIVE, RUN)==(
        3185,420,33,70,490,492,530,1530)
    recipe = Review(True)
    installed = Review(False)
    counts = Counter()
    for s in attempt():
        t = s.ms
        def inject(label,valid=False,**changes):
            stopped = copy(recipe).step(replace(s,**changes))==State.TRIPPED
            assert stopped!=valid,(t,label,changes)
            counts[label,'reject' if stopped else 'consistent'] += 1

        if t:
            inject('pre-existing voltage',v_before=True)
        if START+4<=t<ACQUIRE:
            for name in ('k1_fb','pre_fb','load_p_fb','load_n_fb','timer_a',
                         'timer_b','current_history'):
                inject(name,**{name:False})
        if BAND<t<=ACQUIRE:
            inject('high residual',residual_a_mV=74)
            inject('low residual',residual_b_mV=-74)
            inject('missing dwell',pre_done=False)
        if ACQUIRE<t<=LIVE:
            for line,dead,field in product((True,False),repeat=3):
                ok = field==line==(not dead) and (not line or s.contact=='pulled')
                inject('line, dead, field',ok,actual_line=line,dead=dead,field=field)
        if t==START+1:
            inject('early K1',k1_fb=True)
        if t==START+2:
            inject('early PRE',pre_fb=True,current_history=True,
                   residual_a_mV=40000,residual_b_mV=40000)
        recipe.step(s)
        assert installed.step(s) in (State.DARK,State.OFF,State.TRIPPED)
    assert (recipe.state,installed.state)==(State.RUN,State.TRIPPED)
    assert sum(counts.values())==6289
    for (cause,result),number in sorted(counts.items()):
        yield dict(challenge=cause,response=result,samples=number,authority_W=0,status='HOLD')


def missed():
    # Unknown phase in one-microsecond increments. A half-open pulse may be
    # missed altogether. No claim about actual opto edge rate or minimum width.
    for name,width in (('short interruption',100),('3 samples',768),
                       ('4 samples',1024),('5 samples',1280)):
        for period in (1000,125):
            blind = sum(all(not (phase<=t<phase+width)
                            for t in range(0,phase+width,period)) for phase in range(period))
            assert blind==max(period-width,0)
            yield dict(case=name,width_us=width,poll_us=period,phases=period,
                       completely_missed=blind,authority_W=0,status='HOLD')
