# What the inverter command does

## Signal and return paths

| Chain contacts | C4 wiring |
|---|---|
| S1, S2 | R2205, 120 Ω CAN termination. No transceiver. |
| S3, S4 | LOAD_EN to U9122 pin 1. LOAD_RET from pin 2. Only the keyed master supplies and returns LED current. |
| S7, S8 | INTERLOCK through S90007 seat, S90008 lock, one NC S9150 stop contact and R9115 to INTERLOCK_R. |
| S5, S6, S9 through S12 | Empty cavities on this face. No contacts or taps. |
| C1, C4 | R2207, 330 Ω between REF_TEST and CLK_R_ISO. |
| C2, C3 | R2206, 120 Ω phase clock termination. |
| J9191, J9192 | Distinct flush return targets for P2 and CLK_R_ISO. No jumper between them. |

S4 and S8 are separate conductors. They can meet only through the enabled master return switches at master PGND. Never join either to the DC harness, clock, chassis or a follower ground. A welded follower tap or unintended return bond can divert current during a P2 break. Check this with all station and case connections included before accepting the cable design.

## Remote behavior

[MEAN WELL](https://www.meanwell.com/Upload/PDF/NTS-450/NTS-450-SPEC.PDF) specifies a dry contact, open for normal operation and shorted for remote OFF. U9122 pins 4 and 3 connect only to J402 pins 1 and 2 and the corresponding appliance terminals. Use the matching JST XHP-2 housing with two retained SXH-001T-P0.6 contacts. Never inject an external voltage into RC.

| Condition with the local switch ON | Factory remote sees | Implication |
|---|---|---|
| No command, lost master drive or either LED conductor open, intact contact and harness | Short | Request OFF |
| Sustained LED drive with adequate current | Open | Permit operation |
| RC cable unplugged, either RC lead broken or contact stuck open | Open even with no LED current | Unexpected AC possible whenever DC is available |
| Contact stuck closed or S3 shorted to S4 | Short with intact RC cable | Inverter cannot start |

[Command cases](Command.csv) exercise every binary combination of command and four intact conductors. These are ideal contact states. They do not establish switch timing, successful startup or absence of voltage. The master must withhold enable through precharge and release it only with current station authorization and a qualified bus. A failed interlock affects the request through the master. It does not directly open P1. Verify loss of authority, reset and restart with the actual appliance. Keep the factory switch OFF for connection. Isolate power and verify the outlet and stored energy before service.

The [Panasonic AQY412EHAX](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/8522/semi_eng_ge1b_aqy41_e.pdf) is a Form B candidate. At 25 °C under the specified conditions its dark contact has 2.5 Ω maximum resistance, open leakage is at most 10 µA with 5 mA drive, and maximum opening and reclosing times are 10 ms and 1 ms respectively. Those times exclude the source switches and inverter. Confirm OEM acceptance of a semiconductor contact, actual remote voltage, current, leakage, cable resistance and switching thresholds over temperature. Check the package drawing against the generic SMDIP-4 pad geometry before layout.

## Mechanical and AC boundaries

The [D4NS](https://industrial.omron.eu/en/products/d4ns) seat and lock switches indicate key engagement. Separate hardware restrains the dock. Verify travel, stop action, wetting and bounce throughout the chain. A bypassed switch or a local substitute for the end resistor can leave a plausible reading. One loop cannot identify the fault location or prove a power contact is sound.

Retain the factory GFCI with test/reset access. J9301 feeds a two-pole [ABB SU202M-C6](https://new.abb.com/products/2CDS272337R0064/su202m-c6) candidate and one J9302 outlet. Keep the second factory socket inaccessible. Route PE continuously through W90001 with an approved case bond at PE90001. No added neutral or P2 bond. The [installation manual](https://www.meanwell.com/Upload/PDF/NTS,NTU-E.pdf) requires branch protection. Verify neutral treatment, common trip, clearing on the current-limited inverter, insulation, grounding, strain relief, ventilation and approvals on the exact variant. Keep all mains conductors off the boards. No premises wiring or source paralleling.
