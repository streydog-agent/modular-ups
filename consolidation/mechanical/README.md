# Battery module fit study

**Keep two rigid PCBs for the routed circuitry in each source.** One sits below the dock wiring. The other puts the switching devices at the cooled roof and the bulk capacitors above L501. The 86 mm chain pitch, dock and enclosure stay unchanged. **Engineering hold** applies to fabrication, assembly and operation. Pending circuits, terminations, insulation and retention can still change the layout and board count.

Open [Source.FCStd](Source.FCStd) in FreeCAD. The initial view shows Control, Power, support seats and key interfaces. Toggle Housing, Cooling, Dock and Reserved in the tree to inspect the envelope and future spaces. [Source.step](Source.step) includes all groups in module coordinates. [ExitStudy.step](ExitStudy.step) is an optional overlay showing eight local cable exit trials at the same origin. Keep it separate from the installed parts.

## Why two

The [area screen](OneBoard.csv) retains both routed floorplans without sharing area across opposite faces or moving infrastructure. The two board outlines total 11,228 mm². The proposed internal bounds span 74 × 149.5 × 88 mm. The table gives generous upper bounds for one axis-aligned flat board, before insertion, retention and edge margins.

| Plane | Usable area at most, mm² | Constraint |
| --- | ---: | --- |
| XY | 11,063 | Full width and depth |
| XZ | 6,512 | Full width and height |
| YZ near a side | 8,564 | Exclude an 82 × 56 rectangle inside a J105 termination keepout |
| YZ through the center | 11,173.45 | Exclude a 28.4 × 55.4 rectangle in L501, four Ø10 feedthroughs and the Ø11 control bundle |

The center bound applies at X = 28–58 mm. Each tee contains the corresponding circular feedthrough section. [FreeCAD trials](SinglePlaneTrials.csv) also place smaller 70 × 138 mm sheets at the roof and mid-height and a 138 × 84 mm sheet vertically at the center. They intersect 5, 19 and 15 retained objects respectively. Extending the floor card under L501 leaves 0.4 mm above it. Placing either Ø13 mm capacitor over that extension at the existing XY location overlaps the magnetic envelope by about 5,575 mm³.

A denser double-sided placement, angled assembly, rigid-flex or a redesigned magnetic and cooling stack could change the answer. This screen applies to retaining the present floorplans and fixed architecture. A compact single-board alternative would need a new layout, a short commutation path and a validated heat path to the roof.

## Installed coordinates

All positions use mm. The local KiCad origin is the upper left of each outline looking at F.Cu. Positive t points out of F.Cu. The back is at t = −1.6. See [terminal centers](Lands.csv), [all solid bounds](Inventory.csv) and [station placements](Poses.csv).

| Board | Module coordinates (X, Y, Z) | Laminate bounds | Functions |
| --- | --- | --- | --- |
| [Control](../control/) | (8 + u, 25 + v, 14 − t) | X 8–78, Y 25–131, Z 14–15.6 | Guard, interlock, clock receiver and input disconnect |
| [Power](../power/) | (77 − u, 107 + v, 90.5 + t) | X 9–77, Y 107–163, Z 88.9–90.5 | Boost leg, bypass and bulk reservoir |

The clock land rows at X = 42.5 and 49.5 mm pass between the sensing and M04/M08 volumes. The four TO-220 centerlines remain at X = 17.5, 33.5, 49.5 and 65.5 mm with lead rows at Y = 131.35 mm. Their tabs face the separate 1 mm insulating interfaces. C502 and C503 sit on the opposite face, spanning X = 12.5–54.5 mm at Y = 140 and 155 mm and Z = 82 mm on center. Each has a 5 mm vent allowance.

The [change list](Delta.csv) tracks replaced or reserved bodies from [L3.2](../../l32/mechanical/source/). The previous M01, M12, M18 and local capacitor board blocks yield to the new layouts. R502 has a dedicated external volume. M02P, M02N and M03 share a sensing reservation at X = 9–41, Y = 18–40, Z = 15.6–80.6 mm. M04/M08, M06/M07 and the clock loom retain provisional volumes. None of these volumes establishes that the outstanding functions fit on the two routed PCBs. The former M18 phase card site now overlaps Power. The receiver lives on Control. Timing generation, sensing, processing, drive, supply and protection integration still need placement and design review.

## Fit checks and open work

- [Audit](Audit.csv) and [interference results](Interference.csv) cover 250 features, including 125 new or changed features. Of 105 bounding-box candidates, none had common volume above 0.00001 mm³. Comparisons cover new against new and new against retained parts. Unchanged pairs and internal pairs in individual compounds are excluded. Native reload passed. STEP reload preserved solid count and total volume across 695 solids, including reserve bodies.
- Board profiles, terminal pads and component holes come from KiCad. The model uses 0.05 mm land solids, generic small-device bodies at 74% of the footprint box dimensions, assumed package heights, round formed leads and simplified TO-220 bodies. The [second Control check](ControlBounds.csv) expands all 68 small-device boxes to the full KiCad footprint bounds and placement file height allowances. No boxes intersected non-Control object bounds or the four local Control exit bounds. This check excludes mutual footprint spacing. Neither check covers actual solder, vias, trace thickness, all hardware, complete cabling or production tolerances.
- [Selected distances](Clearance.csv) show 0.4 mm between sleeves and Power, 1.5 mm from C502 to L501, and 0.5 mm between TO-220 bodies and Power. Just 0.5 mm combined motion would consume the first and third gaps. The thermal interface consumes the full 1 mm to the roof. Validate dimensions, electrical separation, clamp load, bow, vibration, temperature and venting. Keep fasteners out of the capacitor space. The sensing and M04/M08 reservations touch the rear Control surface. Allocate insulation and retention before fitting those functions. The eight edge seats show support positions only.
- [Terminal trials](TerminalTrials.csv) show four clear short Ø3.6 mm Control exits from J560–J563. **All four straight Power exits collide** with M06/M07. J551 and J554 also collide with K501. A 4.2 × 1.4 mm envelope rising over the reserve with each inner exit shifted 3.5 mm outward clears the modeled solids to Y = 100 mm. These are local space trials only. Design the conductors, finishes, bends, strain relief, current paths and full harness, then rerun the checks with real parts and installation motion.

All changed solids remain inside the module bounds. The full source including dock details spans X = −1.5–93.5, Y = 0–173.75 and Z = 0–112 mm. The script checks the existing three packed source positions and records both PCBs in packed, deployed, upgrade and 14-source expansion poses. The [existing three-source, 450 W packed case](../../l32/mechanical/packing/Envelope.csv) remains 314 × 282 × 224 mm, or **19.834752 L nominal**. This is inheritance from the unchanged exterior. The whole loaded kit and cable pack still require a physical gauge test.

## Rebuild

From the repository root with KiCad 9 Python bindings and the Debian FreeCAD libraries installed, run

```sh
/usr/bin/python3 consolidation/review/extract.py
bash consolidation/mechanical/run.sh
```

The extractor reads the saved boards. The FreeCAD build imports the original source geometry and produces the native document, STEP, mesh and CSV checks. The separate tail and head modules are outside this source study.
