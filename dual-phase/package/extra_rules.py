"""Replay five additional checks without changing either native project."""
import csv
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

here=Path(__file__).resolve().parent
issues=[]
for board in ('Power','Control'):
    with tempfile.TemporaryDirectory() as tmp:
        dest=Path(tmp)/board
        shutil.copytree(here.parent/'kicad'/board,dest)
        project=dest/(board+'.kicad_pro')
        settings=json.loads(project.read_text())
        rules=settings['board']['design_settings']['rule_severities']
        ignored={k for k,v in rules.items() if v=='ignore'}
        assert ignored=={'npth_inside_courtyard','pth_inside_courtyard','missing_courtyard',
                         'footprint_type_mismatch','footprint_filters_mismatch'},ignored
        for k in ignored:rules[k]='warning'
        project.write_text(json.dumps(settings))
        report=dest/'report.json'
        subprocess.run(['kicad-cli','pcb','drc','--all-track-errors','--schematic-parity',
                        '--format','json','-o',report,dest/(board+'.kicad_pcb')],
                       check=True,env=dict(os.environ,HOME=tmp))
        drc=json.loads(report.read_text())
        assert drc['coordinate_units']=='mm' and not drc['unconnected_items']
        for field in ('violations','schematic_parity'):
            for r in drc[field]:
                desc=' / '.join('{description} at {pos[x]:g},{pos[y]:g}'.format(**v) for v in r['items'])
                issues.append([board,field,r['type'],r['severity'],desc,r['description']])
stream=io.StringIO()
writer=csv.writer(stream,lineterminator='\n')
writer.writerow('board group rule level objects_mm explanation'.split())
writer.writerows(sorted(issues))
path=here/'Warnings.csv'
if sys.argv[1:]==['--write']:
    path.write_text(stream.getvalue())
elif sys.argv[1:]:
    raise SystemExit('Usage: python3 extra_rules.py [--write]')
elif path.read_text()!=stream.getvalue():
    raise SystemExit('Warning set differs. Re-examine project settings, geometry and library references.')
print(len(issues),'warnings with the five ignored categories enabled. HOLD.')
