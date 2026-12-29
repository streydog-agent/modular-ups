"""Shared direct-mount hardware. Absolute S01 frame, millimetres."""
from pathlib import Path
import sys
import io
import csv
from rail import Rail,locks
from datums import HERE
from solid import Model


def exchanges():
    # Both bridge sets are counted once. At deployment, the long rear
    # bridge transfers from Aguard to the INV-to-A operating joint.
    items={
        'INV':Rail('INV').build(),
        'INVguard':Rail('INVguard').build(),
        'INVlock':locks('INV','Front'),
        'INVrear':locks('INVguard','Rear'),
        'Aguard':Rail('Aguard').build(),
        'Aguardlock':locks('Aguard','Front'),
        'Aguardrear':locks('Aguard','Rear'),
    }
    for name,model in items.items():
        model.name=name
    return items


def manifest(items):
    buf=io.StringIO()
    w=csv.writer(buf,lineterminator='\n')
    w.writerow('Assembly Group Instance Part Description Material Process Solids Volume_mm3 '
               'X0_mm Y0_mm Z0_mm X1_mm Y1_mm Z1_mm RGB Source Motion Note State'.split())
    for item in items.values():
        w.writerows(item.rows())
    return buf.getvalue()


def write_step(items,*,write=False):
    folder=HERE/'Exchange'
    for name,model in items.items():
        file=folder/(name+'.step')
        assert model.check()==([],[])
        if write:
            model.export(file)
        count,vol=model.verify_step(file)
        print(name,count,round(vol,3),'mm³ read back',flush=True)
    file=folder/'Parts.csv'
    if write:
        file.write_text(manifest(items))
    assert file.read_text()==manifest(items)


if __name__=='__main__':
    write_step(exchanges(),write=sys.argv[1:]==['--write'])
