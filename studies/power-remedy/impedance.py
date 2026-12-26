"""DC impedance matrices from the filled R2 boards for insertion into AC sensitivity models."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from audit import write,OUT,D,k,ROOT,locations,input_board
import numpy as np
import sys
sys.path.insert(0,str(ROOT/'consolidation/limits/input'))
import copper, inspect

# Keep the inherited filled-zone raster and via treatment, add independent ports,
# account for the two half-weight layers on Control, then solve once per positive
# or return plane with multiple unit loads. No barrel is a perfect conductor.
def solver(layers,depth,weights):
    src=inspect.getsource(copper.measure)
    src=src.replace('port1,port2,','ports,').replace('(4,len(y)','(len(layers),len(y)').replace('range(4)','range(len(layers))')
    src=src.replace('k=1 if ident in port1.split() else 2 if ident in port2.split() else 0','k=ports.index(ident)+1 if ident in ports else 0')
    src=src.replace('set((port1+\' \'+port2).split())','set(ports)').replace('n=2\n','n=len(ports)\n')
    src=src.replace('np.ones(ok.sum())','weights[np.nonzero(ok)[0]]')
    src=src[:src.index('    assert cc[0]')]+'''
    m=len(ports)-1
    assert all(cc[0]==cc[1:m+1]), (net,h,cc[:m+1])
    live=cc==cc[0];live[0]=False
    mat=lap[live][:,live].tocsc()
    rhs=np.zeros((mat.shape[0],m));rhs[:m]=np.eye(m)
    z=sp.linalg.splu(mat).solve(rhs)
    assert abs(mat@z-rhs).max()<1.e-7
    block=1e3*z[:m]*rs
    assert abs(block-block.T).max()<1e-7
    assert np.linalg.eigvalsh(block).min()>0
    return block
'''
    ns=dict(vars(copper),layers=layers,depth=depth,weights=weights)
    exec(compile(src,'R2 six-layer sheet model','exec'),ns)
    return ns['measure']
def calculate():
    rows=[];mats=[]
    for key in ['Power','Control']:
        board=k.LoadBoard(str(OUT/key/(key+'.kicad_pcb')))
        high=key=='Power'
        if high:
            fn=solver([k.F_Cu,k.In1_Cu,k.In2_Cu,k.B_Cu],[0,.27,1.24,1.51],np.ones(4))
            box=(.05,12,67.95,55.9); nets=['HV_LOCAL','PGND']
            pairs=[('D503.2','Q502.3')]
            refs=list(locations)
        else:
            fn=solver([k.F_Cu,k.In1_Cu,k.In2_Cu,k.In3_Cu,k.In4_Cu,k.B_Cu],
                      [0,.35,.5825,.9275,1.16,1.51],np.array([1,1,.5,.5,1,1]))
            box=(148,73,169.8,155); nets=['BOOST_IN','PGND']
            pairs=[('Q561.5','J563.1'),('J560.1','J561.1')]
            refs=['C551']+list(input_board.positions)
        pairs += [(r+'.1',r+'.2') for r in refs]
        for step in [.25,.15]:
            mats_local=[]
            for i,n in enumerate(nets):
                ports=[pair[i] for pair in pairs]
                print(key,n,step,flush=True)
                mat=fn(board,n,ports,box,step)
                mats_local.append(mat)
                for j,row in enumerate(mat):
                    for q,value in enumerate(row):
                        mats.append((key,n,step,ports[0],ports[j+1],ports[q+1],round(value,7)))
            loop=sum(mats_local)
            for j,v in enumerate(loop):
                rows.append([key,step,*pairs[j+1],*[round(x[j,j],6) for x in mats_local],round(v[j],6)])
    write('Copper.csv','board grid_mm positive negative pos_mohm neg_mohm pair_mohm',rows)
    write('Matrices.csv','board net grid_mm reference pickup inject hot_mohm',mats)
if __name__=='__main__':calculate()
