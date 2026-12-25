"""Map populated Control packages onto project-local FreeCAD study shapes."""
from pathlib import Path
import csv
HERE=Path(__file__).resolve().parent

def models():
    rows=csv.DictReader((HERE/'placement.csv').open())
    result={}
    for p in rows:
        r=p['Ref']
        if r.startswith(('J','TP')):continue
        part=p['Footprint'].split(':')[1]
        group=p['origin']
        face='B_'+p['allowance_mm'] if group in ('aux','phase') else 'F'
        result[r]=face+'_'+part
    return result

def install(board):
    import pcbnew
    packages=models()
    for f in board.GetFootprints():
        f.Models().clear()
        ref=f.GetReference()
        if ref in packages:
            m=pcbnew.FP_3DMODEL()
            m.m_Filename='${KIPRJMOD}/Shapes/'+packages.pop(ref)+'.step'
            f.Models().push_back(m)
    assert not packages
