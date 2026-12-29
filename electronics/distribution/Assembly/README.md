# Historical shared-rail schematic review

**Historical comparison only.** This assembly replay uses [the central design](https://github.com/streydog-agent/modular-ups/tree/69f3b0ddb7f5568400ce386c3dcca020d89069a0) from Git and its byte-identical tables. That commit must be available locally. Use the [current distributed drawings](../../drawings/README.md) for the station. The description and counts below apply to the historical assembly.

**HOLD.** The module has a [Control schematic](https://github.com/streydog-agent/modular-ups/blob/69f3b0ddb7f5568400ce386c3dcca020d89069a0/electronics/Control/Control.kicad_sch) and a [Power schematic](https://github.com/streydog-agent/modular-ups/blob/69f3b0ddb7f5568400ce386c3dcca020d89069a0/electronics/Power/Power.kicad_sch). Both are copied byte-for-byte into the review export. Their legacy PCBs implement incompatible designs. The export excludes both layouts. Leave JP401, JP602, R535, R546 and all other physical inhibits open. No manufacturing, programming or power approval follows from this replay.

## Population

Use the [Control BOM](https://github.com/streydog-agent/modular-ups/blob/69f3b0ddb7f5568400ce386c3dcca020d89069a0/electronics/Control/BOM.csv), [Power BOM](https://github.com/streydog-agent/modular-ups/blob/69f3b0ddb7f5568400ce386c3dcca020d89069a0/electronics/Power/BOM.csv) and their two native pin tables for these boards. The [assembly changes](Population.csv) compare each fitted board position to [the earlier placement inventory](../../Parts.csv) by board and reference. A removal has zero new quantity, a new part has zero old quantity, and a replacement retains the installed quantity. Only existing open links still present in the native drawing require DNP footprints. A deleted site has no new footprint. Wire lands, test points and mounting holes are excluded. Reused references such as Power R7804 follow the current schematic. The two native BOMs already include their carrier-mounted capacitors.

| Board | Earlier fitted positions | Current fitted positions | Change per three modules |
|---|---:|---:|---:|
| Control | 245 | 174 | −213 |
| Power | 128 | 105 | −69 |

These figures compare the two board populations only. SharedStation, interfaces, wiring, carrier contacts and head parts are separate. Neither placement nor total kit cost can be inferred from the count. Do not stack historical BridgeDelta or SenseDelta rows onto either BOM. Their superseded studies remain inputs to earlier calculations only. The board-level delta already includes the 17 Control supply omissions per station.

The generated [Front](../../interfaces/Front/) and [Station](../../interfaces/Station/) copies include the new R401 and tap connections. Other shared modifications are driven by [changes](changes.csv). The Supervisor copy has revised head copper, calibration and omissions. Earlier I1 sheets such as Tee and Disconnect remain interface studies. J7401, J7404, J564 and J565 are disconnected in the generated copies. The former dual OVP feeds F90010 and F90011 are DNP. The remaining legacy monitor symbols and service ports have no mating Power function and give no protection credit. Reconcile their remaining consumers under #96 without strapping approvals high.

## Module connections

[Handoff](Handoff.csv) supersedes the affected historical wiring rows. S means every station, H means one head. Unqualified component references use the [shared pin map](../Pins.csv). Check each [Power endpoint](https://github.com/streydog-agent/modular-ups/blob/69f3b0ddb7f5568400ce386c3dcca020d89069a0/electronics/Power/Endpoints.csv) at both boards. The generated sheets do not physically implement the harness.

* The [cold pair](StartPair.csv) connects S01 to J91005. All modules use the same [processor-free tap](../SharedStation/). Count the starter in R9670 once. R9672 measures starter return only. U97320.14 and .13 carry POST_OK and COLD_CLEAR to J7620 and J7621. U1808 translates these to TAP_OK and TAP_PARK at U1802.45 and .47. TAP_OK also joins Station U90109.6 and U90110.3. Neither tap signal proves actual boost current.
* K90008.2 now leads directly to BAT_RAW. Use R401.1 and .4 for force and .2 and .3 for the Kelvin inputs to TP8401 and TP8402. The 1 mΩ main path has shared sensing risk. Prove gain, polarity, pickup and open-wire behavior with U401 and U8401 connected. The main shunt excludes the starter. Precharge and bypass now reach the input bank, D501 and both phase inputs without another series switch. Check cold charging and upstream interruption into a short.
* STM32 DAC output reaches TP8403. U531 FAST_TRIP reaches Q570 and the FPGA. TP1309 conveys that same event to Station U90102. One inversion drives both U90110 and U90111. Use the received reference at TP1805 for the prearm monitor RFQs. Reserve TP1305 CLK_OK for the Cooling monitor only. Requiring CLK_OK at prearm would depend on a converter that has not yet started. Prove actual loading and clock loss response. B0007 now carries CMD_DIG to Power J576 and U501 ISETD, paired with AGND. See [logic replay](../../../firmware/consolidated/README.md) and [Power checks](https://github.com/streydog-agent/modular-ups/blob/69f3b0ddb7f5568400ce386c3dcca020d89069a0/electronics/Power/README.md).
* Feed J7451 from X9604.3 and J7453 from X9605.3. The standard CAN transceiver uses local supplies. Power J7801 takes protected V5 as SYS5 with J7802 returning to X9604.2. X9606 supplies J670 and J570 with paired J671 and J571 return. Do not reconnect the common old RET10 land. [Copper](Copper.csv) retains the previous trace sensitivity exclusively for historical comparison. Repeat loss and stability checks on a routed design.
* [Trunk](Trunk.csv) gives the six through poles. P2 uses a single rated W9601 bond and K90011 remains DNP. Keep K501 proof and both external fuse holders. Clock, raw battery, starter, jaw and signal returns cannot substitute for P2. The old P4 was a return and would short the new SYS5 source. Mechanically exclude the old connector. Use SYS12 via F1401 and K90015 for fan and coil power. LOCSS and TAPSS stay local to their drivers. The P2 continuity and cutoff circuits still require verification.

## Return permission remains blocked

The inherited Tee U90094 is a three-input AND. Pin 1 receives RET_PG from U90087 and U90171. Pins 3 and 6 require OVPG_A and OVPG_B from U90089 and U90092 through U90172 and U90173. Each TPS3700 window has tied open drains and a non-inverting Schmitt receiver. Using 0.400 V nominal and 10 kΩ bottom arms, R90150 and R90152 imply approximately 10.52–13.04 V on RET10. The 107 kΩ and 121 kΩ top arms on each former OVP feed imply 4.68–5.24 V. These arithmetic examples ignore hysteresis and tolerances. The two absent supplies cannot qualify those inputs even with healthy RET10. No output on pin 4 is credited to the module. The generated Tee copy preserves this inhibited interface.

Under #96 evaluate keeping the RET10 window after verification, using a real local logic rail indication and obtaining fail-low P2 continuity evidence from X9661.5. Verify supply loss, open sense lead, loading and timing at Station J7614 and Control J7614. Do not strap the two obsolete inputs high. Do not feed POWER_OK back to create RET_OK because the FPGA already uses RET_OK to form POWER_OK. No connection to the proposed replacement is implemented.

## Head scope

Use [SharedHead](../SharedHead/) with two-pole input selection. J9002 is PRI_RET, J9003 returns to NT91001.1 and J9005 references the primary. Keep J2500 and J2501 absent. The IO1, OV1 and [dock](../../dock/README.md) changes in Handoff require physical rerouting. U2501 and U91001 describe the same converter. Never fit the superseded Supervisor LDOs across the direct copper feeds. Check the changed U2104 reference ratios and [calibration](Limits.csv), F2101, isolation, current limits and the two actual interruption paths.

## Replay

Run from the repository root using Python with assertions enabled. The second command needs KiCad 9 and an unused directory.

~~~sh
python3 -B electronics/distribution/Assembly/build.py --check
python3 -B electronics/distribution/Assembly/build.py --check --cad /tmp/ups-shared-review
~~~

The quick pass verifies [generated hashes](Sources.csv), retirement quantities, shared and board endpoints, rail sensitivities and limits. The CAD pass exports XML and DNP-filtered BOMs for 18 projects, checks every Control and Power pin and fitted value, the revised Front and Station connections, and runs all-severity ERC. Only Supervisor has an accompanying board for parity and DRC. Regenerate reviewed table changes with `--write`. Assembly variants describe electrical boundaries, not additional module boards.
