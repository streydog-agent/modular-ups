"""Frequency-domain tests of output coupling, using the existing local current loop."""
import csv
import json
from itertools import product
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
from model import active,grid,HEAD,NETWORK,paths,save,SOURCES,D

design=json.loads((D.parents[1]/'boost/circuit.json').read_text())
parts={r['ref']:r['value'].split()[0] for r in design['parts']}
for ref,val in dict(R525='95k3',C513='1n',R528='536R',C516='4u7',C517='3n3',R571='1R',R572='1R',C521='100n').items():
    assert parts[ref]==val,(ref,parts[ref])

def stage(s,khz,stress):
    # δq = H δi / V. Same gain/delay probes used for the fixed-HV boost analysis.
    L,r,g,scale,cycles,aux,nH,cn=(54.4,.015,1.2,.5,1.,20e3,0,120) if stress else (68,.025,1.,1.,.5,0,1,100)
    fs=khz*1000
    zcomp=1/(1/(536+1/(s*4.7e-6*scale))+s*3.3e-9+1/5e6)
    h=50*.005*.001*g*zcomp*fs*95300*1e-9
    h*=(1+s*nH*1e-9/.005)/(1+s*(2.098+s*100e-9)*cn*1e-9)
    h*=np.exp(-s*(50e-9+cycles/fs))/((1+s/(2*np.pi*10e6))*(1+s/(2*np.pi*4e6)))
    if aux:h/=1+s/(2*np.pi*aux)
    z0=r+s*L*1e-6
    return z0,h

def sweep(case,loss,corner,khz,stress,n):
    ids,q,i=active(case,loss)
    f=np.geomspace(1,khz*500,n)
    s=2j*np.pi*f
    par=NETWORK[corner]
    local=paths(s,par)[0]
    head,lines=grid(s,ids,par)
    eye=np.eye(len(ids))
    # Open the output interaction loop at each source node. Treat all
    # shunts including the head bank as the passive network.
    zpass=np.linalg.inv(np.linalg.inv(lines+head[:,None,None])+eye/local[:,None,None])
    z0,h=stage(s,khz,stress)
    zb=np.array([.010,.050,.100])[ids-1]+s[:,None]*np.array([.5,2,5])[ids-1]*1e-6
    zbat=1/(1/zb+1/(.005+1/(s*376e-6))[:,None])
    den=(z0+h)[:,None]+zbat
    # Linearized -δoutput / δHV in CCM, no extra direct feedforward term.
    local_dc=HEAD+.6+lines[0].real@(q*i)
    ya=q*(q+i*h[:,None]/local_dc)/den
    interaction=zpass*ya[:,None,:]
    peak_singular=np.linalg.svd(interaction,compute_uv=False)[:,0]
    sigma=np.linalg.svd(eye+interaction,compute_uv=False)[:,-1]
    # Drive head with a test current, local output admittances active and no
    # inverter. Augment the passive branch impedance by each shunt equivalent.
    local_active=1/(1/local[:,None]+ya)
    zlinks=lines+eye*local_active[:,:,None]
    ystations=np.linalg.inv(zlinks).sum(axis=(1,2))
    zsource=1/(ystations+1/head)
    # Compare to an ideal constant-power sink, frozen DC operating point.
    p=np.sum(q*i)*HEAD
    ratio=-p*zsource/HEAD**2
    # Battery-side interaction before closing the HV port.
    feed=np.abs(zbat/(z0+h)[:,None])
    # Low-frequency limit. A CPL with no stabilizing droop can draw a
    # greater incremental conductance than the frozen current sources supply.
    h0=50*.005*.001*(1.2 if stress else 1)*5e6*khz*1000*95300*1e-9
    ya0=q*(q+i*h0/local_dc)/(.015*stress+.025*(not stress)+h0+np.array([.010,.050,.100])[ids-1])
    g0=np.linalg.inv(lines[0].real+np.diag(1/ya0)).sum()
    j=np.argmax(peak_singular)
    m=np.argmax(abs(ratio))
    return dict(sources=case,missing_tap=loss,network=corner,kHz=khz,
                loop='high_gain_delay' if stress else 'reference',DC_equilibrium_W=p,
                max_battery_ratio=np.max(feed),max_coupling=peak_singular[j],coupling_peak_Hz=f[j],
                min_coupled_return=sigma.min(),max_CPL_ratio=abs(ratio[m]),CPL_peak_Hz=f[m],
                min_CPL_return=np.min(abs(1+ratio)),
                peak_source_Z_mohm=max(abs(zsource))*1000,
                DC_CPL_ratio=p/HEAD**2/g0,incremental_deficit_mS=1e3*(p/HEAD**2-g0))

if __name__=='__main__':
    valid={}
    with (D/'Harmonics.csv').open() as f:
        for r in csv.DictReader(f):
            if r['clock']=='slots':
                valid[r['sources'],int(r['missing_tap']),r['network'],int(float(r['kHz']))]=r['OR_positive']=='True'
    rows=[]
    for case,loss,corner,khz,stress in product(SOURCES,range(4),NETWORK,(90,100,110),(False,True)):
        row=sweep(case,loss,corner,khz,stress,1024)
        row['slots_OR_positive']=valid[case,loss,corner,khz]
        rows.append(row)
    save('Stability',rows)
    good=[r for r in rows if r['slots_OR_positive']]
    for metric in ['max_battery_ratio','max_coupling','max_CPL_ratio']:
        w=max(good,key=lambda r:r[metric])
        dense=sweep(w['sources'],w['missing_tap'],w['network'],w['kHz'],w['loop']=='high_gain_delay',8192)
        print(metric,w[metric],dense[metric])
        assert abs(dense[metric]-w[metric])/w[metric]<.005
    print('PASS',len(rows),'sampled coupling cases;',len(good),'with positive synchronized OR test')
