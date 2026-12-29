"""KiCad 9 board primitives for the distributed station Power layout."""
import csv
from collections import defaultdict
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

import pcbnew as pcb

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCH = ROOT / 'electronics/Power'
SYS = Path(os.environ.get('KICAD9_FOOTPRINT_DIR', '/usr/share/kicad/footprints'))
sys.path.insert(0, str(HERE.parent / 'routing'))
from router import Routing, rect

WIDTH, HEIGHT = 160., 100.
MOUNTS = {'H551': (4, 4), 'H552': (156, 4), 'H553': (4, 96), 'H554': (156, 96)}
DNP = {'JP401', 'R91701', 'R97700', 'R97701', 'R97702', 'R90188', 'R90190', 'R90198'}
PAIRING = list(csv.DictReader((ROOT/'docs/relay-pairs.csv').read_text().splitlines()))
POP = {r['Ref']: r for r in csv.DictReader((SCH/'Population.csv').read_text().splitlines())}
PADS = {r['Ref']: r['Footprint'] for r in csv.DictReader((SCH/'Pads.csv').read_text().splitlines())}
SHIFT = {'H553', 'H554'}
def pt(x, y):
    return pcb.VECTOR2I(round(x*1e6), round(y*1e6))


mm = pcb.FromMM
F, I1, I2, I3, I4, B = (pcb.F_Cu, pcb.In1_Cu, pcb.In2_Cu,
                          pcb.In3_Cu, pcb.In4_Cu, pcb.B_Cu)
CU = [F, I1, I2, I3, I4, B]


def xy(v):
    return v.x/1e6, v.y/1e6


def bounds(box):
    return (*xy(box.GetPosition()), *xy(box.GetEnd()))


def source(fp):
    lib, name = fp.split(':')
    local = SCH / (lib+'.pretty')
    return (local if local.is_dir() else SYS/(lib+'.pretty'))/(name+'.kicad_mod')


def export_xml(target):
    subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '--format', 'kicadxml',
                    '-o', str(target.resolve()), 'Power.kicad_sch'],
                   cwd=SCH, check=True)


def fresh(xml, *, artwork=True, library=HERE):
    """Read every electrical instance, pad and native path directly from KiCad."""
    doc = ET.parse(xml)
    top = re.search(r'\(uuid "([^"]+)"\)', (SCH/'Power.kicad_sch').read_text())[1]
    pcb.KIID.SeedGenerator(4505170)
    b = pcb.BOARD()
    b.SetCopperLayerCount(6)
    title = pcb.TITLE_BLOCK()
    title.SetTitle('P01  /  Distributed station  /  Power')
    title.SetCompany('Modular UPS')
    title.SetRevision('Layout review  /  HOLD')
    b.SetTitleBlock(title)
    nets = {}
    for row in doc.findall('nets/net'):
        name = row.get('name')
        net = pcb.NETINFO_ITEM(b, name)
        b.Add(net)
        for node in row.findall('node'):
            key = node.get('ref'), node.get('pin')
            assert key not in nets
            nets[key] = (net, node.get('pinfunction', ''), node.get('pintype', ''))
    assert len(nets) == 706
    comps = {c.get('ref'): c for c in doc.findall('components/comp')}
    assert comps.keys() == PADS.keys() == POP.keys() and len(comps) == 290
    used = set()
    cache = {}
    for ref in sorted(comps.keys() | SHIFT):
        c = comps.get(ref)
        extra = ref in SHIFT
        fp = PADS['H551' if extra else ref]
        if not extra:
            assert fp == c.findtext('footprint')
        lib, name = fp.split(':')
        folder = library/(lib+'.pretty') if artwork else source(fp).parent
        if fp not in cache:
            cache[fp] = pcb.FootprintLoad(str(folder), name)
        f = cache[fp].Duplicate()
        assert f, fp
        f.SetFPID(pcb.LIB_ID(lib, name))
        f.SetReference(ref)
        if artwork and ref == 'C9654':
            # Identical P5 radial land. Lower profile 25SEPF220M assembly.
            f.Models()[0].m_Filename = '${KIPRJMOD}/Shapes/25SEPF220M.step'
        f.SetValue('M2.5 insulated' if extra else c.findtext('value'))
        f.SetPosition(pt(0, 0))
        f.Reference().SetVisible(False)
        f.Value().SetVisible(False)
        flags = f.GetAttributes()
        if extra:
            flags |= pcb.FP_BOARD_ONLY | pcb.FP_EXCLUDE_FROM_BOM | pcb.FP_EXCLUDE_FROM_POS_FILES
        else:
            path = '/' + top + c.find('sheetpath').get('tstamps') + c.findtext('tstamps')
            f.SetPath(pcb.KIID_PATH(path))
            props = {v.get('name'): v.get('value') for v in c.findall('property')}
            f.SetSheetname(props['Sheetname'])
            f.SetSheetfile(props['Sheetfile'])
            assert ('dnp' in props) == (ref in DNP), ref
            if 'dnp' in props:
                flags |= pcb.FP_DNP | pcb.FP_EXCLUDE_FROM_POS_FILES
                # Keep the exact library apertures and copper. The installed
                # assembly omits paste as well as components on open links.
                f.SetLocalSolderPasteMarginRatio(-.5)
            if 'exclude_from_bom' in props:
                flags |= pcb.FP_EXCLUDE_FROM_BOM | pcb.FP_EXCLUDE_FROM_POS_FILES
            if POP[ref]['Population'] != 'FIT':
                flags |= pcb.FP_EXCLUDE_FROM_POS_FILES
        f.SetAttributes(flags)
        b.Add(f)
        for pad in f.Pads():
            if not pad.GetNumber():
                continue
            key = ref, pad.GetNumber()
            net, function, kind = nets[key]
            pad.SetNet(net)
            pad.SetPinFunction(function)
            pad.SetPinType(kind)
            used.add(key)
    assert set(nets) == used
    return b


class Layout:
    def __init__(self, board):
        self.board = board
        self.f = {f.GetReference(): f for f in board.GetFootprints()}
        self.placed = set()
        self.pads = defaultdict(list)
        self.net = {}
        for ref, f in self.f.items():
            for p in f.Pads():
                self.pads[ref + '.' + p.GetNumber()].append(p)
                n = p.GetNetname()
                if n:
                    name = n.split('/')[-1]
                    assert self.net.setdefault(name, p.GetNet()).GetNetCode() == p.GetNetCode()
        self.force = []
        self.blocks = []
        self.rails = []

    def place(self, ref, x, y, angle=0, side='F'):
        """KiCad front view, projected onto the board with X right and Y down.
        At angle 0 the back footprint mirrors Y in its local coordinate system.
        """
        assert ref not in self.placed, ref
        self.placed.add(ref)
        f = self.f[ref]
        f.SetPosition(pt(x, y))
        if (side == 'B') != f.IsFlipped():
            f.Flip(f.GetPosition(), pcb.FLIP_DIRECTION_TOP_BOTTOM)
        f.SetOrientationDegrees(angle)
        return f

    def point(self, pad):
        if isinstance(pad, str):
            return xy(self.pads[pad][0].GetPosition())
        return tuple(pad)

    def n(self, pin):
        return self.pads[pin][0].GetNetname().rsplit('/', 1)[-1]

    def pin(self, ref, num, index=0):
        return xy(self.pads[f'{ref}.{num}'][index].GetPosition())

    def box(self, ref):
        f = self.f[ref]
        items = [bounds(g.GetBoundingBox()) for g in f.GraphicalItems()
                 if g.GetLayer() in (pcb.F_CrtYd, pcb.B_CrtYd)]
        if not items:
            return bounds(f.GetBoundingBox(False, False))
        if ref == 'D501':
            assert f.GetOrientationDegrees()==180 and not f.IsFlipped()
            x,y = xy(f.GetPosition())
            # The formed horizontal tab extends beyond the stock courtyard.
            items.append((x-7.74,y-22.05,x+2.66,y+.35))
        return tuple(round((min if i<2 else max)(a[i] for a in items),6) for i in range(4))

    def track(self, net, layer, width, *pts):
        """Run an explicit trace. String endpoints identify physical pads."""
        xylist = []
        if net is None:
            net = self.n(next(p for p in pts if isinstance(p, str)))
        for point in pts:
            if isinstance(point, str):
                assert net == self.n(point), (point, self.n(point), net)
            xylist.append(self.point(point))
        for a, b in zip(xylist, xylist[1:]):
            if pt(*a) == pt(*b):
                continue
            item = pcb.PCB_TRACK(self.board)
            item.SetLayer(layer)
            item.SetWidth(mm(width))
            item.SetStart(pt(*a))
            item.SetEnd(pt(*b))
            item.SetNet(self.net[net])
            self.board.Add(item)

    def via(self, net, x, y, diameter=.65, drill=.30):
        v = pcb.PCB_VIA(self.board)
        v.SetPosition(pt(x, y))
        v.SetLayerPair(F, B)
        v.SetWidth(F, mm(diameter))
        v.SetDrill(mm(drill))
        v.SetNet(self.net[net])
        self.board.Add(v)

    def polygon(self, net, layer, points, *, gap=.30, priority=2,
                neck=.25, name='', block=False, vias=False):
        zone = pcb.ZONE(self.board)
        zone.SetLayer(layer)
        zone.SetNet(self.net[net])
        zone.SetLocalClearance(mm(gap))
        zone.SetAssignedPriority(priority)
        zone.SetIslandRemovalMode(pcb.ISLAND_REMOVAL_MODE_ALWAYS)
        zone.SetMinThickness(mm(neck))
        zone.SetThermalReliefGap(mm(max(.3, gap)))
        zone.SetThermalReliefSpokeWidth(mm(max(.5, neck)))
        zone.SetPadConnection(pcb.ZONE_CONNECTION_FULL)
        if name:
            zone.SetZoneName(name)
        outline = zone.Outline()
        outline.NewOutline()
        for x, y in points:
            outline.Append(mm(x), mm(y))
        self.board.Add(zone)
        if block:
            self.blocks.append((net, [layer], points, gap, vias))
        return zone

    def line(self, layer, width, a, b):
        g = pcb.PCB_SHAPE(self.board)
        g.SetShape(pcb.SHAPE_T_SEGMENT)
        g.SetLayer(layer)
        g.SetStart(pt(*a))
        g.SetEnd(pt(*b))
        g.SetWidth(mm(width))
        self.board.Add(g)

    def outline(self):
        lines = rect(0, 0, WIDTH, HEIGHT)
        for a, b in zip(lines, lines[1:]+lines[:1]):
            self.line(pcb.Edge_Cuts, .05, a, b)
