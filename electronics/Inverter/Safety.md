# What the inverter command does

**[Engineering HOLD](../../docs/Signoff.csv).** The following checks require future qualification. No electrical operation, service or trial is authorized.

## Signal and return paths

| Chain contacts | C4 wiring |
|---|---|
| S1, S2 | R2205, 120 Ω CAN termination. No transceiver. |
| S3, S4 | LOAD_EN to U9122 pin 1. LOAD_RET from pin 2. Only the keyed master supplies and returns LED current. |
| S7, S8 | INTERLOCK through S90007 seat, S90008 lock, one NC S9150 stop contact and R9115 to INTERLOCK_R. |
| S5, S6, S9 through S12 | Empty cavities on this face. No contacts or taps. |
| C1, C4 | R2207, 330 Ω between REF_TEST and CLK_R_ISO. Passive spare pair. |
| C2, C3 | R2206, 120 Ω phase clock termination. |
| J9191, J9192 | Distinct flush lands on P2 and CLK_R_ISO facing dielectric blanks at S01. No jumper between them. |

S4 and S8 are separate conductors. They can meet only through the enabled master return switches at master PGND. Never join either to the DC harness, clock, chassis or a follower ground. A welded follower tap or unintended return bond can divert current during a P2 break. Check this with all station and case connections included before accepting the cable design.

## Remote behavior

[MEAN WELL](https://www.meanwell.com/Upload/PDF/NTS-450/NTS-450-SPEC.PDF) specifies a dry contact, open for normal operation and shorted for remote OFF. The rear rocker controls main power. The front DIP switches select operating settings. Neither the DIP switches nor a remote command isolates the source. U9122 pins 4 and 3 connect only to J402 pins 1 and 2 and the corresponding appliance terminals. The proposed mating set is a JST XHP-2 housing and two retained SXH-001T-P0.6 contacts. Never inject an external voltage into RC.

| Condition with the rear rocker ON | Factory remote sees | Implication |
|---|---|---|
| No command, lost master drive or either LED conductor open, intact contact and harness | Short | Request OFF |
| Sustained LED drive with adequate current | Open | Permit operation |
| RC cable unplugged, either RC lead broken or contact stuck open | Open even with no LED current | Unexpected AC possible whenever DC is available |
| Contact stuck closed or S3 shorted to S4 | Short with intact RC cable | Inverter cannot start |

[Command cases](Command.csv) exercise both command states and every combination of four intact or broken conductors. These ideal states cannot establish switch timing, successful startup or absence of voltage. The master must withhold enable through precharge and permit operation only with current station authorization and a qualified bus. The red stop interrupts S7. It affects the request through the master and leaves P1 connected. Verify loss of authority, reset and restart on the exact appliance. Any future handling requires the rear rocker OFF, independent isolation and checks for voltage at both outlets and for stored energy.

The [Panasonic AQY412EHAX](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/8522/semi_eng_ge1b_aqy41_e.pdf) is a Form B candidate. At 25 °C under the specified conditions its dark contact has 2.5 Ω maximum resistance, open leakage is at most 10 µA with 5 mA drive, and maximum opening and reclosing times are 10 ms and 1 ms respectively. Those times exclude the source switches and inverter. The [two RC wires](../../physical/Load/Wiring.md#wire-only-loss-screen) add a nominal 122.24 mΩ at 20 °C before contacts. Confirm OEM acceptance of a semiconductor contact, actual remote voltage, current, leakage, full resistance and switching thresholds over temperature. Check the received package against the [corrected land pattern](../../physical/Inverter/README.md#package-correction-and-layout-checks).

## Mechanical and AC boundaries

The [D4NS](https://industrial.omron.eu/en/products/d4ns) seat and lock switches indicate key engagement. Separate hardware restrains the dock. Verify travel, stop action, wetting and bounce throughout the chain. A bypassed switch or a local substitute for the end resistor can leave a plausible reading. One loop cannot identify the fault location or prove a power contact is sound.

**Factory face.** Keep both GFCI receptacles, TEST, RESET, indicators and setting switches accessible. The kit adds no AC cord, plug, breaker, receptacle or cover. INV90001.L and INV90001.N mark the factory outputs only. There is no project AC wiring on the boards or in the harness. Verify the [suffix, actual face, GFCI operation and clear air paths](../../physical/Load/Inspection.md#receiving-the-appliance). The 450 W target is shared. No premises wiring or source paralleling.

**Installation.** The [manufacturer's branch protection instruction](../../docs/User-Manual.md#before-installation) remains in force. Portable use has no confirmed exemption. A balanced line-to-neutral overload can leave the GFCI differential current near zero. F2101 sits in the DC feed. The report of electronic shutdown alone gives no prospective fault current or clearing energy. The installer must resolve protection and conductor coverage for **both** sockets, with the actual source, shutdown and recovery waveforms, overcurrent coordination, load type and applicable approvals. See the [evidence and open questions](../../physical/Load/Inspection.md#manufacturer-obligations).

**Earth.** PE_HEAD represents the factory PE-to-FG connection and [one unswitched green/yellow 12 AWG wire](../../physical/Load/Bond.csv) from FG to the M5 bed lug PE90001. The internal connection is a premise to verify. Confirm low resistance from each receptacle earth to the frame, FG and bed, contact retention and fault duty. The bed bond alone cannot establish site grounding. Determine neutral behavior in every mode. Add no neutral, P2 or isolated clock return bond.
