"""No-dump counterexamples. A scenario never changes a population file."""
from itertools import product
from drive import LATE,replace


def alternatives(full=False):
    base = replace(LATE,dumps=0,extra=.1)
    a1 = replace(base,name='A1',other=3.5)
    a2 = replace(base,name='A2',gyc=3,x7r=12.,last_g=.100)
    a3 = replace(base,name='A3',x7r=12.,cg=45.,c_esr=.035)
    cases = []
    for t in (a1,a2,a3):
        for links,edge in product((0,1,2),(.01,.05)):
            cases.append(replace(t,links=links,slope=edge))
        for key,patch in [
                ('both_peaks',dict(phase=15.,other=15.)),
                ('R501_blind',dict(phase=14.83,other=14.83)),
                ('equal',dict(phase=9.25,other=9.25)),
                ('short_L',dict(L=9.)), ('late',dict(off=2.)), ('precharged',dict(extra=.4)),
                ('fast_neck',dict(slope=.010,neck=.0002)),
                ('slow_neck',dict(slope=.050,neck=.0002)),
                ('one_missing',dict(gyc=t.gyc-1)),
                ('one_missing_live',dict(gyc=t.gyc-1,links=2)),
                ('long_bank',dict(gx=.025)),('small_bank',dict(x7r=t.x7r/2)),
                ('unsorted',dict(cg=31.36,c_esr=.053)),
                ('one_phase',dict(other=0.))]:
            cases.append(replace(t,name=t.name+'_'+key,**patch))
    for inductance in (.015,.045,.1,.2):
        cases.append(replace(a2,name='A2_route',last_g=inductance))
    # Effective capacitance is the installed, hot, biased, end-of-life
    # differential value, not marked capacitance. Extra rails stay unchanged.
    for c, r in product((31.36,36.,40.,43.,45.,48.,50.),(.029,.035,.043,.053)):
        cases.append(replace(a3,name='A3_bin',cg=c,c_esr=r))
    if full:
        for t in (a2,a3):
            for edge, neck, gx, gate in product((.010,.015,.020,.035,.050,.075,.10),
                                               (0.,.0002,.0005,.001),
                                               (.015,.025),(.6,1.,1.5)):
                cases.append(replace(t,name=t.name+'_grid',slope=edge,neck=neck,
                                     gx=gx,off=gate))
    return cases
