# Auxiliary power review

**Earlier circuit study at `b4948e2`.** The [shared-rail handoff](../distribution/README.md) supersedes these supply, return and harness assignments. The original files support regression checks and the review variant.

**Engineering HOLD • 0 units • 0 J.** Offline design only. No procurement, manufacture, connection, programming or powered work. Keep every physical omission, including R90179, R90181, R90182, R90188, R90190, R90198, R90346, JP401 and the carrier enable R2504.

Open the parent project in KiCad 9, then select the child in the hierarchy. These off-board functions have no routed host. Each station still has one Power board and one Control board. The clock, phases, board interfaces and two [field fuse positions](README.md#station-fuses) are unchanged.

| Project | Child sheet | Review plot | Electrical change |
|---|---|---|---|
| [HeadBias](HeadBias/HeadBias.kicad_pro) | [BusBias](HeadBias/BusBias.kicad_sch), 2 | [Meter and brake](../drawings/BusBias-Schematic.pdf) | Separate converters and return paths to BUS_RET |
| [Disconnect](Disconnect/Disconnect.kicad_pro) | [Auxiliary](Disconnect/Auxiliary.kicad_sch), 3 | [Floating drive](../drawings/Auxiliary-Schematic.pdf) | U90138 transfers energy and command to the tee gates |
| [Cooling](Cooling/Cooling.kicad_pro) | [FanBias](Cooling/FanBias.kicad_sch), 2 | [Fan and coils](../drawings/FanBias-Schematic.pdf) | Local buck-boost with separate output cutoff |
| [Cooling](Cooling/Cooling.kicad_pro) | [Cutoff](Cooling/Cutoff.kicad_sch), 3 | [Independent inhibit](../drawings/Cutoff-Schematic.pdf) | Active-pack authorization, asynchronous clear and physical omission |

## What changes in the count

The comparison covers the SCW and UWS plug-in modules in [Parts](Parts.csv) at f4137c8 and their successors. The 48 V carrier, board regulators and other supplies remain outside that count. Each station drops two modules, one external gate bias buck and its filter. The floating driver still transfers power. The local buck-boost still converts battery energy. Only the tee's intermediate 12 V and 5 V rails disappear.

| Count | One station | Compact with head | 14 stations with head |
|---|---:|---:|---:|
| SCW + UWS before | 6 | 29 | 95 |
| SCWN + UWS now | 4 | 23 | 67 |
| Interface units before → now | 494 → 546 | 2,024 → 2,180 | 7,536 → 8,264 |
| Unpriced units before → now | 147 → 180 | 611 → 702 | 2,277 → 2,731 |
| Priced rows only, USD before → now | 326.93 → 259.773 | 1,491.35 → 1,265.859 | 5,241.88 → 4,277.662 |

The last row multiplies nonblank estimates by population. Missing prices include U90145 and support parts. The partial decrease cannot establish net savings. Per station, Disconnect falls by 7 units. Cooling adds 48, Tee adds 9 and Station adds 2. The [assembly counts](Assemblies.csv) include unresolved integration lines. [Exclusions](Exclusions.csv) assign B1401 to the housing owner and avoid double-counting routed boards. The expansion column is arithmetic only.

The [FreeCAD study](../../mechanical/Auxiliary.FCStd) and [station](../../mechanical/Source.FCStd) show selected clearances. [Envelopes](Envelopes.csv) remains a planning inventory. [PartitionFit](PartitionFit.csv) applies a 35% integration allowance to candidate and estimated boxes, including those illustrated as gauges. Do not add the gauges again. Neither a gauge nor a schematic implements the solder lands, thermal vias, creepage, insulation, bus routing or assembly process.

## Isolation and preload

[SCWN03A](https://media.masterelectronics.com/productfiles/mf-mw/scwn03dcwn03-spec.pdfpdfjs.pdf) takes 9–18 V on 22/23 with return 2/3. Leave 9/11 open. Pins 14/16 supply the specified island. The no-minimum-load feature does not extend the published single-output load-regulation test below 10%. [Rail allocations](../../verification/domains/Islands.csv) and [resistor margins](../../verification/domains/Bleeds.csv) are screens.

* Keep the 75 Ω burdens R90155/R90162 on OVP5_A/B. Check operation over the accepted window, including the falling brownout edge where 60 mA may no longer be guaranteed. Require shutdown before leaving the validated range. R90034, R90090, R90104 and R90183 use 412 Ω on BR12, CUT12_A/B and ISO12.
* The other eight channels use 4.7 kΩ bleeds. Prove regulation and decay at light load, check each resistor open or short, verify pulse and hot ratings and independently establish dead state. Counting only those output resistors at nominal voltage gives 4.216 W compact versus 7.685 W previously, excluding conversion losses and the new local loads.
* U90007 feeds J2101 alone. A [shared-meter trial](../../verification/domains/RejectedMeter.csv) required 1.991 W at the branch current limit against a 1.8 W hot allowance. Retain U90010 and U90011 for brake bias. Their primary HOLD12 protection remains common. Preserve separate RUN, loop, monitor, clock and fast-cut channels. Verify isolation inside U90065 and U90066 across BUS_RET and HEAD_RET.
* The manufacturer recommends a 0.8 A fast fuse on each SCWN 12 V input. **Branch protection remains unresolved.** Do not credit the upstream eFuses or F3801 against that requirement. The 28.2 mF head store alone holds 2.46 J at 13.2 V downstream of its eFuse. Determine fault current from the actual ESR, harness, paralleled sources and hot conditions. Select and verify a DC-rated interrupt device, inrush tolerance, clearing energy and selectivity before release. Check input collapse, reverse feed, dielectric working voltage, insulation coordination and common-mode current separately.

## Station handoff

Use [pins](Pins.csv), [net endpoints](Signals.csv), [board lands](Terminals.csv) and [termination details](Handoff.csv) together. Internal child nets carry the child path in KiCad XML. Registers use the leaf name. No two local names may alias a parent wire.

* U8107 stays on TAP12/AUX_R with its own retained RET10/PGND secondary. Keep local senses at the terminals. U90088 and U90091 retain OVA12 and OVB12. No board, shield, signal or fixture may bridge AUX_R to PGND.
* Preserve U90130 and U90131 for the fast input cutoff at J564/J565. U90174 receives OVP_A from U7803 on Power via J7803. R90184 pulls that input to OVP5_A. U90174 drives U90132.2 on OVP_A_BUF with R90354 to SAFE3. OVPG_A enables the buffer, with R90319 defaulting an open enable low. R90185 pulls VETO_ISO to SAFE3 if the buffer goes high impedance. U90133.5 and U90139.16 must be sense-only. Verify Ioff, pull-up delay, open leads, failed-low drive and SAFE3 collapse. Loss of SAFE3 also removes the veto pull-up. Require independent UVLO and gate-off proof. Leave R90188 open.
* ALLOW_B reaches R90198 on the primary side. Its open position and R90201 hold TAPEN low. The [UCC27511](https://www.ti.com/lit/ds/symlink/ucc27511.pdf) drives the [TPSI3052](https://www.ti.com/lit/ds/symlink/tpsi3052-q1.pdf) EN from RET10. R90200 pulls EN down. Check both 65 V/ms minimum edges including slow RET10 loss, parasitic capacitance, active discharge and VGS under fault. Require 220–330 nF effective at VDDP. Confirm the [secondary divider](../../verification/domains/Gate.csv) ratio and charge reserve at temperature and bias. R90202 provides passive decay only. Verify full interruption time including loss of power, recharging and actual gate charge. Do not credit small-signal timing.
* U90138.5 returns directly to TAPSS, the common source of Q90009/Q90010. Keep the floating drive off TEE_N. K90011 still separates TEE_N from PGND. Retain K501, both fuse holders, D90009, physical lockout, independent discharge and zero checks.
* Feed the [LTC3115-1](https://www.analog.com/media/en/technical-documentation/data-sheets/31151fb.pdf) through F1401, K90015 and D90011. Keep BIAS_ALLOW pulled low. Verify wiring loss, hot stall and pickup. The [10.4 V trial](../../verification/domains/Cooling.csv) leaves 9.3 V after the assumed input drop, below the reference application’s 10 V floor. Prove loop stability, startup, reverse stress and transient suppression before sizing the input fuse or crediting any load.
* [TPS26600](https://www.ti.com/lit/ds/symlink/tps2660.pdf) separates COIL_RAW from COIL12. Bond pin 15 and pad 25 to RTN_LOCAL only. Pin 17 uses PGND. Verify internal SHDN bias. The 402 kΩ mode resistor selects current limiting with overload latch. Voltage faults may recover. Require independent stop and reset control. COIL_FLT_N on provisional U90147.24 supplements actual COIL12 sensing, tach and airflow. A high line cannot prove health. Require at least 16 µF effective at C90197 for the trial and check [overshoot](../../verification/domains/Overshoot.csv) at worst current and delay. Several cases exceed 13.8 V. K90015 must interrupt even after a shorted power stage. No release by calculation.

## Cold start and independent stop

* The [Tee parent](Tee/Tee.kicad_sch) separates the three 10 kΩ window pull-ups from the LVC inputs. U90171, U90172 and U90173 are separate Schmitt receivers with individual 100 kΩ input pull-downs. U90090 and U90093 invert OVP_A and OVP_B with hysteresis. The [Disconnect parent](Disconnect/Disconnect.kicad_sch) adds U90174 in the active-high A veto path. Preserve the 5 V tolerant inputs.
* In [Station](Station/Station.kicad_sch), R90174 pulls INPUT_LOSS_LOCAL to SAFE3. U90105 inverts this fault for the local clear path. Q90013 copies the fault to J7616 as an open drain. Control R8311 supplies its own high level from V3V3. Verify the independent loss of either rail, partial bias, power order and release timing.
* [Cooling](Cooling/Cooling.kicad_sch) requires active pack requests, lock, health, retained power and a separate permission from U90147. U90181 cannot set without a fresh arm edge. K90015.3 is a provisional active-high logic input with a 10 kΩ pull-down at the receiver. **R90346 stays absent.** A physical contact driver, independent supply, mirror and fault supervision remain RFQ. Neither BIAS_ALLOW nor converter RUN can command this contact.
* Apply the [cold reset and trip requirements](../../verification/domains/Risks.md#battery-side-bias). U90147 must latch loss, drop BIAS_KEEP and withdraw BIAS_ALLOW even on a stuck converter or recovering eFuse. No coil pickup during the bounded acquisition interval. Require independent pack and actual contact proof, with no re-arm on recovery.
* The [FreeCAD clearance study](../../mechanical/Auxiliary.md) assigns no location to the contact logic, Schmitt receivers, fault mirror or their supporting parts. Their planning boxes remain unallocated. Recheck total SAFE3 loading, volume, routing, timing and insulation before any physical design.

## Replay

From the repository root, run `make electronics` with KiCad 9 and its system Python. [Project checks](../check_projects.py) compare native XML, exported BOMs, pin functions, no-connects, DNP omissions and child ports with the registers. [Auxiliary checks](../check_auxiliary.py) also constrain the named rail pairs, installed quantities, isolated returns and cutoff nets. Regenerate each plot from this directory with the corresponding command.

~~~sh
kicad-cli sch export pdf --pages 2 --no-background-color --exclude-pdf-property-popups --exclude-pdf-hierarchical-links -o ../drawings/BusBias-Schematic.pdf HeadBias/HeadBias.kicad_sch
kicad-cli sch export pdf --pages 3 --no-background-color --exclude-pdf-property-popups --exclude-pdf-hierarchical-links -o ../drawings/Auxiliary-Schematic.pdf Disconnect/Disconnect.kicad_sch
kicad-cli sch export pdf --pages 2 --no-background-color --exclude-pdf-property-popups --exclude-pdf-hierarchical-links -o ../drawings/FanBias-Schematic.pdf Cooling/Cooling.kicad_sch
kicad-cli sch export pdf --pages 3 --no-background-color --exclude-pdf-property-popups --exclude-pdf-hierarchical-links -o ../drawings/Cutoff-Schematic.pdf Cooling/Cooling.kicad_sch
~~~
