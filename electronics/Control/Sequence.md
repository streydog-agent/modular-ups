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
| JOIN_REQ | Never allowed. | Once PRE is off, use the independent resistor across K501 with PA8, PWM_REQ, PWM_GATE and actual EN_PWM low. Check signed current, direction, energy and progress. |
| K_OUT_REQ | Keep K501 energized throughout valid operation. | Require OUT_MATCH before pickup. Hold JOIN through pickup, then withdraw it on verified transfer. Confirm actual sustained conduction and open-resistor behavior. |

Both match decisions must remain valid within characterized closed-contact drops. During pilot charging, OUT_MATCH must transition continuously from the initial dead-bus decision to tracking the battery-dependent ramp. Do not equate an affirmative request to a made contact. Verify neither resistor overheats on timeout or a failed-on MOSFET. Test stale inputs, no progress, welded contacts and loss of the role or EN signal during transitions.

Only with both relay requests and transfer decisions present, and PRE and JOIN commands absent, may RUN_RAW assert. R8619 leaves FIRST_OK low. JP602 separates PWM_DRV from EN_PWM. The master may grant load only after bus stability and adequate aggregate capacity. A normal stop first inhibits the load, ramps down, confirms low current and opens contacts. Fault withdrawal immediately denies local PWM and coil commands. No same-stroke restart. Confirm flyback, contact interruption, actual current extinction, battery removal behavior and any energy returning through a passive path.

## Offline logic and gates

[history.v](history.v) is an inhibited FPGA contract. TRIAL defaults to zero. It consumes internal POWER_OK, RX_VALID, CLK_OK, HARD_OK and STEP_TOGGLE observations. Their implementation and timing remain open. The grant comprises a D2 or D3 byte and 32-bit increasing epoch plus its bitwise inverse, MSB first, jaw deselected. The 160,000-cycle lease is an offline test at 100 MHz. D2 keeps the load off. D3 requires appropriate system authorization. A malformed, expired, replayed or skipped grant inhibits the stroke.

The dry pilot dwell uses bit 22 of a 100 MHz transfer counter, approximately 41.94 ms. The timeout is a 100 million tick study point beginning with pilot output request or follower precharge eligibility. The [testbench](history_tb.sv) shortens these durations and rejects early pilot evidence, skipped follower stages and timeout. Establish separately justified deadlines, including passive fault survival and energy at each step. The model does not validate firmware sensing or prove actual contact closure. The dry LUT estimate is 1,255 of 1,280 including the assumed existing 925. Fit, routing, margin, CDC, reset, timing and single-event response are unproved.

The [native replay](behavior.py) separately checks the physical logic, including stuck EN blocking JOIN and immediate role loss. It tests stable Boolean levels, not glitch widths. It hypothetically bridges individual inhibits to exercise downstream cases. Leave R91501, R91601, R91701, R535, R546, R31319, R8619 and JP602 open.
