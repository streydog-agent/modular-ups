"""Closed-form checks on the copper solver and zero-credit failure modes."""
from sheet import *
from stimulus import cases


def fixture(material):
    n=Network.__new__(Network)
    n.name='fixture'
    n.material=material
    n.ports=['start','end']
    n.holes=[]
    n.barrel=np.zeros((6,0),dtype=np.int32)
    n.vertical=np.zeros((5,0),dtype=float)
    n.grid=[np.zeros((4,4),np.int32) for _ in range(6)]
    n.windows=[(slice(None),slice(None))]*6
    n.scale=16
    return n


def strip(peak):
    n=fixture(Material())
    # 32 mm between opposing, full-edge electrode cell centres,
    # 8 mm transverse. The theoretical resistance is four squares.
    film=-np.ones((128,513+31),np.int32)
    film[:,513:]=0
    film[:,0]=1
    film[:,512]=2
    sizes=grid_nodes(film,3,peak)
    n.grid[0]=film
    n.size=np.r_[np.ones(3,np.int16),sizes]
    n.nodes=len(n.size)-1
    n.solve()
    measured=n.between(0,1)
    target=n.material.resistivity/n.material.outer*4.
    frac=abs(measured/target-1.)
    print(f'{n.nodes} cells, strip {measured*1000:.7f} mΩ, '
          f'analytic {target*1000:.7f} mΩ, error {frac*100:.4f}%')
    assert frac<(.02 if peak else 1e-8)
    currents=np.array([[10.,-10.],[-10.,10.]])
    grid=list(n.rms_field(currents,np.array([.5,.5])))
    assert abs(grid[0][3]-measured*100.)<1e-7


def pair():
    n=fixture(Material())
    via=Hole('',0.,0.,.3,.3)
    n.holes=[via,via]
    n.barrel=np.array([[1,1],[3,4],[5,6],[7,8],[9,10],[2,2]],np.int32)
    n.vertical=np.tile(via.section(n.material.wall)/
                        (n.material.resistivity*np.asarray(stack.sheet_spacing())[:,None]),(1,2))
    n.nodes=10
    n.size=np.ones(11,np.int16)
    target=sum(stack.sheet_spacing())*n.material.resistivity/via.section(n.material.wall)
    assert abs(n.solve().between(0,1)*2.-target)<1e-12
    assert np.max(np.abs(n.via_transfer+.5))<1e-10
    n.vertical[:,0]=0.
    assert abs(n.solve().between(0,1)-target)<1e-12
    n.vertical[:,1]=0.
    try:
        n.solve()
    except OpenElectrode:
        print('Two barrels, one surviving barrel and full bank open agree with analytic checks.')
    else:
        raise AssertionError('Failed to detect an open')


if __name__=='__main__':
    for k in (0,1,2):
        strip(k)
    pair()
    for c in cases():
        assert all(np.max(np.abs(i.sum(axis=1)))<1e-8 for i in c.loads.values())
        if c.scenario:
            for j,p in enumerate(c.phases,1):
                expected=p.end*(p.valley**2+p.valley*p.crest+p.crest**2)/3
                assert abs(c.rms(c.loads[f'SW{j}'][:,0])**2-expected)<1.e-8
    print('All injections balance at each transition. Phase RMS agrees with analytic triangle integrals.')
