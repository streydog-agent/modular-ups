# DP2 engineering evidence

**HOLD.** At the shared 450 W AC target and a 35 °C inlet, both clean-contact floor estimates exceed the 60 °C limit. Cooling, insulation, mounting and fault protection remain open. [Stage decisions](../docs/Signoff.csv) · [Design review](../docs/design.md)

| Review | Evidence |
| --- | --- |
| Winding choice and cost | [Magnetics](magnetics/README.md) · [Terminal pattern](magnetics/Terminals.csv) · [Three priced lines](magnetics/Cost.csv) |
| First-position startup | [Input transfer, staged loads, mixed roles and clock tests](start/README.md) · [Independent numerical check](start/crosscheck.py) |
| Shared rails | [Load and signed return limits](shared/README.md) · [Supply changes](shared/Migration.csv) · [Loss of bias](../electronics/distribution/Failure.csv) |
| Retired auxiliary architecture | [Supply decisions and faults](domains/README.md) · [Retained loads](domains/Chain.csv) · [Brownout](domains/Stores.csv) · [Battery bias](domains/Cooling.csv) |
| External branch fuses | [Holders, links and cold service](fuses/README.md) · [Heating](fuses/Heating.csv) · [Stored energy](fuses/Storage.csv) |
| Temperature and useful airflow | [Cooling model](thermal/README.md) · [Floor temperatures](thermal/Heat.csv) · [Flow limits](thermal/AirLimits.csv) |
| Insertion and electrical clearance | [Joint review](review/README.md) · [GO plate](review/Gauge.FCStd) · [Tool margins](review/Guide.csv) · [Insulation](review/Dielectric.csv) |
| Two-phase calculations | [Switching model](analysis/stage.py) · [Diode loss](analysis/power.py) · [Installed power balance](thermal/balance.py) |
| Related checks | [Board readback](../electronics/Native.csv) · [Assembly records](../mechanical/reports/) · [Clock and inhibit logic](../firmware/sync/) |

The older domain, thermal, fuse, assembly and firmware studies preserve baseline evidence. Recalculate installed losses, clearances and shutdown with [the new distribution](../electronics/distribution/README.md) before relying on them.

## Run from the repository root

`sh verification/verify.sh quick` uses Python 3.11+ and its standard library to compare the winding, bridge, shunt and fuse choices with the parts registers and repeat the price calculations. It checks the shared supply inventory, pin map, variant changes, signed feeder and fault cases, repeats the earlier auxiliary calculations, then repeats the insertion, pressure, stored energy and heat accounting checks against recorded assemblies and thermal tables.

`sh verification/verify.sh` runs the full engineering checks with Debian `/usr/bin/python3`, NumPy, SciPy, KiCad 9.0.2 with pcbnew, FreeCAD 1.0 with Part and Bash. The checks compare the saved records to new calculations and native geometry. They require no network or previous checkout. Keep assertions enabled.

Use [the full suite](../docs/workflow.md#offline-checks) to include all board, mechanical and firmware checks. Reproducing a recorded failure validates the calculation only. No operating limit follows from a passing comparison.
