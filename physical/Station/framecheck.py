"""Regression of the removable two-board assembly before the end plates go on."""
from boards import installed
from comb import saddle,routes
from structure import base
from rail import Rail
from datums import HERE
from solid import *


def framecheck():
    m,c=base()
    saddle(m,c)
    c.finish(m,'Tray','Station • chassis',SHELL)
    for f,x in (('A',0.),('B',126.)):
        m.merge(Rail(f).build(),x*X,prefix=f+'_')
    assert m.check()==([],[])
    e,table=routes()
    with (HERE/'Comb.csv').open() as f:
        assert list(csv.reader(f))[1:]==[list(map(str,x)) for x in table]
    assert e.check()==([],[])
    assert not list(e.collisions(m))
    m.merge(e)
    assert not installed(m,native_steps=True)


if __name__=='__main__':
    framecheck()
