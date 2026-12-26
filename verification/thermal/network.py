"""Coupled steady-state DP2 thermal analogue, W, K, mm.
The fan stream only touches the roof. No airflow through the electrical bay.
"""
from data import read
from air import TRIALS, solution
from functools import lru_cache
from collections import defaultdict
from math import exp
import numpy as np
from scipy import sparse as sp

FLOW = {d.case:solution(d) for d in TRIALS}
PINS = ('blade','drain','source','tile','shoe')
BUS = ('anode','upper1','upper2','ceramic1','ceramic2')


def slab(t,a,k):
    return 1000*t/(a*k)


@lru_cache(None)
def switch(grid,mode,name):
    rows = [p for p in read('Switch.csv') if float(p['grid_mm'])==grid and
            p['net']==name and p['case']==mode]
    assert tuple(p['port'] for p in rows)==(BUS if name=='LEG_H' else PINS)
    u = np.array([[float(p[f'G{q}_W_K']) for q in range(5)] for p in rows])
    assert np.max(abs(u.sum(axis=1)))<3e-6 and np.max(abs(u-u.T))<1.e-6
    return u, np.array([[float(p['R11_mOhm']),float(p['R22_mOhm']),float(p['R12_mOhm'])] for p in rows])


@lru_cache(None)
def face(a,b):
    row, = [p for p in read('Interfaces.csv') if p['lower']==a and p['upper']==b]
    assert float(row['gap_mm'])==0.
    return float(row['face_mm2'])


class Network:
    def __init__(self):
        self.terms = defaultdict(float)
        self.watts = defaultdict(float)

    def link(self,a,b,r):
        assert r>0
        self.terms[a,a] += 1/r
        if b is not None:
            self.terms[b,b] += 1/r
            self.terms[a,b] -= 1/r
            self.terms[b,a] -= 1/r

    def solve(self):
        nodes = {a:i for i,a in enumerate(dict.fromkeys(a for a,b in self.terms))}
        i,j,g = zip(*[(nodes[a],nodes[b],g) for (a,b),g in self.terms.items()])
        A = sp.coo_matrix((g,(i,j)),shape=(len(nodes),len(nodes))).tocsc()
        assert set(self.watts)<=nodes.keys()
        load = np.array([self.watts[a] for a in nodes])
        temp = sp.linalg.spsolve(A,load)
        assert np.max(abs(A@temp-load))<1e-7
        return dict(zip(nodes,temp))


def roof(net,flow,factor,fan,wall,body):
    """5 mm S05 rear plate. Bilinear thermal links to adjacent cells.
    Advance the individual streams in +Y with local exponential effectiveness.
    Thermal conductance to the body is an explicit independent sensitivity.
    """
    nx,ny = 13*factor,16*factor
    dx,dy = 78/nx,92/ny
    c = flow['mcp_W_K']
    blocked = flow['fins']-1-flow['open']
    left = 7.3+71.4*blocked/(flow['fins']-1)
    net.streams = []
    net.link('case',None,wall)
    for i in range(nx):
        # Failed channels form a contiguous blind strip under the low-X bridge.
        part = max(0.,min(78.7,4+(i+1)*dx)-max(left,4+i*dx))/(78.7-left)
        net.streams.append((i,part,ny))
        for j in range(ny):
            p = (i,j)
            if i: net.link(p,(i-1,j),slab(dx,dy*5,167))
            if j: net.link(p,(i,j-1),slab(dy,dx*5,167))
            edge = (dx if j in (0,ny-1) else 0)+(dy if i in (0,nx-1) else 0)
            if edge:
                net.link(p,'case',body*2*(78+92)/edge)
            if not c or not part:
                continue
            # q = mcp*(1-exp(-UA/mcp))*(Tw-Tin), Tin is the sum of
            # all preceding wall contributions plus decayed inlet heat.
            e = exp(-flow['UA_W_K']/c/ny)
            g = c*part*(1-e)
            net.terms[p,p] += g
            for t in range(j):
                net.terms[p,(i,t)] -= g*(1-e)*e**(j-1-t)
            net.watts[p] += g*e**j*fan/c

    def patch(key,x,y,r):
        u = max(0,min(nx-1,(x-4)/dx-.5))
        v = max(0,min(ny-1,(y-68)/dy-.5))
        for i in (int(u),int(u)+1):
            for j in (int(v),int(v)+1):
                w = (1-abs(i-u))*(1-abs(j-v))
                if w>1.e-12:
                    net.link(key,(i,j),r/w)
    return patch


def simulate(b,duct='installed',mode='screen',subset=False,split=1.,scale=1,
             seam_A=None,fixed=False,blade=12.,without='',can=.214):
    flow = FLOW[duct]
    grid = b['grid_mm']
    adverse = mode=='adverse'
    k = {'adverse':3,'k8':8,'k10':10,'mask25k10':10}.get(mode,6)
    contact = 3. if adverse else .5
    net = Network()
    W = net.watts
    # All fan heat goes into the incoming stream, or into the case at stall.
    fan = 2.76 if flow['CFM'] else 0.
    wall = 4 if adverse or not fan else 2.2
    # Independent retained input, inclusive of Control and gate conversion.
    # Subset excludes unplaced protections plus upstream/export networks.
    retained = 6.25 if subset else 13.63775
    excluded = sum(b[k+'_W'] for k in ('contacts','boost','export')) if subset else 0.
    if seam_A is None:
        seam_A = 3*b['DC_W']/48
    seam = 2*seam_A**2*(.001 if b['wear']=='worn' else .0002)
    total = b['input_loss_W']+retained+seam-excluded+(can-b['C502_W'])
    if fixed:
        # Boundary trial only, set the case and contact points isothermal.
        net.link('case',None,1.e-6)
        def patch(key,x,y,r):
            net.link(key,None,r)
    else:
        patch = roof(net,flow,scale,fan,wall,.8 if adverse else .25)

    # Collector path to the 5 mm plate mid-plane. Share two roof footprints.
    cap = face('MP_CapBond','MECH_Cooler')
    foot = face('MP_CollectorBond','MECH_Cooler')
    for x in (17.,34.):
        patch('cap',x,132.5,2*(slab(.2,cap,k)+slab(2.5,cap,167)))
    # The common vertical web starts at 0.90 × 6.4 and broadens to 13.4.
    # Take the narrow section over the whole rise. Include the flange reach.
    patch('shoe2',9.5,126.,slab(6.15,6.4*1.85,385)+slab(8.35,.9*6.4,385)+
          slab(1.75,1.2*7,385)+slab(.2,foot,k)+slab(2.5,foot,167))
    net.link('shoe1','shoe2',sum(slab(dx,1.85*w,385) for dx,w in
                               ((2.8,6.4),(9.6,3.15),(4.6,4.8))))
    def sheet(name,nodes,weights):
        U,H = switch(grid,mode,name)
        heat = H@np.asarray(weights)
        heat *= b['sheet_factor']*.001
        assert abs(sum(heat)-b[name+'_W'])<1.e-6
        for i,a in enumerate(nodes):
            W[a] += heat[i]
            for j,t in enumerate(nodes[:i]):
                if U[i,j]<0:
                    net.link(a,t,-1/U[i,j])

    def ceramic(prefix,node):
        tile = face('MP_'+prefix+'_Tile','MP_'+prefix+'_Top')
        net.link(node,'cap',slab(.50,tile,140)+slab(.1,tile,k)+
                 slab(5.525,tile,385)+contact)

    # Both upper devices share LEG_H; retain the cross-current loss term
    # when two delivery intervals overlap. No credit for the diode leads.
    sheet('LEG_H',BUS,[b['leg1_deliver_ms_A2'],b['leg2_deliver_ms_A2'],2*b['overlap_A2']])
    for n in (1,2):
        coil = f'L50{n}'
        low,high = f'Q{n+4}02',f'Q{n+4}03'
        fraction = split
        if split=='shared':
            # Charge all crest overlap to the low-side switch. Split the two
            # Qoss terms and the recovery penalty equally as a sensitivity.
            fraction = .5+.5*b[f'overlap{n}_W']/b[f'Switch{n}_W']
        W[low] += b[low+'_W']+fraction*b[f'Switch{n}_W']
        W[high] += b[high+'_W']+(1-fraction)*b[f'Switch{n}_W']
        for q in (low,high):
            pad = face('DP2_'+q,'MP_'+q+'_Upper')
            net.link(q,'cap',20+contact+slab(.30,pad,k)+slab(4.65,pad,385))

        # Thermal and electrical sheet reductions on exactly the same nodes.
        nodes = [s+str(n) for s in PINS[:-1]]+[f'pickup{n}']
        sheet(f'SW{n}',nodes,[b[f'leg{n}_charge_ms_A2'],b[f'leg{n}_deliver_ms_A2'],0.])
        net.link(low,nodes[1],.8)
        net.link(high,f'upper{n}',.8)
        if without!='tile':
            ceramic(f'SW{n}',nodes[3])
        if without not in ('tile','upper'):
            ceramic(f'LEG{n}',f'ceramic{n}')
        # The sheet incorporates the distributed rear mask and gap pad.
        # Connections to the actual shoe are joined below, including added
        # contact loss. The pickup itself is a distinct node.
        if blade:
            net.link(nodes[0],coil,blade)

        W[coil] = sum(b[f'{coil}_{term}_W'] for term in ('dc','ac','core'))
        # Bed to arch to floor. Smaller central section includes both feet.
        bed = face('MP_'+coil+'_Bed','DP2_'+coil)
        legs = sum(face('MECH_Base','MP_'+coil+'_Bond'+s) for s in ('A','B'))
        r = (slab(.8,bed,1.5 if adverse else 3)+slab(55.51,legs,167)+
             slab(.20,legs,1 if adverse else 2)+slab(2,legs,167))
        net.link(coil,'floor',r+(12. if adverse else 4.))
        d = f'D50{n+2}'
        tab = face('DP2_'+d,'MP_'+d+'_Pad')*(.5 if adverse else .8)
        W[d] = b[d+'_W']
        net.link(d,'tab'+str(n),1)
        patch('tab'+str(n),52.5 if n==1 else 66.8,145.,
              slab(1,tab,1.5 if adverse else 3)+contact+slab(2.5,tab,167))
    net.link('floor','case',.8 if adverse else .30)
    net.link('L501','L502',100.)
    for i in (1,2):
        if without!='shoe':
            net.link(f'pickup{i}',f'shoe{i}',contact)
    # Local power-card case surrogate. Count its copper and shunts once.
    power = sum(b[n+'_W'] for n in ('L_IN','L1_IN','L2_IN','PGND','joints',
                                    'R591','R592','HV_LOCAL','OUT_AN','R580','MLCC'))
    W['board'] = power+.348
    net.link('board','case',6 if adverse else 3)
    W['can'] = can
    net.link('can','board',80 if adverse else 50)
    # Auxiliary and return heating plus unassigned conversion loss.
    local = sum(W[q] for q in W if isinstance(q,str))
    W['case'] = total-fan-local
    assert W['case']>0
    T = net.solve()
    if fixed:
        peak = case = effective = 0.
        outlet = 0.
    else:
        peak = max(T[q] for q in T if isinstance(q,tuple))
        case = T['case']
        effective = max(peak,case)/total
        outlet = (total-case/wall)/flow['mcp_W_K'] if fan else 0.
        if fan:
            # Recompute outlet from successive wall temperatures, independently
            # of the case loss and loaded conductance matrix.
            mixed = 0.
            for i,share,count in net.streams:
                t = fan/flow['mcp_W_K']
                e = exp(-flow['UA_W_K']/flow['mcp_W_K']/count)
                for j in range(count):
                    t = t*e+T[i,j]*(1.-e)
                mixed += share*t
            assert abs(mixed-outlet)<1.e-6
            assert outlet>=0 and outlet<=max(peak,fan/flow['mcp_W_K'])+1.e-6
        else:
            assert abs(case/wall-total)<1.e-6
    result = dict(through_A=seam_A,seam_W=seam,retained_W=retained,excluded_W=excluded,
                  heat_W=total,CFM=flow['CFM'],peak_K_W=effective,
                  tile1_W=(T['tile1']-T['cap'])/net_res(net,'tile1','cap') if without!='tile' else 0.,
                  tile2_W=(T['tile2']-T['cap'])/net_res(net,'tile2','cap') if without!='tile' else 0.,
                  LEG1_W=(T['ceramic1']-T['cap'])/net_res(net,'ceramic1','cap') if without not in ('tile','upper') else 0.,
                  LEG2_W=(T['ceramic2']-T['cap'])/net_res(net,'ceramic2','cap') if without not in ('tile','upper') else 0.,
                  rear1_W=(T['pickup1']-T['shoe1'])/contact if without!='shoe' else 0.,
                  rear2_W=(T['pickup2']-T['shoe2'])/contact if without!='shoe' else 0.)
    hot = {n:T[n] for n in ('Q502','Q503','Q602','Q603','L501','L502','D503','D504',
                             'cap','floor','board','drain1','drain2','tab1','tab2')}
    hot.update(roof=peak,body=case,exhaust=outlet,C502=T['can'],seam=case+4*seam,
               R501=case+25*b['R501_W'],R591=T['board']+25*b['R591_W'],
               R592=T['board']+25*b['R592_W'],R580=T['board']+25*b['R580_W'],
               Qiso=case+50*b['Qiso_W']/2,K501=case+3*(1.33+
               (.100 if b['wear']=='worn' else .010)*(b['DC_W']/48)**2))
    for q in ('Q502','Q503','Q602','Q603','L501','L502'):
        result[q+'_W'] = W[q]
    return result,hot


def net_res(net,a,b):
    return -1/net.terms[a,b]
