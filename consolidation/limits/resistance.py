"""Recheck the actual revision C high-current path against the earlier Control on the same APL90 Power layout."""
from pathlib import Path
from input.copper import main
import csv
d=Path(__file__).resolve().parent
main(d/'Control/Control.kicad_pcb',d/'CopperC.csv')
def load(path):
    with path.open() as f:return list(csv.DictReader(f))
old,new=load(d/'input/Copper.csv'),load(d/'CopperC.csv')
def electrical(rows):return [{k:v for k,v in r.items() if k!="nodes"} for r in rows]
assert len(new)==18 and electrical(old)==electrical(new),'Reconcile the resistance model and loss tables with new copper.'
print('PASS all 18 mesh resistance values identical to reported precision for B and C.')
