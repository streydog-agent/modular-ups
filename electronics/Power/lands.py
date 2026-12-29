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
            shape = "circle" if self.number != "1" or self.kind == "round" else "rect"
            layers = '"*.Cu" "*.Mask"'
        else:
            shape = "circle" if self.kind == "ball" else "rect"
            layers = '"F.Cu" "F.Mask"' + (' "F.Paste"' if self.paste else "")
        if self.kind == "paste":
            layers = '"F.Paste"'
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
    # 2.8 mm pitch to Control. Hand solder the insulated 18 AWG pair.
    name, wire = package("Wire18", "18 AWG wire end. External clamp required. No paste",
                         1.8, 3.4, [smd(1, 0, 0, 1.8, 3.4, False)])
    products.append((name, wire.replace("(attr smd)", "(attr smd exclude_from_bom exclude_from_pos_files)")))
    # TDK CKG57K PA=3.9..4.3, PB=1.5..2.0, PC=4.5..5.0.
    products.append(package("C_CKG57K_6x5", "TDK MEGACAP CKG57K. PA 4.1 PB 1.75 PC 4.75",
                            6, 5, [smd(1, -2.925, 0, 1.75, 4.75), smd(2, 2.925, 0, 1.75, 4.75)]))
    # TI INA241A SBOSA30D, DDF0008A drawing 4222047/E. Radius 0.05 mm.
    name, ddf = package("DDF0008A", "TI SOT-23 THIN DDF0008A 4222047/E", 1.6, 2.9,
                        perimeter(4, 2.6, .65, 1.05, .45))
    ddf = ddf.replace(" smd rect ", " smd roundrect ")
    products.append((name, ddf.replace('(layers "F.Cu"', '(roundrect_rratio 0.111111) (layers "F.Cu"')))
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
    # Six controlled finished holes. Round the inner duplicate of pin 1
    # for the p4 charged metal exclusion. Keep the square outer positive.
    products.append(package("G9EJH_1_P_E", "Omron G9EJH-1-P-E, positive terminal 1. Four contact pins", 31, 27, [
        thru(1, -12.4, 10.25, 3, 1.75), Land("1", -12.4, 5.15, 3, 3, "round", drill=1.75),
        thru(2, -12.4, -10.25, 3, 1.75), thru(2, -12.4, -5.15, 3, 1.75),
        thru(3, 8.5, 8.15, 3, 1.75), thru(4, 8.5, -8.15, 3, 1.75)]))
    # Cincon standard version p7 bottom view. Remote is an input. Sense pins are 5 and 7.
    products.append(package("CQB50W8", "Cincon CQB50W8 standard. Hole fit pending stack and bushing check", 57.9, 36.8,
                            [thru(i, -25.4, (i-2)*7.62, 2.5, 1.6) for i in (1, 2, 3)] +
                            [thru(i, 25.4, (6-i)*3.81, 2.8 if i in (4, 8) else 2.5,
                                  2.1 if i in (4, 8) else 1.6) for i in range(4, 9)] +
                            [thru("", -23.6, -13.1, 4.2, 4.2), thru("", 23.6, 13.1, 4.2, 4.2)]))
    products.append(package("RH025_Wire", "Chassis connection only, two wire ends. No paste", 18, 8, [
        smd(1, -6, 0, 5, 8, False), smd(2, 6, 0, 5, 8, False)]))
    products.append(package("OpenCut", "Inhibited. No strap, no copper bridge, no paste", 22, 8, [
        smd(1, -8, 0, 5, 8, False), smd(2, 8, 0, 5, 8, False)]))
    products.append(package("Probe6", "Isolated instrument only, pad 5 unused", 23, 3, [
        smd(i, 3.81*(i-3.5), 0, 1.5, 1.5, False) for i in range(1, 7)]))
    # Nichicon CAT.1000N PDF p14 hybrid, vibration-resistant, diameter 10.
    # X=4.3 across, Y=5.6 along each termination, a=3.3 clear between
    # inner edges. The two aid electrodes share each end's rectangle.
    products.append(package("CP_GYC_10x12.5_W", "Nichicon CAT.1000N p14 hybrid W diameter 10",
                            11, 10.3, [smd(1, -4.45, 0, 5.6, 4.3), smd(2, 4.45, 0, 5.6, 4.3)]))
    # TI SBVS372C DRV0006A, component side. Two stencil openings, 87.5% EP coverage.
    drv = perimeter(3, 1.95, .65, .45, .30)
    drv.append(smd(7, 0, 0, 1, 1.6, False))
    drv.extend(Land("", 0, y, 1, .7, "paste") for y in (-.45, .45))
    products.append(package("DRV0006A", "TI TPS7A2501 WSON 6 with grounded thermal pad", 2, 2, drv))
    return dict(products)
