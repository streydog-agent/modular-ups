"""Frequency-resolved beat examples. Run with phases.py in this directory."""
from phases import *


def beat(p, count, scale, multiplier):
    # Station offsets have a common divisor of 100 Hz or 1 kHz.
    grid = scale*100
    f = 100000 + scale*OFFSETS[p.ids-1]
    bins = f//grid
    assert np.all(bins*grid==f)
    N = (2400000//scale)*multiplier
    nh = N//2//max(bins)-1
    h,q,dc,_,_,_ = setup(p,f,68e-6,48.,count,nh)
    k = np.arange(1,nh+1)[:,None]
    phi0 = (p.ids-1)/len(ROSTERS[p.case][0])-q
    rot = np.exp(-2j*np.pi*k*phi0)
    # Add coincident harmonics as phasors at the identical physical frequency.
    def signal(name,node=0):
        c = np.zeros(N//2+1,complex)
        np.add.at(c,(k*bins).ravel(), (h[name][:,node,:]*rot).ravel())
        assert c[0]==0 and c[-1]==0
        w = np.fft.irfft(c)*N
        assert np.isclose(rms(c),np.sqrt(np.mean(w*w)))
        return w
    head = signal("head")
    bus = signal("bus")*1e3
    wc = N//(100//scale)  # 100 us per block
    wh,wb = head.reshape(-1,wc),bus.reshape(-1,wc)
    hr = np.sqrt((wh**2).mean(axis=1))
    vpp = np.ptp(wb,axis=1)
    bmin,bmax = [],[]
    for j in range(len(p.u)):
        a = signal("branch",j)+dc[j]
        bmin.append(a.min())
        bmax.append(a.max())
    ro = dict(**p.info, layout="bypass" if count==1 else "buffer",
              scale=scale, repeat_ms=1e3/grid, points=N, harmonic_count=nh,
              frequencies_Hz=" ".join(map(str,f)))
    row = dict(**ro, OR_positive=min(bmin)>0, branch_min_A=min(bmin),
               min_pos=p.ids[np.argmin(bmin)],branch_max_A=max(bmax),max_pos=p.ids[np.argmax(bmax)],
               head_AC_Arms=np.sqrt(np.mean(head**2)), head_peak_A=head.max()+sum(dc),
               head_100us_min_Arms=min(hr),head_100us_max_Arms=max(hr),
               bus_mVrms=np.sqrt(np.mean(bus**2)),bus_min_mV=bus.min(),
               bus_max_mV=bus.max(),bus_mVpp=np.ptp(bus),
               min_100us_bus_mVpp=min(vpp),max_100us_bus_mVpp=max(vpp))
    blocks = [dict(case=p.case,lost=p.lost,layout=ro["layout"],scale=scale,start_us=j*100,
                   head_AC_Arms=hr[j],bus_mVpp=vpp[j]) for j in range(len(hr))]
    return row,blocks


def main():
    rows, windows, refined = [],[],[]
    for case in ROSTERS:
        for p in list(points(case))[:2]:
            for scale in (1,10):
                count = 2 if case=="C" else 1
                r,w = beat(p,count,scale,1)
                rows.append(r)
                windows.extend(w)
                print(case,p.lost,scale,r["OR_positive"],r["head_AC_Arms"],r["bus_mVpp"],flush=True)
                if not p.lost and scale==1:
                    refined.append(beat(p,count,scale,2)[0])
    save("Beats",rows)
    save("BeatWindows",windows)
    save("BeatRefined",refined)
    assert len(rows)==12 and len(windows)==660
    assert all(r["OR_positive"] for r in rows)


if __name__=="__main__":
    main()
