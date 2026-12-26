# Two boards per battery module

**Current revision** — [Control C](limits/README.md) replaces Control B in the source station. [Routed PCB](limits/Control/Control.kicad_pcb) · [Schematic](limits/Control.pdf) · [FreeCAD](limits/fit/Source.FCStd). The full kit, release studies and figures below document Control B. Its current and power assumptions are historical.

[Release checklist](Release.md) · [Illustrated placement and copper](review/Boards.pdf) · [Schematics](review/Schematics.pdf) · [Interactive layout](review/Explore.html) · [Component index](review/Index.csv) · [FreeCAD source](mechanical/Source.FCStd) · [Packed](mechanical/Packed.FCStd) · [Deployed](mechanical/Deployed.FCStd)

![Two-board installation, rear capacitors and local LM5170-Q1 controller](review/Overview.png)

**Engineering review only. Keep fabrication and operation on hold.** The six earlier circuits and the local boost controller now occupy two rigid PCBs per battery. The two passive end-cap circuits share a third design. The existing clock master stays in the controller. For three batteries the routed subset drops from 21 boards to **eight**, spanning four designs. This count excludes the inverter internals and all unfinished electronics. The earlier [nine engineering designs](../boards/) remain available to audit the change.

## Finding the boost controller

[U501](power/Capture.md) is the LM5170-Q1 on **B.Cu of Power**. It is centered 43 mm from the left and 12 mm from the top as seen through the board from F.Cu. The [KiCad project](power/Power.kicad_pro) has local STEP models. [Power.FCStd](mechanical/Power.FCStd) opens directly on the controller side. The [offline viewer](review/Explore.html) starts on U501 with shortcuts to both gate outputs, feedback, compensation and sync.

![Controller, shunt input and bootstrap detail](review/Controller.png)

[The local loop analysis](boost/) covers the controller and drive. The [Control schematic](control/Control.kicad_sch) now includes U8103 bias, U8210/U8211 fault detection and foldback, U1802 phase generation, watchdog, feedback and hardware enable latches. JP602 remains open. [All 13 low-current leads](review/Harness.csv) now have matched endpoint nets and [modeled paths](mechanical/Harness.FCStd). The [available-power study](aux/Capacity.md) projects 181 W nominal and 168 W adverse with three 24 V sources at 88% assumed net boost efficiency. The 450 W figure describes the inverter.

![Control B on both faces](review/ControlFaces.png)

## What changed

| Location | Current project | Previous cards | Size | Quantity in a three-source kit |
| --- | --- | --- | --- | --- |
| Roof | [Power](power/Power.kicad_pro) | BoostLeg, BulkBank, new U501 circuit | 68 × 56 mm, four layers | 3 |
| Floor | [Control](control/Control.kicad_pro) | InputCutoff, guard, Interlock, ClockTap | 70 × 106 mm, four layers | 3 |
| Removable cap | [Tail](tail/Tail.kicad_pro) | Service, ClockTail | 56 × 40 mm, two layers | 1 |
| Controller | [ClockHead](../boards/clock/ClockHead.kicad_pro) | Unchanged | 77 × 40 mm | 1 |

A single rigid board would have to retain the cooled tab locations and fit around the magnetic core, relay and mating hardware. The [single-plane trials](mechanical/SinglePlaneTrials.csv) found five obstacles at the roof, 19 at mid-height and 15 in the vertical trial. At the floor a 13 mm capacitor cannot fit in the 5 mm underside space and collides with L501 above the board in either proposed position. The [area check](mechanical/OneBoard.csv) assumes the two current floorplans stay intact. A denser double-sided layout or changes to the magnetic and thermal hardware could reopen the choice. The two-board approach keeps the current case and the 86 mm chain pitch.

The [source model](mechanical/) places real pad locations and component envelopes in the shell. Open the [system models](review/Kit.csv) to inspect both poses with the 450 W class inverter, controller, all three sources, tail, three harnesses and six clamps. Batteries travel separately. The packed design retains the 314 × 282 × 224 mm external envelope, about **19.835 L nominal**. The system documents group the parts by module and function. Toggle the hidden housing, cooling, dock, support, interface and reserve groups to restore the complete geometry. The individual source and [tail](tail/Tail.FCStd) documents expose the part names. STEP exports include the hidden geometry.

## Trace a circuit

Download [Explore.html](review/Explore.html) and open it locally. Select a board, search for a reference, net or old board name, then select a pin to highlight its net. Select B.Cu for C502 and C503. Use **Find phase engine** for U1802. Select an interboard signal and follow the wire to its opposite end. Every view projects from the front. For precise shapes and drills use the native KiCad projects.

- [Control](control/) now joins BR_CLEAR, POWER_OK, BRANCH_TRIP, V3V3 and PGND internally. Five redundant probe locations are gone. TP1351 carries PWM_REQ and TP1805 carries CLK_RX. J1801 and J1802 maintain the isolated clock path independently of local logic power.
- [Power](power/) connects C502 and C503 directly to HV_LOCAL and PGND. Removing J555, J558 and J559 removes the two wire paths that crossed C502. The high-current path still traverses external L501 between Control J562 and Power J551. Control J563 and Power J552 provide the associated return. J553 goes to external R502 pin 1. Keep the R502 sense conductors at TP1202 and TP1203 separate from the force connections. U501 replaces the J556 and J557 drive cables. Its outputs reach Q502 and Q503 through R512 and R513 on the board.
- [Tail](tail/) terminates the clock and CAN pairs separately at 120 Ω each. The two distinct HEALTH and DOCK codes remain. No power rail or return joins the four circuits.

The [KiCad 9 audit](review/Native.csv) covers all 318 footprints and 855 numbered pins on the three revised PCBs. It found zero ERC and DRC violations, zero unconnected items and zero schematic parity differences under the project rules. [Pin migration](review/PinMigration.csv) accounts for all 422 previous numbered pin positions across the eight replaced designs, including merged probes and discarded wire pads. Also see [part migration](review/PartMigration.csv) and [current nets](review/Nets.csv). These checks cover the saved circuits only.

## Remaining engineering risks

1. **Wiring and fit.** The [source audit](mechanical/Audit.csv) found no intersections in the nominal model. The full [packed and deployed checks](review/Kit.csv) also found none. The [four insulated copper links](mechanical/Links.csv) clear the nominal relay and logic volumes where four straight wires collided in [separate trials](mechanical/TerminalTrials.csv). The links stop at Y = 100 mm. Their final joints, full power wiring, strain relief, tooling access and tolerances remain open. The tightest can-to-PCB gap is 0.4 mm. The unchanged [clock head](../engineering/Review.md) still has only 0.1 mm behind its wire lands. A [front-entry option](head/) improves clearance using a separate floor and contact design.
2. **Heat and current.** Use the [lower of battery and system capability](../engineering/controls/README.md#battery-draw-per-module) within the 10 A total average battery ceiling. Retain the simultaneous branch limits of 6 A RMS, 8 A repetitive crest and 240 W mean. The modeled gain and shunt corner can draw 10.055 A including auxiliaries at 9 A nominal. Compare [profile pin bounds and nominal hardware range](boost/ProfileCommand.csv) when checking proposed commands. The [cutoff estimate](control/audit.json) reaches 1.924 W of a 2 W budget at twice nominal switch resistance. The [capacitor model](power/README.md) now uses central supply and return feeds. All 36 matched cases meet the 52% target. Opposite ±10% ESR variation reaches 54.94%. Screen the pair and verify ripple, temperatures and insulation before assigning usable power.
3. **Protection and missing circuitry.** Metrology, upstream rail generation and part of the supervision and isolation chain still use reserved volumes. L501, fuses, relay and external R502 still require detailed integration. Verify the [bias and command limits](aux/), [phase logic](phase/) and local latches. Complete independent interruption, switch and contact proof and discharge. Qualify the local gate drives and sense input, including the 300 mV differential absolute limit. The external-disconnect configuration disables the chip’s switch check. A second PWM request must never erase the only record of clock loss. The controller and inverter interface electronics also remain incomplete. Removal requires shutdown and a verified cold restart.
4. **Clock distribution.** The [length table](review/ClockLengths.csv) uses saved copper, new pad coordinates and two wire assumptions. Each line section takes the longer A/B path. The [216-case study](review/ClockSweep.csv) varies shunt load, source impedance, line impedance and length. Across 72 three-source cases the modeled receiver crossing span peaked at 4.975 ns against a 15 ns allocation. At 14 and 16 sources, 52 and 60 of 72 cases exceeded it, respectively. The lumped tap and lossless line model omits measured cable behavior, distributed stub effects, receiver propagation spread, phase control and switching noise. Confirm impedance and timing on the installed harness. This calculation cannot establish converter stability.

## Reproduction

Use KiCad 9.0.2 with the stock libraries and Python bindings. Keep each project directory intact. Run from the repository root. The verification script re-extracts the saved copper and writes fresh tables. The analysis uses NumPy and SciPy. For a quick audit of the saved files run `python3 -B consolidation/check.py --native`. Full phase tests require Icarus Verilog 12 and Yosys 0.52 with MachXO2 support. Use the board-specific build scripts only on a copy to regenerate native files.

```sh
/usr/bin/python3 -B consolidation/control/verify.py
python3 -B consolidation/aux/design.py
python3 -B consolidation/aux/evaluate.py
python3 -B consolidation/aux/capacity.py
python3 -B consolidation/boost/audit.py
python3 -B consolidation/boost/command.py
python3 -B consolidation/boost/evaluate.py
/usr/bin/python3 -B consolidation/power/audit_capture.py
/usr/bin/python3 -B consolidation/power/check.py
python3 -B consolidation/verify.py
python3 -B consolidation/phase/screen.py
python3 -B consolidation/phase/verify.py --board
bash l32/clock/simulate.sh
python3 -B consolidation/timing.py
bash consolidation/head/run.sh
bash consolidation/mechanical/run.sh
export QT_QPA_PLATFORM=offscreen
export PYTHONPATH=/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part
/usr/bin/python3 -B consolidation/tail/fit.py
/usr/bin/python3 -B consolidation/kit.py --parallel
/usr/bin/python3 -B consolidation/mechanical/kit_audit.py
/usr/bin/python3 -B consolidation/mechanical/check_step.py
/usr/bin/python3 -B consolidation/control/shapes.py
unset PYTHONPATH
python3 -B consolidation/check.py --native
bash consolidation/review/native.sh
blender -b --factory-startup -t 4 --python-exit-code 1 -P consolidation/review/render.py
python3 -B consolidation/review/atlas.py
```

The CAD commands use the Debian FreeCAD module paths. The review exports use Blender, Inkscape, DejaVu Sans and PyMuPDF. KiCad supplies the schematic plots. The previous phase evidence remains under [engineering](../engineering/). Its checksums apply to that baseline. Use the audits in this directory for the consolidation.
