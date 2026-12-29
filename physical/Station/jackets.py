"""Installed through sizes. Incoming lot and free liner IDs are gauged separately."""
from datums import PHYSICAL, read

WIRE = {int(p["AWG"]): round((float(p["NomOD_in"])+float(p["PlusMinus_in"]))*25.4,4)
        for p in read(PHYSICAL / "Harness" / "Wire.csv")}
assert WIRE == {10:3.4544,14:2.4892,18:1.7526,20:1.4478,22:1.2954,24:1.143,26:1.016}

# The four integral motor leads have their own PVC jacket.
FAN = 1.24
