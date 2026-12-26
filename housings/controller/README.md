# HD · Central controller housing M01

**Offline candidate #63. Manufacturing and operation on hold.** [Assembly](Assembly.FCStd) · [STEP](Assembly.step) · [Native parts](parts/) · [Hardware](Parts.csv) · [Assembly instructions](../../manufacturing/controller/README.md) · [Shared origin and rebuild](../../studies/dock-datums/README.md)

The head sits to the left of station one. Use X-80 at the inverter coupling, X0 at J106, Y0 at the front stop actuator and Z0 at the feet. The 80 mm spacing between planes excludes projecting guides and return hooks at X+11.5. [Free envelope](Envelope.csv) reaches Y284 and Z112. The inverter and first source each stand on their own feet. Review the [common joint](../../studies/dock-datums/Interface.pdf) before moving either one.

## Electrical and mechanical alignment

| Item | Position in installed mm | Check still required |
| --- | --- | --- |
| [Supervisor](../../consolidation/controller/Parts.csv) | KiCad (u,v,t) maps to (-10-u,45+v,88+t) with t from the underside. Corrected X_mm is 60-u. Body X-70 to -10, Y45 to 157. Front Z89.6. | 224 footprints including 191 fitted parts, simplified bodies and lead starts. Package courtyards, insulation, flex and full wiring remain separate. |
| H14/H15 cleats | Ø2.4 NPTH at X-67 and -13 crossed with Y48 and 154. Install F06 from above. | Front right cleat reduces J106 cable relief locally at Z80.6. No credit for a full 21 deep termination block there. |
| J2201 | First pogo at X-35.5 Y75. Pin 6 at X-44.5. | Lid, actuator and lock witness removed. Probe along -Z only with approved isolated tooling. |
| [S18 front ECO](../../consolidation/head/README.md) | Pocket X-52 Y45 depth 1.60 leaves 2.40 web. H16 carrier, board underside Z9.1, front Z10.7. Four passages at Y24.5, Z34.5 to 46.5 at 4 pitch. | Keep the floating return separate. Rear leads are incompatible. Sleeve and formed contact retention remain unproved. |
| Bank | Six horizontal C2101 sleeves, axes parallel X, Y178, 210, 242 by Z27,59. Ø31.50 × 52 max. H17 lower saddles and H21/22 webs. | Carrier and six vent volumes provisional. Only 0.25 nominal to rear panel. Zero residual under the screening stack. Require actual OD, location, vent clearance and pressure tests. |
| Distribution | R_SUM, R_LOAD, F_HEAD and disconnect envelopes in X-51 to -32. BUS_RET and AUX_R have distinct unconnected lower routes. S05, S06, brake and auxiliary fuses retain separate reserves. | Missing switching, fusing, independent stop mechanisms, conductor cross-sections, both end terminations and bend sweeps prevent physical release. |
| Inverter | H04 window Y58–102 Z26–70; J405 Y75–85 Z14–19. Keyed surround, monitored seats and shutter on X-80. | H11 and H12 are solid inert blanks. No AC terminals on this housing. Both the 450 W and separately carried expansion interfaces still need qualified connectors. |

[model.py](model.py) generates exact mechanical solids and applies the [corrected wire positions](../../studies/controller-architecture/Ports.csv). [Inventory.csv](Inventory.csv) records the installed coordinates and [Inputs.csv](Inputs.csv) pins the source hashes. [29 custom drawings](PartsReopen.csv) include editable FreeCAD operations. The assembly is a positioned review copy. Change Motion B2 to 24 mm to inspect the cover with its controls after disconnection. B3 separates the lower deck for inspection. Return both to zero for nominal positions.

## Review result

The [assembly reopen](AssemblyReopen.csv) returned 573 solids in each format. [569 installed objects](Audit.csv) yielded 161,596 pairs, 204 narrow checks and [no intersections](Interference.csv) over 0.00001 mm³ between objects. [Vertical drivers and six probe axes](Access.csv) clear in their designated states. [Lid lifts](Service.csv) clear at seven samples. A wider Ø5.2 tool at X-67 Y48 intersects two top pieces if left in place. [Joint checks](../../studies/dock-datums/Mates.csv) include absent, compact and expansion inverter states. The two inverter planes merely meet. Their internal geometry is not approved.

A 7.5 mm component allowance leaves 1.90 nominal under the lid and 1.39 in the assumed height stack. The 0.8 OD lead starts have an illustrative 2.4 minimum centre radius. A side-edge bend has space at nominal width. Contacts do not include full cable bundles or tools. [P01](../../studies/housing-process/README.md) screens floor strength and heat conduction. See [unresolved stacks](../../studies/dock-datums/Stacks.csv). No seal, handling, shock, separation, torque, temperature or service approval is implied. Hold J406 shuttered in compact service. No expansion bank, hard starter, appliance branch or other optional hardware is added to this housing parts list.
