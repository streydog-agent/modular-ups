# Engineering evidence

**Distributed 450 W · HOLD.** Start with the [installed review](../physical/Review/README.md), [schematic and layout comparison](../physical/Fabrication/README.md#electrical-change-boundary), [reproduction commands](../docs/handoff.md#reproduction) and [release decisions](../docs/Signoff.csv). Keep all physical work at zero units and zero joules.

* [Power](distributed/review/power.py), [Control](distributed/review/control.py) and [pulse measurement](distributed/review/characterization.py) check exported data and adverse cases. [Inverter](distributed/review/inverter.py) compares the current C3/C4 electrical changes with the original schematic baseline.
* [Chain and load enable](distributed/review/LoadEnable.md) and [master](distributed/review/Master.md) place authority at the keyed end. The [Control sequence](../electronics/Control/Sequence.md) documents the actual trial pin assignments, default inhibits and remaining timing and pickup risks.
* The [clock](clock-interface/README.md), [M1](metrology/README.md) and [K1](pack-limit/README.md) checks retain their historical source inputs. The additional distributed pin and path tests verify the specified connections only. Earlier numerical trials cannot qualify these boards.

## DP2 engineering evidence

**Historical centralized design.** The following analytical limits and cases belong to that configuration.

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

The older domain, thermal, fuse, assembly and firmware studies preserve baseline evidence. Recalculate installed losses, clearances and shutdown with the [distributed system](../docs/implementation-plan.md) before relying on them.

## Run from the repository root

`sh verification/verify.sh quick` checks the distributed station calculations and replays archived winding, shunt, fuse, auxiliary, startup, insertion and cooling records. Use Python 3.11+ with assertions enabled.

`sh verification/verify.sh full` also runs [native clock checks](clock-interface/README.md), startup RTL and the analytical thermal and mechanical regressions. Use a full Git checkout with Debian `/usr/bin/python3`, NumPy, SciPy, KiCad 9.0.2 with pcbnew, Icarus Verilog, FreeCAD 1.0 with Part and Bash. No network is required once dependencies and history are present.

Use the [broader Make targets](../docs/workflow.md#offline-checks) plus the [separate distributed checks](../docs/handoff.md#reproduction). Reproducing a failure validates the comparison. No operating limit follows from a passing replay.
