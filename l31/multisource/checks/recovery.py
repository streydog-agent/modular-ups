"""Switching snapshots at simultaneous bus and current operating points in the loss simulation."""
import sys
from pathlib import Path
from dataclasses import replace
from roster import save
import numpy as np
root=Path(__file__).resolve().parents[1]
for sub in ('phases','loss'):
    sys.path.insert(0,str(root/sub))
from phases import points,record,setup,wave
from loss import prefault,Scenario,Plant

def observe(phase_count=12):
    # Loss immediately following a sample. Observe survivors 5/6 of the way
    # through a command hold, after >15 modeled current-loop time constants.
    rows=[Scenario(key,47.52,'base','H',wait) for key in 'ABC' for wait in (0,3,10,25)]
    grid=(24,phase_count,(0.,))
    sim=Plant(rows,*grid)
    sim.restore(prefault(rows,*grid))
    sim.trial(logging=True)
    selected={}
    for a in sim.traces:
        t=a['t_ms']
        if abs(t%1.-5/6)>1e-6 or t>70:continue
        key=(a['case'],int(a['freeze_ms']))
        # All cases retain an L. Compute mean current from delivered watts.
        I=a['L_W']/(.88*12*(2 if key[0]=='C' else 1))
        item=(round(I,5),-a['V'],a['phase_deg'],t)
        if key not in selected or item>selected[key]:selected[key]=item
    assert len(selected)==len(rows)
    return selected

def witness(p,v,count,pos):
    # Realizable near-coincident phase arrangement for the identified branch.
    n=4096
    h,q,dc,tee,*_=setup(p,90e3,54.4e-6,v,count,n//2-1)
    j=list(p.ids).index(pos)
    delay=-wave(h['branch'][:,j,:],n).argmax(axis=0)/n
    rot=np.exp(-2j*np.pi*np.arange(1,n//2)[:,None]*delay)
    def sig(key):return wave((h[key]*rot[:,None,:]).sum(axis=2),n)
    b=dc+sig('branch')
    assert b.min()>0
    power=b*(tee+sig('tee'))
    return dict(peak=round(b[:,j].max(),6),peak_power=round(power[:,j].max(),6),
             ns_above_5=round((b[:,j]>5).mean()*1e9/90000,3),
             QL_deg=' '.join('%.3f'%x for x in ((q+delay)%1*360)))
def main():
    data=[]
    for (key,wait),(I,negV,angle,t) in observe().items():
        p=next(p for p in points(key) if p.lost==1 and p.state=='frozen')
        p=replace(p,mean=I,state='snapshot')
        count=2 if key=='C' else 1
        for a in record(p,90e3,54.4e-6,-negV,count,4096):
            if a['mode'] not in ['free','slots','stride','respaced']:continue
            details=witness(p,-negV,count,a['max_pos']) if a['mode']=='free' else {}
            if details:assert abs(details['peak']-a['branch_max_A'])<1e-5
            data.append(dict(case=key,lag_ms=wait,time_ms=t,phase_deg=angle,bus_V=-negV,
                 mean_A=I,mode=a['mode'],min_A=a['branch_min_A'],max_A=a['branch_max_A'],
                 worst_slot=a['max_pos'],bus_mVpp=a['bus_mVpp'],head_rms_A=a['head_AC_Arms'],
                 witness_peak_W=details.get('peak_power',''),witness_ns_above5A=details.get('ns_above_5',''),
                 witness_QL_start_deg=details.get('QL_deg','')))
    save('Recovery',data)
if __name__=='__main__':main()
