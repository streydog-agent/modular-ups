#!/usr/bin/python3
"""Check the real schematic exports against the L3.2 functional allocation."""
import csv
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as xml

HERE = Path(__file__).resolve().parent
L32 = HERE.parents[1] / 'l32'
DESIGNS = ('InputCutoff','BoostLeg','BulkBank')

def expected():
    nets = {}
    with (L32/'electrical/intended_nets.csv').open() as f:
        for row in csv.DictReader(f):
            if row['Sheet'] in ('M05','M11'):
                nets.setdefault(row['Ref'],{})[int(row['Pin'])] = row['Net']

    # Each tuple is the original *function pin*, indexed by the new physical pad.
    remap = {'R501':(1,2,4,3),'D501':(2,1),'D502':(2,1),
             'Q502':(2,1,3),'Q503':(2,1,3),'D503':(1,2,1),'D504':(1,2,1)}
    for i in [*range(502,510),*range(512,516)]:
        remap[('C' if i<510 else 'R')+str(i)] = (1,2)
    wanted = {ref:[nets[ref][p] for p in pins] for ref,pins in remap.items()}
    for ref,drain in [('Q561',1),('Q562',2)]:
        wanted[ref] = [nets['Q501'][3]]+['ISO_SRC']*3+[nets['Q501'][drain]]
    wanted.update({'R561':['ISO_GATE','ISO_SRC'],'C551':['BOOST_IN','PGND']})
    # Check both ends of the soldered interfaces, including high-side return.
    terminals = ['SW1','PGND','OUT_AN','PGND','HV_LOCAL PGND','LO1 PGND','HO1 SW1',
                 'HV_LOCAL','PGND','BOOST_IN','PGND','L_IN','PGND','ISO_GATE',
                 'ISO_SRC','CSB1','CSA1','LV_FAST']
    for n,net in enumerate(terminals,551):
        wanted['J'+str(n)] = net.split()
    return {(ref,str(i)):net for ref,v in wanted.items() for i,net in enumerate(v,1)}

def run(*args):
    result = subprocess.run(['kicad-cli',*args],cwd=HERE,capture_output=True,text=True)
    if result.returncode:
        print(result.stdout,result.stderr)
        for arg in args:
            if arg.endswith('.rpt') and Path(arg).is_file():
                print(Path(arg).read_text())
        result.check_returncode()

def verify():
    actual = {}
    with TemporaryDirectory() as tmp:
        for name in DESIGNS:
            path = str(Path(tmp)/name)
            cfg = json.loads((HERE/(name+'.kicad_pro')).read_text())
            ds = cfg['board']['design_settings']
            assert ds['rules']['min_clearance']>=0.3 and not ds['drc_exclusions']
            run('sch','erc','--exit-code-violations','-o',path+'.erc.rpt',name+'.kicad_sch')
            run('pcb','drc','--all-track-errors','--schematic-parity',
                '--exit-code-violations','-o',path+'.drc.rpt',name+'.kicad_pcb')
            run('sch','export','netlist','--format','kicadxml',
                '-o',path+'.xml',name+'.kicad_sch')
            root = xml.parse(path+'.xml')
            for net in root.findall('./nets/net'):
                for node in net.findall('node'):
                    key = (node.get('ref'),node.get('pin'))
                    assert key not in actual, key
                    actual[key] = net.get('name').lstrip('/')
            print(name,'ERC, DRC and schematic parity passed')
    wanted = expected()
    if actual != wanted:
        for key in sorted(set(wanted)|set(actual)):
            if wanted.get(key)!=actual.get(key):
                print(key,'required',wanted.get(key),'observed',actual.get(key))
        raise ValueError('Schematic exports and pin/interface map differ')
    print(len(actual),'electrical pin assignments match the physical map')

def outline_check():
    import pcbnew as p
    board = p.LoadBoard(str(HERE/'BoostLeg.kicad_pcb'))
    pts = [(0,0),(68,0),(68,10),(48,10),(48,32),(20,32),(20,10),(0,10),(0,0)]
    required = {frozenset((a,b)) for a,b in zip(pts,pts[1:])}
    observed = {frozenset((p.ToMM(obj.GetStart()),p.ToMM(obj.GetEnd())))
                for obj in board.GetDrawings() if obj.GetLayer()==p.Edge_Cuts}
    assert observed==required, observed
    for footprint in board.GetFootprints():
        box=footprint.GetBoundingBox(False,False)
        if p.ToMM(box.GetBottom())>10:
            assert p.ToMM(box.GetLeft())>=20 and p.ToMM(box.GetRight())<=48, footprint.GetReference()
    print('T outline and component extents checked against the J105 cutouts')

def screen():
    # Bounding boxes only. Composite solids and allocations may overlap on purpose.
    boxes = {
        'InputCutoff with 3.9 mm top allowance':(9,42,16,29,124,21.5),
        'BoostLeg rail':(9,126.4,86.9,77,128,96.9),
        'BoostLeg stem':(29,126.4,64.9,57,128,86.9),
        'BulkBank substrate':(61,133.5,75,62.6,161.5,89)
    }
    print('Bounding box overlaps against the original Source1 inventory in mm')
    with (L32/'mechanical/review/Deployed_inventory.csv').open() as f:
        for r in csv.DictReader(f):
            if r['Group']!='Source1':
                continue
            a = [float(r[k]) for k in ('Xmin','Ymin','Zmin','Xmax','Ymax','Zmax')]
            for name,b in boxes.items():
                overlap = [min(a[i+3],b[i+3])-max(a[i],b[i]) for i in range(3)]
                if min(overlap)>0:
                    print(name,r['Description'],[round(d,3) for d in overlap])
    print('Hot copper sensitivity only, 100 °C resistivity, 4-way via banks')
    from math import pi
    rho = 1.724e-8*(1+.00393*80)
    # Rectangular strip proxies, dimensions in mm. Parallel current sharing
    # assumes half in each replicated power layer.
    squares = 48/(2*7) + 5/4 + 4/2 + 67/(16+7)
    via_mohm = rho*1.6e-3/(pi*.4e-3*25e-6)*1000
    for foil in (35,70):
        copper_mohm = squares*rho*1000/(foil*1e-6)
        copper_mohm += via_mohm/4*(2+6*.5**2)
        for factor in [1,1.5,2]:
            resistance_mohm = 2*2.53*factor+5
            print(f'{foil} µm foil, switch resistance multiplier {factor:.1f}, '
                  f'switch + shunt {resistance_mohm:.2f} mΩ, Cu estimate {copper_mohm:.2f} mΩ, '
                  f'total loss at 10 A DC {(resistance_mohm+copper_mohm)*.1:.3f} W vs 2 W allocation')
    for dt_us in [2,5,10]:
        L = 54.4e-6
        cut = 20 + 32 * dt_us*1e-6 / L
        peak = (cut**2+1e-6*32**2/L)**.5
        print(f'{dt_us} µs total latency, {peak:.3f} A with 1 µF downstream, '
              f'{L*peak**2*500:.3f} mJ stored')

if __name__=='__main__':
    verify()
    outline_check()
    screen()
