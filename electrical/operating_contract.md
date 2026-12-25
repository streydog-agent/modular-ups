# Circuit boundaries and controls • D.01

Use this note with the [logic vectors](../verification/inhibit_vectors.csv), [MCU map](firmware_map.csv), [CAN layout](can_v4.csv) and §§08, 15, 20–22, 35–39, 45, 48–51. These are design requirements for review. No control software or tested shutdown hardware is supplied.

## Domains and remaining energy

| Reference domain | Physical boundary | Loss or off state |
|---|---|---|
| H01 poles | Each force jaw is electrically separate from its Kelvin jaw until attached to a post. F101 protects the red feed. K8101 interrupts both force poles and K8102/3 all ten signals. | A clamped battery remains live up to isolation. The selectable starter path precedes K8101. No green indicator implies safe battery metal. |
| PGND / AGND | K8101 connects PORT_N to PGND. NT301 is the analog star. W1107 bonds PGND to the P2 tee. | Admitted negatives share the main return. Reject incompatible grounds and grounded instruments. A split return must remove permission immediately. |
| M02P / ISO_GND and M02N / ISO_GND | SENS_P_GND and SENS_N_GND in Rev D. Each ADC, bead, comparator and isolated DC output uses its own floating circuit. | Any missing rail invalidates its contact stream and drops its optical TEMP_OK. The battery can still bias an unpowered input. Prove current limits independently. |
| P1 / P2 | F1101 protects the branch at the tee. W1101–04 carry neighbor current outside the board. Main bank and brake at S01. | Both through conductors can remain live with no battery or K_OUT open. Provide discharge and measurement on both sides of every possible break. |
| P3 / P4 | AUX12 / AUX_R through W1105/6. Separate isolated feed and local protected DC/DC at U8107. Bus-side CAN shares AUX_R. | Safety can remain awake without battery power. Loss removes drive, drops permits and locks access. Never borrow a shield, debug return or PGND. |
| External loads | S03 accessory secondary, S04 telemetry and external AC safety assembly use distinct barriers. | Loss de-energizes both AC permits and opens DC paths. The inverter RC contact can start on a broken lead. Require independent output proof and manual reset. |
| FX01 | J8906 connects a future isolated service source. W8901/2 represent mating the substitute harness to the K_SEN input banks. | Omit H01, the starter, normal tap supply, power stage and head. JP401/601/602 absent. R8924 asserts lockout, R8925/6 ground both enables. J490 is reserved and omitted. No power authorization. |

## Startup and shutdown contract

| Phase | Conditions to advance | Failure action |
|---|---|---|
| Cold or reset | Local enables pulled low. Access and starter mechanically isolated. Prove accepted chain order and locks with no main energy. | Remain isolated. E-stop alone never certifies dead contacts. |
| Diagnostic auxiliary | One protected supply. Check DOCK and roster, then verify healthy contacts, emergency channels, watchdogs and open paths. | Drop both run trains. A code cannot prove main continuity. |
| SAFE_OFF | Local force, sense, start and transfer contacts positively open, all reservoirs safe, no backfeed, controls healthy. | Preserve HEALTH only with affirmative containment. No RUN prerequisite for HEALTH. |
| Inspection | Locked, verified profile and polarity. K_SEN for protected checks, K_PORT after polarity proof. No draw. Require two fresh frames, independent voltage windows and successful path tests. | Any uncertainty inhibits qualification. No source contribution. |
| Precharge entry | End every stimulus. U615 may request K_OUT after PERMIT and safe matching, **before** Q_ISO_OK. Require actual output proof, then isolate-switch proof, K_PRE and U401. U613 uses start window on entry. | U409 qualifies FRONT_OK only after enable. Never let a pulled-up FLT line authorize startup. No waiting for own downstream status to enter. |
| Precharge tail | Slope, energy, direction and every tee proven. Signed residual plus error below §11 bound continuously for 100 ms. Close and prove MAIN before opening PRE. | Hold K_MAIN open and latch on stall, heat, timeout, leakage or mismatch. No fixed-delay bypass. |
| Active | Require continuous qualified proofs, run window, relay evidence, both RUN decoders, fresh addressed command and bias. Prove run-feed transfer and starter isolation before loads. | Hard fault directly cuts drive, front, Q_ISO and relay permission. Provide freewheel, clamp and safe contact decay. Loss of either RUN path cross-trips. |
| Exchange request | Re-evaluate capacity and reserve without the source. Transfer contribution before commanding zero. Verify decay and every independent open state. | Deny transfer if reserve is insufficient. Shed AC, B, A only if safe. Trip directly when containment fails. |
| Release | Prove both total currents including starter within 10 mA including error for at least 200 ms before and after isolation. Verify all four local stores below 0.5 V without rebound and remove test injection. | Lock on loss, stale feedback, weld or missing proof. Green applies to one battery port only. All dock and cap changes require full cold service. |
| Trip | Set-dominant latch. Fresh reset intent, mechanical key, discharged energy and independent state checks before rearming. | No restart from insertion, voltage recovery or serial command. Keep power-down-only service until release qualification. |

The review population never reaches the active path. U610 selects only keyed PATH and OUT substitutes. It cannot assert Q_ISO_OK. Both enable links are deliberately absent even when upstream requests are high. U615, U613 and U8109 represent state machines still requiring actual circuit synthesis, timeout design and independent review. U615 must never gate K_OUT entry on Q_ISO_OK. Use independent fast paths through all startup and fault transitions.

## Measurement and communication timing

- P and N each use their own SPI controller and DRDY capture. Mode 1 at 500 kHz. On a configuration change write and verify all four ADS1220 registers, invalidate automatic conversions and discard pending edges. Issue explicit START/SYNC. Require high, timed falling edge, read 24 bits with DIN low and prove return high. Retire once only. No WREG during that token.
- Apply §08 C = 0A 80 00 00, B = 01 81 00 00, T = A1 80 C0 00 and startup Z = EA 80 00 00. Eight 5 ms slots C C B B C C T T. Discard each first shot. Bracket B with both retained contact samples. Never compensate raw temperature trips.
- Proof for both poles requires valid C magnitudes below 55 mV, difference at most 5 mV, absolute B 100–310 mV and step 145–250 mV. Renew only a fully validated hardware timer on each side. Timer span 50–60 ms. Reject any hard failure immediately. A missed frame consumes much of the 100 ms cutoff budget. V13 and V22 remain open.
- Commission physical head-to-tail positions 1…N offline. Map to bus indices 0…N−1 and establish a fresh session. CAN FD uses standard 11-bit IDs, nominal 1/5 Mbit/s and little-endian fields. Sequence is modulo 65536 with bounded forward acceptance still to be specified. Version 4 only. Unload overrides enable. Unused currents and reserved flags are zero. Reject wrong sessions, stale data, invalid state and out-of-range commands.
- Use CRC-32C over preceding bytes per §38. Each frame is atomic. Expire commands at 3 ms, status at 60 ms and diagnostics at 300 ms. Until a valid diagnostic frame arrives, do not dispatch. Event ID 0x080 + index, event rates, bitmap definitions, rollover windows, contact-proof intervals and worst-case latency require allocation before firmware. Network availability provides no physical permission by itself.
