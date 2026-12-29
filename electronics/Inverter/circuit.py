"""One-page inverter interface. Pin numbers match the field connectors and devices."""
from dataclasses import dataclass
from pathlib import Path
import csv

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
G, F, X = "P2", "CLK_R_ISO", "NC"
products = {}


@dataclass
class Device:
    ref: str
    value: str
    mpn: str
    land: str
    name: str
    pads: dict
    nets: dict
    types: dict
    page: str
    fit: str
    duty: str
    left: tuple
    bypass: str = ""


def rows(file):
    with file.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def add(ref, value, mpn, land, name, pads, nets, duty, *, ids=None, fit="FIT", left=None):
    assert ref not in products, ref
    pads = pads.split()
    nets = nets.split()
    keys = list(map(str, ids if ids else range(1, len(pads)+1)))
    assert len(keys) == len(pads) == len(nets) == len(set(keys)), ref
    left = tuple(map(str, left if left else keys[:(len(keys)+1)//2]))
    assert len(left) == len(set(left)) and set(left) <= set(keys)
    types = {n: "no_connect" if pad == X else "passive" for n, pad in zip(keys, pads)}
    products[ref] = Device(ref, value, mpn, land, name, dict(zip(keys, pads)),
                           dict(zip(keys, nets)), types, "Inverter", fit, duty, left)


def res(n, val, a, b, duty, size="0603"):
    metric = {"0603": "1608", "2512": "6332"}[size]
    add("R"+str(n), val+" 1%", "RC"+size+"FR-07"+val+"L",
        f"Resistor_SMD:R_{size}_{metric}Metric", "Resistor", "1 2", a+" "+b, duty)
