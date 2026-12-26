# Components and fixture inputs

Open [Source](../Source.FCStd), [Packed](../Packed.FCStd) or [Deployed](../Deployed.FCStd) for the installed design. **Engineering HOLD.** The housing input documents include inherited hardware and occupied space used by the assembly code. Their raw parts lists and original board envelopes do not represent the final assembly.

| Input | Purpose |
|---|---|
| [Source housing](source/Assembly.FCStd) · [inventory](source/Inventory.csv) · [parts](source/Parts.csv) | Frame, mechanical interfaces, wire tails and retained links. The [assembly code](../tools/assemble.py) filters the inherited geometry and installs the active Power and Control pair. |
| [Controller housing](controller/Assembly.FCStd) · [inventory](controller/Inventory.csv) · [parts](controller/Parts.csv) | Supervisor and the front-entry clock distributor. The active assembly replaces the reserved 75 W block with the installed Carrier. |
| [Carrier](Installed.step) · [solids](Installed.csv) · [bridge](Bridge.step) | Located supply, bridge, film and lead clearances in controller coordinates. |
| [Tail](Tail.FCStd) · [dock parts](dock/) | Passive combined termination and common mechanical interfaces. The two transit guards have no electrical codes. |

Individual S, H and D part models describe the source, controller and common dock features respectively. The [shared model](../kit/model.py) positions the components and the [case generator](../kit/case.py) defines the storage envelope. The [reference checks](../kit/reference/) use only the 26 mating lands and the kit features outside the three sources from the [integration baseline](https://github.com/streydog-agent/modular-ups/tree/1b243a9223437bb2b394ae6264abda0041835a56/compact-kit/). The active [inventory](../reports/Source.csv) and [hardware definitions](../tools/hardware.py) control the occupied geometry.

The source housing input predates the service bay. Its F501 and F1101 bodies, terminals, Kelvin drops, lamp strip, front rail cuts and latch witness are superseded by the [fuse bay generator](../tools/fusebay.py). Inspect [Source](../Source.FCStd) for the seated hardware and [Service](../Service.FCStd) for the open cover. Only the installed source and its copies in the two kit poses define the revised clearances. The shared side interfaces, head and tail stay fixed. Changes to the external kit reference are confined to J101 transit guards and deployed harness poses.

The [hardware allocation](../reports/Hardware.csv) accounts for replacement coil arches, capacitor restraints, thermal interfaces, grille relief, fan posts and duct fins. [Nest](../Nest.FCStd) and the [GO plate](../../verification/review/Gauge.FCStd) are bench tooling only.
