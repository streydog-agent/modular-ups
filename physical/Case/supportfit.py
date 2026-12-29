"""Confirm support stock, exclusion and flat contacts before bearing setup."""
from bearings import *
from sources import imported
from tempfile import TemporaryDirectory


def flat(land):
    x,y,z=land.local
    h=land.width/2.
    d=land.depth/2.
    start=z-.10 if land.upper else z
    return block(x-h,y-d,start,x+h,y+d,start+.10)


def delivered(land):
    """Bearing surfaces belong exclusively to the installed owner exchange."""
    m=imported(land.owner)
    if land.owner=='LoadAdapter':
        if land.upper:
            return m.items[land.name].shape
        if int(land.name[-1]) in OUTER:
            return m.items['Dock'+land.name[-1]].shape
        return m.items['Plinth'].shape
    return m.items[land.part].shape


def tests():
    with TemporaryDirectory() as d:
        target=Path(d)
        table(target)
        for k in ['Supports.csv','Lands.csv']:
            assert (target/k).read_bytes()==(HERE/k).read_bytes(),k
    proof()
    for item in lands():
        s=delivered(item)
        witness=flat(item)
        if item.pin:
            witness=bore(witness,recess(item))
            assert intersection(recess(item),s)<.0001,item
        contact=s.common(witness).Volume*10.
        assert abs(contact-10.*witness.Volume)<.001,(item,contact)
        print(item.name,'available',round(contact,3),'mm²',flush=True)
        if item.owner=='Station':
            continue
        if item.upper:
            assert item.z<=RESERVE[5]
        else:
            assert item.z==.50


if __name__=='__main__':
    tests()
