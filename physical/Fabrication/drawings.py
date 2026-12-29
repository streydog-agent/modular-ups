"""Vector review set from the re-opened Gerbers and the checked site register."""
from collections import Counter, defaultdict
import math
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from freeze import DESIGN, DNP, read_csv
from population import KIT, natural

W, H = landscape(A3)
INK, MUTED, TEAL = "#152f43", "#445f70", "#006e70"
LINE, MIST, ALERT = "#b3c8d2", "#edf4f6", "#a42837"
OCHRE, WHITE, VIOLET = "#975416", "#ffffff", "#66298b"

KEY = {
    "Power": "C502 C552 C553 C554 C555 C9652 C9653 C9654 D501 D506 K402 K501 L501 L502 "
             "R502 R591 R592 R9670 U501 U5801 U5802 U9652",
    "Control": "U701 U704 U707 U711 U714 U736 U740 U750 U781 U782 U1801 U1802 U1806 "
               "U1859 U1880 U505 U8401 X701 X1801 K2601 K2602 K90070 K90071",
    "Inverter": "R2205 R2206 R2207 R9115 U9122"
}
NOTES = {
    "Power": [
        ("01   Interruption hardware",
         "For soldered relay pins, request finished Ø1.75 ±0.05 on all six K501 holes and Ø1.30 ±0.05 on all six K402 holes. Obtain written agreement and an actual bore report. Omron allows ±0.10 on K402. The published precision service describes press-fit parts. These are soldered."),
        ("02   Polarity and exposed metal",
         "K501 has two positive pads 1, two switched pads 2 and coil +3 / −4. Keep metal clear below X 122.5–127.5, Y 63–71. K402 coil spans 1 and 8. On D501 and D506 the tab and 2 are live L_IN, both anodes PGND. Pad 1 is positive on all eight capacitors in Polarity.csv."),
        ("03   Kelvin paths",
         "For R591 and R592 use the specified 1 mΩ R version despite the footprint suffix. Force goes to 1 and 4, sense B to 2 and A to 3. R502 and R9670 use force 1 and 3, sense 2 and 4. Reject an end-for-end swap."),
        ("04   Holes and retention",
         "L501 and L502 need four plated slots total, 1.54 × 4.83 overall. Verify tab fit, slot plating and body supports. U9652 takes six Ø1.60 and two Ø2.10 bores on 4 and 8. Check M3 hardware, live metal, C502 vent space and rear clearance against the assembly."),
        ("05   Process trial",
         "Review 125 µm foil against TI’s 4.60 square aperture at U501 and the rear DDF lands. Qualify double-sided reflow with Nichicon W parts, X-ray the exposed pads and check solder volume and relay heating. TI recommends 2 oz for LM5170. Keep the 1 oz thermal hold. A copper change needs new checks."),
        ("06   Exclusions",
         "R414, R415, R503 and R504 are chassis loads. The board receives eight lead ends only. R415 uses the 50 W RH050. Check thermal contact, insulation and strain relief. Check all 31 numbered pairs against Pairs.csv.")
    ],
    "Control": [
        ("01   Processor orientation",
         "Verify pin 1 and package index on U701 and U1802 with the board axes in Pin-1.csv. U701.1 is VBAT and U1802.1 is PL2C. Verify 0.50 mm pitch, coplanarity and no solder bridges at the processor escapes. Keep all programming and power inhibited."),
        ("02   Regulator stencil",
         "For U740 and U750 keep the three mask-defined bars, each 2.40 × 0.25 on 0.50 pitch. The copper extends 0.05 beneath each edge. Keep three 0.66 × 0.25 windows per bar at 0.86 pitch, nine central and eight peripheral per device. Review TI’s 125 µm foil example. Check registration, volume and voids."),
        ("03   Solid-state switches",
         "For K2601, K2602, K90070 and K90071 use VO14642AABTR. LED +1, −2. Outputs on 4 and 6, NC on 3 and 5. Check 1.50 square lands, 2.54 pitch and 9.50 row spacing. Confirm actual creepage and allowable switching duty."),
        ("04   Hand connections",
         "There are 71 joints on 65 sites, including TP1202, TP1203, TP8401 and TP8402. Use Terminals.csv to separate them from the 116 probe sites. J6815 and J6816 take 18 AWG at V12_LOCAL and PGND on 1.8 × 3.4 lands. Verify forming, strain relief and spacing."),
        ("05   Registration",
         "The 31 numbered Power to Control connections are listed in Pairs.csv. Both boards use upper-left datums with Y increasing down on the inspection maps. Check each connection by pin and net. Some net names change at the board boundary."),
        ("06   Access",
         "All fitted parts are on the front. The rear legend is a mirrored component index. Inspect markings, access to probes and the full 5 mm front budget. Verify the real lead bend and the case clearances before any release.")
    ],
    "Inverter": [
        ("01   Signal board only",
         "Keep the isolated return and P2 separate. J9191 on the rear carries P2. J9192 carries CLK_R_ISO. Each target is Ø2.30. Keep them flush and clear of paste, lead ends and coatings. Check probe centring, travel, masking and nearby tented vias."),
        ("02   Isolated contact",
         "U9122 is a Panasonic AQY412EHAX Form B switch. Pin 1 is the LED dot, 2 the return, 3 RC2 and 4 RC1. Check 1.90 × 1.50 pads on 8.30 row centres and 2.54 pitch. Copper edge separation is nominally 6.40 across the contact barrier. Verify installed air paths and insulation."),
        ("03   Lead fitting",
         "Use Terminals.csv for all 13 wire lands and Harness.csv for the field connections. W8 receives the 20 AWG stop chain on a nominal 24 AWG footprint. Require a formed sample, strain relief, pull check and clearance review before acceptance."),
        ("04   Signal pairs",
         "R2205 terminates CAN, R2206 terminates the clock and R9115 closes the stop-loop path. W12 and W13 take RC1 and RC2. Verify polarity, actual cable impedance, pair continuity and contact intermittency independently of the matched board lengths."),
        ("05   Mechanical interface",
         "Check the 73 × 28 outline with R1.50 corners, four Ø2.70 mounting holes and asymmetric upper-left hole at X 4, Y 10. Reserve Ø7 around supports. Verify the rear contact stack and the 8 mm front budget including wire bends."),
        ("06   Factory output",
         "Both factory GFCI receptacles share the 450 W goal. There is no kit AC wiring or downstream breaker. The chassis bond is a separate field item. Confirm protection for both sockets, the bond and appliance instructions with a qualified reviewer.")
    ]
}

# Named colors separate the assembly operations from the physical soldermask.
CATEGORIES = {
    "SMT": ("#d6eeee", "#075654"), "Through-hole": ("#ffe5bc", "#7d410c"),
    "DNP": ("#fae0e1", ALERT), "Chassis": ("#f3deeb", "#7b325c"),
    "Wire": ("#d9e7fb", "#18497c"), "Probe": ("#e8ebf1", "#38435b"),
    "Target": ("#f4e0ff", VIOLET), "Mount": ("#eceded", "#48575b")
}


def fonts():
    directory = Path("/usr/share/fonts/truetype/dejavu")
    for face, file in (("Text", "DejaVuSans"), ("Weight", "DejaVuSans-Bold"),
                       ("Mark", "DejaVuSansCondensed-Bold"), ("Mono", "DejaVuSansMono")):
        pdfmetrics.registerFont(TTFont(face, str(directory/(file+".ttf"))))


def text(c, x, y, s, size=11, font="Text", color=INK, align=0, limit=None):
    width = pdfmetrics.stringWidth(s, font, size)
    assert limit is None or width <= limit, (s, width, limit)
    c.setFont(font, size)
    c.setFillColor(HexColor(color))
    c.drawString(x-width*align, y, s)


def bar(c, x, y, w, h, color):
    c.setFillColor(HexColor(color))
    c.rect(x, y, w, h, stroke=0, fill=1)


def wrap(c, x, y, s, width, size=10.5, step=15, color=MUTED):
    for line in simpleSplit(s, "Text", size, width):
        text(c, x, y, line, size, "Text", color, limit=width+.1)
        y -= step
    return y


def draw_boxes(c, boxes, color):
    c.setFillColor(HexColor(color))
    for x, y, w, h, r, *_ in boxes:
        c.roundRect(x-w/2, y-h/2, w, h, r, stroke=0, fill=1)


def artwork(c, film, color, pads=None, routes=None):
    """Paths are in X-right, Y-down coordinates. Use even-odd fill for cutouts."""
    c.setFillColor(HexColor(color))
    for _, points in film.regions:
        path = c.beginPath()
        path.moveTo(*points[0])
        for p in points[1:]:
            path.lineTo(*p)
        path.close()
        c.drawPath(path, stroke=0, fill=1, fillMode=0)
    strokes = defaultdict(list)
    for s in film.strokes:
        strokes[s.width].append(s)
    c.setLineCap(1)
    c.setStrokeColor(HexColor(routes or color))
    for width, segments in strokes.items():
        c.setLineWidth(width)
        for start in range(0, len(segments), 400):
            path = c.beginPath()
            for s in segments[start:start+400]:
                path.moveTo(*s.start)
                if s.center:
                    x, y = s.center
                    r = math.dist(s.start, s.center)
                    a, b = (math.degrees(math.atan2(p[1]-y, p[0]-x)) for p in s[:2])
                    path.arcTo(x-r, y-r, x+r, y+r, a, (b-a) % 360)
                else:
                    path.lineTo(*s.end)
            c.drawPath(path)
    draw_boxes(c, film.flashes, pads or color)


def coordinates(c, x, y, width, height, scale, flip):
    for v, length, horizontal in [(width, width, True), (height, height, False)]:
        step = 10 if width > 100 else 5
        for i in [*range(0, v, step), length]:
            if horizontal:
                pos = x + ((width-i) if flip else i)*scale
                text(c, pos, y+8, str(i), 8, "Mono", MUTED, .5)
                bar(c, pos-.3, y+1, .6, 4, LINE)
            else:
                pos = y - i*scale
                text(c, x-8, pos-2.8, str(i), 8, "Mono", MUTED, 1)
                bar(c, x-5, pos-.3, 4, .6, LINE)


class Proof:
    def __init__(self, folder, name, images, drills, sites, stats):
        self.name = name
        self.images = images
        self.sites = sites
        self.stats = stats
        self.pop = Counter(r["Operation"] for r in sites)
        self.holes = [(*d[:4], min(d.w, d.h)/2) for d in drills]
        self.orient = read_csv(folder/"Assembly/Pin-1.csv")
        self.output = folder/(name+"-fabrication.pdf")
        self.c = Canvas(str(self.output), pagesize=(W, H), invariant=True, pageCompression=True)
        self.c.setAuthor("Distributed 450")
        self.c.setTitle(name+" | Fabrication and assembly review")
        self.w, self.h = stats["width_mm"], stats["height_mm"]

    def page(self, label, title, caption, large=False):
        c = self.c
        scale = 2 if large else 1
        c.setPageSize((W*scale, H*scale))
        c.scale(scale, scale)
        n = c.getPageNumber()
        c.bookmarkPage(f"sheet{n}")
        c.addOutlineEntry(title, f"sheet{n}")
        text(c, 42, H-36, f"DISTRIBUTED 450     /     {self.name.upper()}     /     {label.upper()}",
             10, "Weight", TEAL)
        text(c, W-42, H-36, "ENGINEERING HOLD     /     0 UNITS     /     0 J", 10, "Weight", ALERT, 1)
        bar(c, 42, H-48, W-84, 1.1, LINE)
        text(c, 42, H-85, title, 27, "Weight")
        text(c, 42, H-108, caption, 11, "Text", MUTED, limit=W-84)
        bar(c, 42, 45, W-84, .8, LINE)
        text(c, 42, 24, f"PCB  {DESIGN[:10]}     /     KiCad 9.0.2     /     mm     /     Use native data for dimensions",
             9, "Mono", MUTED)
        text(c, W-42, 24, f"{self.name.upper()}    /    {n:02d}", 10, "Weight", TEAL, 1)

    def order(self):
        c, n, s = self.c, self.name, self.stats
        holes, layers = s["holes"], s["layers"]
        self.page("01   Fabrication", "Fabrication order card",
                  "JLCPCB process comparison only. Engineering approval, supplier review and hardware release remain open.")
        outline = f"{self.w} × {self.h} mm"
        items = [(outline, "ROUTED OUTLINE"), (f"{layers} layers", "COPPER"),
                 (f"{KIT[n]} per kit", "DESIGN COUNT"), (str(self.pop["SMT"]), "SMT PARTS / BOARD"),
                 (str(s["x2_groups"]), "COPPER NETS")]
        for i, (a, b) in enumerate(items):
            x = 42+i*224
            text(c, x, 682, a, 23, "Weight", INK, limit=215)
            text(c, x, 661, b, 9.5, "Weight", MUTED)
        text(c, 42, 617, "Board specification", 15, "Weight", TEAL)
        rows = [
            ("Profile", "Single board, CNC route, ±0.20 regular precision, "+
             ("square corners" if n == "Power" else "R1.50 corners")),
            ("Material", "FR-4, 1.60 ±10% finished. Obtain actual laminate and Tg."),
            ("Copper", "1 oz outer"+(", 0.5 oz inner" if layers == 6 else "")+
             ". Require minimum finished thickness and plating report."),
            ("Finish", "Flat ENIG, 2 µin gold target. Confirm deposit and shelf life."),
            ("Mask and ink", "Green LPI on both faces. White legend. Keep supplier marks off the board."),
            ("Electrical test", "100% net test against original data, including intentional opens."),
            ("Via treatment", ("Epoxy filled and capped, covered both faces. Confirm offered process."
                              if layers == 6 else "Tent both faces. Protect flush rear targets. Verify finished coverage.")),
            ("Drilled features", f'{holes["via"]} through vias, {holes["NPTH"]} NPTH, '+
             f'{holes.get("terminal", 0)} round terminal bores, {holes.get("slot", 0)} plated slots'),
            ("Registration", "Hole position ±0.075. Request NPTH diameter ±0.10 for mechanical review."),
            ("Files", f"{n}-bare-CAM.zip   /   X2 4.6 metric, separate metric PTH and NPTH"),
            ("Datum", "Front upper left. Photo and drill files use X right and Y up, so board Y is negative."),
            ("Assembly", f'{self.pop["SMT"]} SMT, {self.pop["Through-hole"]} through-hole, '+
             f'{self.pop["Chassis"]} chassis, {self.pop["DNP"]} open per board. No substitution.'),
            ("Paste", f'{s["front_paste"]} front and {s["back_paste"]} rear apertures. '+
             ("Two foil reviews." if s["back_paste"] else "Rear paste file intentionally blank.")),
        ]
        for i, (field, value) in enumerate(rows):
            y = 583-29*i
            bar(c, 42, y+18, 685, .6, LINE)
            text(c, 42, y, field, 10.5, "Weight", INK, limit=132)
            text(c, 183, y, value, 10.4, limit=547)
        x = 775
        text(c, x, 617, "Layer order from front", 15, "Weight", TEAL)
        order = [(k, g) for k, g in self.images.items() if k.endswith("_Cu")]
        for i, (key, img) in enumerate(order, 1):
            y = 590-(i-1)*26
            outside = i in (1, layers)
            bar(c, x, y-2, 36, 7 if outside else 3.5, OCHRE if outside else TEAL)
            text(c, x+46, y-2, f"L{i}   "+key.replace("_", "."), 10.8, "Mono")
            role = (img.regions[0][0] if len(img.regions) == 1 and not img.strokes else
                    "Traces and pours" if img.regions else "Traces")
            text(c, W-42, y-2, role, 10.6, "Text", MUTED, 1, limit=180)
        top = 590-26*layers-3
        trial = ("Trial stack uses 35 µm outer and 17.5 µm inner copper. "
                 "Dielectrics from front are 150 / 460 / 210 / 460 / 150 µm. Mask is modelled at 15 µm per face."
                 if layers == 6 else
                 "Target 35 µm copper on both faces. The project records overall thickness only. "
                 "Obtain the actual dielectric, copper and finish data.")
        top = wrap(c, x, top, trial+" Confirm the supplier stack. No controlled impedance has been qualified.", 370)
        top -= 22
        text(c, x, top, "Artwork checks", 14, "Weight", TEAL)
        for j, k in enumerate(("Track width", "Foreign surface pads", "Legend stroke", "Via drill")):
            y = top-22-19*j
            text(c, x, y, k, 10.5, "Text", MUTED)
            text(c, W-42, y, f"{s['minimum_mm'][k]:.3f} mm min", 10.5, "Mono", INK, 1)
        bottom = min(187, top-112)
        assert bottom >= 165, bottom
        bar(c, 42, bottom+2, W-84, .9, LINE)
        text(c, 42, bottom-19, "Supplier review needed", 12.5, "Weight", ALERT)
        note = ("No solder-mask plugging. Confirm panel support and flatness. For supplier SMT, review 5 mm handling rails, "
                "Ø2 tooling holes, Ø1 fiducials centred 3.85 from panel edges and 2 mm routed spacing. "
                "No V-score. Require a panel proof with clear breakaway positions. Check stencil registration, feeder rotation and a first article. "
                "Design counts exclude process loss and samples.")
        if layers == 6:
            note += (" Use the specific 0.25 mm SMD rule. The six-layer page also lists 1.0 mm pads. "
                     f"Check {s['minimum_mm']['Surface pad short side']:.2f} mm lands in the DFM preview or RFQ.")
        y = wrap(c, 42, bottom-41, note, W-84, 10.4, 15)
        assert y >= 75
        text(c, 42, 61, "Process reference     /     jlcpcb.com/capabilities/pcb-capabilities     ·     jlcpcb.com/6-layer-pcb     /     26 Dec 2026",
             9.4, "Mono", MUTED)
        c.showPage()

    def inspection(self):
        c = self.c
        self.page("02   Population", "Assembly and inspection",
                  "Verify these items before release. All coordinates use the board front, X right and Y down. Pad 1 may be a power, signal or NC terminal.")
        rows = {r["Ref"]: r for r in self.sites}
        y = 699
        for title, detail in NOTES[self.name]:
            text(c, 42, y, title, 12.5, "Weight", TEAL)
            y = wrap(c, 42, y-20, detail, 513, 10.5, 14.2)-18
        assert y > 60, y
        x = 588
        text(c, x, 699, "Key orientation checks", 13, "Weight", TEAL)
        xs = [x, x+75, x+116, x+165, x+237, x+319]
        for tx, h in zip(xs, ("Ref", "Face", "Deg", "Pin 1 X", "Pin 1 Y", "Pin 1 net")):
            text(c, tx, 674, h, 9.7, "Weight", MUTED)
        keys = KEY[self.name].split()
        pins = [r for r in self.orient if r["Ref"] in keys]
        assert {r["Ref"] for r in pins} == set(keys)
        if self.name == "Inverter":
            for t in read_csv(self.output.parent/"Assembly/Terminals.csv"):
                pins.append({"Ref": t["Ref"], "Side": t["Side"], "Rotation_deg": rows[t["Ref"]]["Rotation_deg"],
                             "Pad1_X_mm": t["X_mm"], "Pad1_Y_mm": t["Y_mm"], "Net": t["Net"]})
        for j, r in enumerate(sorted(pins, key=lambda r: natural(r["Ref"]))):
            y = 653-18.2*j
            if j % 2 == 0:
                bar(c, x-4, y-4, W-38-x, 18.2, MIST)
            for tx, value in zip(xs, [r["Ref"], r["Side"], str(int(float(r["Rotation_deg"]))),
                                      r["Pad1_X_mm"], r["Pad1_Y_mm"], r["Net"]]):
                text(c, tx, y, value, 9.7, "Mono", limit=235)
        y = wrap(c, x, y-27, "Signed KiCad angles. See Pin-1.csv for every fitted site. "+
                 ("K501 has two pad 1 bores." if self.name == "Power" else
                  "W and J references here are contact locations." if self.name == "Inverter" else
                  "Do not apply a rear reflection to the machine file."), 548, 10, 14)-15
        text(c, x, y, "Excluded from placement and paste", 12, "Weight", ALERT)
        dnp = ", ".join(sorted(DNP[self.name], key=natural)) or "No DNP components"
        y = wrap(c, x, y-19, dnp+". Keep all wire and probe lands clear. Preserve mounting holes and existing isolation gaps.", 554, 10.3, 14)
        assert y > 62, y
        c.showPage()

    def frame(self, flip=False, fill=WHITE):
        c = self.c
        width = min(1064/self.w, 603/self.h)
        # Report dimensions as coordinates rather than a nominal print scale.
        x, y = (W+12-width*self.w)/2, 386+width*self.h/2
        coordinates(c, x, y, self.w, self.h, width, flip)
        c.saveState()
        c.translate(x+(width*self.w if flip else 0), y)
        c.scale(-width if flip else width, -width)
        c.setStrokeColor(HexColor(MUTED))
        c.setFillColor(HexColor(fill))
        c.setLineWidth(.1)
        c.roundRect(0, 0, self.w, self.h, self.stats["radius_mm"], fill=1)
        return width

    def finish(self, legend):
        c = self.c
        c.restoreState()
        x = 42
        for color, title in legend:
            bar(c, x, 58, 11, 8, color)
            text(c, x+18, 58, title, 10, "Weight", INK)
            x += 47+pdfmetrics.stringWidth(title, "Weight", 10)
        assert x < W, x
        c.showPage()

    def assembly(self, side):
        c = self.c
        back = side == "B"
        group = [r for r in self.sites if r["Side"] == side]
        self.page("03   Assembly map", "Rear placement" if back else "Front placement",
                  ("Rear view, X decreases to the right." if back else "Front view, X increases to the right.")+
                  f"   {len(group)} site references. Outlines show allocation envelopes. For exact pads use Pad-map.csv.",
                  large=True)
        scale = self.frame(back)
        draw_boxes(c, self.holes, "#cbd9dc")
        counts = Counter(r["Operation"] for r in group)
        for site in group:
            x0, y0, x1, y1 = [float(site[v+"_mm"]) for v in ("Left", "Top", "Right", "Bottom")]
            w, h = x1-x0, y1-y0
            center = (x0+x1)/2, (y0+y1)/2
            fill, color = CATEGORIES[site["Operation"]]
            c.setStrokeColor(HexColor(color))
            c.setFillColor(HexColor(fill))
            c.setLineWidth(.085)
            c.roundRect(x0+.055, y0+.055, w-.11, h-.11, min(.22, .15*min(w, h)), fill=1)
            c.saveState()
            c.translate(*center)
            c.scale(-1 if back else 1, -1)
            if h > 1.16*w:
                c.rotate(90)
                w, h = h, w
            ref = site["Ref"]
            size = min(14/scale, .68*(h-.18), (w-.22)/pdfmetrics.stringWidth(ref, "Mark", 1))
            assert size*scale*2 >= 5.6, (ref, size*scale*2)
            text(c, 0, -.36*size, ref, size, "Mark", color, .5)
            c.restoreState()
        self.finish([(CATEGORIES[k][1], f"{k}  {counts[k]}") for k in CATEGORIES if k in counts])

    def mask(self, side):
        back = side == "B"
        c = self.c
        self.page("04   X2 artwork", ("Rear" if back else "Front")+" mask and legend",
                  ("Viewed from the rear." if back else "Viewed from the front.")+
                  "   Unmasked areas are highlighted. The dark bore overlay shows nominal drill locations, including covered vias.",
                  large=True)
        self.frame(back, "#124940")
        artwork(c, self.images[side+"_Mask"], "#edc376")
        draw_boxes(c, self.holes, "#091b23")
        artwork(c, self.images[side+"_Silkscreen"], WHITE)
        self.finish([("#124940", "Solder mask"), ("#edc376", "Mask opening"),
                     ("#091b23", "Drill overlay"), (LINE, "White legend")])

    def foil(self, side):
        back = side == "B"
        c = self.c
        paste = self.images[side+"_Paste"]
        copper = self.images[side+"_Cu"]
        self.page("05   X2 artwork", ("Rear" if back else "Front")+" stencil and pin 1",
                  ("Rear view." if back else "Front view.")+
                  f"   {len(paste.flashes)} paste windows. Pin 1 dots show orientation for fitted parts, including through-hole parts. Use the foil ZIP for aperture geometry.",
                  large=True)
        self.frame(back)
        draw_boxes(c, [a for a in copper.flashes if a.ref], "#c7d7df")
        draw_boxes(c, self.holes, "#e5ebee")
        artwork(c, paste, "#047f80")
        anchors = [r for r in self.orient if r["Side"] == side]
        c.setFillColor(HexColor(VIOLET))
        c.setStrokeColor(HexColor(WHITE))
        c.setLineWidth(.075)
        for a in anchors:
            c.circle(float(a["Pad1_X_mm"]), float(a["Pad1_Y_mm"]), .26, stroke=1, fill=1)
        self.finish([("#047f80", "Paste window"), ("#c7d7df", "Land without paste"),
                     ("#e5ebee", "Drilled hole"), (VIOLET, "Pin 1")])

    def copper(self, n, layer, film):
        c = self.c
        self.page("06   X2 artwork", f"Copper L{n}    /    "+layer.replace("_", "."),
                  f"Through the front, X right and Y down.   {len(film.strokes)} traces, {len(film.flashes)} pad and via flashes, "
                  f"{len(film.regions)} filled regions. All bores subtracted at nominal tool size.", large=True)
        self.frame()
        artwork(c, film, "#82adb5", pads="#923c20", routes=INK)
        draw_boxes(c, self.holes, WHITE)
        self.finish([(INK, "Track"), ("#923c20", "Pad or via"), ("#82adb5", "Filled copper"),
                     (LINE, "White gaps and drilled holes")])

    def draw(self):
        fonts()
        self.order()
        self.inspection()
        self.assembly("F")
        if any(r["Side"] == "B" for r in self.sites):
            self.assembly("B")
        for side in "FB":
            self.mask(side)
        for side in "FB":
            if self.images[side+"_Paste"].flashes:
                self.foil(side)
        for i, (key, film) in enumerate(self.images.items(), 1):
            if key.endswith("_Cu"):
                self.copper(i, key, film)
        pages = self.c.getPageNumber()-1
        self.c.save()
        return pages
