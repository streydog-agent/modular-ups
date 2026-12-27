# Compact shared-rail review variant

> [AC1](../../dock/README.md) retires Collector Q90001–04 for the eight-device trial and shifts J405 to a physically incompatible guarded 3.3 V pair. The two RC relays are operational inhibits only. Apply the revised [handoff](Handoff.csv). No AC permission.

**Engineering HOLD · 0 units · 0 J.** No purchasing, fabrication, assembly, wiring, programming, connection or power. Keep every physical inhibit open. The old P4 contact carried a return. It would short the new 5 V source. Mechanically exclude legacy plugs, boards and tails at every joint. No adapter or field modification.

## Inspect the proposed hardware

[SharedHead](../SharedHead/) and [SharedStation](../SharedStation/) control the architecture. This directory applies it to the earlier six-board and I1 inputs. The generated KiCad 9 projects are the review variants for Control, Power, Supervisor and 13 interface projects. The [routed carrier](../../Carrier/Carrier.kicad_pro) already uses the wide-input converter. ClockHead, Tail and untouched I1 functions retain their original project files. The old register quantities, printed isolated-feed notes and legacy wiring maps do not apply to changed connections.

* [Population](Population.csv) gives **deltas** for three stations, omitted links and expansion-only inverter alternatives. Apply by project and reference. The 63 known supply devices removed include the 23 packaged SCWN/UWS units. Remove the separate U90071 coil-supply RFQ too. U2501 is U91001, counted once. The three new child stages have their own [parts list](../SharedHead/Parts.csv). Count identical references such as F2101, R2501 and K2501 once. Functional blocks and integration RFQs still need a physical BOM. No total savings estimate follows from these deletions.
* [Handoff](Handoff.csv) replaces affected physical terminals, including T05–08, T11, T19–21 and B0022. H means one head and S means each of S01–03. Unqualified pin names refer to the [shared schematics](../Pins.csv). Ranges and exceptions in [changes](changes.csv) select retirements. An asterisk selects all compact parts except integration lines. An exclamation mark retains a named item.
* [Start pair](StartPair.csv) connects S01.J9671 to J91005, keyed only on the controller face. Every identical station has R9670, F9671 and the same dead-front socket. Neither the return nor the positive starter conductor passes down the chain. The protected press circuit precedes K8101/K90008. Include its current when limiting pack draw.
* [Trunk](Trunk.csv) replaces the compact N3 power rows. J9105A/B and J9107 designate **new** keyed incoming, through and insulated tail positions, replacing J105A/B and J107 power wells. No power reaches the Tail PCB. Keep S1–S10 functions via J93011 and separate signal contacts. S11/S12 remain unused. Keep clock receiver returns isolated at each station. Never use a signal, shield, fixture or mounting rail as P2.

## B1 overlay on the reviewed seats

Apply [BridgeDelta](BridgeDelta.csv) after [Population](Population.csv). The latter remains the seat inventory used by the earlier mechanical model. B1 retires five pull-ups, retunes seven passives on the original lands and records every new or superseded site. These changes cover the three-station kit. Each physical source reference, fuse, switch, resistor and contact counts once. COPPER and EXISTING are zero additional packages.

The generated KiCad copies apply the five physical omissions and the seven same-footprint changes to both schematic and layout where applicable. The [B1 component sheets](../../bridge/README.md) govern the remaining changes, including the new R580 footprint, R581, the four hybrids, direct drains, guard feeds, independent launches and driver vetoes. The earlier routed copies cannot implement these connections. They retain the old copper and incompatible land patterns as a comparison. No mechanical allowance, placement, new routing or release follows from a clean check on these copies.

## Changed copper and omissions

[IO1](../../head/README.md) replaces R2150–52, C2150 and U2121 in the effective population. Keep C2121 beside its replacement amplifier. The legacy overlay marks the old components absent. The meter and panel ECO changes are captured on the separate HeadIO schematic only. In generated Supervisor copies U2103.13 still connects to BUS_3V3 and the MCU still reaches the three LED resistors. These traces must be replaced in the next layout. Inspect Host.csv and the HeadIO pins alongside the overlay. The six X986 aliases carry no additional hardware.

Control J7451 and J7453 formerly shared RET10. The variant deletes the common B.Cu track and both input stubs. PARK_5 and PARK_3 each connect only pins 2 and 3 of the respective absent AP63200. The revised V5 and V3V3 paths go from separate lands through their former input vias to existing output vias. C740 and C750 become local decouplers. Keep the output capacitors, U704/U714 and their sense dividers. Both inductors, bootstrap capacitors and feedback networks are absent. No pad on an old switch node becomes a supply terminal.

X9606 supplies one paired splice at J670/J671 with the existing B0001/B0002 link to J570/J571. Gate current bypasses the Control sense trace. D8200, L8200, U8103 and their control network remain absent. Keep C8201 and U8200. R8203–05 become 16.2 kΩ, 33.2 Ω and 619 Ω. Their total error limits are 0.05%, 0.40% and 0.05%. Require actual power-end sensing in addition to this local check. Verify the remote leads and gate pulses independently.

Supervisor J2204 and J2101 now feed separate protected 3.3 V domains. Copper crosses empty U2203 and U2110 lands 1 to 5 with 2.275 mm × 0.4 mm F.Cu spans. Never fit those LDOs. Verify the inherited 0.125 mm input tracks under load. Keep J2205.1 unwired to prevent a clock-logic backfeed. [U2104 ratios and calibration](../SharedHead/README.md#supervisor-reference-impact) change with the direct supply. The proposed resistor codes are candidates requiring catalogue and tolerance confirmation.

[Control copper](Copper.csv) screens just the new positive segments at 85 °C using 17.2 nΩ·m at 20 °C, 0.393%/K, 70 µm outer copper, two Ø0.30 mm via barrels and assumed 20 µm plating through 1.6 mm. Widths are 0.6 mm for the first 1.697 mm and 0.9 mm thereafter. Assign the entire tap current to each route as a sensitivity. In the concentrated cases the extra drops of 13.19 and 18.68 mV consume much of the [selected DC reserves](../SharedHead/Windows.csv). Only 6.94 mV remains on V3V3 after subtracting this worst local route from the worst selected allowance. The head screen already charges launch and branch switches. Local plane, return, contact, transient and thermal margins still need proof.

For U8200, the selected head case already assumes 4 mΩ at launch and 12 mΩ per station. The nominal 0.3 A source and 0.1 A tap cost 2.4 mV combined. At 10.62 V the divider draws 0.630 mA. Even assigning the full inherited 38.10 mm inner and 20.74 mm outer V10_AUX trace inventory to that divider at 0.2 mm width and 35/70 µm copper, plus two 20 µm plated barrels, adds under 0.10 mV at 85 °C. This excludes C8201 recharge and shared return shifts. The 17.51 mV UV reserve is a DC sensitivity only.

## Station and head boundaries

J554.1 goes straight to J104.2 and J90006.6. W9601 is the sole rated connection to P2. K90011 is DNP and all six former drive and feedback pins are explicit no-connects. The X9661 continuity proof is still unresolved. Keep independent K501 proof and both fuse holders on the positive path. Do not infer a dead return or bypass either negative contact on the battery side. Port K8101 and K90008, jaw sense contacts and independent voltage checks remain necessary.

Use only the switched unheld SYS12 path F1401 → K90015 → U90170 → COIL12. Retire the battery takeoff and D90011. Prove reverse blocking, latch, pickup and fan stall before relying on U90170. Its local RTN pins 15 and 25 stay separate from PGND. X9651 represents existing U90134. X9650 and X9652 require separate gate circuitry. R96510–12 and R96521–22 represent the existing pull-downs R90189, R90193, R90201 and bleeds R90194, R90202. Maintain the open command links. Neither ISO_SRC, TAPSS nor LOCSS may connect to the shared return.

At the head, use two-pole input selection before the converter. J9002 is floating PRI_RET. J9003 alone returns the output to NT91001.1. The J9005 driver uses J9002 as its primary reference. Do not populate F2503, K2502, D90003, D90004 or U2502, or fit either legacy J2500 or J2501 interface. The old B0017–20 harness is superseded. Reference legacy head-side local returns to NT91001.1, including MON_RET, BR and cut returns, through distinct rated leads. Never bond AC_RET, appliance grounds, jaw commons, raw pack negatives or the upstream starter negative. The old Meter and isolated jaw acquisition chains are DNP. X9621 and T94010 need qualified isolation, temperature, independent crest, stale-data and shutdown circuits. Withhold all permits until these are implemented.

## Replacement harness

The IO1 and OV1 rows in [Handoff](Handoff.csv) are required cuts and new conductors. The generated baseline Supervisor, Collector, Guardian and Panel files alone do not realize these changes. Maintain the U93002 TX path and IO1 substitutions. Insert OV1 ahead of both DC commands and consume the independent safe arms at each stop destination. Keep every abandoned enable link open. Check unavailable and contradictory mirrors as faults. The product remains unpowered.

## M1 shunt polarity and protected departures

Apply [SenseDelta](SenseDelta.csv) after BridgeDelta. The [M1 review](../../../verification/metrology/README.md) adds 100 Power and two Control sites plus six aliases. No M1 site or route is approved. Do not reuse the exposed J566 and J567 departures. Keep R8210 and R8211 directly at R501.2 and .3, then branch independently through R98050 and R98054 on Control before J566 and J567 respectively. J580 and J579 feed R98051 and R98055 on Power. These two wires now carry SUM_PF and SUM_NF after the respective 1.50 kΩ source resistors. Preserve their existing endpoint positions for clearance study only. Both generated PCB copies still predate these source limiters. Do not wire or energize the review copies.


**Keep Q01 on Power and Control.** The [physical comparison](../../../verification/metrology/Polarity.md) shows why the battery-side CSB input must be positive in boost. Both phase layouts keep their existing sense wiring. The Control variant moves R8210 and R8211 from force copper onto the two R501 Kelvin exits. Use the review copies generated below. Check both polarities on all three paths. The head uses a different 2 mΩ land.

## Replay

From the repository root use Python 3.11+ with assertions enabled. The second command requires KiCad 9 and an unused destination path.

~~~sh
python3 -B electronics/distribution/Assembly/build.py --check
python3 -B electronics/distribution/Assembly/build.py --check --cad /tmp/ups-shared-review
~~~

The quick check regenerates native files in temporary storage and checks [hashes](Sources.csv), quantities, routes and limits. The CAD check also exports fresh XML and DNP-filtered BOMs, verifies key pins and runs full-severity ERC plus DRC and schematic parity on the two revised PCBs. Open each project with its local libraries. KiCad keeps DNP components and pads in XML. Use the DNP flag and the filtered BOM. Never derive a stencil or assembly program from these files. Review intentional changes before refreshing the CSV results with `--write`. No routed harness, replacement isolation circuit or fabrication approval is implied by a clean replay.

## K1 physical setting overlay

Apply [SenseDelta ordering](SenseDelta.csv) once after the base population and B1. The [SensePack](../SharedStation/SensePack.kicad_sch) and [SenseProof](../SharedStation/SenseProof.kicad_sch) sheets replace U308 and U90108 RFQ blocks and reissue twelve existing positions. The [K1 review](../../../verification/pack-limit/README.md) contains the signed pickup changes, challenge protocol, unassigned sites and inhibited guards. No generated assembly copy implements these connections. R401 changes the old .3 and .4 assignments. U307 must lose both REF025 connections. Station U701.6 is still NC until physically remapped. Do not mate or power either variant.
