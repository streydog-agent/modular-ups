"""Offline BUS48 disturbance study. No hardware interface or dispatch authority."""
import csv
from dataclasses import dataclass
from pathlib import Path
import itertools as it
import numpy as np

DEST = Path(__file__).resolve().parent
CASES = {'A': ('HML', 200, 100), 'B': ('HHHML', 450, 300), 'C': ('H'*12+'LL', 1500, 1500)}
T, OMEGA = 1.e-3, 2*np.pi*120.
VOLTS = np.array([24., 18., 12.])
SET = (47.52, 48., 48.48)
# tracking offset A, delay samples, assumed upward slew A/update, Hz by H/M/L
CORNERS = {'base': (0., 1, 9., (3000., 3000., 3000.)),
           'slow': (-.10, 2, .50, (2400., 3000., 3600.)),
           'plus': (.10, 1, 9., (3600., 3000., 2400.))}
NOM, ACT = .92, .88
HORIZON = 200
HAZARDS = [(key, ch) for key in CASES for ch in dict.fromkeys(CASES[key][0])]


@dataclass(frozen=True)
class Scenario:
    case: str
    ref: float
    corner: str
    lost: str = ''
    wait: int = 0
    reduced: bool = False

    @property
    def ac(self):
        return CASES[self.case][1] if not self.reduced else post_step(self.case, self.lost)


def post_step(key, lost):
    return 0 if (key, lost) == ('A', 'H') else CASES[key][2]


def write(name, rows):
    with (DEST / (name+'.csv')).open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        for row in rows:
            w.writerow({k: ('' if not np.isfinite(v) else format(v, '.9g'))
                        if isinstance(v, (float, np.floating)) else v for k, v in row.items()})


class Plant:
    """One trial per column. Identical independent sources of one type share a state by symmetry."""
    state = ('vc', 'ia', 'x1', 'x2', 'lp', 'integ', 'prev', 'older', 'hold')

    def __init__(self, rows, n, phases, offsets):
        assert n % 3 == 0 and all(abs(o*n-round(o*n)) < 1.e-7 for o in offsets)
        self.rows, self.n = rows, n
        self.grid = list(it.product(offsets, range(phases)))
        self.q = len(self.grid)
        self.dt = T/n
        self.off = np.tile([k[0] for k in self.grid], len(rows))  # time into sample at loss, ms
        self.deg = np.tile([k[1]*360./phases for k in self.grid], len(rows))
        self.idx = np.tile(np.arange(self.q), len(rows))
        # Pre-tabulate periodic cosine at edges and midpoints, relative to fault.
        y = np.arange(50*n+1)*.5/n
        self.wave = np.cos(np.deg2rad(self.deg[:self.q, None]) +
                           OMEGA*T*(y-self.off[:self.q, None])).T.copy()
        def expand(f):
            return np.repeat(np.array([f(s) for s in rows]), self.q, axis=0).T.copy()
        large = expand(lambda s: s.case == 'C')
        self.ref = expand(lambda s: s.ref)
        self.cap = np.where(large, .120, .032)
        self.r = .20/(OMEGA*.0068*.8*np.where(large, 20., 6.))
        self.kp = 2*np.pi*12.*np.where(large, .136, .0408)
        self.ki = 2*np.pi*2.4*self.kp
        self.before = expand(lambda s: [CASES[s.case][0].count(c) for c in 'HML'])
        self.after = self.before - expand(lambda s: [c == s.lost for c in 'HML'])
        self.vsum = np.sum(self.before*VOLTS[:, None], axis=0)
        self.vleft = np.sum(self.after*VOLTS[:, None], axis=0)
        self.ac = expand(lambda s: CASES[s.case][1]/.8)
        self.final = expand(lambda s: s.ac/.8)
        self.release = expand(lambda s: s.wait+1)
        self.err, self.delay, self.slew, freq = [expand(lambda s: CORNERS[s.corner][j]) for j in range(4)]
        self.p0 = self.ac+100.
        self.vc = self.ref.copy()
        self.x1 = np.zeros((2, len(self.ref)))
        self.x2 = self.x1.copy()
        self.lp = np.zeros_like(self.ref)
        self.integ = self.lp.copy()
        self.hold = self.p0/(NOM*self.vsum)
        self.prev = self.hold.copy()
        self.older = self.hold.copy()
        self.ia = np.broadcast_to(self.hold, self.before.shape).copy()
        self.a = np.exp(-2*np.pi*freq*self.dt)
        self.beta = (1.-self.a)/(2*np.pi*freq*self.dt)
        self.rad = .94
        self.co = np.cos(OMEGA*T)
        self.k = (1-2*self.rad*self.co+self.rad**2)/(2-2*self.co)
        self.b = (np.pi*20.*T)/(1+np.pi*20.*T)
        self.h = 1-2*self.b

    def restore(self, pre):
        index = {s: j for j, s in enumerate(pre.rows)}
        src = [index[Scenario(s.case, s.ref, s.corner)] for s in self.rows]
        take = (np.array(src)[:, None]*self.q+np.arange(self.q)).ravel()
        for field in self.state:
            setattr(self, field, getattr(pre, field)[..., take].copy())

    def bus(self, dp, x=None):
        if x is None:
            x = self.vc
        return .5*(x+np.sqrt(x*x+4*self.r*dp))

    def demand(self, i):
        return 100.+self.ac*(1.+self.wave[i, self.idx])

    def update(self, v, demand, vsum, frozen=False):
        # Same 120 Hz notch, LP20, sampled PI and 25 ms antiwindup as control/periodic.py.
        diff = np.array([v-self.ref, demand/v-self.p0/self.ref])
        y = self.k*diff+self.x1
        self.x1 = -2*self.co*self.k*diff+2*self.rad*self.co*y+self.x2
        self.x2 = self.k*diff-self.rad**2*y
        dv, di = y
        ff = self.b*di+self.lp
        self.lp = self.h*ff+self.b*di
        raw = (self.ref+dv)*(self.p0/self.ref+ff-self.kp*dv+self.integ)
        target = np.clip(np.minimum(raw, np.minimum(2944., 64.*v))/(NOM*vsum), 0., 9.)
        ceil = np.where(frozen, self.prev, self.prev+self.slew)
        cmd = np.floor(np.minimum(ceil, target)*1000.+1e-9)/1000.
        self.integ += -T*self.ki*dv+T/.025*(cmd*NOM*vsum-raw)/self.ref
        self.hold = np.where(self.delay == 1, self.prev, self.older)
        self.older, self.prev = self.prev, cmd
        # Fixed tracking error on active setpoints, no off-state generation.
        return np.where(self.hold > 0., np.maximum(0., self.hold+self.err), 0.)

    def advance(self, dp):
        mid = self.vc + .5*self.dt*dp/(self.cap*self.bus(dp))
        self.vc += self.dt*dp/(self.cap*self.bus(dp, mid))

    def run_up(self):
        self.pre = []
        w = self.before*(ACT*VOLTS[:, None])
        for m in range(-500, 0):
            j = 2*self.n*(m % 25)
            load = self.demand(j)
            v = self.bus((w*self.ia).sum(axis=0)-load)
            target = self.update(v, load, self.vsum)
            for tick in range(self.n):
                avg = target+self.beta*(self.ia-target)
                self.advance((w*avg).sum(axis=0)-self.demand(j+2*tick+1))
                self.ia = target+self.a*(self.ia-target)
                if m >= -25:
                    self.pre.append(self.bus((w*self.ia).sum(axis=0)-self.demand(j+2*tick+2)))
        self.pre = np.asarray(self.pre)
        assert np.max(self.prev) < 9. and np.min(self.prev) > 0.

    def initial_table(self):
        rows = []
        for i, s in enumerate(self.rows):
            sl = slice(i*self.q, (i+1)*self.q)
            x = self.pre[:, sl]
            rows.append(dict(case=s.case, ref_V=s.ref, corner=s.corner, min_V=x.min(), max_V=x.max(),
                             max_pp_V=np.ptp(x, axis=0).max(), min_mean_V=x.mean(axis=0).min(),
                             max_mean_V=x.mean(axis=0).max(), pre_brake=int(x.max() >= 48.9),
                             min_cmd_A=self.prev[sl].min(), max_cmd_A=self.prev[sl].max()))
        return rows

    def event(self):
        """Control time m=0 just before or up to 1 ms before the fault. Preserve pending commands."""
        load = self.demand(0)
        w = self.before*(ACT*VOLTS[:, None])
        target = self.update(self.bus((w*self.ia).sum(axis=0)-load), load, self.vsum)
        until = np.rint(self.off*self.n).astype(int)
        for j in range(self.n):
            avg = target+self.beta*(self.ia-target)
            x = self.vc.copy()
            self.advance((w*avg).sum(axis=0)-self.demand(2*j+1))
            self.vc = np.where(j < until, self.vc, x)
            self.ia = np.where(j < until, target+self.a*(self.ia-target), self.ia)
        self.at_loss = self.vc.copy()
        self.p_lost = ((self.before-self.after)*(ACT*VOLTS[:, None])*self.ia).sum(axis=0)
        self.p_remain = (self.after*(ACT*VOLTS[:, None])*self.ia).sum(axis=0)
        return target

    def trial(self, logging=False):
        """Only a counterfactual transfer. Stop counting excursions at 46 V. No brake model."""
        n, dt = self.n, self.dt
        target = self.event()
        w = self.after*(ACT*VOLTS[:, None])
        self.traces = []
        def arr(x=0.):
            return np.full(len(self.ref), x)
        t46, brake, hi = arr(np.inf), arr(np.inf), arr(np.inf)
        low, high, low10 = arr(np.inf), arr(-np.inf), arr(np.inf)
        sat, peak, peak_i = arr(), arr(), arr()
        tmin, tpeak = arr(), arr()
        # Trapezoidal average over exactly one ripple cycle at each 1 ms boundary.
        cycle = 25*n//3
        hist = np.zeros((cycle, len(self.ref)))
        total, last_fail = arr(), arr(-np.inf)
        mean100 = arr(np.nan)
        def observe(v, t, valid):
            lower = valid & (v < low)
            higher = valid & (v > high)
            np.copyto(low, v, where=lower)
            np.copyto(high, v, where=higher)
            np.copyto(tmin, t, where=lower)
            np.copyto(tpeak, t, where=higher)
            np.minimum(low10, v, out=low10, where=valid & (t <= 10.))
            for threshold, flag in ((46., t46), (48.9, brake), (49.8, hi)):
                cross = v <= threshold if threshold == 46. else v >= threshold
                np.minimum(flag, t, out=flag, where=valid & cross)
        v = self.bus(self.p_remain-self.demand(2*np.rint(self.off*n).astype(int)))
        observe(v, 0., np.ones_like(v, dtype=bool))
        for m in range(HORIZON+1):
            j = 2*n*(m % 25)
            if m:
                self.ac = np.where(m >= self.release, self.final, self.ac)
                ps = (w*self.ia).sum(axis=0)
                load = self.demand(j)
                v = self.bus(ps-load)
                observe(v, m-self.off, np.isinf(t46))
                target = self.update(v, load, self.vleft, m < self.release)
            peak = np.maximum(peak, np.where(np.isinf(t46), self.hold, 0.))
            for tick in range(n):
                y = m+tick/n
                t = y-self.off
                valid = (t >= 0.) & (t < HORIZON) & np.isinf(t46)
                if logging and tick % (n//6) == 0:
                    power = w*self.ia
                    for k in np.flatnonzero(valid):
                        s = self.rows[k//self.q]
                        self.traces.append(dict(case=s.case, lost=s.lost, ref_V=s.ref, corner=s.corner,
                            after_AC_W=s.ac, freeze_ms=s.wait, phase_deg=self.deg[k], into_hold_ms=self.off[k],
                            t_ms=t[k], V=v[k], Vc=self.vc[k], load_W=self.demand(j+2*tick)[k],
                            H_W=power[0,k], M_W=power[1,k], L_W=power[2,k], hold_A=self.hold[k]))
                if m == 0:
                    # Fault can lie between updates. State at y=off already includes the pre-fault part.
                    x = self.vc.copy()
                avg = target+self.beta*(self.ia-target)
                dp = (w*avg).sum(axis=0)-self.demand(j+2*tick+1)
                self.advance(dp)
                new = target+self.a*(self.ia-target)
                if m == 0:
                    self.vc = np.where(valid, self.vc, x)
                    new = np.where(valid, new, self.ia)
                self.ia = new
                # Arrest invalid trials algebraically to avoid a CPL singularity. All metrics masked.
                np.maximum(self.vc, 45., out=self.vc)
                v1 = self.bus((w*self.ia).sum(axis=0)-self.demand(j+2*tick+2))
                when = t+1./n
                observe(v1, when, valid)
                sat += (valid & (self.hold >= 9.))/n
                peak_i = np.maximum(peak_i, np.where(valid, np.where(w>0, self.ia, 0.).max(axis=0), 0.))
                p = (m*n+tick) % cycle
                seg = .5*(v+v1)
                total += seg-hist[p]
                hist[p] = seg
                v = v1
                if m >= 9:
                    sample = valid & (np.abs(when-np.rint(when)) < 1.e-7)
                    mean = total/cycle
                    np.copyto(last_fail, when, where=sample & ((mean < 47.52) | (mean > 48.48)))
                    np.copyto(mean100, mean, where=sample & (abs(when-100.) < 1.e-7))
        self.result = []
        for i, s in enumerate(self.rows):
            sl = slice(i*self.q, (i+1)*self.q)
            crossed = np.isfinite(t46[sl])
            n46 = np.count_nonzero(crossed)
            # Identify earliest 46 V crossing, or deepest dip among all survivors.
            k = sl.start + (np.argmin(t46[sl]) if n46 else np.argmin(low[sl]))
            h = sl.start + np.argmax(high[sl])
            f = last_fail[sl].max()
            settled = np.nan if n46 or f >= HORIZON else max(9., 1.+f)
            self.result.append(dict(case=s.case, lost=s.lost, ref_V=s.ref, corner=s.corner,
                after_AC_W=s.ac, freeze_ms=s.wait, trials=self.q,
                lost_W_max=self.p_lost[sl].max(), n_under46=n46, first46_ms=t46[sl].min(),
                min10_V=low10[sl].min() if t46[sl].min() > 10. else np.nan,
                min_V=low[sl].min() if not n46 else np.nan,
                low_ms=tmin[k] if not n46 else np.nan,
                critical_deg=self.deg[k], into_hold_ms=self.off[k], peak_V=high[h], peak_ms=tpeak[h],
                peak_deg=self.deg[h], peak_into_hold_ms=self.off[h], n_brake=np.isfinite(brake[sl]).sum(),
                first_brake_ms=brake[sl].min(), first49p8_ms=hi[sl].min(),
                max_hold_A=peak[sl].max(), max_actual_A=peak_i[sl].max(), max_at9_ms=sat[sl].max(),
                min_mean100_V=mean100[sl].min() if not n46 else np.nan,
                max_mean100_V=mean100[sl].max() if not n46 else np.nan,
                last_entry_ms=settled))
        assert peak.max() <= 9. and peak_i.max() <= 9.1+1.e-9
        return self.result


def prefault(scenarios, *grid):
    pre = Plant(sorted({Scenario(s.case, s.ref, s.corner) for s in scenarios},
                       key=lambda s: (s.case, s.ref, s.corner)), *grid)
    pre.run_up()
    return pre


def sweep(scenarios, *grid):
    pre = prefault(scenarios, *grid)
    sim = Plant(scenarios, *grid)
    sim.restore(pre)
    return pre, sim.trial()


def scenarios():
    return [Scenario(k, v, a, lost, lag, shed)
            for k, lost in HAZARDS for v, a in it.product(SET, CORNERS)
            for lag in (0, 3, 10, 25) for shed in ([False] if k == 'C' else [False, True])]


GRID = (24, 24, (0., .25, .5, .75, 1.))


def hard_stop(pre):
    """Timing sensitivities for opposite trip orders, no brake, clamp or contact dynamics."""
    base = [Scenario(k, ref, 'base', lost) for k, lost in HAZARDS for ref in SET]
    sim = Plant(base, pre.n, len(set(pre.deg)), sorted(set(pre.off)))
    sim.restore(pre)
    sim.event()

    def first46(ps):
        sim.vc = sim.at_loss.copy()
        # Constant survivors or all drive gone. Maintain full pulsating CPL until the first violation.
        deadline = np.full_like(sim.vc, np.inf)
        for j in range(250*sim.n):
            i = 2*(j % (25*sim.n))
            p = ps-sim.demand(i)
            v = sim.bus(p)
            np.minimum(deadline, j/sim.n, out=deadline, where=v <= 46.)
            if np.isfinite(deadline).all():
                return deadline
            sim.advance(ps-sim.demand(i+1))
            np.maximum(sim.vc, 45., out=sim.vc)
        raise ValueError('Unresolved 46 V crossing')

    # At loss, the forcing angle is deg. Re-index the waveform at that instant.
    sim.wave = np.cos(np.deg2rad(sim.deg[:sim.q])[:, None] +
                      OMEGA*sim.dt*.5*np.arange(50*sim.n+1)).T.copy()
    all_off = first46(0.)
    frozen = first46(sim.p_remain)

    def rejection(limit, ps):
        v0 = sim.bus(ps, sim.at_loss)
        assert np.all(ps > 0.)
        return 1000.*np.maximum(0., sim.cap*((limit**2-v0*v0)/(2*ps) + sim.r*np.log(limit/v0)))

    onset = rejection(48.9, sim.p_remain)
    guard = rejection(49.8, sim.p_remain)
    trip = rejection(51., sim.p_remain)
    rows = []
    for i, s in enumerate(base):
        sl = slice(i*sim.q, (i+1)*sim.q)
        k, h = (sl.start+np.argmin(v[sl]) for v in (all_off, guard))
        rows.append(dict(case=s.case, lost=s.lost, ref_V=s.ref, trials=sim.q,
            t46_all_off_ms=all_off[k], all_off_deg=sim.deg[k], t46_survivors_held_ms=frozen[sl].min(),
            survivors_peak_W=sim.p_remain[sl].max(), t48p9_reject_ms=onset[sl].min(),
            t49p8_reject_ms=guard[h], guard_deg=sim.deg[h], t51_reject_ms=trip[sl].min()))
    return rows


def static():
    rows = []
    for key, lost in HAZARDS:
        chain, pac, _ = CASES[key]
        rest = chain.replace(lost, '', 1)
        vp = sum(VOLTS['HML'.index(k)] for k in rest)
        pmin, pnom, pmax = (vp*ACT*(9.+e) for e in (-.1, 0., .1))
        plan = .8*(pmin-max(45., .1*pmin)-100.)
        step = max(p for p in (0, 100, 200, 300, 600, 900, 1200, 1260, 1380, 1500) if p <= plan)
        ideal = 100.+pac/.8
        rows.append(dict(case=key, lost=lost, AC_W=pac, mean_demand_W=ideal,
            floor_W=pmin, zero_bias_W=pnom, plus_W=pmax, floor_margin_W=pmin-ideal,
            guaranteed_raw_shed_at_least_W=max(0., .8*(ideal-pmin)),
            reserve_useful_uncapped_W=plan, post_step_W=step))
        assert step == post_step(key, lost)
    return rows


def traces():
    cases = [Scenario(key, 48., 'base', 'H', 0, cut) for key, cut in
             [('A', False), ('A', True), ('B', False), ('B', True), ('C', False)]]
    grid = (24, 1, (0.,))
    pre = prefault(cases, *grid)
    sim = Plant(cases, *grid)
    sim.restore(pre)
    sim.trial(logging=True)
    return sim.traces


def main():
    write('Capacity', static())
    study = scenarios()
    pre, values = sweep(study, *GRID)
    write('Initial', pre.initial_table())
    write('Transfer', values)
    write('Shutdown', hard_stop(pre))
    write('Trace', traces())
    focus = [s for s in study if s.ref == 47.52 and (
        (s.corner == 'base' and s.wait == 0 and not s.reduced)
        or (s.corner == 'slow' and s.wait == 3 and s.lost == 'H'))]
    focus.append(Scenario('B', 48., 'slow', 'L', 0, True))  # edge of brake action
    fine = (48, 48, GRID[-1])
    _, refined = sweep(focus, *fine)
    write('Fine', refined)
    pre = prefault([Scenario(k, v, 'base') for k in CASES for v in SET], *fine)
    write('FineShutdown', hard_stop(pre))
    assert len(study) == 504 and len(focus) == 14
    assert refined[-1]['peak_V'] > 48.9
    assert all((r['n_under46'] == 0 and r['n_brake'] == 0)
               for r in values if r['case'] == 'C' and r['ref_V'] == 48.)
    for r in pre.initial_table():
        assert r['pre_brake'] == (r['ref_V'] == 48.48 and r['case'] in ('B', 'C'))
        assert abs(r['min_mean_V']-r['ref_V']) < .002

    for s, detail in zip(focus, refined):
        rough = values[study.index(s)]
        assert bool(detail['n_under46']) == bool(rough['n_under46'])
        if detail['n_under46']:
            assert abs(detail['first46_ms']-rough['first46_ms']) < .25
        else:
            assert abs(detail['min_V']-rough['min_V']) < .01


if __name__ == '__main__':
    main()
