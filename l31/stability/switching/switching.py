"""Offline Rev D / L3.1 CCM pulse and distributed HF current screen. SI internally."""
import csv
from dataclasses import dataclass
from pathlib import Path
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np

OUT = Path(__file__).resolve().parent
ETA = .88
RH, RS = .40e-3, .35e-3      # paired head and each tee segment
C0, RC = 470e-6, .020         # local seed, assumed ESR
KITS = (("3H", "HHH", 300), ("4H", "HHHH", 450), ("14", "H"*12+"LL", 1500))


@dataclass(frozen=True)
class Layout:
    label: str
    c: float = C0
    r: float = RC
    esl: float = 10e-9
    edge: float = 100e-9
    lb: float = 100e-9
    ls: float = 20e-9
    ceramic: bool = False
    bulk_count: int = 1


BASE = Layout("reference")
LAYOUTS = (BASE, Layout("fast", edge=40e-9),
           Layout("high_Z", c=.8*C0, r=.060, esl=20e-9),
           Layout("short_path", lb=25e-9, ls=5e-9), Layout("bypass", ceramic=True),
           Layout("buffer", ceramic=True, bulk_count=2))


def save(name, rows):
    with (OUT / (name + ".csv")).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: round(float(v), 7) if isinstance(v, (float, np.floating))
                             else v for k, v in row.items()})


def point(kit, packs, watts, corner, vbus, upper=False):
    """Equal controlled current. Allocate all DC path losses inside 88% net."""
    n = len(packs)
    vin = np.array([24. if s == "H" else 12. for s in packs]) * (24.4/24 if upper else 1.)
    i = 9.1 if upper else (100 + watts/.80) / (ETA * vin.sum())
    assert upper or i <= 9
    f, L = (90e3, 54.4e-6) if corner else (100e3, 68e-6)
    q = ETA * vin / vbus
    dc = q*i
    assert np.isclose(dc.sum()*vbus, ETA * vin.sum()*i)
    assert upper or np.isclose(dc.sum()*vbus, 100 + watts/.80)
    shared = np.minimum.outer(np.arange(1, n+1), np.arange(1, n+1))
    tee = vbus + (RH + shared*RS) @ dc
    leg = tee + 1.75
    assert np.all(q * leg <= vin)
    di = q*(1-q)*leg/(f*L)
    pk = i + di/2
    assert np.all(i-di/2 > dc)   # monotone C502 charge throughout off-time
    cap = np.sqrt(q*(1-q)*i*i + q*di**2/12)
    key = dict(kit=kit, operation="max_tracking" if upper else "load",
               AC_W="" if upper else watts, BUS48_V=vbus, f_kHz=f/1000,
               L_uH=L*1e6, IL_mean_A=i)
    legs = []
    for j, s in enumerate(packs):
        legs.append(dict(**key, position=j+1, profile=s, Vpost_V=vin[j],
                         Vtee_DC_V=tee[j], Vleg_V=leg[j], duty=1-q[j],
                         IL_App=di[j], IL_min_A=i-di[j]/2, IL_pk_A=pk[j],
                         IL_Arms=np.hypot(i, di[j]/np.sqrt(12)),
                         QL_Arms=np.sqrt((1-q[j])*(i*i+di[j]**2/12)),
                         D503_Arms=np.sqrt(q[j]*(i*i+di[j]**2/12)), D503_mean_A=dc[j],
                         post_pk_if_no_filter_A=pk[j]+.8,
                         C501_Arms=di[j]/np.sqrt(12), C501_charge_mVpp=1e3*di[j]/(8*f*C0),
                         C501_ESR_mVpp=1e3*di[j]*RC, C502_Arms=cap[j],
                         C502_charge_mVpp=1e3*dc[j]*(1-q[j])/(f*C0),
                         C502_ESR_mVpp=1e3*pk[j]*RC, C502_loss_W=cap[j]**2*RC))
    # All delivery intervals start together. Integrate each pair of linear ramps.
    t = np.minimum.outer(q, q)
    m = di/q
    overlap = (np.outer(pk, pk)*t - (np.outer(pk, m)+np.outer(m, pk))*t**2/2
               + np.outer(m, m)*t**3/3)
    assert np.allclose(np.diag(overlap) - dc**2, cap**2)
    raw = dict(**key, D503_total_DC_A=dc.sum(), coincident_pk_A=pk.sum(),
               aligned_AC_Arms=np.sqrt(overlap.sum()-dc.sum()**2),
               independent_AC_Arms=np.linalg.norm(cap), sum_AC_Arms=cap.sum())
    return legs, raw, (key, f, shared, tee, q, pk, di, dc)


def waveform(coef, N):
    # Fourier-series coefficients at k = 1 .. N/2-1, no DC or Nyquist.
    first = np.zeros((1, *coef.shape[1:]), complex)
    return N*np.fft.irfft(np.concatenate((first, coef)), n=N, axis=0)


def ac_rms(coef):
    return np.sqrt(2*np.sum(abs(coef)**2, axis=0))


def envelope(coef, N):
    # Axes are harmonic, observation node, driving leg.
    w = waveform(coef, N)
    return w.min(axis=0).sum(axis=-1), w.max(axis=0).sum(axis=-1)


def network(args, p, N=4096):
    key, f, shared, tee, q, pk, di, dc = args
    n = len(dc)
    assert n in (3, 4, 14)
    k = np.arange(1, N//2)
    a = 2j*np.pi*k[:, None]
    e = np.exp(-a*q)
    # Integral from 0 to q of (pk - di*t/q) exp(-2j*pi*k*t) dt.
    ip = (pk - (pk-di)*e)/a - (di/q)*(1-e)/a**2
    # Check first harmonic separately by direct midpoint quadrature on the ramp.
    x = (np.arange(2048)+.5)[:, None]/2048
    direct = q*np.mean((pk-di*x)*np.exp(-2j*np.pi*q*x), axis=0)
    assert np.allclose(direct, ip[0], rtol=1e-6)
    ip *= np.sinc(k*f*p.edge/2)[:, None]**2
    s = 2j*np.pi*k*f
    zbulk = p.r + s*p.esl + 1/(s*p.c)
    zcer = .003 + s*1e-9 + 1/(s*4.7e-6)
    zc = 1/(p.bulk_count/zbulk + 1/zcer) if p.ceramic else zbulk
    zb = .020 + s*p.lb
    zcan = .012 + s*15e-9 + 1/(s*(.006 if n == 14 else .032/6))
    zh = zcan/6
    zp = zcan/14 + .002 + s*100e-9
    zbank = 1/(1/zh + 1/zp) if n == 14 else zh
    zbus = zbank + s*2e-9
    ztee = ((RH + s*p.ls + zbus)[:, None, None]
            + (RS + s*p.ls)[:, None, None]*shared)
    eye = np.eye(n)
    drive = ip[:, :, None]*eye
    # One column per source for arbitrary phase superposition.
    mat = ztee + (zc+zb)[:, None, None]*eye
    branch = np.linalg.solve(mat, zc[:, None, None]*drive)
    cap = drive - branch
    vt = ztee @ branch
    vc = cap*zc[:, None, None]
    assert np.allclose(vc, vt + zb[:, None, None]*branch, atol=1e-10)
    head = branch.sum(axis=1)
    bus = head*zbus[:, None]
    headcan = head*(zbank/zh)[:, None]/6
    podcan = head*(zbank/zp)[:, None]/14 if n == 14 else np.zeros_like(head)
    assert np.allclose(head, 6*headcan+14*podcan)
    imin, imax = envelope(branch, N)
    tmin, tmax = envelope(vt, N)
    cmin, cmax = envelope(vc, N)
    hmin, hmax = envelope(head, N)
    bmin, bmax = envelope(bus, N)
    # Inductance makes local peak voltage edge-sensitive. Add 1 V for D_OR + path.
    bulk = vc/zbulk[:, None, None]
    ceramic = vc/zcer[:, None, None]
    assert np.allclose(cap, p.bulk_count*bulk + ceramic if p.ceramic else bulk)
    aligned = lambda x: ac_rms(x.sum(axis=-1))
    random = lambda x: np.linalg.norm(ac_rms(x), axis=-1)
    limit = lambda x: ac_rms(x).sum(axis=-1)
    assert aligned(head) <= limit(head)+1e-10
    assert np.isfinite(imax).all() and np.isfinite(bmax)
    branch_idx = int(np.argmax(dc+imax))
    # For each aligned pulse, check instantaneous branch power at its tee.
    branch_aligned = waveform(branch.sum(axis=-1), N) + dc
    tee_aligned = waveform(vt.sum(axis=-1), N) + tee
    bus_aligned = waveform(bus.sum(axis=-1), N)
    assert bus_aligned.min() >= bmin-1e-12 and bus_aligned.max() <= bmax+1e-12
    return dict(**key, layout=p.label, samples=N,
                OR_linear_positive=bool(min(dc+imin) > 0),
                branch_min_A=min(dc+imin), branch_max_A=max(dc+imax),
                min_position=int(np.argmin(dc+imin))+1, max_position=branch_idx+1,
                branch_aligned_min_A=branch_aligned.min(), branch_aligned_max_A=branch_aligned.max(),
                aligned_power_max_W=(branch_aligned*tee_aligned).max(),
                branch_power_bound_W=max((dc+imax)*(tee+tmax)),
                C502_independent_max_Arms=max(random(bulk)),
                C502_aligned_max_Arms=max(aligned(bulk)),
                C502_RMS_bound_A=max(limit(bulk)),
                C502_loss_bound_W=p.r*max(limit(bulk))**2,
                ceramic_RMS_bound_A=max(limit(ceramic)) if p.ceramic else "",
                HV_LOCAL_max_Vpp=max(cmax-cmin), HV_LOCAL_pk_V=max(tee+1+cmax),
                max_tee_mVpp=1000*max(tmax-tmin), tee_min_V=min(tee+tmin),
                tee_max_V=max(tee+tmax), head_independent_AC_Arms=random(head),
                head_aligned_AC_Arms=aligned(head), head_AC_RMS_bound_A=limit(head),
                head_min_A=sum(dc)+hmin, head_max_A=sum(dc)+hmax,
                head_can_AC_RMS_bound_A=limit(headcan),
                pod_can_AC_RMS_bound_A=limit(podcan) if n == 14 else "",
                bus_independent_mVrms=1000*random(bus), bus_aligned_mVrms=1000*aligned(bus),
                bus_aligned_mVpp=1000*np.ptp(bus_aligned), bus_min_AC_mV=1000*bmin, bus_max_AC_mV=1000*bmax, bus_mVpp=1000*(bmax-bmin))


def magnetic_checks():
    """Independent Rev D §12 lossless ripple comparison, not a dispatch model."""
    rows = []
    for u in (10., 10.4, 12., 24., 24.875, 31.5, 32.):
        for f, L in ((100e3, 68e-6), (90e3, 54.4e-6)):
            duty = 1-u/49.75
            delta = u*duty/(f*L)
            assert 0 < delta <= 49.75/(4*f*L)
            rows.append(dict(LV_IN_V=u, Vleg_V=49.75, f_kHz=f/1e3, L_uH=L*1e6,
                             duty=duty, IL_App=delta, C501_Arms=delta/np.sqrt(12)))
    return rows


def superpose(ladder):
    """Overlay the existing L3.1 sinusoidal ripple estimate at each mean."""
    rows = []
    with (OUT.parents[1]/"analysis"/"Ripple.csv").open() as f:
        lf = list(csv.DictReader(f))
    for row in ladder:
        if row["operation"] != "load" or row["f_kHz"] != 90:
            continue
        for case in lf:
            if (int(case["AC W"]) != row["AC_W"] or
                    float(case["Mean V"]) != row["BUS48_V"] or
                    (case["Bank"] == "Upgrade") != (row["kit"] == "14")):
                continue
            pk = float(case["Peak V"]) + row["bus_max_AC_mV"]/1000
            lo = float(case["Trough V"]) + row["bus_min_AC_mV"]/1000
            rows.append(dict(kit=row["kit"], AC_W=row["AC_W"], mean_V=row["BUS48_V"],
                             layout=row["layout"], OR_linear_positive=row["OR_linear_positive"],
                             ESR_120Hz_mOhm=case["ESR mOhm"], LF_Vpp=case["V pp"],
                             HF_mVpp=row["bus_mVpp"], combined_Vpp=pk-lo, peak_V=pk, min_V=lo,
                             brake_margin_mV=1000*(48.9-pk), ripple_margin_mV=1000*(1.2-pk+lo)))
    assert len(rows) == 4*len(LAYOUTS)*len(KITS)
    return rows


def main():
    legs, raw, ladder, refinement = [], [], [], []
    for kit, packs, watts in KITS:
        for corner, vbus, upper in [(False, 48., False), (True, 48., False),
                                      (True, 48.48, False), (True, 46., True),
                                      (True, 50., True)]:
            rows, pulses, args = point(kit, packs, watts, corner, vbus, upper)
            legs.extend(rows)
            raw.append(pulses)
            for layout in LAYOUTS:
                row = network(args, layout)
                ladder.append(row)
                if corner and vbus == 48. and layout.label in ("reference", "fast", "bypass", "buffer"):
                    refinement.extend([row, network(args, layout, 8192)])
    save("Magnetics", magnetic_checks())
    save("Combined", superpose(ladder))
    save("Legs", legs)
    save("Pulses", raw)
    save("Network", ladder)
    save("Refinement", refinement)
    print(len(legs), "legs,", len(raw), "pulse cases,", len(ladder), "network cases")
    print("Nonpositive OR minima:", sum(not r["OR_linear_positive"] for r in ladder))


if __name__ == "__main__":
    main()
