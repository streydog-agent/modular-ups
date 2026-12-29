"""Permanent electrical joints. All occupied profiles are process targets, in mm."""
from math import pi
from dataclasses import dataclass
import numpy as np
from terminals import ANCHOR, PADS, X, Y, Z
from forming import Axis
from pieces import SPLICES, TAPS, prepare
from wireforms import forms
from tubes import s, vector, sweep
from solid import Model, block, bore, union, cyl, prism

SAC = 'SAC305'
CU = 'C110 half hard, post-tin'
SIL = 'SI 5607'
BOARD = ('LAP', 'POST', 'RAMP', 'RISE')
BOUND = BOARD + ('EYE', 'BLADE', 'RH', 'CUP', 'DEEP', 'SIDE')


def cylinder(p, d, a, b, diameter):
    assert b > a and abs(np.linalg.norm(d)-1.) < .00001
    return cyl(float(diameter), vector(p+d*a), vector(d*(b-a)))


def add(model, key, title, shape, group, *, family='Fillet', color=s.TIN,
        material=SAC, process='solder', part='', note=''):
    assert len(shape.Solids) == 1, key
    model.add(key, title, shape.Solids[0], color, material, process, part or family,
              group=group, family=family, note=note)


def bond(p, d, n, run, diameter, width, gap):
    """Extruded solder meniscus under a straight toe. n points out of the land."""
    assert abs(d @ n) < 1.e-6 and abs(np.linalg.norm(n)-1.) < 1.e-6
    side = np.cross(d, n)
    r = diameter/2.
    assert r+.015 < width/2 and gap > .02
    foot = p-(r+gap)*n
    top = p-.10*r*n
    points = [foot-width/2*side, foot+width/2*side, top+(r+.015)*side, top-(r+.015)*side]
    blank = prism([vector(pt) for pt in points], vector(d*run))
    return bore(blank, cylinder(p, d, -.1, run+.1, diameter))


def pad(e, a, diameter, awg):
    """Check all four footprint corners against the exposed rectangle."""
    width = {10: 3.18, 14: 2.46, 18: 1.56, 20: 1.26, 22: .89, 24: .86, 26: .82}[awg]
    # Leave 0.10 at each end of the straight toe. Stop 0.10 before a pad edge.
    run = min(a.l-.20, 1.65 if width <= .90 else a.l)
    p = a.p+.10*a.t
    row = PADS[e.pin]
    land = np.array([float(row[k+'_mm']) for k in ('Height', 'Width')])
    slack = [land/2.-abs((p+a.t*k+np.cross(a.t, Z)*sign*width/2.-ANCHOR[e.pin][0])[:2])
             for k in (0., run) for sign in (-1, 1)]
    assert np.min(slack) >= .05-1.e-6 and run > 1.2, (e.pin, slack)
    return bond(p, a.t, Z, run, diameter, width, .08)


def contacts(e, a, dia, awg):
    """Nominal wetting solids, separate from all purchased metal."""
    method = e.method
    if method in BOARD:
        return pad(e, a, dia, awg)
    p, d = ANCHOR[e.pin]
    if method == 'BLADE':
        return bond(a.p+.12*d, d, X, 2.04, dia, .82, .35-dia/2)
    if method == 'EYE':
        center = p-1.10*d
        # Normal of the 0.40 thick perforated blade. B NO crosses it obliquely.
        side = (abs(a.t) > .8) * np.sign(a.t)
        assert abs(np.linalg.norm(side)-1.) < .00001
        blank = union(cylinder(center, side, -.20, .20, 1.20),
                      cylinder(center, side, -.42, -.20, 1.54))
        cut = cylinder(a.p, a.t, -1., 1.90, dia)
        if e.pin == 'S90071.3':
            # Move only the UV seam off the oblique eye-plane intersection.
            cut.rotate(vector(a.p), vector(a.t), 90.)
        return bore(blank, cut)
    if method == 'RH':
        blank = cylinder(p, d, -.45, .45, 2.16)
        return bore(blank, cylinder(p, d, -.80, .80, dia))
    if method == 'CUP':
        return bore(cylinder(p, d, -2.14, -.10, 1.35), cylinder(p, d, -2.22, .0, dia))
    if method in ('SIDE', 'DEEP'):
        if method == 'DEEP':
            n, height, run = -Z, 1.45, 5.05
        else:
            n, height, run = np.cross(X, a.t), 1.42, 3.94
        assert abs((a.p-p) @ n-height) < 1.e-6
        body = bond(a.p+.20*a.t, a.t, n, run, dia, 2.72, height-.40-dia/2.)
        # Fill the punched tag aperture through the full blade thickness.
        return union(body, cylinder(p, n, -.40, .40, 2.))
    raise KeyError(method)


@dataclass
class Workshop:
    vector: dict
    material: dict
    forms: dict
    solids: dict
    model: object

    def __getitem__(self, key):
        return self.solids[key] if key in self.solids else self.model.items[key].shape

    def wet(self, key, title, shape, metal, group, category='Fillet'):
        add(self.model, key, title, bore(shape, *(self[k] for k in metal)),
            group, family=category)

    def cover(self, key, title, blank, members, **kw):
        shape = bore(blank, *(self[k] for k in members))
        add(self.model, key, title, shape, 'Protection', family='Mould', color=s.ACCENT,
            material=SIL, process='dispense', **kw)

    def terminals(self):
        for piece in self.material.values():
            for end, ab in ((piece.a, 'A'), (piece.b, 'B')):
                if end.method not in BOUND:
                    continue
                key = piece.mark+'_Metal'+ab
                b = self.forms[key]
                shape = contacts(end, b.axis.elements[0], b.diameter, piece.stock.awg)
                add(self.model, piece.mark+'_Join'+ab, end.pin+' · '+end.method, shape,
                    piece.group, note=key)

    def sensor(self):
        # NTCLE100E3. Leave 4.50 free from epoxy to the bend. Mask the body.
        for mark in ('AIR_T', 'AIR_N'):
            piece = self.material[mark]
            p, d = ANCHOR[piece.a.pin]
            core = Axis(p, d).line(4.50).arc(Z, 2.45, pi/2).line(4.55)
            assert np.linalg.norm(core.p+.70*Y+.20*Z-piece.a.p) < .00001
            shape = sweep(core, .60)
            add(self.model, mark+'_Tail', piece.a.pin+' · integral lead', shape, piece.group,
                family='NTC', color=s.BRASS, material='Tinned copper', process='form',
                part='Included with RT1401', note=f'{core.l:.3f} mm from body')
            join = block(p[0]-.245, 17.95, 51.45, p[0]+.245, 18.65, 54.80)
            self.wet(mark+'_JoinA', piece.a.pin+' · overlap', join,
                     [mark+'_Tail', mark+'_MetalA'], piece.group)


    def parallel(self, key, a, b, first, second, group):
        # Bridge the central 3.60 mm of a gauged 4 mm parallel lap.
        q = a.p+.20*a.t
        r = b.p+((q-b.p) @ b.t)*b.t
        assert abs(abs(a.t @ b.t)-1.) < 1.e-6
        assert all(.01 < (q+dist*a.t-b.p) @ b.t < b.l-.01 for dist in (0., 3.60))
        n = np.cross(a.t, q-r)
        n *= .23/np.linalg.norm(n)
        blank = prism([vector(pt) for pt in (q-n, r-n, r+n, q+n)], 3.60*vector(a.t))
        self.wet(key+'_Splice', key+' · 4.00 lap', blank, (first, second), group)

    def thermal(self):
        for mark, (target, span, diameter) in SPLICES.items():
            first, second = mark+'a_MetalB', mark+'b_MetalA'
            a, b = (self.forms[k].axis.elements[-1] for k in (first, second))
            group = self.material[mark+'a'].group
            self.parallel(mark, a, b, first, second, group)
            p, d = a.p+.5*(b.p-a.p), a.t
            # Maximum occupied sleeve. Recovered wall varies over the lap.
            shell = cylinder(p, d, -.5*span, .5*span, diameter)
            assert abs(span-14.) < .001
            arms = []
            for sign, suffix in ((-1, 'a'), (1, 'b')):
                piece = self.material[mark+suffix]
                e = piece.b if sign < 0 else piece.a
                start = (e.p-p) @ d * sign
                assert 3. < start < 4.
                arms.append(cylinder(p, sign*d, start, .5*span+.2, piece.stock.od))
            middle = cylinder(p, d, -.5*span-.1, .5*span+.1, 1.57)
            # Keep just one cylindrical bore through the bare overlap.
            if mark == 'LOCAL_NC':
                e = self.material[mark+'a'].b
                start = (e.p-p) @ d
                middle = cylinder(p, d, start, .5*span+.1, 1.57)
                shell = bore(shell, arms[0])
            shell = bore(shell, middle)
            add(self.model, mark+'_Sleeve', mark+' · recovered lap sleeve', shell, 'Protection',
                family='Tube', color=s.SKIRT, material='Crosslinked polyolefin', process='shrink',
                part='FIT-221-3/32 Black')

    def signals(self):
        main, secondary = [], []
        for mark in TAPS:
            first, second = mark+'T_MetalA', mark+'_Takeoff'
            a = self.forms[first].axis.elements[-1]
            b, = self.forms[second].axis.elements
            self.parallel(mark, a, b, first, second, self.material[mark].group)
            parts = secondary if mark == 'S7' else main
            parts.extend([first, second, mark+'_Splice', mark+'_JacketA',
                          mark+'_JacketB', mark+'T_Jacket'])
        self.cover('RearBranch', 'Five isolated signal tees',
                   block(58.40, 143., 65.20, 70.50, 152., 76.80), main)
        self.cover('SideBranch', 'S7 interlock tee',
                   block(86.05, 107.40, 63.70, 89.95, 119.45, 65.90), secondary)

    def common(self):
        # Seven individually landed leads on an insulated copper strip.
        bus = block(84.05, 34., 63., 84.65, 42., 74.)
        add(self.model, 'WetBar', 'WET · tapped strip', bus, 'WET', family='Copper',
            color=s.BRASS, material=CU, process='shear', part='H-WET')
        members = ['WetBar']
        for i in range(1, 8):
            mark = 'WET'+str(i)
            key = mark+'_MetalB'
            form = self.forms[key]
            a, = form.axis.elements
            shape = bond(a.p+.15*a.t, a.t, -X, 2.35, form.diameter, 1., .45-form.diameter/2.)
            add(self.model, mark+'_JoinB', mark+' · common strip', shape, 'WET')
            members.extend([mark+'_Jacket', key, mark+'_JoinB'])
        self.cover('WetCover', 'Seven-way common', block(81.85, 32., 62.40, 85.65, 44., 74.60),
                   members)

    def buses(self):
        for idx, branch, y in ((1, 'TAP1', 119.), (2, 'W9603', 134.)):
            tag = 'BUS'+str(idx)
            group = self.material[tag].group
            # Opposed saddle channels. Section at web centre at least 1.23 x 3.9.
            upper = np.array([0., y, 74.])
            lower = np.array([0., y, 70.30])
            tool1 = cylinder(upper, X, 60., 69., 2.94)
            tool2 = cylinder(lower, X, 60., 69., 2.)
            bar = block(60.9, y-1.95, 70.1, 67.85, y+1.95, 74.20)
            add(self.model, tag+'_Saddle', group+' · permanent saddle', bore(bar, tool1, tool2),
                group, family='Copper', color=s.BRASS, material=CU, process='machine', part='H-TEE')
            members = [tag+'_JacketA', tag+'_JacketB', tag+'_Saddle',
                       branch+('_JacketA' if idx == 2 else '_Jacket')]
            for title, tool, key in (('Trunk', tool1, tag+'_Takeoff'),
                                    ('Spur', tool2, branch+'_MetalA')):
                lead = tag+'_'+title
                self.wet(lead, group+' · '+title.lower(), bar.common(tool), [key], group)
                members.extend([lead, key])
            self.cover(tag+'_Cover', group+' · permanent tee',
                       block(56.5, y-2.90, 68.4, 72., y+2.90, 76.5), members)
        self.cover('NegativeSeal', 'J104.2 · return test window after inspection',
                   cyl(4.35, (108.5, 148., 18.80), 8.20*s.Z),
                   ['W9603_JacketA', 'W9603_Takeoff', 'W9603_JacketB'])

    def positive(self):
        # One continuous tinned-copper strap. Through drilled bosses accept
        # the short tinned tails passed through the rear wall of each pod.
        link = block(26.5, 64.35, 75.38, 51.50, 64.89, 79.62)
        parts = ['TestLink']
        for x, tag in ((26.50, 'W9515'), (51.50, 'W9516')):
            base = np.array([x, 0., 77.50])
            link = union(link, cylinder(base, Y, 64.35, 69.0, 3.00))
            tool = cylinder(base, Y, 64.30, 69.10, 2.04)
            link = bore(link, tool, cylinder(base, Y, 64.15, 64.75, 2.60))
            self.wet(tag+'_Ring', 'J104.1 · '+tag, cylinder(base, Y, 64.75, 69.0, 2.04),
                     [tag+'_MetalB'], 'BUS_TAP')
            parts.extend([tag+'_Ring', tag+'_MetalB', tag+'_Jacket'])
        add(self.model, 'TestLink', 'J104.1 · fused test strip', link, 'BUS_TAP',
            family='Copper', color=s.BRASS, material=CU, process='machine', part='H-TEST')
        box = block(25.80, 63.93, 74.85, 52.20, 65.29, 80.15)
        ends = [cyl(3.67, (x, 63.93, 77.5), 6.17*s.Y) for x in (26.5, 51.5)]
        self.cover('PositiveSeal', 'J104.1 · protection after inspection',
                   union(box, *ends), parts)


def workshop(solids=None):
    vector, material, _ = prepare()
    wires = {r.name: r for r in forms(material, vector)}
    if solids is None:
        solids = {k: sweep(w.axis, w.diameter) for k, w in wires.items()}
    assert solids.keys() == wires.keys()
    return Workshop(vector, material, wires, solids, Model('Harness'))
