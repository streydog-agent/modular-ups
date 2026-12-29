"""Check X2 photo layers, routed drill files and stack against the paired KiCad PCB."""
from collections import Counter
import json
import math
import re
from dataclasses import replace
from zipfile import ZipFile

import numpy as np

import pcbnew as k

import films
from films import Flash, Stroke, Drill
from freeze import DNP, cli, paired_project, require_failure, write_csv

SPECS = {
    # Outline mm, copper layers, corner radius, front/rear paste flashes, electrical nodes.
    "Power": ((160, 100), 6, 0, (297, 438), 161),
    "Control": ((160, 70), 6, 1.5, (880, 0), 220),
    "Inverter": ((73, 28), 2, 1.5, (12, 0), 13)
}


def layer_functions(name):
    n = SPECS[name][1]
    layers = ["F_Cu", *(f"In{i}_Cu" for i in range(1, n-1)), "B_Cu"]
    functions = {s: f"Copper,L{i}," + ("Top" if i == 1 else "Bot" if i == n else "Inr")
                 for i, s in enumerate(layers, 1)}
    for side, desc in (("F", "Top"), ("B", "Bot")):
        for layer, role in (("Mask", "Soldermask"), ("Paste", "Paste"), ("Silkscreen", "Legend")):
            functions[f"{side}_{layer}"] = f"{role},{desc}"
    functions["Edge_Cuts"] = "Profile,NP"
    return functions


def plot(name, work, reports):
    path = paired_project(work, name)
    drc = reports/"DRC.json"
    cli("pcb", "drc", "--severity-all", "--all-track-errors", "--schematic-parity",
        "--exit-code-violations", "--format", "json", "-o", drc, path)
    drc = json.loads(drc.read_text())
    assert not any(drc[s] for s in ("violations", "unconnected_items", "schematic_parity"))
    layers = ",".join(layer_functions(name)).replace("_", ".")
    folder = work/"cam"/name
    folder.mkdir(parents=True)
    cli("pcb", "export", "gerbers", "--layers", layers, "--no-protel-ext", "--precision", "6",
        "--use-drill-file-origin", "-o", str(folder)+"/", path)
    cli("pcb", "export", "drill", "--drill-origin", "plot", "--excellon-separate-th",
        "--excellon-oval-format", "route", "--generate-map", "--map-format", "pdf",
        "-o", str(folder)+"/", path)
    cli("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--exclude-dnp",
        "--use-drill-file-origin", "-o", folder/"Placement.csv", path)
    return path, folder


def project(name, path, board, work):
    """Read the effective rules back from a disposable KiCad save."""
    cfg = path.with_suffix(".kicad_pro")
    saved = json.loads(cfg.read_text())
    rules = saved["board"]["design_settings"]
    probe = work/f"{name}-readback.kicad_pcb"
    assert k.SaveBoard(str(probe), board, False)
    loaded = json.loads(probe.with_suffix(".kicad_pro").read_text())
    active = loaded["board"]["design_settings"]
    assert len(active["rule_severities"]) == 57
    assert set(active["rule_severities"].values()) == {"error", "warning"}
    assert rules["rule_severities"] == active["rule_severities"]
    assert not rules["drc_exclusions"] and not active["drc_exclusions"]
    assert rules["rules"].items() <= active["rules"].items()
    assert (saved["net_settings"]["classes"][0]["clearance"] ==
            loaded["net_settings"]["classes"][0]["clearance"] == active["rules"]["min_clearance"])
    ds = board.GetDesignSettings()
    assert ds.m_TentViasFront and ds.m_TentViasBack
    assert ds.GetBoardThickness() == 1600000 and board.GetCopperLayerCount() == SPECS[name][1]
    assert (ds.m_MinSilkTextThickness, ds.m_MinSilkTextHeight, ds.m_SilkClearance,
            ds.m_SolderMaskToCopperClearance) == (150000, 1000000, 150000, 90000)
    if board.GetCopperLayerCount() == 6:
        spec = path.read_text().split("(stackup", 1)[1].split("(pad_to_mask_clearance", 1)[0]
        assert ds.m_HasStackup and '(copper_finish "ENIG")' in spec
        assert list(map(float, re.findall(r"\(thickness ([\d.]+)\)", spec))) == [
            .015, .035, .15, .0175, .46, .0175, .21, .0175, .46, .0175, .15, .035, .015]
    return active["rules"]


def dimensions(pad, drill=False):
    w, h = pad.GetDrillSize() if drill else pad.GetSize()
    turns = pad.GetOrientationDegrees()/90
    assert abs(turns-round(turns)) < 1e-7
    return (h/1e6, w/1e6) if round(turns) % 2 else (w/1e6, h/1e6)


def local(board):
    origin = board.GetDesignSettings().GetAuxOrigin()
    return lambda p: ((p.x-origin.x)/1e6, (p.y-origin.y)/1e6)


def padshape(p, pos, layer):
    w, h = dimensions(p)
    r = 0.
    if p.GetShape() in (k.PAD_SHAPE_OVAL, k.PAD_SHAPE_CIRCLE):
        r = min(w, h)/2
    elif p.GetShape() == k.PAD_SHAPE_ROUNDRECT:
        r = p.GetRoundRectCornerRadius()/1e6
    else:
        assert p.GetShape() == k.PAD_SHAPE_RECT
    ref, pin, net = p.GetParentAsString(), p.GetNumber(), p.GetNetname()
    if layer in (k.F_Mask, k.B_Mask):
        margin = p.GetSolderMaskExpansion(layer)/1e6
        w, h, r = (round(d+v*margin, 6) for d, v in ((w, 2), (h, 2), (r, 1)))
        r = min(w/2, h/2, max(0, r))
        pin = net = ""
    elif layer in (k.F_Paste, k.B_Paste):
        margin = p.GetSolderPasteMargin(layer)
        assert margin.x == margin.y == 0
        pin = net = ""
    elif layer not in (k.F_Cu, k.B_Cu):
        pin = ""
    return Flash(*pos(p.GetPosition()), w, h, r, ref, pin, net)


def match(expected, found, reason):
    a, b = Counter(expected), Counter(found)
    assert a == b, (reason, a.total(), b.total(), (a-b).most_common(2), (b-a).most_common(2))


def check_holes(board, drills):
    pos = local(board)
    wanted = []
    for p in board.GetPads():
        if not p.GetDrillSizeX():
            continue
        w, h = dimensions(p, drill=True)
        kind = "NPTH" if p.GetAttribute() == k.PAD_ATTRIB_NPTH else "terminal" if w == h else "slot"
        if kind == "slot":
            assert min(w, h) >= .5 and max(w, h) >= 2*min(w, h)
        wanted.append((Drill(*pos(p.GetPosition()), w, h, kind), p.GetParentAsString(), p.GetNumber()))
    for via in board.GetTracks():
        if isinstance(via, k.PCB_VIA):
            assert via.GetViaType() == k.VIATYPE_THROUGH and (via.TopLayer(), via.BottomLayer()) == (k.F_Cu, k.B_Cu)
            d = via.GetDrillValue()/1e6
            wanted.append((Drill(*pos(via.GetPosition()), d, d, "via"), "via", ""))
    assert len(wanted) == len(drills)
    # Enforce the Excellon 1 um grid independently on both axes.
    key = lambda d: (round(d.x, 2), round(d.y, 2))
    centers = {key(d): d for d in drills}
    assert len(centers) == len(drills)
    rows = []
    for native, ref, pin in wanted:
        printed = centers.pop(key(native), None)
        assert printed and printed[2:] == native[2:], (native, printed)
        errors = [round(abs(a-b), 6) for a, b in zip(native[:2], printed[:2])]
        assert max(errors) <= .0005, (native, printed)
        rows.append((native.kind, ref, pin, *native[:4], printed.x, printed.y, *errors))
    return sorted(rows)


def check_outline(image, dim, radius):
    w, h = dim
    r = radius
    lines = [((r, 0), (w-r, 0)), ((w, r), (w, h-r)),
             ((r, h), (w-r, h)), ((0, r), (0, h-r))]
    arcs = [] if not r else [((0, r), (r, 0), (r, r)), ((w-r, 0), (w, r), (w-r, r)),
                             ((w, h-r), (w-r, h), (w-r, h-r)), ((r, h), (0, h-r), (r, h-r))]
    assert not image.flashes and not image.regions
    assert all(s.width == .05 for s in image.strokes)
    match([frozenset(pair) for pair in lines],
          [frozenset(s[:2]) for s in image.strokes if not s.center], "routed profile")
    match(arcs, [(s.start, s.end, s.center) for s in image.strokes if s.center], "corner radii")


def area(points):
    return abs(sum(x*v-y*u for (x, y), (u, v) in zip(points, points[1:]+points[:1])))/2


def openings(board, layer, film, omitted):
    pos = local(board)
    paste = layer in (k.F_Paste, k.B_Paste)
    assert not film.strokes and not (film.regions and film.flashes)
    wanted = [padshape(p, pos, layer) for p in board.GetPads() if p.IsOnLayer(layer)
              and not (paste and p.GetParentAsString() in omitted)]
    if not film.regions:
        match(wanted, film.flashes, film.function)
        return 0., 0.
    # KiCad converts min-bridge mask artwork to polygons. Match one opening
    # per site by position and check its actual outline, centroid box and area.
    assert not paste and len(film.regions) == len(wanted)
    centers = {(round(a.x, 1), round(a.y, 1)): a for a in wanted}
    assert len(centers) == len(wanted)
    max_edge = max_area = 0.
    for _, pts in film.regions:
        x, y = zip(*pts)
        cx, cy = (min(x)+max(x))/2, (min(y)+max(y))/2
        x0, y0 = min(centers, key=lambda p: abs(p[0]-cx)+abs(p[1]-cy))
        a = centers.pop((x0, y0))
        edge = max(abs(cx-a.x)+abs(max(x)-min(x)-a.w)/2, abs(cy-a.y)+abs(max(y)-min(y)-a.h)/2)
        shape = a.w*a.h-(4-math.pi)*a.r*a.r
        delta = abs(area(pts)/shape-1)
        assert edge < .01 and delta < .025, (a, edge, delta)
        max_edge, max_area = max(max_edge, edge), max(max_area, delta)
    return round(max_edge, 6), round(100*max_area, 4)


def contour(net, points):
    # Orientation and starting vertex can differ in the Gerber writer.
    j = min(range(len(points)), key=points.__getitem__)
    path = points[j:]+points[:j]
    return net, tuple(min(path, path[:1]+path[:0:-1]))


def copper(board, layer, film):
    pos = local(board)
    flashes = [padshape(p, pos, layer) for p in board.GetPads() if p.IsOnLayer(layer)
               and p.GetAttribute() != k.PAD_ATTRIB_NPTH]
    traces = []
    for t in board.GetTracks():
        if isinstance(t, k.PCB_VIA):
            w = t.GetWidth(layer)/1e6
            flashes.append(Flash(*pos(t.GetPosition()), w, w, w/2, net=t.GetNetname()))
        elif t.GetLayer() == layer:
            traces.append(Stroke(pos(t.GetStart()), pos(t.GetEnd()), t.GetWidth()/1e6, t.GetNetname()))
    match(flashes, film.flashes, film.function+" pads and vias")
    match(traces, film.strokes, film.function+" strokes")
    expected = []
    for zone in board.Zones():
        if zone.GetLayer() == layer and not zone.GetIsRuleArea():
            poly = zone.GetFilledPolysList(layer)
            for i in range(poly.OutlineCount()):
                assert not poly.HoleCount(i)
                expected.append(contour(zone.GetNetname(), [pos(p) for p in poly.Outline(i).CPoints()]))
    assert Counter(expected) == Counter(contour(*p) for p in film.regions), (
        "zone geometry", film.function, len(expected), len(film.regions))


def gap(a, b, different=False, joined=None):
    """Minimum signed separation between axis-aligned rounded boxes, in mm."""
    if not a or not b or (a is b and len(a) == 1):
        return math.inf
    x, y, w, h, r = np.array([p[:5] for p in a]).T
    u, v, d, e, s = np.array([p[:5] for p in b]).T
    dx = np.abs(x[:, None]-u) - (w/2-r)[:, None] - (d/2-s)
    dy = np.abs(y[:, None]-v) - (h/2-r)[:, None] - (e/2-s)
    values = np.hypot(dx.clip(0), dy.clip(0)) - r[:, None] - s
    if a is b:
        np.fill_diagonal(values, math.inf)
    if different:
        same = np.array([p.net for p in a])[:, None] == np.array([p.net for p in b])
        values[same] = math.inf
    if joined is not None:
        for i, j in np.argwhere(np.triu(values <= 0, 1)):
            left, right = a[i], b[j]
            assert left.ref and left.ref == right.ref
            joined.append((left, right))
            values[i, j] = values[j, i] = math.inf
    return round(float(values.min()), 6)


def mask_clearance(mask, vias, pads):
    """Web and covered-via clearance on mask flashes or the actual LDI polygons."""
    merged = []
    if mask.flashes:
        minimum = gap(mask.flashes, mask.flashes, joined=merged)
        land = {a[:2]: (a.ref, a.pin) for a in pads if a.ref}
        for a, b in merged:
            assert land[a[:2]] == land[b[:2]] == (a.ref, "5") and a.ref.startswith("Q")
        return minimum, gap(vias, mask.flashes), len(merged)
    bounds, distance = [], math.inf
    x, y, r = np.array([(v.x, v.y, v.r) for v in vias]).T
    for _, pts in mask.regions:
        u, v = np.array(pts).T
        w, h = u.max()-u.min(), v.max()-v.min()
        cx, cy = u.min()+w/2, v.min()+h/2
        bounds.append(Flash(cx, cy, w, h, 0.))
        # A bounding box underestimates clearance at the corners of probe
        # disks. Resolve every possible closest approach against polygon edges.
        lower = np.hypot((abs(x-cx)-w/2).clip(0), (abs(y-cy)-h/2).clip(0))-r
        if lower.min() >= distance:
            continue
        u1, v1 = np.roll(u, -1), np.roll(v, -1)
        du, dv = u1-u, v1-v
        for i in np.argsort(lower):
            if lower[i] >= distance:
                break
            dx, dy = x[i]-u, y[i]-v
            hit = (v > y[i]) != (v1 > y[i])
            assert np.count_nonzero(dx[hit] < dy[hit]*du[hit]/dv[hit]) % 2 == 0
            t = ((dx*du+dy*dv)/(du*du+dv*dv)).clip(0, 1)
            distance = min(distance, np.hypot(dx-t*du, dy-t*dv).min()-r[i])
    return gap(bounds, bounds), round(float(distance), 6), 0


def dimensions_report(images, holes):
    """Measurements on the delivered artwork, independent of native rule settings."""
    copper_layers = [a for n, a in images.items() if n.endswith("_Cu")]
    minimum = {
        "Track width": min(t.width for g in copper_layers for t in g.strokes),
        "Legend stroke": min(t.width for s in "FB" for t in images[s+"_Silkscreen"].strokes)
    }
    via, other = [], []
    for d in holes:
        (via if d.kind == "via" else other).append(Flash(*d[:4], min(d.w, d.h)/2))
    minimum.update({"Via drill": min(d.w for d in via), "Via to via bore": gap(via, via),
                    "Via to other bore": gap(via, other), "Non-via holes": gap(other, other)})
    plated = {(a.x, a.y): a for a in holes if a.kind not in ("via", "NPTH")}
    def lower(key, value):
        minimum[key] = min(minimum.get(key, math.inf), round(value, 6))
    joined = 0
    for side in "FB":
        pads = images[side+"_Cu"].flashes
        smd = []
        lands = []
        for a in pads:
            if not a.ref:
                lower("Via ring, nominal", (a.w-min(via, key=lambda d: math.dist(a[:2], d[:2])).w)/2)
                lands.append(a)
            elif a[:2] in plated:
                d = plated[a[:2]]
                lower("Terminal ring", min(a.w-d.w, a.h-d.h)/2)
            else:
                smd.append(a)
                lower("Surface pad short side", min(a.w, a.h))
        lower("Foreign surface pads", gap(smd, smd, different=True))
        paste = images[side+"_Paste"].flashes
        lower("Via land to paste", gap(lands, paste))
        lower("Paste web", gap(paste, paste))
        web, via_mask, count = mask_clearance(images[side+"_Mask"], lands, pads)
        lower("Separate mask web", web)
        lower("Via land to mask opening", via_mask)
        joined += count
    assert joined == (36 if plated else 0)
    limits = {
        "Track width": .10 if len(copper_layers) == 2 else .09, "Legend stroke": .15,
        "Via drill": .20, "Via to via bore": .20, "Via to other bore": .45,
        "Non-via holes": .45, "Via ring, nominal": .075, "Terminal ring": .20,
        "Surface pad short side": .25, "Foreign surface pads": .15, "Via land to paste": .01,
        "Paste web": .10, "Separate mask web": .10, "Via land to mask opening": .09
    }
    assert all(n >= limits[key] for key, n in minimum.items()), minimum
    return [(key, val, limits[key]) for key, val in minimum.items() if math.isfinite(val)]


def stencil(name, images, sites, reports):
    populations = {s["Ref"]: s for s in sites if s["Operation"] == "SMT"}
    rows = []
    for side, expected in zip("FB", SPECS[name][3]):
        pads = images[side+"_Paste"].flashes
        assert len(pads) == expected
        assert {a.ref for a in pads} == {k for k, s in populations.items() if s["Side"] == side}
        for a in pads:
            area = a.w*a.h - (4-math.pi)*a.r*a.r
            perimeter = 2*(a.w+a.h) - (8-2*math.pi)*a.r
            ratios = [round(area/(t*perimeter), 4) for t in (.100, .125)]
            rows.append((side, a.ref, *a[:5], round(area, 6), *ratios))
        if name == "Control" and side == "F":
            for ref in ("U740", "U750"):
                bar = [a for a in pads if a.ref == ref]
                assert len(bar) == 17 and sum(sorted([a.w, a.h]) == [.25, .66] for a in bar) == 9
    write_csv(reports/"Stencil.csv", "Side Ref X_mm Y_mm W_mm H_mm Radius_mm Area_mm2 AR_100um AR_125um",
              sorted(rows))
    return min(r[-2] for r in rows), min(r[-1] for r in rows)


def inspect(name, board, archive, reports, sites):
    """Open and check the actual inner CAM zip after compression."""
    dim, count, radius, paste, nodes = SPECS[name]
    layers = layer_functions(name)
    files = [f"{name}-{layer}.gbr" for layer in layers] + [f"{name}-{n}.drl" for n in ("PTH", "NPTH")]
    with ZipFile(archive) as z:
        match(files, z.namelist(), "CAM zip manifest")
        images = {code: films.parse(z.read(f"{name}-{code}.gbr").decode(), func)
                  for code, func in layers.items()}
        drills = [h for kind in ("PTH", "NPTH") for h in
                  films.holes(z.read(f"{name}-{kind}.drl").decode(), kind == "PTH", count)]
    drilled = check_holes(board, drills)
    write_csv(reports/"Holes.csv", "Type Ref Pin X_mm Y_mm W_mm H_mm Drill_X_mm Drill_Y_mm "
              "Abs_error_X_mm Abs_error_Y_mm", drilled)
    rows, stack = [], []
    for code, image in images.items():
        layer = board.GetLayerID(code.replace("_", "."))
        edge, delta = "", ""
        if code.endswith("_Cu"):
            copper(board, layer, image)
            stack.append(image)
        elif code.endswith(("_Mask", "_Paste")):
            edge, delta = openings(board, layer, image, DNP[name])
        elif code == "Edge_Cuts":
            check_outline(image, dim, radius)
        else:
            assert code.endswith("_Silkscreen") and image.strokes
        a = image.extent()
        if not a:
            assert code == "B_Paste" and not paste[1]
        else:
            margin = min(a[0], a[1], dim[0]-a[2], dim[1]-a[3])
            assert margin >= (.2 if code.endswith("_Cu") else 0), (code, a, margin)
        rows.append((code, image.function, len(image.flashes), len(image.strokes), len(image.regions),
                     *(a or ("", "", "", "")), edge, delta))
    write_csv(reports/"Layers.csv", "Image FileFunction Flashes Strokes Regions Left_mm Top_mm "
              "Right_mm Bottom_mm Max_opening_bound_delta_mm Max_opening_area_delta_percent", rows)
    dims = dimensions_report(images, drills)
    ar = stencil(name, images, sites, reports)
    write_csv(reports/"Minimums.csv", "Measurement Minimum_mm Screen_mm", dims)
    routes = []
    for img in stack:
        lengths, angles = [], []
        for t in img.strokes:
            dx, dy = (abs(b-a) for a, b in zip(t.start, t.end))
            assert max(dx, dy) > 0 and min(dx, dy, abs(dx-dy)) < 1e-6, t
            angles.append("H" if dy == 0 else "V" if dx == 0 else "D")
            lengths.append(math.hypot(dx, dy))
        routes.append((img.function, len(lengths), *(angles.count(k) for k in "HVD"),
                       round(sum(lengths), 6), round(min(lengths), 6) if lengths else "",
                       sum(v < .25 for v in lengths)))
    write_csv(reports/"Routes.csv", "FileFunction Traces Horizontal Vertical Diagonal "
              "Planar_length_mm Shortest_mm Below_0.25_mm", routes)
    # Different grids check sampling sensitivity. Vector parity above is exact.
    for scale in (40, 64):
        assert films.continuity(stack, dim, drills, resolution=scale) == nodes
    # Adversarial tests operate only on copies held in memory.
    shifted = [drills[0]._replace(x=drills[0].x+.002), *drills[1:]]
    require_failure(lambda: check_holes(board, shifted), "drill moved by 2 um")
    front = images["F_Paste"]
    missing = replace(front, flashes=front.flashes[:-1])
    require_failure(lambda: openings(board, k.F_Paste, missing, DNP[name]), "missing stencil window")
    stray = next(a for a in stack[0].flashes if a.ref and any(
        s["Ref"] == a.ref and s["Operation"] == ("DNP" if DNP[name] else "Wire") for s in sites))
    extra = replace(front, flashes=front.flashes+[stray._replace(pin="", net="")])
    require_failure(lambda: openings(board, k.F_Paste, extra, DNP[name]), "paste on excluded pad")
    if name == "Inverter":
        cut = [s for s in stack[0].strokes if s.net != "/CANH"]
        bridge = Stroke((27.5, 3.), (31.5, 3.), .4, "/CANL")
        for strokes in (cut, stack[0].strokes+[bridge]):
            modified = replace(stack[0], strokes=strokes)
            require_failure(lambda: films.continuity([modified, *stack[1:]], dim, drills), "open or short")
    stats = {
        "board": name, "width_mm": dim[0], "height_mm": dim[1], "layers": count, "radius_mm": radius,
        "tracks": sum(len(f.strokes) for f in stack), "zones": sum(len(f.regions) for f in stack),
        "planar_length_mm": round(sum(row[5] for row in routes), 4),
        "holes": dict(sorted(Counter(d.kind for d in drills).items())), "x2_groups": nodes,
        "max_drill_error_per_axis_mm": max(max(r[-2:]) for r in drilled),
        "front_paste": paste[0], "back_paste": paste[1], "min_area_ratios_100_125_um": ar,
        "minimum_mm": dict((r[0], r[1]) for r in dims)
    }
    (reports/"Readback.json").write_text(json.dumps(stats, indent=2)+"\n")
    return images, drills, stats
