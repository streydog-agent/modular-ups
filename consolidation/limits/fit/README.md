# Control C mechanical fit

[Control C in FreeCAD](Control.FCStd) · [Installed station in FreeCAD](Source.FCStd) · [KiCad PCB](../Control/Control.kicad_pcb) · [Audit](Audit.csv)

**Nominal fit passes for the modeled hardware. Manufacturing, operation and kit approval remain on hold.** The 70 × 106 × 1.6 mm Control laminate uses the existing mounting position. The station still uses two boards. Open the Control model from the rear and expand **Current sensing** for the new components. The Source model includes the [single KEMET APL90 reservoir on Power](../../mechanical/README.md#polymer-reservoir-c502), its two body bands and the harness. [KiCad STEP comparison](KiCad3D.csv) covers all 164 populated Control C component models. Toggle Housing, Dock, Cooling and Reserved in the tree to inspect the normally hidden constraints.

| Check | Result |
| --- | --- |
| KiCad extraction | 240 footprints and 704 pad records. U8401 uses a 0° placement before the rear-side flip. C8401 is at u = 1.4 mm. |
| [Population](Changes.csv) | 24 new references and 10 removed. All 164 fitted package bodies modeled. R535, R546, R8405, R8408 and JP602 retain bare copper only. |
| [Station inventory](Inventory.csv) | All 580 records matched the [full station](../../mechanical/Inventory.csv) by group, label, role, solid count and installed bounds. These include 285 records outside Control. All 13 existing harness routes matched. |
| [Interference](Interference.csv) | No common volumes over 0.00001 mm³ in 560 candidate pairs. The empty data table records the absence of hits. |
| [Package allowance](Bounds.csv) | 169 packages including unfilled sites checked against external obstacles. The minimum for a new component is 0.80 mm between R8406 and the F501 contact allowance. A hypothetical 0.50 mm stack consumes all but 0.30 mm. |
| [Existing harness](HarnessClearance.csv) | 144 checks. J579 and J580 retain 0.20 mm nominal separation and 0.05 mm after the assumed 0.15 mm stack. |
| FreeCAD reload | Control has 295 features and 1,239 solids. Source has 580 features and 1,809 solids. Both reopened and passed shape checks. |

### Outstanding integration

* [TP8401 through TP8405](PadAccess.csv) are bare 1 × 2 mm rear lands. There are no new wires, joints, service loops, probe access allowances or restraints for POST_KP, POST_KN, PACK_PWM, POST_AVG or PACK_SET. TP1216 now carries PACK_OC. Confirm its use and any external connections.
* The new total-post shunt R8400 has no installed location, high-current terminations, Kelvin route or thermal model. The earlier R502 allocation is a separate output shunt reserve. Fit, insulation and temperature must be checked again with these items and the final selected components.
* The updated [packed](../../mechanical/Packed.FCStd) and [deployed](../../mechanical/Deployed.FCStd) assemblies use the same station geometry. Repeat installed and full-kit checks after closing the physical interfaces. The case volume remains a nominal model result.

### Reproduction and scope

After [regenerating the station](../../mechanical/README.md#rebuild), run `bash consolidation/limits/fit/run.sh` from the repository root with KiCad 9.0.2 and FreeCAD 1.0 system Python bindings. [extract.py](extract.py) reads the native board and checks placement and DNP flags. [build.py](build.py) reuses the [station study](../../mechanical/fit.py), redirects generated tables into a temporary workspace, and checks the saved models in independent FreeCAD processes. The [saved check](check.py) runs separately with `python3 -B consolidation/limits/fit/check.py`. It verifies the two PCB digests, model archives, counts and saved tables. A board change requires a rebuild.

The collision pass uses Open CASCADE shape intersections after bounding-box culling. It skips unchanged legacy-to-legacy pairs. The package screen uses full footprint bounds at the placement height allowance, including segmented cable and local wire-exit constraints. The solid model uses simplified bodies and terminals. Copper pads and drilled terminal holes are represented. Tracks, vias, mask, solder fillets, exact component tolerances, wire motion and assembly access require separate review. The reported gaps are geometric, with no dielectric or thermal credit.
