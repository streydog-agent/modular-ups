"""Attach new evidence to frozen TDR decisions. No inferred qualification."""
import csv,os,re
from pathlib import Path
from collections import Counter
os.chdir(Path(__file__).resolve().parents[1])
def rows(path):
    with open(path) as f:return list(csv.DictReader(f))
def write(path,table):
    with open(path,'w') as f:
        w=csv.DictWriter(f,fieldnames=list(table[0]),lineterminator='\n')
        w.writeheader();w.writerows(table)
entries="""Proposed|120 V dry use, cold service, S03 omitted, S05 and keyed blank included. Larger kit separate.|electrical/README.md|Approve scope and compact bank exception. Retain loss tests and rebaseline exchange acceptance.
CAD check|Coils rerouted. Five-column shelves and coil guides. Proposed 19.968 L loaded gauge.|mechanical/packing/Cable.csv mechanical/packing/Fit.csv mechanical/packing/Envelope.csv|Gauge a populated inert kit and establish tolerance, flex, extraction and stowed strap limits.
CAD check|Housing feet and protected carrier restrain individual units. A separate recovery case takes a detached unit.|mechanical/review/Packed_inventory.csv coupon/Recovery_audit.csv|Verify supported transport, isolation, seals and restraint loads at extremes.
CAD check|Grip wedge, pivot brake and flex saddle allocated. Six 200 mm high dry gauge targets solved together.|mechanical/packing/Jaw.csv mechanical/review/Reach.csv|Validate hinge flex, approved post layouts, lock forces and safe dry separation.
CAD check|Profiles and guide timing revised. 128 cavity roles, 80 guided poses and inert coupon.|mechanical/interfaces/Capture.csv mechanical/interfaces/Logical_docks.csv coupon/Inspection.csv|Confirm wire exit, crimp tooling, force and positive locking on supplier parts.
Schematic and CAD|Two modular builds, separate J405 bias and eight-position J406. Cold bank connection protected at both ends.|mechanical/review/AC_mating.csv electrical/fixtures/connector_schedule.csv electrical/verification/cold_logic.csv|Prove fit, signal segregation, AC bonding, restart block and control power independently.
Schematic and logic|Two hardwired paths, mirror barriers, protected CAN feeds and fail-off bias requirements.|electrical/verification/stop_logic.csv electrical/verification/net_audit.md|Confirm analog defaults, isolation, selective clearing and every single failure including welds.
Schematic and logic|Starter omitted. Keyed absence and local dead proofs. NC bleed feedback and discharge controls.|controls/Guards.csv controls/Transitions.csv|Resolve safe external diagnostic supply. Require physical proof and access lock under power loss.
Blocking result|Split bank, supervised switching, higher impedance dividers and corner sweeps. Known leakage budget and response still open.|analysis/Steps.csv analysis/Rejection.csv electrical/verification/divider_budget.csv analysis/Ripple.csv|Redesign or qualify leakage, phase, timing, reachable capacitance and braking before bank acceptance.
Partial placement|Signal reference and U501 map, alternate challenge, 152 drawing positions. No PCB transfer.|floorplan/allocation.csv floorplan/stack.csv electrical/verification/continuity_screen.csv|Place remaining references. Verify channel treatment, spacing, leakage, noise, returns and inhibit levels.
Blocking result|Three coupled source temperatures and two exhaust studies. Passive middle source can exceed allowance.|analysis/Middle.csv mechanical/interfaces/Air.csv|Obtain actual loss, pressure-flow, thermal path, neighbor and blockage data. Derate or change enclosure.
Schematic and CAD|Temperature pickups on both poles and first seam, including through-current protection.|analysis/Trip.csv mechanical/interfaces/Pole_stress.csv mechanical/review/Deployed_inventory.csv|Measure lag, gradients, hot paths and interrupted energy before choosing limits.
Offline replay|91 orders and all single losses, sag, stale commands and rebound checked. No 450 W step added.|dispatch/Scenarios.csv dispatch/OrderSummary.csv dispatch/OrderTransfers.csv|Validate every allowed roster including real-time settling, decay and aged resistance.
Offline replay|Per-face, serialized mating and retirement including contacting covers.|dispatch/Wear.csv mechanical/interfaces/Wear_replay.csv|Determine actual cover contact, wear and independent lead lifetime. Verify inspection controls.
Hold|Fixture straps and omitted starter and normal links retained. No service or appliance permission.|electrical/population.csv controls/Injections.csv ../verification/issues.csv|Resolve inherited holds, especially issue 03. Independent safety review required before any physical powered stage.""".splitlines()
acts=rows('../tdr/decisions/Actions.csv');tests=rows('../tdr/brief/Verification.csv')
assert len(entries)==len(acts)==15 and len(tests)==44
for a,s in zip(acts,entries):
    typ,work,files,nxt=s.split('|')
    for path in files.split():assert Path(path).is_file(),path
    a.update({'Evidence type':typ,'L3.1 response':work,'Evidence link':files,'Remaining gate':nxt})
    assert a['State']=='OPEN'
assert Counter(f['Finding'] for f in rows('../tdr/decisions/Findings.csv'))==Counter(x for a in acts[:-1] for x in a['Findings'].split())
for v in tests:
    links=[a['ID'] for a in acts[:-1] if v['ID'] in a['Risk and tests'].split()]
    v['L3.1 actions']=' '.join(links+['A15'])
    v['Release note']='Cold change pending. Retain unplanned loss and lockout requirements.' if v['ID'] in ['V25','V26','V31','V38'] else 'Open. No hardware verification.'
    assert v['State']=='OPEN'
write('review/Actions.csv',acts);write('review/Verification.csv',tests)
print('36 individual findings, 15 actions and 44 open tests')
