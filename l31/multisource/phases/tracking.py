"""Bound current tracking errors independently at each energized station."""
from phases import *


def limits(p,bus,count,N=2048):
    f,L = 90e3,54.4e-6
    h,q,dc,tee,di,pk = setup(p,f,L,bus,count,N//2-1)
    # At fixed duty every phasor is affine in the *vector* of battery currents.
    # D maps battery amps to ripple, including the change in tee voltage.
    R = RH+RS*np.minimum.outer(p.ids,p.ids)
    D = (q*(1-q)/(f*L))[:,None]*R*q
    k = np.arange(1,N//2)[:,None]
    a = 2j*np.pi*k
    e = np.exp(-a*q)
    m = (1-e)/a
    d = (1+e)/(2*a)-(1-e)/(q*a**2)
    drive = p.mean*m+di*d
    S = np.diag(q)
    assert np.allclose(di,D.sum(axis=1)*p.mean+q*(1-q)/(f*L)*(bus+1.75))
    for mode,delay in schedules(p,q,f):
        if mode not in ("free","slots","respaced","stride"):
            continue
        free = delay is None
        rot = 1. if free else np.exp(-a*delay)
        def bounds(name,initial,dc_slope):
            transfer = h[name]*(rot/drive)[:,None,:]
            per_amp = wave(transfer*m[:,None,:],N)+dc_slope
            per_delta = wave(transfer*d[:,None,:],N)
            # DC terms already included in per_amp. Remove once from the nominal.
            base = p.mean*(per_amp-dc_slope)+di*per_delta
            if free:
                # Bound each driven column separately, then sum. Allow the tiny
                # cross-terms in D to vary independently for each such maximum.
                change = .10*(abs(per_amp+per_delta*np.diag(D))+
                              abs(per_delta)*(D.sum(axis=1)-np.diag(D)))
                return (initial+(base-change).min(axis=0).sum(axis=1),
                        initial+(base+change).max(axis=0).sum(axis=1))
            total = initial+base.sum(axis=2)
            change = .10*np.sum(abs(per_amp+per_delta@D),axis=2)
            return (total-change).min(axis=0), (total+change).max(axis=0)
        ib,ix = bounds("branch",dc,S)
        _,tx = bounds("tee",tee,R*q)
        vl,vh = bounds("bus",0.,0.)
        if free:
            min_free,max_free = ib,ix
        else:
            assert np.all(ib>=min_free-.002) and np.all(ix<=max_free+.002)
        yield dict(**p.info, bus_V=bus, f_kHz=90, L_uH=54.4, samples=N,
                   layout="bypass" if count==1 else "buffer",mode=mode,
                   OR_positive=min(ib)>0,branch_min_A=min(ib),min_pos=p.ids[ib.argmin()],
                   branch_max_A=max(ix),max_pos=p.ids[ix.argmax()],
                   branch_W_bound=max(ix*tx),above_5A_or_240W_bound=max(ix)>5 or max(ix*tx)>240,
                   bus_low_mV=1e3*vl[0],bus_high_mV=1e3*vh[0],bus_mVpp_bound=1e3*(vh-vl)[0])


def main():
    rows=[]
    for case in ROSTERS:
        count = 2 if case=="C" else 1
        for p in points(case):
            for bus in (46.,48.,48.48):
                rows.extend(limits(p,bus,count))
        print(case,len(rows),flush=True)
    save("Tracking",rows)
    assert len(rows)==555


if __name__=="__main__":
    main()
