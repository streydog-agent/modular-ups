# Control sequence and withdrawal

The [relay architecture](../../docs/relay-450.md) replaces the previous startup store, cam sequence, extra relay feedback, electronic breaker and output diode. The [earlier stroke study](https://github.com/streydog-agent/modular-ups/blob/b539b03/electronics/Interconnect/Stroke.csv) is historical evidence only.

## From zero to a valid local command

1. Manual START on Power requests 12 V from the fused diode-OR supply. After boot, firmware must drive PB9 AUX_HOLD before release. It must remain possible to drive PB9 low with no control permission. A held START can defeat a software request to shut the auxiliary supply down. Measure standby current, brownout and handover at both input extremes.
2. Check local rails, physical key, pilot token, return challenge, independent jaw activity, airflow, calibrated analog inputs, DAC readback and inverter-off state. PB8 COMP_OK must default low until COMP1 and its flash boot configuration are valid. The logic requires a low-to-valid return proof. Missing proof, nonadvancing heartbeats and stale PA8 all deny authorization.
3. A fresh BR_CLEAR captures the independent key and pilot assignments and starts U1865. Only then may AUX_ARM rise with idle precharge, join, PA8, EN, gate and load request. U1852 captures one cold stroke. LIVE raises MR_OK. U1859 requires the FPGA progress edge every 256 µs nominal, using both an MCU heartbeat and independent completed steps. Verify timing and firmware scheduling before use.
4. Check bias, perform the quiet line challenges, qualify the passive loop at the key, then enumerate CAN. CLOCK_ARM starts a 49.48 ms nominal acquisition window. Qualify phase, SYNCIN, genuine SYNCOUT edges, clock watchdog, nFAULT and the local grant. Initial command must arrive within the approximately 20.93 s BR_CLEAR window. These are [timer trials](Timers.csv). No clock switchover or live reassignment is supported.

## Separate input and output precharge

| Stage | Pilot S02 | Followers S01 and S03 |
|---|---|---|
| Initial output | Only after a fresh dead-bus decision and discharged local storage set OUT_MATCH. Request K501 at zero with MAIN_REQ, PRE_REQ and JOIN_REQ low. | Keep K501 open. |
| PRE_REQ | Hold K501 and allow pickup before the first resistor pulse. Then observe both storage and P1 rising. Assert OUT_VERIFIED only on evidence through the input precharge path. | Charge local storage alone through the input resistor. |
| MAIN_REQ | After output evidence and LV_MATCH request K402. Hold PRE through pickup, verify the transfer, then clear PRE. | Require LV_MATCH, keep PRE during K402 pickup and clear PRE after MAIN_VERIFIED. |
| Optional enrollment pulse | Keep K501 and K402 closed with P1 settled, inverter remote off and every other station isolated. | Keep K402 closed and K501 open. Wait for successful recovery before JOIN. |
| JOIN_REQ | Never allowed. | Once PRE is off, use the independent resistor across K501 with PA8, PWM_REQ, PWM_GATE and actual EN_PWM low. Check signed current, direction, energy and progress. |
| K_OUT_REQ | Keep K501 energized throughout valid operation. | Require OUT_MATCH before pickup. Hold JOIN through pickup, then withdraw it on verified transfer. Confirm actual sustained conduction and open-resistor behavior. |

Both match decisions must remain valid within characterized closed-contact drops. During pilot charging, OUT_MATCH must transition continuously from the initial dead-bus decision to tracking the battery-dependent ramp. Do not equate an affirmative request to a made contact. Verify neither resistor overheats on timeout or a failed-on MOSFET. Test stale inputs, no progress, welded contacts and loss of the role or EN signal during transitions.

Only with both relay requests and transfer decisions present, and PRE and JOIN commands absent, may RUN_RAW assert. R8619 leaves FIRST_OK low. JP602 separates PWM_DRV from EN_PWM. The master may grant load only after bus stability and adequate aggregate capacity. A normal stop first inhibits the load, ramps down, confirms low current and opens contacts. Fault withdrawal immediately denies local PWM and coil commands. No same-stroke restart. Confirm flyback, contact interruption, actual current extinction, battery removal behavior and any energy returning through a passive path.

## Enrollment and reuse of charge

Issue D0 at the first epoch for enrollment or a pack change. With a separately qualified unchanged pack the ordinary first D2 bypasses testing. The MCU owns that distinction and must reject unsafe or unrecognized batteries. Slot and pilot selection are independent of clock ownership.

1. Renew D0 through the normal cold sequence. Once K402 transfer is proven, disable PRE. Keep JOIN, PWM and load requests low. The pilot retains its already matched K501. Admit the pilot pulse only if all other sources are disconnected, the inverter remains remote-off, both high voltages are stable and the actual R502 current is negligible. Reject bus motion, unexpected reverse flow or another active source. The FPGA cannot infer these analog conditions from the grant.
2. D1 then holds TEST_FIRE high under renewed leases. U1960 accepts only the first transition until a cold hardware reset. U1961, U1962 and U1967 generate and interrupt TEST_REQ independently of the FPGA clock. The inverter-enable line remains inhibited. Loss of a qualifying signal breaks the pulse and the restored signal cannot restart it.
3. U1963 inverts the timer level so U1962.11 captures the surviving TEST_CAPTURE on the falling edge. The resulting PULSE_DONE enables no switch by itself. K402 remains closed on success. The pilot also keeps K501 closed. Wait for measured current to recover, temperature and voltage to stabilize, and a valid battery decision. Require a fresh D2 transaction beginning after the pulse and this decision. A test grant cannot directly authorize D3.
4. D2 withdraws TEST_MODE and TEST_FIRE, enabling the original downstream gates. The pilot can now proceed to qualified switching. Followers must still precharge across K501 and confirm match before coupling. No storage discharge or new cold stroke occurs on success. Abort with a latched stop on missing evidence, breached limits, stale grants or withdrawal. Verify actual isolation and stored energy before any subsequent cold start.

The dry request monitor expects an edge within 2.62 ms, accepts a falling edge in the approximate 94.37–110.10 ms range from fire and times out recovery at 167.77 ms from fire. These are trial bins at 100 MHz. The FPGA sees the command wire only. Require measured Q415 load removal and recovery before D2. Repeated D1 maintains the existing lease without a new edge.

## Offline logic and gates

[history.v](history.v) is an inhibited FPGA contract. TRIAL defaults to zero. It consumes internal POWER_OK, RX_VALID, CLK_OK, HARD_OK and STEP_TOGGLE observations. Their implementation and timing remain open. The grant comprises a D0 through D3 byte and 32-bit increasing epoch plus its bitwise inverse, MSB first, jaw deselected. The 160,000-cycle lease is an offline test at 100 MHz. D2 keeps the load off. D3 requires appropriate system authorization. The serial epoch check requires the unchanged prefix, one 0-to-1 carry and all trailing 1-to-0 transitions. A malformed, expired, replayed or skipped grant inhibits the stroke.

The dry pilot dwell uses bit 22 of a 100 MHz transfer counter, approximately 41.94 ms. The timeout is a 100 million tick study point beginning with pilot output request or follower precharge eligibility. The 1 s trial can reject a healthy but slow transfer. A 26.8 V source driving 20 mF plus 1.059 mF through 22 Ω takes about 2.17 s to approach within 0.25 V even in the ideal RC model. The [testbench](history_tb.sv) shortens these durations and rejects early pilot evidence, skipped follower stages and timeout. Establish separately justified deadlines, including passive fault survival and energy at each step. The model does not validate firmware sensing or prove actual contact closure. The dry model maps to 206 LUT4, 41 CCU2D and 203 flip-flops. Counting two LUTs per CCU2D and adding the earlier 925 assumption yields 1,213 of 1,280. Defer physical capacity review to the Control simplification. Fit, routing, margin, CDC, reset, timing and single-event response are unproved.

The [native replay](behavior.py) separately checks the physical logic, including stuck EN blocking JOIN and immediate role loss. It tests stable Boolean levels, not glitch widths. It hypothetically bridges individual inhibits to exercise downstream cases. Leave R91501, R91601, R91701, R535, R546, R31319, R8619 and JP602 open.
