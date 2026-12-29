# Direct inverter chain

**Offline study on `study/inverter-simplification`.** [Control p. 14](../../../electronics/drawings/Control-Schematic.pdf#page=14) → [station harness p. 10](../../../electronics/drawings/Interconnect-Schematic.pdf#page=10) → [inverter](../../../electronics/drawings/Inverter-Schematic.pdf). See [Seats](../../../electronics/Interconnect/Seats.csv) for the current population. B7 coordinates survive as a geometry fixture only. Old harnesses are electrically incompatible and need mechanical exclusion.

| Contact | Fitted function |
|---|---|
| P1, P2 | Continuous DC pair. F2101 in the positive feed to the appliance, rating and holder open. |
| S1, S2 | Station CAN FD. A passive 120 Ω termination at each end. |
| S3, S4 | LOAD_EN and LOAD_RET pass through each station, with switched taps J2611 and J2613. |
| S5, S6 | Empty. The second RUN path is retired. |
| S7, S8 | One series latch, seat, lock and stop circuit with a 2.20 kΩ end resistor and dedicated return. |
| S9, S10 | Empty. No separate lock code. |
| S11, S12 | B face only. The cap connects the keyed clock transmitter to the separate differential clock trunk. |

## Trace the two pairs

The cap selects S03, farthest from the inverter. Its local 5 V rail feeds R2607 (510 Ω), K2601, J2611, S3 and the input LED of U9122. S4 returns via J2613 and K2602. Both switches open on followers. Master export and interlock must be true for the maintained request. An intact unpowered PhotoMOS shorts RC1 to RC2, requesting OFF. LED current opens that contact, allowing the factory switch to operate. A broken S3 or S4 removes LED drive. **A broken RC wire can permit operation even with S3 off.** Neither remote state verifies absence of AC. See [C4 evidence](../../../electronics/Inverter/Safety.md) and [control trials](../../../electronics/Control/Boundary.md).

At S03 the local 5 V supply feeds R90100 and K90070. The J90070 tap sees S7 before the first latch. S7 passes S90071 then S90072 on each station, followed by inverter S90007 (seat), S90008 (lock), S9150 (stop) and R9115. S8 returns through J90071 and K90071. The master compares the divider voltage against the [window](../../../electronics/Control/Interlock.csv). A seated but unpowered station preserves the circuit. No roster authorization follows from continuity. At nominal 5 V through two 2.2 kΩ resistors the current is 1.136 mA. U9012 uses the same 5 V rail, with a separate 3.3 V pull-up on its open-drain outputs. Verify low-current contact performance, leakage, switch timing and contamination. An open or short fails the window. A substituted 2.2 kΩ resistor or bridged latch can pass it. The master cannot locate a break.

## Switch current and reference clock

The [D2F-01L-D3 station latches](https://omronfs.omron.com/en_US/ecb/products/pdf/en-d2f.pdf#page=2) and [D4NS-1BF seat and lock](https://assets.omron.eu/downloads/latest/datasheet/en/d4ns_d4ns-sk_safety-door_switch_datasheet_en.pdf#page=5) have an N-level reference of 1 mA resistive at 5 V DC. This is a reliability reference for the contact surfaces. A contact can conduct at lower current. The 3.3 V trial gave 0.75 mA. Using the existing 5 V rail gives 1.037–1.214 mA in the 4.71–5.29 V sensitivity sweep with 1% resistor extremes and 0–100 Ω series resistance. The low rail remains below the manufacturer's 5 V test point. The [ZBE102 sheet](https://www.se.com/us/en/product/download-pdf/ZBE102) lists silver-alloy contacts and no corresponding minimum in the cited table. Retain qualification of the assembled loop, including that contact and dry switching. A high-resistance open results in lost permission. The code cannot identify which contact caused it.

The 100 kHz reference bypasses these switches. U1801 [ISO1452DWR](https://www.ti.com/lit/ds/symlink/iso1410.pdf) §6.9 drives Y/Z from the keyed B face through the cap onto clock C2/C3. In the nominal two 120 Ω termination model, the driver sees 60 Ω at steady state. For 4.5 V < VCC2 < 5.5 V the 60 Ω driver test gives 2.1 V minimum and 3.7 V typical at nominal supplies. This corresponds to 35 mA and 61.7 mA total, or 17.5 and 30.8 mA per termination, neglecting wire and receiver loading. Each station's high-impedance A/B receiver measures voltage. These are static data-sheet estimates. Check line losses, edge integrity and skew separately.

## What changed on loss

* An open interlock removes the master's local permission and load drive. Followers have no direct electronic stop path through this loop. Loss of reference or fresh commands must inhibit each follower independently. A local battery trip remains local and invalidates the roster. [Master replay](Master.md) describes the timing and missing proof.
* The two returns meet PGND only through the enabled master switches. They have no P2 connection at the inverter, on the harness or at a healthy follower. [Continuity](../../../electronics/Interconnect/Continuity.csv) tests every pair conductor at each seam and all nine series contacts. A second S4 or S8 ground, including a shorted follower switch, creates a bypass around broken P2. Bound actual current and wire heating. A fuse cannot be assumed to clear it.
* The [relay station](../../../docs/relay-450.md) replaces the old sample circuit. Review [charge trials](../../../electronics/Interconnect/Charge.csv) before qualifying the appliance.
* Historical evidence only. [Pilot](https://github.com/streydog-agent/modular-ups/blob/b539b03/electronics/Interconnect/Pilot.csv) sweeps assumed total input capacitance, remote-off draw and path resistance. No external capacitor is fitted. The earlier S02 samples the rise using U8184/U8186. With 26.8 V, 20 mF, 2.85 mA total and immediate first flow, 114.03 ms gives 13.10 V at 8.49 Ω but 14.37 V at 7.41 Ω. Only the latter exceeds the nominal 13.884 V upper sample bound. A 10 mF trial is already at 19.79 V at 8.49 Ω. Measure the actual appliance ramp and revisit the sample logic before adding storage. These values describe the detector, not damage thresholds.
* The adapter provides no DC samples or CAN responses. Replace the former inverter feedback model before claiming stable operation. The supplied boards, settings, harness, timing and outlet are unqualified. [HOLD](../../../docs/Signoff.csv) remains in force.
