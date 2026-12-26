# Source Control B

**Control B reference.** For the replacement design, thresholds and per-battery protection see [Control C](../limits/README.md). The fixed current ranges and power assumptions on this page belong to the earlier study.

**Unpowered design review only. Keep fabrication, assembly and battery connection on hold.** Open [Control.kicad_pro](Control.kicad_pro) in KiCad 9. The [schematic](Control.kicad_sch) has 29 numbered circuit groups. The [routed PCB](Control.kicad_pcb) merges the previously separate InputCutoff, guard, Interlock and ClockTap circuits. The [Power board](../power/) remains a separate assembly.

[FreeCAD detail](../mechanical/Control.FCStd) · [KiCad front](../review/ControlFront.png) · [KiCad rear](../review/ControlBack.png) · [Interboard harness](../review/Harness.csv)

![Input board, rear timing and local bias](../review/ControlOverview.png)

The 10 A average input limit covers the entire battery path. Use the [lower of pack and system capability](../../engineering/controls/README.md#battery-draw-per-module) for each module. The nominal hardware range remains 8.50 A or 6.02 A at the boost input. Verify the operating range and include ripple, thermal and protection margins within 6 A RMS, 8 A repetitive peak and 240 W mean on the output branch.

## Where to look

All dimensions are in mm. KiCad's upper left board corner is at (100, 50). Local coordinates (u, v) start there. The 70 × 106 × 1.6 laminate sits at x = 8 + u and y = 25 + v with front copper facing the floor at z = 14. Front components extend toward lower z. Rear components extend upward from z = 15.6. Only J1801 and J1802 have through pads. See [placement](placement.csv) for part locations and provisional height allowances and [pads](pads.csv) for individual contacts and legacy references. Check actual package heights, termination access, wire bends, insulated supports and solder tails in the mechanical study.

| Area in front view | Circuit | External boundary |
| --- | --- | --- |
| Top, v < 23 | M18 U1801 isolated receiver with J1801 in and J1802 out | Pins 1–4 carry CLK5_ISO, CLK_A, CLK_B and CLK_R_ISO. The head drives the pair. The far end retains termination. |
| Left, u < 29 and v ≥ 24 | M12 U505 current measurement, U532/U533 reference and bias, U535 RMS path, comparators and U534 latch | TP1201/02/03 connect to external R502 pins 3/4/2. Use separate voltage and Kelvin conductors. |
| Lower centre, u = 30–47 | M13 U631 request sample, U632/U633 qualification and U634 direct trip OR | TP1351 receives PWM_REQ. TP1304/11 receive HARD_OK and INPUT_LOSS. TP1305/08/09 now monitor local CLK_OK, CLK_BAD and FAST_TRIP. TP1312 carries FAST_PLUS. |
| Right, u ≥ 49 and v ≥ 23 | M05 Q561/Q562 opposed disconnect, D501 flywheel reservation and R501 four-terminal input shunt | J560/561 receive conditioned BOOST_IN and return. J562 goes to external L501 pin 1. J563 returns from the power stage. J564–568 carry ISO_GATE, ISO_SRC, CSB1, CSA1 and LV_FAST. |

## Rear components and test points

The back face uses 111 additional footprints, including eleven wire lands. Both faces use the same coordinates in the copper maps. The [KiCad renders](../review/ControlFaces.png) show each mounting face directly.

| Area | Circuit | Verification boundary |
| --- | --- | --- |
| U8103, L8200 and D8200 | V5 to 10.5 V. U8200 verifies the local bias window | J670 and J671 supply U501 only. The fan, contactors and other rails require their own supplies. Check [bias delivery](../aux/Delivery.csv) at both ends. |
| U8210, U8211 | Amplify R501 force taps independently of the U501 Kelvin pair. High input voltage selects current foldback. | R8210 and R8211 are distinct from the Kelvin filters. The shunt itself is common to both measurements. Prove faults independently. |
| U8220, U8221, U618, U619 | Limit and filter the duty command. U619 selects zero when inhibited. | TP8200 accepts external duty. J676 drives ISETA. Use a high-impedance isolated probe at TP8201. Keep AGND separate from PGND here. |
| X1801, U1802, U1803, U1807 | 100 MHz oscillator, phase synthesis, local one-shot and returned clock buffer | CLK_RX feeds U1802. R1801 connects to J675. J681 returns the pulse proof. Test open SYNCOUT and a stopped oscillator independently. |
| U507, U612, U617, JP602 | Cold arm then run permission with asynchronous fault removal | TP8314–16 are external enrollment, auxiliary arm and run arm. R8310 and R8311 bias missing POWER_OK and INPUT_LOSS toward inhibit. **JP602 stays unpopulated.** |

The [analog design](../aux/) describes component limits. The [logic design](../phase/) includes the RTL, pin constraints and fault simulations. Neither provides cold enrollment, rail generation upstream of V5 and V3V3, independent isolation or proof of a dead bus.

The local library includes TI DCU0008 and DGK0008 land patterns with 0.20 mm pad gaps. Their row spans are 3.10 and 4.40 mm respectively. Check [U1803](https://www.ti.com/lit/ds/symlink/sn74lvc1g123.pdf) and [U8211](https://www.ti.com/lit/ds/symlink/tlv9032.pdf) against the ordered packages. Require the board house to review paste, mask webs, 70 µm copper etching and four filled and capped 0.30 mm holes in the U1802 exposed pad. The XO trace is 5.004 mm without vias. The boost switch node is 6.75 mm of 0.48–0.50 mm copper. The two local differential trip traces each total 4.125 mm. These are geometry checks. Verify all coupling, return paths, noise and timing on actual hardware.

## Connections that changed

* BR_CLEAR, POWER_OK, BRANCH_TRIP, V3V3 and PGND now connect in copper. Removed duplicate TP1302/03/10/06/07 correspond to retained TP1205/07/04/08/06. M13 TP1301 became TP1351 to avoid a reference collision with Service. TP1210 receives V5.
* TP1805 replaces J1805 pin 2, the CLK_RX output. The receiver now draws local power directly from V3V3 and PGND, replacing J1805 pins 1 and 3. CLK_RX now feeds U1802. CLK_OK and CLK_BAD come from U617 and U1805.
* Logic fixture terminals use surface contacts. The local [WireHands library](WireHands.pretty) derives from KiCad 9 Connector_Wire with paste apertures removed on J560–568. High-current lands need strain relief, solder process qualification and joint temperature measurements. The small surface pads are review interfaces pending connector and harness design.
* In1 connects the logic return to the power return beside J561 through one 1.8 mm long, 3 mm wide copper bridge. Keep force current on the right. Avoid additional external paths through the sense and fixture returns. In2 distributes V5 and V3V3 separately. The on-board R502 sense paths including the matched input filters total 6.249 and 6.331 mm of trace, with no vias. Verify ground movement, reference noise and false trips with the actual harness and switch edges.

## Electrical holds

**Clock integrity and isolation.** Four copper exclusion areas provide a nominal 7 mm barrier around the clock island. Only the isolated receiver package straddles the barrier. Verify required creepage, clearance, board-edge exposure and wire insulation for the installed environment. The front pair retains its original 0.25 mm width and 0.50 mm gap in the parallel sections. Each conductor has 8.346 mm through length and 9.131 mm receiver stub. A four-layer trial stack uses 70 µm copper throughout, 0.28 mm outer dielectrics, 0.74 mm core and 0.01 mm masks. At relative permittivity 4.5, a coupled microstrip approximation gives 119.3 Ω differential versus 101.9 Ω at 0.20 mm dielectric. The 0.26–0.30 mm sensitivity spans 115.8–122.4 Ω. Mask, etch, pads and wire transitions are omitted. Require fabricator confirmation, field solution, TDR and measured end-to-end timing before relying on interleaving. Check the [clock study](../../boards/clock/) before expansion.

**Input losses and shutdown.** The [cutoff estimate](../../boards/power/) carries over the 100 °C conductor model with 25 µm via plating. Estimated copper resistance is 4.115 mΩ. At twice 2.53 mΩ per switch, including the 5 mΩ shunt, 10 A DC gives 1.9235 W against a 2 W allocation. At 2.2× the estimate reaches 2.0247 W. This excludes ripple, joints, switching and auxiliary losses. Confirm 70 µm etching at 0.20 mm minimum track and spacing, via plating, current density, hot resistance and temperatures in the packed assembly. C501, L501, gate driver, independent interruption, fuse coordination and shorted-shunt proof remain external. R561 alone cannot guarantee rapid turn-off. Qualify D501, failed-short behavior and reverse feed.

**Trip and reset.** The [guard review](../../boards/guard/) still applies. Only a qualified external U630 clear after dead and open proof may drive TP1205. Every rising PWM_REQ resamples clock state. A second request or relock can erase the loss indication. FAST_PLUS clears U612 through U1805 and U507. U617 gates PWM_DRV, which stops at the unfitted JP602. Keep a separate, verified dead-state supervisor. Verify sensor bandwidth, rail sequencing, clear timing, gate removal and removal under load before powered review.

## Reproduce the checks

Use KiCad 9.0.2, matching stock footprints, system Python with pcbnew and a C++17 compiler. From this directory run the following commands. The first rebuilds the native files and placement tables from the four archived projects under [boards](../../boards/), the aux and phase part definitions and [rear placements](back.json), overwriting local edits. The second works independently on the saved files.

```sh
/usr/bin/python3 -B build.py
/usr/bin/python3 -B verify.py
```

The [audit](audit.json) records zero native ERC or DRC violations, zero unconnected items and zero schematic parity differences. The 319 retained assignments and 321 additional rear pin assignments match the saved schematic and 668 numbered pad instances across 226 footprints. The seven removed contacts are checked against the surviving nets. The verifier also compares all 68 cutoff and 57 clock trace/via objects at 0.00001 mm coordinate resolution, all 11 cutoff zone outlines outside In1, the clock keepouts and stack thicknesses. [Route totals](routes.csv) omit planes and via barrel lengths. These checks cover the model and leave installed wiring, fabrication capability, protection, timing and thermal performance open.

The [3D comparison](KiCad3D.csv) matches 474 solids in 158 mounted packages to the FreeCAD envelopes. The local STEP files use the installed orientation and package allowances. Regenerate them after changes with the [mechanical instructions](../mechanical/README.md).
