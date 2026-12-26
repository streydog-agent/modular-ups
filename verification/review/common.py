"""Offline DP2 evidence tables. No board or assembly writes."""
from pathlib import Path
import csv
import io
import sys

HERE = Path(__file__).resolve().parent
CAD = HERE.parents[1]/'mechanical/reports'
KICAD = HERE.parents[1]/'electronics'
THERMAL = HERE.parent/'thermal'
if not __debug__ or sys.argv[1:] not in ([],['--write']):
    raise SystemExit('Run with assertions enabled, no flags or --write to refresh evidence')


def rows(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


def table(name, header, data):
    out = io.StringIO()
    writer = csv.writer(out,lineterminator='\n')
    writer.writerow([*header.split(),'release'])
    def fmt(x):
        return round(x,6) if isinstance(x,float) else x
    for i,line in enumerate(data,1):
        assert len(line)==len(header.split()),(name,line)
        writer.writerow([*map(fmt,line),'HOLD'])
    result = out.getvalue().encode()
    file = HERE/(name+'.csv')
    if '--write' in sys.argv:
        file.write_bytes(result)
    assert file.read_bytes()==result,file
    print('Verified',name,i,'rows. HOLD.',flush=True)
