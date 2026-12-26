# Source R1 · offline integration candidate

**HOLD for design review.** No fabrication, assembly, purchasing, connection, programming or power authorization. Preserve JP602, R535, R546, R8405 and R8408 open. All five positions still require stencil suppression.

Open [Power](Power/Power.kicad_pro) and [Control](Control/Control.kicad_pro) with KiCad 9. R1 supersedes Power and Control C only in this candidate. Do not add both inventories. [Pin table](Pins.csv) · [U701 contract](U701.csv) · [Population](Population.csv) · [Native audits](Native.csv) · [Delta](Delta.csv) · [STEP comparison](../../studies/source-floorplan/KiCad3D.csv).

The two PCB boundaries include the local guard, current controller, watchdogs, MCU, rail conversion and monitoring, isolated CAN and acquisition interfaces. External measurement electronics, cutoff and independent voltage proofs, thermal hardware and wire terminations still need physical integration. Single R501 fails the 2 W requirement. R580 cannot resolve the pickup conflict or prove 2 µs cutoff. No approved instrument population.
