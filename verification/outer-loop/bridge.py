"""Compile and query the reviewed model in a temporary directory."""
import ctypes as ct
from pathlib import Path
import subprocess
import tempfile
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
D = ct.c_double
P = ct.POINTER(D)
FREQ = 119.8


def data(x):
    assert x.dtype == np.float64 and x.flags.c_contiguous
    return x.ctypes.data_as(P)


class Model:
    def __init__(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "plant.so"
            sources = [HERE / name for name in ("pulse.c", "plant.c")]
            subprocess.run(["gcc", "-std=c11", "-pedantic", "-O2", "-Wall", "-Wextra",
                            "-Werror", "-fPIC", "-ffp-contract=off", "-shared", "-o", str(out),
                            *(str(p) for p in sources if p.is_file()), "-lm"], check=True)
            self.lib = ct.CDLL(str(out))
        self.lib.integrate.restype = None
        self.lib.integrate.argtypes = [P, P, P, ct.c_int, D, D, D, D, D, P]

    def phase(self, driver, vl, vh, ind, target, n=1, initial=(1., 0., 0.), ss=8., log=False):
        """One column per state followed by switching-cycle observables."""
        x = np.array(initial, dtype=float)
        d = np.array(driver, dtype=float)
        assert x.shape == (3,) and d.shape == (10,)
        assert vh > vl > 0 and ind > 0 and 0 < n < 1000000
        y = np.empty((n, 11) if log else 11)
        self.lib.integrate(data(d), data(x), data(y), n, vl, vh, ind, target, ss,
                           data(y) if log else None)
        return y

    def run(self, p, drivers, spacing=10.):
        assert set(p) == set(PARAMS), (set(p) - set(PARAMS), set(PARAMS) - set(p))
        vec = np.array([p[x] for x in PARAMS], dtype=float)
        h = p['h_us']
        assert p['transit_us'] < p['frame_us'] and p["frame_us"] >= 300.
        assert 0. <= p["extra_us"] < p["frame_us"] and p["sense_us"] > 68.
        assert round(10. / h) * h == 10. and 1 <= p['mask'] <= 7
        drivers = np.array(drivers, dtype=float)
        assert drivers.shape == (3, 10) and all(drivers[:, 6] == 10.)
        n, stride = round(p['duration_us']/h), round(spacing/h)
        assert n > stride >= 1
        raw = np.empty(((n+stride-1)//stride, len(COLS)))
        stats = np.empty(3)
        self.lib.simulate.argtypes = [P, P, ct.c_int, P, ct.c_int, P]
        k = self.lib.simulate(data(vec), data(drivers), n, data(raw), stride, data(stats))
        if k == -2:
            raise ValueError('unbounded passive forward path')
        if k < 0:
            raise ValueError('trajectory outside 20 to 78 V')
        assert k == len(raw) and np.all(np.isfinite(raw))
        result = dict(zip(COLS, raw.T))
        return result, dict(zip(('max_res', 'max_feed', 'min_pri'), stats))


def fields(name):
    """Keep the interface definition in just one place."""
    text = (HERE / "plant.h").read_text().split("enum " + name + " {", 1)[1]
    return [a.strip() for a in text.split("};", 1)[0].split(",")][:-1]


PARAMS = fields("Setting")
COLS = fields("Output")
