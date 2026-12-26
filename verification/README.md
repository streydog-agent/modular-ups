# DP1 engineering evidence

**HOLD.** The modeled single-leg fault reaches 27 A in 1.151 µs. Worn contacts put the 24 V, 240 W trial above nominal command. Neither fault interruption nor installed cooling has been qualified. [Stage decisions](../docs/Signoff.csv) · [Design review](../docs/design.md)

| Review | Evidence |
| --- | --- |
| Winding choice and cost | [Magnetics](magnetics/README.md) · [Terminal pattern](magnetics/Terminals.csv) · [Three priced lines](magnetics/Cost.csv) |
| Phase current and fault interruption | [Electrical model](analysis/README.md) · [Waveforms](analysis/Waveforms.csv) · [Shorted leg](analysis/Arrest.csv) |
| Connections and losses | [Contact checks](review/Contacts.csv) · [Hot copper](review/Balance.csv) · [Independent review](review/README.md) |
| Related checks | [Board readback](../electronics/Native.csv) · [Assembly records](../mechanical/reports/) · [Clock and inhibit logic](../firmware/sync/) |

## Run from the repository root

`sh verification/verify.sh quick` uses Python 3.11+ and its standard library to compare the winding, bridge and shunt choices with the station parts and repeat the price calculations.

`sh verification/verify.sh` runs the full engineering checks with Debian `/usr/bin/python3`, NumPy, SciPy, KiCad 9.0.2 with pcbnew, FreeCAD 1.0 with Part and Bash. The checks compare the saved records to new calculations and native geometry. They require no network or previous checkout. Keep assertions enabled.

Use [the full suite](../docs/workflow.md#offline-checks) to include all board, mechanical and firmware checks. Reproducing a recorded failure validates the calculation only. No operating limit follows from a passing comparison.
