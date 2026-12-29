"""Candidate Power footprints with package-view transformations kept explicit.

No copper placement, routing, board-outline, tooling or fabrication data. All
geometry below is nominal mm. The package review list is in Packages.md.
"""
from dataclasses import dataclass
from pathlib import Path
import re


@dataclass
class Land:
    number: str
    x: float
    y: float
    w: float
    h: float
    kind: str
    drill: float = 0
    paste: bool = True

    def kicad(self):
        shape = "rect"
        if self.drill:
            shape = "circle" if self.number != "1" else "rect"
            layers = '"*.Cu" "*.Mask"'
        else:
            shape = "circle" if self.kind == "ball" else "rect"
            layers = '"F.Cu" "F.Mask"' + (' "F.Paste"' if self.paste else "")
        tech = "np_thru_hole" if self.drill and not self.number else ("thru_hole" if self.drill else "smd")
        drill = f"(drill {self.drill})" if self.drill else ""
        return (f'  (pad "{self.number}" {tech} {shape} (at {self.x:.4f} {self.y:.4f}) '
                f'(size {self.w:.4f} {self.h:.4f}) {drill} (layers {layers}))')


def smd(n, x, y, w, h, paste=True):
    return Land(str(n), x, y, w, h, "smd", paste=paste)


def thru(n, x, y, width, drill):
    return Land(str(n), x, y, width, width, "thru", drill=drill)


def package(name, source, a, b, pads):
    extent_x = max(a/2, *(abs(p.x) + p.w/2 for p in pads)) + .5
    extent_y = max(b/2, *(abs(p.y) + p.h/2 for p in pads)) + .5
    attrs = "through_hole" if any(p.drill for p in pads) else "smd"
    content = [
        f'(footprint "{name}" (version 20241229) (generator "pcbnew")(layer "F.Cu")',
        f'  (descr "{source} / C1 / HOLD") (attr {attrs})',
        f'  (property "Reference" "REF**" (at 0 {-extent_y-1.3:.3f} 0) (layer "F.SilkS")'
        ' (effects (font (size 1 1)(thickness 0.15))))',
        f'  (property "Value" "{name}" (at 0 {extent_y+1.3:.3f} 0)(layer "F.Fab")'
        ' (effects (font(size 1 1)(thickness 0.15))))',
        f'  (fp_rect (start {-a/2:g} {-b/2:g})(end {a/2:g} {b/2:g})'
        ' (stroke(width 0.12)(type default))(fill none)(layer "F.Fab"))',
        f'  (fp_rect(start {-extent_x:.3f} {-extent_y:.3f})(end {extent_x:.3f} {extent_y:.3f})'
        ' (stroke(width 0.05)(type default))(fill none)(layer "F.CrtYd"))',
        *(p.kicad() for p in pads), ")", "",
    ]
    return f"C1.pretty/{name}.kicad_mod", "\n".join(content)


def perimeter(count, spacing, pitch, length, width):
    return [smd(i if k < 0 else 2*count+1-i, k*spacing/2, (i-(count+1)/2)*pitch, length, width)
            for k in (-1, 1) for i in range(1, count+1)]


def drawings():
    products = []
    # Littelfuse 314/324 p3, 324 <=15 A leads 0.81 ±0.05. Body envelope at maxima.
    products.append(package("Littelfuse_324_Axial", "0324 axial. Trial 42.5 pitch, <=15 A only", 33.84, 7.285,
                            [thru(1,-21.25,0,2.4,1.1), thru(2,21.25,0,2.4,1.1)]))
    # Bourns page 2. Board numbering is FORCE 1-4 and SENSE 2-3.
    products.append(package("CSS4J_4026R", "Bourns CSS4J 4026R, 1 mOhm, 1/4 force", 10.2, 6.5,
                            [smd(1, -4.025, .85, 2.55, 5.6), smd(2, -4.025, -3.2, 2.55, .9),
                             smd(3, 4.025, -3.2, 2.55, .9), smd(4, 4.025, .85, 2.55, 5.6)]))
    # Vishay 30108 p2. Long T has larger force area. Always 1/3 force, 2/4 sense.
    for t, a, gap in [(119, 2.29, 3.68), (221, 3.30, 1.65)]:
        x, y = (gap + a)/2, gap/2 + a - .85
        products.append(package(f"WSK2512_T{t}", f"Vishay WSK2512 T={t/100:.2f}mm, force 1/3", 6.35, 3.18, [
            smd(1, -x, -.635, a, 2.03), smd(2, -y, 1.27, 1.7, .76),
            smd(3, x, .635, a, 2.03), smd(4, y, -1.27, 1.7, .76)]))
    # TI example lands. RTN floats on LM74800 and LM74930. No thermal vias assumed.
    products.append(package("DRR0012E", "TI LM74800 WSON", 3, 3,
                            perimeter(6, 2.78, .5, .62, .25) + [smd(13, 0, 0, 1.3, 2.5)]))
    products.append(package("DRB0008B", "TI TPS7A1650 VSON", 3, 3,
                            perimeter(4, 2.8, .65, .6, .3) + [smd(9, 0, 0, 1.65, 2.4)]))
    rge = []
    for i in range(6):
        t = (i-2.5)*.5
        rge.extend([smd(i+1, -1.9, t, .6, .25), smd(i+7, t, 1.9, .25, .6),
                    smd(i+13, 1.9, -t, .6, .25), smd(i+19, -t, -1.9, .25, .6)])
    products.append(package("RGE0024T", "TI LM74930 24 plus floating RTN", 4, 4,
                            rge + [smd(25, 0, 0, 2.1, 2.1)]))
    products.append(package("YFF0006", "TI TPS61046 DSBGA 0.4 pitch", .88, 1.28,
                            [Land(row+str(col), (col-1.5)*.4, (i-1)*.4, .23, .23, "ball")
                             for i, row in enumerate("ABC") for col in (1, 2)]))
    products.append(package("DWZ0008A", "TI TPSI3052 DWZ, 9.1 mm nominal copper gap", 7.5, 5.85,
                            perimeter(4, 10.90, 1.27, 1.8, .6)))
    # Omron G2R p9 *bottom* view. Mirror the y axis for a component-side drawing.
    products.append(package("G2R_1A_E", "Omron G2R-1A-E NO. Paired blade pins 3/6 and 4/5", 29, 13, [
        thru(n, x, y, 2.25, 1.3) for n, x, y in [
            (1, -12.5, 3.75), (3, 7.5, 3.75), (4, 12.5, 3.75),
            (8, -12.5, -3.75), (6, 7.5, -3.75), (5, 12.5, -3.75)]]))
    # Omron G9EJH p3 *top* view, rotate terminal diagram clockwise 90 degrees.
    products.append(package("G9EJH_1_P_E", "Omron G9EJH-1-P-E, positive terminal 1. Four contact pins", 31, 27, [
        thru(1, -12.4, 10.25, 3, 1.7), thru(1, -12.4, 5.15, 3, 1.7),
        thru(2, -12.4, -10.25, 3, 1.7), thru(2, -12.4, -5.15, 3, 1.7),
        thru(3, 8.5, 8.15, 3, 1.7), thru(4, 8.5, -8.15, 3, 1.7)]))
    # Cincon standard version p7 bottom view. Remote is an input. Sense pins are 5 and 7.
    products.append(package("CQB50W8", "Cincon CQB50W8 standard. Hole fit pending stack and bushing check", 57.9, 36.8,
                            [thru(i, -25.4, (i-2)*7.62, 2.5, 1.3) for i in (1, 2, 3)] +
                            [thru(i, 25.4, (6-i)*3.81, 2.8 if i in (4, 8) else 2.5,
                                  1.8 if i in (4, 8) else 1.3) for i in range(4, 9)] +
                            [thru("", -23.6, -13.1, 3.4, 3.4), thru("", 23.6, 13.1, 3.4, 3.4)]))
    products.append(package("RH025_Wire", "Chassis connection only, two wire ends. No paste", 18, 8, [
        smd(1, -6, 0, 5, 8, False), smd(2, 6, 0, 5, 8, False)]))
    products.append(package("OpenCut", "Inhibited. No strap, no copper bridge, no paste", 22, 8, [
        smd(1, -8, 0, 5, 8, False), smd(2, 8, 0, 5, 8, False)]))
    products.append(package("Probe6", "Isolated instrument only, pad 5 unused", 23, 3, [
        smd(i, 3.81*(i-3.5), 0, 1.5, 1.5, False) for i in range(1, 7)]))
    products.append(package("GYC_10x12.5_W", "Nichicon MCW 10x12.5. Provisional aid electrodes. No mechanical release",
                            11, 10.3, [smd(1, -4.2, 0, 4.4, 2.5), smd(2, 4.2, 0, 4.4, 2.5)] +
                            [smd("", x, y, 1.8, 1.0) for x in (-4.2, 4.2) for y in (-3.6, 3.6)]))
    # TI SLVSH28A RYQ0021A, transferred from Control. Pads 7–11 span the package.
    ryq = []
    for i in range(4):
        y = -.75 + .5*i
        ryq.extend([smd(i+1, -2.4, y, .6, .25), smd(17-i, 2.4, y, .6, .25)])
    for i, x in enumerate([-2.04, -1.54, -1.04, -.54, 0, .54, 1.04, 1.54, 2.04]):
        if i in (0, 1, 7, 8):
            h = .65 if i in (0, 8) else .6
            ryq.extend([smd(5+i, x, 1.7-h/2, .25, h), smd(21-(0, 1, 7, 8).index(i), x, -1.7+h/2, .25, h)])
        else:
            ryq.append(smd(5+i, x, 0, .25, 3.4))
    products.append(package("RYQ0021A", "TI TPS552892 VQFN 21", 5, 3, ryq))
    return dict(products)
