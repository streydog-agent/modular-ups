# Two boards per battery module

[Placement and copper](review/Boards.pdf) · [Schematic set](review/Schematics.pdf) · [Interactive layout](review/Explore.html) · [Component index](review/Index.csv) · [Electrical review](limits/Current-review.pdf) · [Release checklist](Release.md)

**Power now uses one KEMET APL90A821LH080 at C502.** Control C handles current sensing, per-pack protection and synchronization. Both boards fit the current source housing. Keep the assembly on engineering hold. JP602 and all four current threshold resistors remain open.

![One APL90 at C502 with its leads, jacket and insulated supports](review/Polymer.png)

## Where to look

| Location | Active project | Functions | Board | Quantity in compact kit |
| --- | --- | --- | --- | ---: |
| Roof | [Power](power/Power.kicad_pro) | U501, gate drives, switching leg and reservoir | 68 × 56 mm, four layers | 3 |
| Floor | [Control C](limits/Control/Control.kicad_pro) | Input cutoff, current trips, phase and interlock | 70 × 106 mm, four layers | 3 |
| End cap | [Tail](tail/Tail.kicad_pro) | Service codes and clock termination | 56 × 40 mm, two layers | 1 |
| Controller | [ClockHead](../boards/clock/ClockHead.kicad_pro) | Isolated clock master | 77 × 40 mm | 1 |

The routed subset uses eight PCBs for three sources. This count excludes inverter internals and unfinished electronics. [Earlier boards](../boards/), [Control B](control/) and the original functional drawings preserve the design history.

[FreeCAD station](mechanical/Source.FCStd) · [Power detail](mechanical/Power.FCStd) · [Control detail](mechanical/Control.FCStd) · [Harness](mechanical/Harness.FCStd) · [Packed kit](mechanical/Packed.FCStd) · [Deployed kit](mechanical/Deployed.FCStd)

[Both configurations](review/Kit.csv) include the three stations, controller, 450 W class inverter, six battery clamps and leads, coded tail and associated hardware. The packed case measures **314 × 282 × 224 mm, or 19.835 L nominal**, excluding batteries. The 86 mm chain pitch remains unchanged. The [single-board trials](mechanical/SinglePlaneTrials.csv) show the APL90 overlaps L501 on the proposed floor extension. The two-board arrangement leaves 2.65 mm between the maximum capacitor body and its PCB. Review [lead forming, support and vent clearances](mechanical/README.md#polymer-reservoir-c502). The external R8400 shunt, additional supervision wires and final power terminations are still missing from the fit study.

## Trace a circuit

Download [Explore.html](review/Explore.html) and open it locally. Use **Find APL90**, **Find U501** or **Battery current**. Select a pin to highlight a net or follow a harness connection to the opposite board. Copper views project from the front. See the native projects for exact drills and copper contours.

![Boost controller and local circuit](review/Controller.png)

* [Power](power/) carries the LM5170-Q1 at U501 on B.Cu, centered at (43, 12) mm as viewed from F.Cu. R512 and R513 connect the gate drives to Q502 and Q503. The [two sense leads](review/Kelvin.csv) return to R501 on Control. External L501 sits between Control J562 and Power J551. The return is J563 to J552. J553 goes to external R502. Its sense leads at TP1202 and TP1203 must be separate from the force path.
* C502.1 goes to HV_LOCAL and C502.2 to PGND. C503 is retired. C504–C509 and C524 remain on those rails. See [copper and polarity](power/Feeder.png), [component data](limits/reservoir/), [variant quantities and precharge](System.md) and [pin migration](review/PinMigration.csv).
* [Control C](limits/) measures battery post current with U8401 and the proposed four-terminal R8400. U8402 and U531 provide a programmable per-pack trip. U8210 and U8211 monitor the boost path. U530 and U535/U536 cover output crest and RMS. U1802 generates local phase timing. See the [wiring drawing](limits/Wiring.pdf) and [pack programming checks](limits/pack/).
* [Tail](tail/) terminates clock and CAN separately at 120 Ω each. The independent HEALTH and DOCK codes remain. Neither power nor return joins these four circuits.

![Control C front and rear with post sensing and phase logic](review/ControlFaces.png)

## What the checks establish

The [KiCad 9 audit](review/Native.csv) covers **331 footprints and 889 numbered pins** across Power, Control C and Tail. There were zero ERC, DRC, connectivity or schematic parity findings under project rules. The [migration audit](review/PartMigration.csv) tracks all 422 old pin positions, including merged and retired items. All [13 existing harness connections](review/Harness.csv) agree at the endpoints. [FreeCAD checks](mechanical/) compare both boards with their KiCad models and check installed solids in each kit pose.

The [240 W goal](limits/Goal.csv) is per source. The [host model](../engineering/controls/) takes the lowest verified limit of the installed paths, the characterized battery and any optional per-pack reduction. The [electrical study](limits/reservoir/) finds an acceptable reference ripple estimate for C502, plus a hot high-inductance case that exceeds its rating. Load rejection, outer-loop damping, actual battery removal, hot current capability and programmable protection remain unresolved. See the [release review](Release.md) before interpreting any pass.

## Reproduction

Run from the repository root with KiCad 9.0.2 and its stock libraries and Python bindings. Use Python with NumPy and SciPy. Run `python3 -B consolidation/check.py` for a quick consistency check or add `--native` to repeat native electrical checks. These commands can refresh generated tables. Use a disposable checkout for regeneration.

The [Power build](power/README.md#native-models-and-verification) and [Control C build](limits/README.md#reproduction) describe their native generators and electrical studies. Regenerate the review index after board changes and the mechanical studies before the final check. The phase tests require Icarus Verilog 12 and Yosys 0.52 with MachXO2 support. FreeCAD paths below match Debian. For illustrations use Blender, Inkscape, DejaVu Sans and PyMuPDF.

```sh
python3 -B consolidation/verify.py
python3 -B consolidation/system.py
python3 -B consolidation/aux/delivery.py
python3 -B consolidation/phase/screen.py
python3 -B consolidation/phase/verify.py --board
bash l32/clock/simulate.sh
python3 -B consolidation/timing.py
sh engineering/controls/test.sh
bash consolidation/head/run.sh
bash consolidation/mechanical/run.sh
export QT_QPA_PLATFORM=offscreen
export PYTHONPATH=/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part
/usr/bin/python3 -B consolidation/tail/fit.py
/usr/bin/python3 -B consolidation/kit.py --parallel
/usr/bin/python3 -B consolidation/mechanical/kit_audit.py
/usr/bin/python3 -B consolidation/mechanical/step_models.py
/usr/bin/python3 -B consolidation/mechanical/check_step.py
unset PYTHONPATH
bash consolidation/limits/fit/run.sh
bash consolidation/review/native.sh
blender -b --factory-startup -t 4 --python-exit-code 1 -P consolidation/review/render.py
python3 -B consolidation/review/atlas.py
python3 -B consolidation/check.py --native
```
