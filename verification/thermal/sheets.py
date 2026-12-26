"""DP2 multiport extraction from DP1 review/sheets.py, extended for two masks and via fields. KiCad 9, NumPy, SciPy."""
from math import pi
import re
from data import POWER, save
import pcbnew as k
import numpy as np
from scipy import sparse as sp

LAYERS = (k.F_Cu,k.In1_Cu,k.In2_Cu,k.In3_Cu,k.In4_Cu,k.B_Cu)
Z = (0., .27, .52, .99, 1.24, 1.51)
RHO = 1.724e-8*(1+.00393*80)
SHEET = 1000*RHO/70e-6  # mOhm
PORTS = {
    'L_IN': ['J589.1','R591.1','R592.1'],
    'L1_IN': ['R591.4','L501.1'],
    'L2_IN': ['R592.4','L502.1'],
    'SW1': ['L501.2','Q502.5','Q503.1 Q503.2 Q503.3'],
    'SW2': ['L502.2','Q602.5','Q603.1 Q603.2 Q603.3'],
    'LEG_H': ['D503.1 D503.3','Q503.5','Q603.5'],
    'HV_LOCAL': ['D503.2','D504.1 D504.3','R580.1']+[f'C50{i}.1' for i in range(4,10)],
    'CAP_P': ['R580.4','C502.1'],
    'OUT_AN': ['D504.2','J553.1'],
    'PGND': ['J552.1','Q502.1 Q502.2 Q502.3','Q602.1 Q602.2 Q602.3','J571.1',
             'J554.1','C502.2']+[f'C50{i}.2' for i in range(4,10)],
}


def solve(board, net, step, cooling, coverage, feed):
    """Four-neighbour grid as in consolidation/limits/input, six-layer multiport solve."""
    ports = PORTS[net]
    terminals = {p:i for i,row in enumerate(ports) for p in row.split()}
    x, y = (np.arange(a+step/2,b,step) for a,b in ((0.,68.),(-29.,56.)))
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
    barrels, holes = [], []
    thermal = net in ('SW1','SW2')
    fill = {}
    if thermal:
        # Drain land from the saved footprint, restricted to the exposed pad.
        target = ports[1].split('.')[0]
        pads = board.FindFootprintByReference(target).Pads()
        centre, = [k.ToMM(p.GetPosition()) for p in pads if p.GetNumber()=='5'
                   and k.ToMM(p.GetSize())==(4.5,4.7)]
        assert centre == ((45.825 if net=='SW1' else 62.825),25.)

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
        copper_slug = (thermal and abs(a-centre[0])+d/2<2.25
                       and abs(b-centre[1])+d/2<2.35)
        if copper_slug:
            assert len(hits)>=2 and hits[0]==(1,0.) and hits[-1][1]==Z[-1], (net,hits)
            fill[(a,b)] = d
        for (j,p),(l,q) in zip(hits,hits[1:]):
            if j != l:
                # Conductance in units of one 70 um square.
                barrels.append([j,l,pi*d*25/(70*(q-p)),d*1000/100 if copper_slug else 1.])
                holes.append((a,b,d,p,q))

    cells = grid == -1
    grid[cells] = np.arange(n,n+cells.sum())
    n += cells.sum()
    edges = []
    for a,b in [(grid[:,1:,:],grid[:,:-1,:]),(grid[:,:,1:],grid[:,:,:-1])]:
        ok = (a>=0)&(b>=0)&(a!=b)
        edges.append(np.vstack([a[ok],b[ok],np.ones(ok.sum())]))
    if barrels:
        edges.append(np.array(barrels).T[:3])
    a,b,g = np.hstack(edges)
    lap = operator(a,b,g,n)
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
    if net in ('L_IN','L1_IN','L2_IN','SW1','SW2'):
        probes = ([(6.,6.)] if net=='L_IN' else [(7.2,0.),(0.,7.2)] if thermal else [(7.2,)])
        for probe in probes:
            potential = np.zeros(n)
            potential[live] = v@probe
            power = 0.
            for axis in (1,2):
                delta = np.diff(potential[grid],axis=axis)
                valid = np.diff((grid>=0).astype(int),axis=axis)==0
                delta = abs(delta*valid)
                power += np.sum(delta**2)
                idx = np.unravel_index(np.argmax(delta),delta.shape)
                z,iy,ix = idx
                peak = float(delta[idx])
                feed.append(dict(net=net,grid_mm=step,port_A='/'.join(map(str,probe)),
                              direction='v' if axis==1 else 'u',layer=board.GetLayerName(LAYERS[z]),
                              u=x[ix]+(axis==2)*step/2,v=y[iy]+(axis==1)*step/2,
                              section_mm2=.07*step,peak_cell_A=peak,peak_A_mm2=peak/(.07*step)))
            if barrels:
                j,l,f,_ = np.array(barrels).T
                dV = potential[j.astype(int)]-potential[l.astype(int)]
                power += np.sum(f*dV**2)
                densities = abs(f*dV)/(.025*pi*np.array(holes)[:,2])
                ix = np.argmax(densities)
                u,w,diam,p,q = holes[ix]
                feed.append(dict(net=net,grid_mm=step,port_A='/'.join(map(str,probe)),
                              direction='via',layer=f'{p} to {q} mm',u=u,v=w,section_mm2=.025*pi*diam,
                              peak_cell_A=abs(f[ix]*dV[ix]),peak_A_mm2=densities[ix]))
            assert abs(power*SHEET-probe@matrix@probe)<1.e-5,(net,power)
    if thermal:
        assert len(fill)==12 and set(fill.values())=={.35}
    if thermal or net=='LEG_H':
        thermal_ports(net,step,x,y,grid,n,a,b,g,barrels,live,v,matrix,fill,cooling,coverage)
    return matrix


def operator(a,b,g,n):
    return sp.coo_matrix((np.r_[g,g,-g,-g],(np.r_[a,b,a,b],np.r_[a,b,b,a])),
                         shape=(n,n)).tocsr()


# Perimeter of both thermal interfaces on Power in station coordinates.
def patches(net):
    if net=='LEG_H':
        return [(0,x,135.2,x+4.6,136.9) for x in (37.75,20.75)]
    dx = 0 if net=='SW1' else 17
    dy = .45 if net=='SW1' else 0.
    end = 134.45 if net=='SW1' else 134.2
    return [(0,29.-dx,135.2,34.2-dx,137.7), (5,28.5-dx,129.4+dy,33.9-dx,end)]


def thermal_ports(net,step,x,y,grid,n,a,b,g,barrels,live,v,matrix,fill,cooling,coverage):
    """Kron reduce the switch copper to five terminals, retaining coupling.
    Represent the upper/lower compound paths by distributed contact branches.
    Partition Joule power by the same linear map. Both upper drains share a third reduction.
    """
    assert matrix.shape==(2,2)
    live[0] = True
    contact_nodes = []
    for z,x0,y0,x1,y1 in patches(net):
        # Fractional boundary cells. Total contacting area can only fall.
        dx = np.maximum(0,np.minimum(x1,77-x+step/2)-np.maximum(x0,77-x-step/2))
        dy = np.maximum(0,np.minimum(y1,107+y+step/2)-np.maximum(y0,107+y-step/2))
        weights = np.outer(dy,dx)
        use = (weights>1.e-10)&(grid[z]>=0)&live[grid[z]]
        area = weights[use]
        contact_nodes.append((grid[z][use],area))
        filled = sum(pi*d*d/4 for d in fill.values())
        coverage.append(dict(net=net,grid_mm=step,face='F' if z==0 else 'B',
            X0=x0,Y0=y0,X1=x1,Y1=y1,area_mm2=weights.sum(),covered_mm2=area.sum(),
            covered_frac=area.sum()/weights.sum(),drain_vias=len(fill),Cu_mm2_filled=filled))
        assert area.sum()>.6*weights.sum(), coverage[-1]

    # Normalized electrical solutions for 1 A charge and 1 A delivery. Assign
    # half of each edge's I²R at either end for the hot-sheet power projection.
    potential = np.zeros((n,2))
    live[0] = False
    potential[live] = v
    live[0] = True
    i,j = a.astype(int),b.astype(int)
    dv = potential[i]-potential[j]
    edge = np.column_stack((dv**2,dv[:,0]*dv[:,1]))*(g*SHEET)[:,None]
    heat = np.zeros((n,3))
    np.add.at(heat,i,edge/2)
    np.add.at(heat,j,edge/2)
    expected = np.r_[matrix.diagonal(),matrix[0,1]]
    assert np.allclose(heat.sum(axis=0),expected,atol=1e-7)
    keep = np.r_[0,1,2,n,n+1]
    interior = np.flatnonzero(live)[3:]
    for mode,k_tim,mask,packed in [('screen',6,.010,True),('plated',6,.010,False),
                                   ('k8',8,.010,True),('k10',10,.010,True),
                                   ('mask25',6,.025,True),('mask25k10',10,.025,True),
                                   ('oldgap',6,.010,True),('adverse',3,.035,False)]:
        # Thermal Cu conductance of one square. For DC take plating only.
        G = g*385*70e-6
        if packed and barrels:
            G[-len(barrels):] *= np.array(barrels)[:,3]
        M = operator(i,j,G,n+2)
        for m,(nodes,areas) in enumerate(contact_nodes):
            gap = .175 if m==0 or net=='LEG_H' else .450
            if mode=='oldgap': gap -= .080
            Gcontact = .001*areas/(mask/.3+gap/k_tim)
            M += operator(nodes,np.full(len(nodes),n+m),Gcontact,n+2)
        C = M[interior][:,keep]
        # Temperatures on all interior nodes for each imposed boundary.
        Y = -sp.linalg.splu(M[interior][:,interior].tocsc()).solve(C.toarray())
        assert np.max(abs(Y.sum(axis=1)-1))<1.e-7 and Y.min()>-1.e-7
        U = M[keep][:,keep].toarray()+C.T@Y
        assert np.max(abs(U-U.T))<1.e-7 and np.max(abs(U.sum(axis=1)))<1.e-7
        W = np.vstack([heat[:3],np.zeros((2,3))])+Y.T@heat[interior]
        assert np.max(abs(W.sum(axis=0)-expected))<1.e-7
        labels = (('anode','upper1','upper2','ceramic1','ceramic2') if net=='LEG_H' else
                  ('blade','drain','source','tile','shoe'))
        for p,label in enumerate(labels):
            cooling.append(dict(net=net,grid_mm=step,case=mode,index=p,port=label,
                         G0_W_K=U[p,0],G1_W_K=U[p,1],G2_W_K=U[p,2],G3_W_K=U[p,3],
                         G4_W_K=U[p,4],R11_mOhm=W[p,0],R22_mOhm=W[p,1],R12_mOhm=W[p,2]))


def main():
    board = k.LoadBoard(str(POWER))
    assert board.GetCopperLayerCount()==6
    # Guard the exact layer-centre distances, including both mask thicknesses.
    text = POWER.read_text().split('(stackup',1)[1].split('(copper_finish',1)[0]
    stack = [float(t) for t in re.findall(r'\(thickness ([0-9.]+)\)',text)[:13]]
    assert stack==[.01,.07,.2,.07,.18,.07,.4,.07,.18,.07,.2,.07,.01], stack
    assert abs(sum(stack)-1.6)<1e-6
    data,cooling,coverage,feed = [],[],[],[]
    for h in (.125,.10):
        for net,ports in PORTS.items():
            matrix = solve(board,net,h,cooling,coverage,feed)
            print(h,net,np.diag(matrix).round(4),flush=True)
            for i,f in enumerate(ports[1:]):
                for j,t in enumerate(ports[1:]):
                    data.append(dict(grid_mm=h,net=net,common=ports[0],from_port=f,to_port=t,
                                     hot_mOhm=matrix[i,j]))
    save('Sheets',data)
    save('Coverage',coverage)
    save('Feed',feed)
    save('Switch',cooling)


if __name__=='__main__':
    main()
