#!/usr/bin/python3
"""KiCad 9 checks, including comparison to each legacy schematic export."""
from collections import Counter, defaultdict
from math import exp, log, pi, sqrt
from pathlib import Path
from tempfile import TemporaryDirectory
import csv
import json
import os
import re
import subprocess
import xml.etree.ElementTree as ET
import pcbnew as k
import extension
rear=extension.components()

os.chdir(Path(__file__).resolve().parent)
legacy = ['guard/guard','guard/Interlock','power/InputCutoff','clock/ClockTap']
base = Path('../../boards')
assembly = Path('Control.kicad_pcb')
report = {}

def net(name):
    return name.lstrip('/')

def xmlpins(path, out):
    subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml',
                    '-o',out,path],check=True)
    pins = {}
    doc = ET.parse(out)
    for n in doc.findall('./nets/net'):
        for p in n.findall('node'):
            ident = p.get('ref')+'.'+p.get('pin')
            assert ident not in pins
            pins[ident] = net(n.get('name'))
    return pins

with TemporaryDirectory() as temp:
    tmp = Path(temp)/'report.json'
    for mode,check,suffix,options in [('sch','erc','sch',[]),('pcb','drc','pcb',
                                     ['--all-track-errors','--schematic-parity'])]:
        subprocess.run(['kicad-cli',mode,check,*options,'--severity-all','--format',
                        'json','-o',tmp,'Control.kicad_'+suffix],check=True)
        data = json.loads(tmp.read_text())
        report['kicad'] = data['kicad_version']
        if check == 'erc':
            report['erc'] = sum(len(s['violations']) for s in data['sheets'])
        else:
            for field in ('violations','unconnected_items','schematic_parity'):
                report[field] = len(data[field])
        assert not any(v for key,v in report.items() if key!='kicad'), data
    tmp = Path(temp)/'export.xml'
    expected = {}
    origins = defaultdict(list)
    for source in legacy:
        old = xmlpins(base/(source+'.kicad_sch'),tmp)
        assert not old.keys() & expected.keys()
        expected.update(old)
        for n in set(old.values()):
            origins[n].append(source)
    report['shared_nets'] = {n:v for n,v in sorted(origins.items()) if len(v)>1}
    assert set(report['shared_nets']) == {'V3V3','PGND','BR_CLEAR','BRANCH_TRIP','POWER_OK'}
    report['source_pins'] = len(expected)
    for old,new in [('TP1302','TP1205'),('TP1303','TP1207'),('TP1310','TP1204'),
                    ('TP1306','TP1208'),('TP1307','TP1206'),('J1805.1','TP1208'),
                    ('J1805.3','TP1206')]:
        assert expected.pop(old if '.' in old else old+'.1') == expected[new+'.1']
    expected['TP1805.1'] = expected.pop('J1805.2')
    expected['TP1351.1'] = expected.pop('TP1301.1')
    added=extension.expected()
    assert not expected.keys() & added.keys()
    expected.update(added)
    report["rear_pins"] = len(added)
    merged = xmlpins('Control.kicad_sch',tmp)
    assert expected == merged, expected.items() ^ merged.items()
    report['matched_schematic_pins'] = len(merged)

b = k.LoadBoard(str(assembly))
physical = {}
holes = Counter()
by_net = defaultdict(list)
for f in b.GetFootprints():
    ref = f.GetReference()
    assert f.GetLayer() == (k.B_Cu if ref in rear else k.F_Cu)
    assert f.IsDNP() == (ref=="JP602")
    for p in f.Pads():
        if not p.GetNumber():continue
        name = net(p.GetNetname())
        ident = ref+'.'+p.GetNumber()
        assert physical.setdefault(ident,name) == name
        by_net[name].append(ident)
        if p.GetDrillSize().x:
            holes[ref]+=1
        if ref.startswith(('TP','J')) and ref!='JP602':
            assert not p.IsOnLayer(k.F_Paste) and not p.IsOnLayer(k.B_Paste)
assert physical == expected, physical.items() ^ expected.items()
assert holes == {'J1801':4,'J1802':4}
report['footprints'] = len(list(b.GetFootprints()))
report['physical_pads'] = sum(map(len,by_net.values()))
report['through_pads'] = dict(sorted(holes.items()))
report['active_nets'] = sum(not n.startswith('unconnected-') for n in by_net)
report['rule_areas'] = sum(z.GetIsRuleArea() for z in b.Zones())
assert report['rule_areas'] == 4
def outline(zone, card, u=0, v=0):
    bb = card.GetBoardEdgesBoundingBox()
    poly = zone.Outline().COutline(0)
    def xy(point):
        return (round(k.ToMM(point.x)+u-round(k.ToMM(bb.GetLeft())),5),
                round(k.ToMM(point.y)+v-round(k.ToMM(bb.GetTop())),5))
    return tuple(xy(poly.CPoint(i)) for i in range(poly.PointCount()))
barrier_layers = set()
for z in b.Zones():
    if z.GetIsRuleArea():
        assert z.GetDoNotAllowTracks() and z.GetDoNotAllowPads()
        assert z.GetDoNotAllowVias() and z.GetDoNotAllowCopperPour()
        assert outline(z,b) == ((18,0),(25,0),(25,16),(45.5,16),(45.5,0),
                                (52.5,0),(52.5,23),(18,23))
        barrier_layers.add(z.GetLayer())
assert barrier_layers == {k.F_Cu,k.In1_Cu,k.In2_Cu,k.B_Cu}
grounds = [outline(z,b) for z in b.Zones()
           if z.GetLayer()==k.In1_Cu and z.GetNetname()=='PGND']
assert len(grounds)==1
assert grounds[0][4:6]==((47.9,29),(49.7,29))
assert grounds[0][10:12]==((49.7,32),(47.9,32))
def force_planes(card, u=0, v=0):
    return Counter((net(z.GetNetname()),z.GetLayer(),outline(z,card,u,v))
                   for z in card.Zones() if z.GetLayer()!=k.In1_Cu and not z.GetIsRuleArea())
old = k.LoadBoard(str(base/'power/InputCutoff.kicad_pcb'))
legacy_force = force_planes(old,49,23)
assert not legacy_force-force_planes(b)
report['cutoff_unmodified_zone_outlines_except_In1'] = sum(legacy_force.values())
raw = assembly.read_text()
stack = raw[raw.index('(stackup'):raw.index('(pad_to_mask_clearance')]
assert re.findall(r'\(thickness ([.\d]+)\)',stack) == [
    '0.01','0.07','0.28','0.07','0.74','0.07','0.28','0.07','0.01']
box = b.GetBoardEdgesBoundingBox()
report['outline_mm'] = [round(k.ToMM(box.GetWidth())),round(k.ToMM(box.GetHeight()))]
assert report['outline_mm'] == [70,106]
report['layers'] = b.GetCopperLayerCount()

# Check every legacy clock and cutoff via and track against the merged geometry.
def paths(card, u=0, v=0):
    bb = card.GetBoardEdgesBoundingBox()
    dx = k.FromMM(u-round(k.ToMM(bb.GetLeft())))
    dy = k.FromMM(v-round(k.ToMM(bb.GetTop())))
    def pos(p):
        return round(k.ToMM(p.x+dx),5),round(k.ToMM(p.y+dy),5)
    for t in card.GetTracks():
        name = net(t.GetNetname())
        if t.GetClass()=='PCB_VIA':
            yield name,pos(t.GetPosition()),t.GetWidth(k.F_Cu),t.GetDrill()
        else:
            yield name,pos(t.GetStart()),pos(t.GetEnd()),t.GetLayer(),t.GetWidth()

new = Counter(paths(b))
for source,dx,dy in [('power/InputCutoff',49,23),('clock/ClockTap',-21.5,0)]:
    old = k.LoadBoard(str(base/(source+'.kicad_pcb')))
    required = Counter(paths(old,dx,dy))
    assert not required-new, required-new
    report[source+'_matched_tracks_and_vias'] = sum(required.values())

length,segments,vias = Counter(),Counter(),Counter()
width = defaultdict(set)
for t in b.GetTracks():
    n = net(t.GetNetname())
    if t.GetClass()=='PCB_VIA':
        vias[n] += 1
    else:
        length[n] += k.ToMM(t.GetLength())
        width[n].add(k.ToMM(t.GetWidth()))
        segments[n] += 1
with open('routes.csv','w') as f:
    w = csv.writer(f,lineterminator='\n')
    w.writerow(['Net','pads','segments','vias','length_no_planes_mm','widths_mm'])
    for n in sorted(by_net):
        if not n.startswith('unconnected-'):
            w.writerow([n,len(by_net[n]),segments[n],vias[n],round(length[n],3),
                        ' '.join(map(str,sorted(width[n])))])
report['segments'] = sum(segments.values())
report['vias'] = sum(vias.values())
# Critical local circuits and filled, capped PGND via-in-pad quartet.
assert length['XO_100M'] < 5.1 and not vias['XO_100M']
assert length['AUX_SW'] < 7 and not vias['AUX_SW'] and min(width['AUX_SW'])>=.48
assert abs(length['TRIP_P']-length['TRIP_N'])<.01
assert not vias['TRIP_N'] and not vias['TRIP_P']
thermal=[v for v in new if len(v)==4 and v[0]=='PGND'
         and abs(v[1][0]-36.75)<1.72 and abs(v[1][1]-34.25)<1.72]
assert {v[1] for v in thermal}=={(36.75+u,34.25+v) for u in (-.6,.6) for v in (-.6,.6)}
report['U1802_thermal_vias']=len(thermal)
report['DNP']=['JP602']
for s in 'PN':
    report['R502_Kelvin_'+s+'_mm'] = round(length['OUT_K'+s]+length['BR_IN_'+s],3)
assert width['CLK_A']==width['CLK_B']=={.25}
assert abs(length['CLK_A']-length['CLK_B']) < .01
def zpair(h):
    z0 = 87/sqrt(4.5+1.41)*log(5.98*h/(.8*.25+.070))
    return round(2*z0*(1-.48*exp(-.96*.50/h)),2)
report['clock_pair_ohm_estimate_by_height_mm'] = {h:zpair(h) for h in (.20,.26,.28,.30)}
# Same trial as boards/power/verify.py, no heat spreading or AC model.
rho = 1.724e-8*(1+.00393*80)
squares = 48/(2*7) + 5/4 + 4/2 + 67/(16+7)
via_mohm = rho*1.6e-3/(pi*.4e-3*25e-6)*1000
copper_mohm = squares*rho*1000/(70e-6) + via_mohm/4*(2+6*.5**2)
report['cutoff_copper_mohm_estimate'] = round(copper_mohm,4)
report['cutoff_10A_DC_W_by_FET_R_multiplier'] = {
    m:round(.1*(copper_mohm+2*2.53*m+5),4) for m in (1,1.6,2,2.2)}
Path('audit.json').write_text(json.dumps(report,indent=2)+'\n')
print('Matched all retained schematic pins and physical connectivity.')
