"""Independent DC sheet model for DP1 Power. KiCad 9, NumPy, SciPy."""
import csv
from math import pi
import os
from pathlib import Path
import sys

os.environ['OPENBLAS_NUM_THREADS'] = '1'
import pcbnew as k
import numpy as np
from scipy import sparse as sp

D = Path(__file__).resolve().parent
FILE = D.parents[1]/'electronics/Power/Power.kicad_pcb'
LAYERS = (k.F_Cu,k.In1_Cu,k.In2_Cu,k.In3_Cu,k.In4_Cu,k.B_Cu)
Z = (0., .27, .52, .99, 1.24, 1.51)
RHO = 1.724e-8*(1+.00393*80)
SHEET = 1000*RHO/70e-6  # mOhm
PORTS = {
    'L_IN': ['J589.1','R591.1','R592.1'],
    'L1_IN': ['R591.4','J591.1'],
    'L2_IN': ['R592.4','J592.1'],
    'SW1': ['J551.1','Q502.5','Q503.1 Q503.2 Q503.3'],
    'SW2': ['J590.1','Q602.5','Q603.1 Q603.2 Q603.3'],
    'LEG_H': ['D503.1 D503.3','Q503.5','Q603.5'],
    'HV_LOCAL': ['D503.2','D504.1 D504.3','R580.1']+[f'C50{i}.1' for i in range(4,10)],
    'CAP_P': ['R580.4','C502.1'],
    'OUT_AN': ['D504.2','J553.1'],
    'PGND': ['J552.1','Q502.1 Q502.2 Q502.3','Q602.1 Q602.2 Q602.3','J571.1',
             'J554.1','C502.2']+[f'C50{i}.2' for i in range(4,10)],
}


def solve(board, net, step):
    """Four-neighbour grid as in consolidation/limits/input, six-layer multiport solve."""
    ports = PORTS[net]
    terminals = {p:i for i,row in enumerate(ports) for p in row.split()}
    x, y = (np.arange(step/2,b,step) for b in (68.,56.))
    grid = np.full((6,len(y),len(x)), -2, dtype=int)  # -1 internal node, -2 empty
    for z in board.Zones():
        if z.GetNetname().lstrip('/') != net or z.GetIsRuleArea():
            continue
        for l in z.GetLayerSet().Seq():
            shape = z.GetFilledPolysList(l)
            for i in range(shape.OutlineCount()):
                assert not shape.HoleCount(i)
                path = shape.Outline(i)
                pts = [k.ToMM(path.CPoint(n)) for n in range(path.PointCount())]
                mask = np.zeros(grid.shape[1:], bool)
                for (a,b),(c,d) in zip(pts,pts[1:]+pts[:1]):
                    j = (y >= min(b,d)) & (y < max(b,d))
                    if j.any():
                        cross = a+(c-a)*(y[j]-b)/(d-b)
                        mask[j] ^= x < cross[:,None]
                grid[LAYERS.index(l),mask] = -1

    def patch(a,b,w,h):
        sy = slice(*np.searchsorted(y,[b-h,b+h]))
        sx = slice(*np.searchsorted(x,[a-w,a+w]))
        return grid[:,sy,sx],x[sx][None,:]-a,y[sy][:,None]-b

    vias = []
    for t in board.GetTracks():
        if t.GetNetname().lstrip('/') != net:
            continue
        a,b = k.ToMM(t.GetStart())
        if t.GetClass() == 'PCB_VIA':
            vias.append((a,b,k.ToMM(t.GetWidth(k.F_Cu))/2,k.ToMM(t.GetDrill())))
            continue
        assert t.GetClass() == 'PCB_TRACK'
        c,d = k.ToMM(t.GetEnd())
        r = k.ToMM(t.GetWidth())/2
        c,d = c-a,d-b
        g,u,v = patch(a,b,r+abs(c),r+abs(d))
        f = np.clip((c*u+d*v)/max(c*c+d*d,1e-16),0.,1.)
        g[LAYERS.index(t.GetLayer()),(u-c*f)**2+(v-d*f)**2 <= r*r] = -1

    found = set()
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNetname().lstrip('/') != net or not pad.GetNumber():
                continue
            key = fp.GetReference()+'.'+pad.GetNumber()
            if key in terminals:
                found.add(key)
            a,b = k.ToMM(pad.GetPosition())
            w,h = k.ToMM(pad.GetSize())
            assert pad.GetOrientationDegrees()%90 == 0
            if pad.GetOrientationDegrees()%180:
                w,h = h,w
            w,h = w/2,h/2
            g,u,v = patch(a,b,w,h)
            radii = {k.PAD_SHAPE_ROUNDRECT:k.ToMM(pad.GetRoundRectCornerRadius()),
                     k.PAD_SHAPE_RECT:0., k.PAD_SHAPE_CIRCLE:w, k.PAD_SHAPE_OVAL:min(w,h)}
            r = radii[pad.GetShape()]
            mask = np.maximum(abs(u)-w+r,0)**2+np.maximum(abs(v)-h+r,0)**2 <= r*r
            for i,l in enumerate(LAYERS):
                if pad.IsOnLayer(l):
                    g[i,mask] = terminals.get(key,-1)
            if pad.GetDrillSize().x and key not in terminals:
                vias.append((a,b,min(w,h),k.ToMM(pad.GetDrillSize().x)))
    assert found == set(terminals)

    m = len(ports)
    n = m
    barrels = []
    for a,b,r,d in vias:
        g,u,v = patch(a,b,r,r)
        hits = []
        mask = u*u+v*v <= r*r
        for i,z in enumerate(Z):
            section = g[i,mask]
            if not section.size or section.max() == -2:
                continue
            idx = section.max()
            assert idx < m
            if idx < 0:
                idx,n = n,n+1
            g[i,mask] = idx
            hits.append((idx,z))
        for (j,p),(l,q) in zip(hits,hits[1:]):
            if j != l:
                # Conductance in units of one 70 um square.
                barrels.append([j,l,pi*d*25/(70*(q-p))])

    cells = grid == -1
    grid[cells] = np.arange(n,n+cells.sum())
    n += cells.sum()
    edges = []
    for a,b in [(grid[:,1:,:],grid[:,:-1,:]),(grid[:,:,1:],grid[:,:,:-1])]:
        ok = (a>=0)&(b>=0)&(a!=b)
        edges.append(np.vstack([a[ok],b[ok],np.ones(ok.sum())]))
    if barrels:
        edges.append(np.array(barrels).T)
    a,b,g = np.hstack(edges)
    lap = sp.coo_matrix((np.r_[g,g,-g,-g],(np.r_[a,b,a,b],np.r_[a,b,b,a])),shape=(n,n)).tocsr()
    _,components = sp.csgraph.connected_components(lap,directed=False)
    live = components == components[0]
    assert live[:m].all(), (net,step,live[:m])
    live[0] = False
    lap = lap[live][:,live].tocsc()
    rhs = np.zeros((lap.shape[0],m-1))
    rhs[:m-1] = np.eye(m-1)
    v = sp.linalg.splu(lap).solve(rhs)
    assert abs(lap@v-rhs).max() < 1e-7
    matrix = v[:m-1]*SHEET
    assert abs(matrix-matrix.T).max() < 1e-8 and np.linalg.eigvalsh(matrix).min() > 0
    return matrix


def main():
    assert __debug__ and sys.argv[1:] in ([],['--write'])
    board = k.LoadBoard(str(FILE))
    assert board.GetCopperLayerCount() == 6
    data = [['grid_mm','net','common','from_port','to_port','hot_mOhm','release']]
    for h in (.125,.10):
        for net,ports in PORTS.items():
            matrix = solve(board,net,h)
            print(h,net,np.diag(matrix).round(4),flush=True)
            for i,f in enumerate(ports[1:]):
                for j,t in enumerate(ports[1:]):
                    data.append([h,net,ports[0],f,t,round(matrix[i,j],6),'HOLD'])
    dest = D/'Sheets.csv'
    if '--write' in sys.argv:
        with dest.open('w') as stream:
            csv.writer(stream,lineterminator='\n').writerows(data)
    else:
        with dest.open() as stream:
            assert list(csv.reader(stream)) == [list(map(str,row)) for row in data]
    print('Recomputed',len(data)-1,'matrix entries. HOLD.')


if __name__ == '__main__':
    main()
