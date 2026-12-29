"""Control board construction from a fresh KiCad 9 hierarchy. Coordinates in mm."""
from __future__ import annotations

from collections import defaultdict
import csv
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

import pcbnew as k
import rules
import stack

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT / 'electronics/Control'
STOCK = Path(os.getenv('KICAD9_FOOTPRINT_DIR', '/usr/share/kicad/footprints'))
sys.path.insert(0, str(HERE.parent/'routing'))
from router import Routing, rect

mm = k.FromMM
F, G1, P, I, G2, B = k.F_Cu, k.In1_Cu, k.In2_Cu, k.In3_Cu, k.In4_Cu, k.B_Cu
LAYERS = (F, G1, P, I, G2, B)
ORIGIN = (55., 70.)
GND, V3, V5, VIN = 'PGND', 'V3V3_LOCAL', 'V5_LOCAL', 'V12_LOCAL'
DNP = set('JP602 R535 R546 R8619 R31319 R91501 R91601'.split())
MOUNT = 'MountingHole:MountingHole_2.7mm_M2.5'


def rows(path):
    with path.open(encoding='utf8', newline='') as f:
        return list(csv.DictReader(f))


SITE = next(r for r in rows(HERE.parent/'Interface.csv') if r['Board']=='Control')
WIDTH, HEIGHT = (float(SITE[s]) for s in ('u_mm', 'v_mm'))
MOUNTS = {f'H{n}':tuple(map(float, xy.split()))
          for n,xy in enumerate(SITE['hole_centres_uv_mm'].split('|'), 1)}
PAIRS = [r['Control'].split('.')[0] for r in rows(ROOT/'docs/relay-pairs.csv')]
CIRCUIT = {r['Ref']:r for r in rows(SOURCE/'Netlist.csv')}
ENDPOINTS = {r['Control']:r for r in rows(SOURCE/'Endpoints.csv')}


def pt(x,y):
    return k.VECTOR2I(round((x+ORIGIN[0])*1e6),round((y+ORIGIN[1])*1e6))


def point(v):
    return round(v.x/1e6-ORIGIN[0],6),round(v.y/1e6-ORIGIN[1],6)


def box(bb):
    return (*point(bb.GetOrigin()), *point(bb.GetEnd()))


def as_mm(v):
    return v.x/1e6,v.y/1e6


def circ(x,y,r,segments=32):
    return [(x+r*math.cos(t*2*math.pi/segments),y+r*math.sin(t*2*math.pi/segments))
            for t in range(segments)]


def stock_file(lid):
    lib,name=lid.split(':')
    folder = {'C1':SOURCE.parent/'Power', 'C2':SOURCE, 'WireHands':SOURCE}.get(lib,STOCK)
    return folder/(lib+'.pretty')/(name+'.kicad_mod')


def project(folder, local_lands=None):
    folder.mkdir(exist_ok=True,parents=True)
    design = {
        'rules': rules.DIMENSIONS,
        'rule_severities':rules.SEVERITY,
        'defaults': {'silk_line_width':.15, 'silk_text_size_h':1.,
                     'silk_text_size_v':1., 'silk_text_thickness':.16},
        'drc_exclusions': [], 'meta': {'version':2},
        'track_widths': [0,.15,.18,.20,.25,.30,.35,.50,.60,.80,1.,1.5,2.],
        'via_dimensions': [{'diameter':a,'drill':b} for a,b in [(0,0),(.55,.25),(.65,.30),(.8,.4)]],
    }
    settings = {
        'meta': {'filename':'Control.kicad_pro','version':1},
        'board': {'design_settings':design},
        'net_settings': {'classes':[{
            'name':'Default', 'clearance':.15, 'track_width':.18,
            'via_diameter':.55, 'via_drill':.25, 'diff_pair_gap':.25,
            'diff_pair_width':.20, 'diff_pair_via_gap':.25, 'priority':2147483647,
        }],'meta':{'version':3}},
    }
    (folder/'Control.kicad_pro').write_text(json.dumps(settings,indent=2)+'\n')
    libs = {MOUNT}|{r['Footprint'] for r in CIRCUIT.values()}
    table=['(fp_lib_table (version 7)']
    for lid in sorted({a.split(':')[0] for a in libs}):
        if local_lands:
            base=local_lands
        else:
            base = {'C1':SOURCE.parent/'Power', 'C2':SOURCE, 'WireHands':SOURCE}.get(
                lid, chr(36)+'{KICAD9_FOOTPRINT_DIR}')
        table.append(f'  (lib (name "{lid}")(type "KiCad")(uri "{base}/{lid}.pretty")(options "")(descr ""))')
    (folder/'fp-lib-table').write_text('\n'.join(table+[')','']))


def cli(*args, strict=True):
    p = subprocess.run(['kicad-cli',*map(str,args)], text=True, capture_output=True)
    if p.returncode and strict:
        raise RuntimeError(f'{p.args} {p.stdout} {p.stderr}')
    return p.stdout


def hierarchy(folder):
    """Copy current production input unchanged next to the disposable PCB."""
    for path in [*SOURCE.glob('*.kicad_sch'),SOURCE/'Control.kicad_sym',SOURCE/'sym-lib-table']:
        shutil.copyfile(path,folder/path.name)
    xml=folder/'Control.xml'
    cli('sch','export','netlist','--format','kicadxml','-o',xml,folder/'Control.kicad_sch')
    return xml


def drc(folder):
    rules.roundtrip(folder/'Control.kicad_pcb')
    dest=folder/'drc.json'
    cli('pcb','drc','--all-track-errors','--severity-all','--schematic-parity',
        '--format','json','-o',dest,folder/'Control.kicad_pcb')
    return json.loads(dest.read_text())


def bbox_overlap(a,b,margin=0):
    x,y,u,v = a
    l,t,r,d = b
    return x < r+margin and l < u+margin and y < d+margin and t < v+margin


class Board:
    def __init__(self,xml,libs=None,models=False):
        k.KIID.SeedGenerator(118450)
        board = self.pcb=k.BOARD()
        board.SetCopperLayerCount(6)
        ds = board.GetDesignSettings()
        ds.SetAuxOrigin(pt(0,0))
        ds.SetGridOrigin(pt(0,0))
        ds.SetBoardThickness(mm(float(SITE['t_mm'])))
        ds.m_SolderMaskExpansion=mm(.025)
        ds.m_SolderMaskMinWidth=mm(.10)
        ds.m_TentViasFront=ds.m_TentViasBack=True
        title=k.TITLE_BLOCK()
        title.SetTitle('Station Control')
        title.SetCompany('Modular UPS   /   Distributed 450')
        title.SetRevision('C2 layout review 3   /   HOLD')
        board.SetTitleBlock(title)
        self.fp,self.pads,self.nets,self.pins={},{},{},defaultdict(set)
        self.placed={}
        self.courtyards={}
        self.blocks=[]
        self.complete=set()
        self.partial=defaultdict(set)
        self.branch=defaultdict(list)
        self.planes=[]
        doc=ET.parse(xml)
        self.native={}
        root=re.search(r'\(uuid "([^"]+)"\)',(SOURCE/'Control.kicad_sch').read_text())[1]
        for n in doc.findall('nets/net'):
            name=n.get('name')
            short=name.rsplit('/',1)[-1]
            net=k.NETINFO_ITEM(board,name)
            board.Add(net)
            assert short not in self.nets
            self.nets[short]=net
            for node in n.findall('node'):
                key=node.get('ref')+'.'+node.get('pin')
                assert key not in self.native
                self.native[key]=(short, node.get('pinfunction',''),node.get('pintype',''))
        assert len(self.native)==1069
        comps={c.get('ref'):c for c in doc.findall('components/comp')}
        assert comps.keys()==CIRCUIT.keys() and len(comps)==455
        cache={}
        for ref in sorted(comps.keys() | MOUNTS.keys()):
            c=comps.get(ref)
            mech=c is None
            land=MOUNT if mech else c.findtext('footprint')
            lib,name=land.split(':')
            if land not in cache:
                directory=libs/(lib+'.pretty') if libs else stock_file(land).parent
                cache[land]=k.FootprintLoad(str(directory),name)
                assert cache[land], land
            f=cache[land].Duplicate()
            f.SetFPID(k.LIB_ID(lib,name))
            f.SetReference(ref)
            f.SetValue('M2.5' if mech else c.findtext('value'))
            f.SetPosition(pt(0,0))
            f.Reference().SetVisible(False)
            f.Value().SetVisible(False)
            if mech:
                f.SetAttributes(f.GetAttributes()|k.FP_BOARD_ONLY)
                f.SetExcludedFromBOM()
                f.SetExcludedFromPosFiles()
            else:
                x=CIRCUIT[ref]
                assert x['Footprint']==land and x['Value']==f.GetValue()
                path='/'+root+c.find('sheetpath').get('tstamps')+c.findtext('tstamps')
                f.SetPath(k.KIID_PATH(path))
                props={p.get('name'):p.get('value') for p in c.findall('property')}
                f.SetSheetname(props['Sheetname'])
                f.SetSheetfile(props['Sheetfile'])
                assert ('dnp' in props)==(ref in DNP)==(x['Population']=='DNP')
                assert ('exclude_from_bom' in props)==(x['Population']=='LAND')
                if ref in DNP:
                    f.SetDNP()
                    # KiCad 9 CLI render otherwise shows a loaded part on an open link.
                    f.Models().clear()
                    f.SetLocalSolderPasteMarginRatio(-.5)
                if x['Population']=='LAND':
                    f.SetExcludedFromBOM()
                if x['Population']!='FIT':
                    f.SetExcludedFromPosFiles()
                if models and x['Population']=='FIT':
                    self.model(f,name)
            board.Add(f)
            self.fp[ref]=f
            for pad in f.Pads():
                if not pad.GetNumber():
                    continue
                key=ref+'.'+pad.GetNumber()
                assert key not in self.pads,key
                self.pads[key]=pad
                label,function,kind=self.native[key]
                pad.SetNet(self.nets[label])
                pad.SetPinFunction(function)
                pad.SetPinType(kind)
                self.pins[label].add(key)
        assert self.pads.keys()==self.native.keys()
        self.outline()
        for h,pos in MOUNTS.items():
            self.place(h,*pos)

    @staticmethod
    def model(f,name):
        models=f.Models()
        if not len(models):
            m=k.FP_3DMODEL()
            m.m_Filename=chr(36)+'{KIPRJMOD}/Shapes/'+name+'.step'
            f.Add3DModel(m)
        else:
            assert len(models)==1
            models[0].m_Filename=chr(36)+'{KIPRJMOD}/Shapes/'+name+'.step'

    def name(self,net):
        return self.nets[net].GetNetname()

    def net(self,end):
        return self.native[end][0]

    def pos(self,a):
        if isinstance(a,str):
            return point(self.pads[a].GetPosition())
        return tuple(a)

    def place(self,ref,x,y,angle=0,back=False):
        assert ref not in self.placed, ref
        f=self.fp[ref]
        f.SetPosition(pt(x,y))
        if back:
            f.Flip(f.GetPosition(),k.FLIP_DIRECTION_TOP_BOTTOM)
        f.SetOrientationDegrees(angle)
        self.placed[ref]=point(f.GetPosition())
        f.BuildCourtyardCaches()
        self.courtyards[ref]=box(f.GetCourtyard(f.GetLayer()).BBox())

    def row(self,items,x,y,dx,dy,angle=0):
        refs=items.split() if isinstance(items,str) else items
        for i,ref in enumerate(refs):
            if ref:
                self.place(ref, x+dx*i, y+dy*i, angle if isinstance(angle,(int,float)) else angle[i])

    def line(self,a,b,layer=k.F_SilkS,width=.15):
        g=k.PCB_SHAPE(self.pcb)
        g.SetShape(k.SHAPE_T_SEGMENT)
        g.SetLayer(layer)
        g.SetStart(pt(*a))
        g.SetEnd(pt(*b))
        g.SetWidth(mm(width))
        self.pcb.Add(g)

    def outline(self):
        r=1.5
        x,y=WIDTH,HEIGHT
        for a,b in (((r,0),(x-r,0)),((x,r),(x,y-r)),((x-r,y),(r,y)),((0,y-r),(0,r))):
            self.line(a,b,k.Edge_Cuts,.05)
        d=r*(1-1/math.sqrt(2))
        for a,m,b in (((0,r),(d,d),(r,0)),((x-r,0),(x-d,d),(x,r)),
                      ((x,y-r),(x-d,y-d),(x-r,y)),((r,y),(d,y-d),(0,y-r))):
            arc=k.PCB_SHAPE(self.pcb)
            arc.SetShape(k.SHAPE_T_ARC)
            arc.SetLayer(k.Edge_Cuts)
            arc.SetWidth(mm(.05))
            arc.SetArcGeometry(pt(*a),pt(*m),pt(*b))
            self.pcb.Add(arc)

    def zone(self,name,layer,outline,net=GND,*,priority=1,gap=.2,neck=.2,block=False):
        z=k.ZONE(self.pcb)
        z.SetLayer(layer)
        z.SetNet(self.nets[net])
        z.SetLocalClearance(mm(gap))
        z.SetMinThickness(mm(neck))
        z.SetZoneName(name)
        z.SetAssignedPriority(priority)
        z.SetIslandRemovalMode(k.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetPadConnection(k.ZONE_CONNECTION_FULL)
        z.SetThermalReliefGap(mm(max(.3,gap)))
        z.SetThermalReliefSpokeWidth(mm(max(.5,neck)))
        path=z.Outline()
        path.NewOutline()
        for x,y in outline:
            v=pt(x,y)
            path.Append(v.x,v.y)
        self.pcb.Add(z)
        if block:
            self.block(outline,(layer,),net=net,gap=gap)
        return z

    def block(self,poly,layers=LAYERS,net='',gap=.2,vias=True):
        self.blocks.append((poly,layers,net,gap,vias))

    def trace(self,net,layer,width,*ends,manual=False):
        pins=[p for p in ends if isinstance(p,str)]
        net=net or self.net(pins[0])
        for pin in pins:
            assert self.net(pin)==net,(pin,self.net(pin),net)
        points=list(map(self.pos, ends))
        for a,b in zip(points,points[1:]):
            dx,dy=abs(a[0]-b[0]),abs(a[1]-b[1])
            if max(dx,dy)<1e-6:
                continue
            assert min(dx,dy,abs(dx-dy))<1e-5,(net,a,b)
            t=k.PCB_TRACK(self.pcb)
            t.SetStart(pt(*a))
            t.SetEnd(pt(*b))
            t.SetLayer(layer)
            t.SetWidth(mm(width))
            t.SetNet(self.nets[net])
            self.pcb.Add(t)
        if manual:
            self.partial[net].update(pins)

    def wire(self,*ends,width=.2,layer=F,net=None):
        self.trace(net,layer,width,*ends,manual=True)

    def via(self,net,x,y,d=.55,h=.25):
        v=k.PCB_VIA(self.pcb)
        v.SetPosition(pt(x,y))
        v.SetLayerPair(F,B)
        v.SetWidth(F,mm(d))
        v.SetDrill(mm(h))
        v.SetNet(self.nets[net])
        self.pcb.Add(v)

    def drop(self,*ends,width=.25,net=None,d=.55,h=.25):
        net=net or self.net(ends[0])
        self.wire(*ends,width=width,net=net)
        self.via(net,*self.pos(ends[-1]),d,h)

    def save(self,path,partial=False):
        if partial:
            for ref in sorted(self.fp.keys()-self.placed.keys()):
                self.pcb.Remove(self.fp[ref])
        else:
            assert self.fp.keys()==self.placed.keys(),sorted(self.fp.keys()-self.placed.keys())
        assert k.SaveBoard(str(path),self.pcb,True)
        stack.inject(path)
        stack.verify(path)
        rules.persisted(path.with_suffix('.kicad_pro'))


def fill(path):
    rules.persisted(path.with_suffix('.kicad_pro'))
    board=k.LoadBoard(str(path))
    rules.effective(board)
    board.BuildConnectivity()
    k.ZONE_FILLER(board).Fill(board.Zones())
    assert k.SaveBoard(str(path),board,True)
    stack.verify(path)
    rules.persisted(path.with_suffix('.kicad_pro'))
    return board
