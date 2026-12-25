"""Separate BOOST_IN cut at C501, current command fixed, output clamped. Sensitivity only."""
from inner import OUT,networks,gain
from itertools import product
import numpy as np
import csv
f=np.geomspace(1,45e3,9000)
s=2j*np.pi*f
def sweep(network,L,fs,delay,pole,lead_R,lead_L,cap,r):
    # Use effective 25 mOhms downstream of C501. Separate trial battery + harness.
    H=gain(f,network,L,25,1,fs,delay,pole)
    Zreg=(.025+s*L*1e-6)*(1+H)
    Zlead=lead_R*1e-3+s*lead_L*1e-6
    Zc=r*1e-3+1/(s*cap*1e-6)
    Zout=1/(1/Zlead+1/Zc)
    M=Zout/Zreg
    k=np.argmax(abs(M))
    return [network[0],L,fs,delay,pole,lead_R,lead_L,cap,r,abs(M[k]),f[k],min(abs(1+M))]
if __name__=='__main__':
    with (OUT/'Input.csv').open('w') as fp:
        w=csv.writer(fp,lineterminator='\n')
        w.writerow('network L501_uH fs_kHz delay_cycles CS_pole_kHz_or_0 Rfeed_mohm Lfeed_uH C501_uF ESR_mohm ratio_max peak_Hz min_return_distance'.split())
        for args in product(networks,[54.4,68],[90,100],[.5,1],[0,20],[10,50,100],[.5,2,5],[376,470],[5,20]):
            w.writerow(sweep(*args))
