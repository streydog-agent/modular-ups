# Station boundary · C1

[Endpoints.csv](Endpoints.csv) assigns thirty-one internal connections to C2 and eight field connections to C3. [The pair contract](../../docs/relay-pairs.csv) fixes the two net names and sense direction at each inter-board position. These are logical lands. Physical connector selection, separation and pin-current qualification remain open.

## Field wiring

| Power land | Route |
|---|---|
| J7840 | PORT_P from fused battery positive. R9670 is ahead of the battery auxiliary tap and both input paths. |
| J7841, J554 | PGND from battery negative and bus P2 respectively. Both stay bonded when all contacts are open. |
| J7842 | OUT_F after R502. Through F501, J104.1 and F1101 to J7843. |
| J7843, J7844 | P1 after the holders with direct copper to the trunk. Supply the bus tap through its own F9673. |
| J7845, J7846 | S9672.1 and S9672.3 form the normally open START_N circuit with dedicated PGND return. |

R414, R415, R503 and R504 are chassis resistors. Each pair of power leads lands on the corresponding resistor footprint. The independent normally closed TS415 contact monitors R415 on the Control field loop. P2 is the force return. Measure possible circulating current from external bonds and loss of the intended force return. Do not use AGND, Kelvin pairs, auxiliary returns or signal wiring as substitutes.

## Control interface

* J7815/16 carry 12 V and return. Control derives logic supplies. U9652 shares PGND at both ends. START can wake the converter without requesting PWM. AUX_HOLD is an MCU command through Q9650. Verify release, failed boot, a stuck button and loss of the MCU during startup or shutdown.
* J583 receives the early 5 V MR_OK from Control J683. This drives U7803.3 and reaches the [local gate regulator](GateBias.kicad_sch) only through open R91701. J570 returns active-high 3.3 V BIAS_OK to J670, paired with J571 to J671 PGND. U8201 PG can float high without input power or while charge remains. Require a fresh transition with valid supplies. The former J670 bias feed would overdrive the logic input. Prevent mixed assembly. Check open wires, partial supplies and return shifts against the [interface screens](Limits.md#local-gate-supply).
* J7832 and J7833 request input precharge and K402. J7831 and J7834 request live-bus precharge and K501. Never run the two precharges together. Do not infer contact position from commands. Use sustained voltage and signed-current evidence, with coverage for open and welded contacts.
* J7836 receives active-high TEST_REQ from J7636. Control owns the one-shot request and interlocks. R97702 remains physically open. R419 pulls U415 IN+ low, IN− is wired low, and R418 discharges the MOSFET gate. Test with K402 closed and the converter, inverter and both precharge switches off. Only the pilot retains K501 from verified dead closure. A successful test preserves existing capacitor charge and contact state for the next startup step.
* U501 gets its 100 kHz phase reference and a separate 20 kHz current command. Its local supply veto and winding trip paths can pull the common fault line low. Verify trip timing, capture and restart inhibition after any rail or clock loss.
* R9670 and R502 each use pads 1 and 3 for current and independent 2 and 4 sense pads. PC2 sees battery draw positive. PC4 sees export positive, including negative inward precharge through R503/R504. The P1 bias tap bypasses R502. Remote tap current, clipping, faults and opposing phase currents can spoil power estimates.
* PC1, PA0, PA1 and PA2 monitor BAT_F, L_IN, HV_LOCAL and P1. Check common-mode range, ADC sampling and buffer offsets at operating temperature. A powered-down buffer may conduct into V3V3. Reversed clips can drive nodes negative. No MCU clamp or injection-current tolerance is assumed.
