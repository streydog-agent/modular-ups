"""Offline phase comparison for L3.1. SI internally. No device access.
The passive HF model follows ../../stability/switching/switching.py.
"""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
from pathlib import Path
import csv
from dataclasses import dataclass
import numpy as np

OUT = Path(__file__).resolve().parent
ROSTERS = {"A": ("HML", 200), "B": ("HHHML", 450), "C": ("H"*12+"LL", 1500)}
POST = dict(H=24., M=18., L=12.)
ETA, RH, RS = .88, .40e-3, .35e-3
# Distinct, illustrative 100 Hz bins, 10 ms common period.
OFFSETS = np.array([0,100,-200,500,300,-400,700,-600,900,-800,200,-300,400,-100])


def save(name, rows):
    with (OUT / (name + ".csv")).open("w", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k:round(float(v), 8) if isinstance(v, (float, np.floating))
                             else v for k,v in row.items()})


@dataclass(frozen=True)
class Point:
    case: str
    lost: int              # 1-based physical positions, 0 means intact
    state: str
    mean: float            # mean battery amps per converter
    ids: np.ndarray
    u: np.ndarray

    @property
    def info(self):
        roster, load = ROSTERS[self.case]
        return dict(case=self.case, AC_W=load, lost=self.lost,
                    profile=roster[self.lost-1] if self.lost else "",
                    state=self.state, I_A=self.mean)


def points(case):
    roster, load = ROSTERS[case]
    u = np.array([POST[s] for s in roster])
    demand = 100 + load/.8
    initial = demand/(ETA*u.sum())
    assert initial <= 9
    for lost in range(len(u)+1):
        ids = np.arange(1, len(u)+1)
        ids = ids[ids!=lost]
        v = u[ids-1]
        yield Point(case, lost, "frozen" if lost else "intact", initial, ids, v)
        if lost:
            req = demand/(ETA*v.sum())
            yield Point(case, lost, "restored" if req<=9 else "limited", min(9.,req), ids, v)


def operating_point(p):
    demand = 100 + p.info["AC_W"]/.8
    per_amp = ETA*p.u.sum()
    required = demand/per_amp
    return dict(**p.info, active=" ".join(map(str,p.ids)), DC_request_W=demand,
                DC_at_cmd_W=p.mean*per_amp, deficit_W=demand-p.mean*per_amp,
                I_required_A=required, I_required_with_tracking_A=required+.10,
                shortfall_at_8p9_A_W=max(0., demand-8.9*per_amp),
                can_balance_nominal=required<=9., can_cover_minus_0p1=required<=8.9)


def setup(p, f, L, bus, count, nh):
    """One steering column per source. f scalar for locked clocks, vector for beats."""
    ids, i = p.ids, p.mean
    n = len(ids)
    share = np.minimum.outer(ids, ids)
    q = ETA*p.u/bus
    dc = q*i
    tee = bus+(RH+share*RS) @ dc
    di = q*(1-q)*(tee+1.75)/(f*L)
    peak = i+di/2
    assert np.all(i-di/2>dc) and np.all(q*(tee+1.75)<=p.u)
    assert np.isclose(bus*sum(dc), np.sum(i*ETA*p.u))
    k = np.arange(1,nh+1)[:,None]
    s = 2j*np.pi*k*f
    a = 2j*np.pi*k
    e = np.exp(-a*q)
    ip = (peak-(peak-di)*e)/a - (di/q)*(1-e)/a**2
    x = (np.arange(2048)+.5)[:,None]/2048
    assert np.allclose(ip[0], q*np.mean((peak-x*di)*np.exp(-2j*np.pi*x*q), axis=0), rtol=1e-6)
    ip *= np.sinc(k*f*50e-9)**2
    zbulk = .020+s*10e-9+1/(s*470e-6)
    zcer = .003+s*1e-9+1/(s*4.7e-6)
    zc = 1/(count/zbulk+1/zcer)
    zb = .020+s*100e-9
    large = p.case=="C"   # Bank stays installed when a battery vanishes
    zcan = .012+s*15e-9+1/(s*(.006 if large else .032/6))
    zh = zcan/6
    zp = zcan/14+.002+s*100e-9
    zbank = 1/(1/zh+1/zp) if large else zh
    zbus = zbank+s*2e-9
    eye = np.eye(n)
    drive = ip[:,None,:]*eye
    # At each harmonic solve for every driven column at its own frequency.
    def paths(col):
        w = s[:,col,None,None]
        return ((RH+w*20e-9+zbus[:,col,None,None])+
                (RS+w*20e-9)*share+(zc+zb)[:,col,None,None]*eye)
    if s.shape[1]==1:
        branch = np.linalg.solve(paths(0), zc[:,:,None]*drive)
    else:
        branch = np.empty_like(drive)
        for j in range(n):
            branch[:,:,j] = np.linalg.solve(paths(j), (zc[:,j,None]*drive[:,:,j])[:,:,None])[:,:,0]
    vc = (drive-branch)*zc[:,None,:]
    vt = vc-zb[:,None,:]*branch
    head = branch.sum(axis=1,keepdims=True)
    assert np.allclose(vt, (RH+s*20e-9+zbus)[:,None,:]*head+
                       (RS+s*20e-9)[:,None,:]*(share @ branch),atol=1e-10)
    bulk = vc/zbulk[:,None,:]
    ceramic = vc/zcer[:,None,:]
    assert np.allclose(count*bulk+ceramic+branch, drive)
    hb = head*(zbank/zh)[:,None,:]/6
    pod = head*(zbank/zp)[:,None,:]/14 if large else np.zeros_like(head)
    assert np.allclose(6*hb+14*pod,head)
    # Observation axes are harmonic, node, driven station.
    h = dict(head=head,bus=head*zbus[:,None,:],branch=branch,tee=vt,
             local=vc,bulk=bulk,ceramic=ceramic,head_can=hb,pod_can=pod)
    return h, q, dc, tee, di, peak


def raw_ramp(q, di, pk, delay):
    """Exact D503 sum before edge smoothing. Integrate on every open event interval."""
    if delay is None:
        rms = np.sqrt(q*(1-q)*(pk-di/2)**2+q*di**2/12)
        return np.linalg.norm(rms), 0., pk.sum()
    t = np.unique(np.round(np.r_[0.,1.,delay%1,(delay+q)%1],13))
    dt = np.diff(t)
    age = ((t[:-1]+dt/2)[:,None]-delay)%1
    on = age<q
    mid = ((pk-age*di/q)*on).sum(axis=1)
    delta = dt*(on*di/q).sum(axis=1)
    dc = sum(q*(pk-di/2))
    assert np.isclose(dt@mid, dc, atol=1e-10)
    return np.sqrt(dt@((mid-dc)**2+delta**2/12)), min(mid-delta/2), max(mid+delta/2)


def rms(x):
    return np.sqrt(2*np.sum(abs(x)**2,axis=0))


def wave(x, N):
    return np.fft.irfft(np.concatenate((np.zeros_like(x[:1]),x)),n=N,axis=0)*N


def schedules(p, q, f):
    """Phase of QL rising edge. The D503 delivery interval begins 1-q cycles later."""
    n0 = len(ROSTERS[p.case][0])
    base = (p.ids-1)/n0
    yield "free", None
    yield "coincident", np.zeros_like(q)
    yield "slots", base-q
    stride = dict(A=2,B=2,C=5)[p.case]
    yield "stride", (base*stride)%1-q
    if p.lost:
        yield "respaced", np.arange(len(q))/len(q)-q
    yield "delivery_slots", base
    yield "skew", base-q+(-1.)**p.ids*f*100e-9
    collision = base.copy()
    collision[-1] = base[-2]
    yield "collision", collision-q


def record(p, f, L, bus, count, N):
    h, q, dc, tee, di, pk = setup(p,f,L,bus,count,N//2-1)
    for mode,delay in schedules(p,q,f):
        free = delay is None
        if not free:
            rot = np.exp(-2j*np.pi*np.arange(1,N//2)[:,None]*delay)
        lo, hi, r = {}, {}, {}
        for name,coef in h.items():
            if free:
                r[name] = np.linalg.norm(rms(coef),axis=1)
                if name in ("head","bus","branch","local","tee"):
                    w = wave(coef,N)
                    lo[name] = w.min(axis=0).sum(axis=-1)
                    hi[name] = w.max(axis=0).sum(axis=-1)
            else:
                sig = (coef*rot[:,None,:]).sum(axis=-1)
                r[name] = rms(sig)
                if name in ("head","bus","branch","local","tee"):
                    w = wave(sig,N)
                    lo[name],hi[name] = w.min(axis=0),w.max(axis=0)
                    if name=="branch":
                        branch = w+dc
                    if name=="tee":
                        power = (w+tee)*branch
        bmin = dc+lo["branch"]
        bmax = dc+hi["branch"]
        bp = bmax*(tee+hi["tee"]) if free else power.max(axis=0)
        raw,raw_min,raw_pk = raw_ramp(q,di,pk,delay)
        if mode=="coincident":
            assert np.isclose(raw_pk,pk.sum())
        if free:
            limit = {name:rms(sig).sum(axis=1) for name,sig in h.items()}
            blo,bhi = bmin,bmax
            free_v = (lo["bus"], hi["bus"])
        else:
            for name,v in r.items():
                assert (v<=limit[name]+1e-10).all()
            assert np.all(bmin>=blo-.002) and np.all(bmax<=bhi+.002)
            assert lo["bus"][0]>=free_v[0][0]-.0001 and hi["bus"][0]<=free_v[1][0]+.0001
        yield dict(**p.info, bus_V=bus, f_kHz=f/1e3, L_uH=1e6*L, samples=N,
                   layout="bypass" if count==1 else "buffer", mode=mode,
                   OR_positive=min(bmin)>0, branch_min_A=min(bmin),
                   min_pos=p.ids[np.argmin(bmin)], branch_max_A=max(bmax),
                   max_pos=p.ids[np.argmax(bmax)], branch_peak_W=max(bp),
                   above_5A_or_240W=max(bmax)>5 or max(bp)>240,
                   branch_max_AC_Arms=max(r["branch"]),
                   D503_DC_A=sum(dc), raw_AC_Arms=raw, raw_min_A=raw_min, raw_peak_A=raw_pk,
                   head_AC_Arms=r["head"][0], head_min_A=sum(dc)+lo["head"][0],
                   head_max_A=sum(dc)+hi["head"][0], bus_mVrms=1e3*r["bus"][0],
                   bus_low_mV=1e3*lo["bus"][0], bus_high_mV=1e3*hi["bus"][0],
                   bus_mVpp=1e3*(hi["bus"]-lo["bus"])[0],
                   head_can_Arms=r["head_can"][0], pod_can_Arms=r["pod_can"][0] if p.case=="C" else "",
                   IL_peak_A=max(pk), C501_Arms=max(di)/np.sqrt(12), C502_Arms=max(r["bulk"]),
                   C502_W=.020*max(r["bulk"])**2, ceramic_Arms=max(r["ceramic"]),
                   C502_RMS_bound_A=max(limit["bulk"]) if free else "",
                   ceramic_RMS_bound_A=max(limit["ceramic"]) if free else "",
                   head_RMS_bound_A=limit["head"][0] if free else "",
                   HV_LOCAL_peak_V=max(tee+1+hi["local"]),
                   tee_mVpp=1e3*max(hi["tee"]-lo["tee"]))


def main():
    pts = [p for case in ROSTERS for p in points(case)]
    save("Operating", [operating_point(p) for p in pts])
    rows, refined = [], []
    for p in pts:
        for count in (1,2):
            for f,L,bus in ((100e3,68e-6,48.),(90e3,54.4e-6,48.),(90e3,54.4e-6,48.48)):
                if bus>48 and p.lost:
                    continue
                rows.extend(record(p,f,L,bus,count,4096))
                if not p.lost and f==90e3 and bus==48.:
                    refined.extend(record(p,f,L,bus,count,8192))
        print(p.case,p.lost,p.state,flush=True)
    save("Switching",rows)
    save("Refined",refined)
    assert len(pts)==47 and len(rows)==1534
    assert all(r["OR_positive"] for r in rows if r["layout"]=="buffer")


if __name__=="__main__":
    main()
