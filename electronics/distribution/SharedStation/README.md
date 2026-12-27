# Shared station · B1 and S4

**HOLD · no energized hardware.** [B1](../../bridge/README.md) expands the power stage and local inhibit functions on [BridgeCore](BridgeCore.kicad_sch), [BridgeHalt](BridgeHalt.kicad_sch), [BridgeGuardA](BridgeGuardA.kicad_sch), [BridgeGuardB](BridgeGuardB.kicad_sch) and [BridgeStores](BridgeStores.kicad_sch). Read the [position changes](../Assembly/BridgeDelta.csv) once per physical board, including all five omissions. [Bridge pins](BridgePins.csv) cover every numbered terminal. [Bridge parts](BridgeParts.csv) lists package quantities separately from the S4 tap below. Each station retains Power and Control only.

## Battery tap S4 · #78

**Design hold. Zero units, zero electrical energy.** The same three tap sheets appear in every station. They replace the S2 functional symbols X9671 and X9672. Open [SharedStation.kicad_pro](SharedStation.kicad_pro) or the [nine-sheet print](../../drawings/SharedStation-Schematic.pdf). R97700 and R97701 are physical **DNP** breaks in the two positive switch enables. Keep their paste and population absent. Do not bridge either one. The drawing is a component-level review, with package selections but no qualified footprints, routing, harnesses, software image, contact tooling or safety release.

The [desk checks](../../../verification/tap/README.md) include adverse cases, failed margins and placement estimates. [Parts](Parts.csv) counts two silver contacts per station. The matching moving contacts and [TapWitness](../SharedHead/TapWitness.kicad_sch) belong to the head. K9671 is the two-pole mechanical function of the single J9671/J91005 joint. No second connector or separate K9671 hardware is fitted. Add the [housing and plug hardware](Hardware.csv) and exactly one [captive key](Key.csv) per eligible pack. No new board. The head still supplies all four shared rails. The pack-side interrupter needs its own private bias while those rails are absent.

## Trace the paths

[StartTap](StartTap.kicad_sch) sits immediately inside J101. The two J101 power-output declarations represent the external fused battery. The raw negative has no deliberate DC connection to P2 through this circuit.

```text
J101.1 → Q9673 → DIR_P → R9670 → PRE_P → Q9674 → POST_P
                                                    ├→ X9630.1 → K8101 → K90008 → boost
                                                    └→ F9671 → Q9671 → Q9672 → J9671.1   gap   J91005.1 → START_P
J101.2 → PORT_N  ────────────────────────────────────┬→ X9630.2 → K8101 → K90008 → main return
                                                    └→ R9672 → J9671.2   gap   J91005.2 → START_N
```

* **Ahead of R9670** count the protected jaw, harness and upstream sensing, D9671, Q9673, U9670 including its charge pump, C9678 at A, C9670 at VS and both Kelvin loads. The first body diode admits correct-polarity bias. Reversal blocks that diode, leaves the guard unpowered and exposes the A pin, gate, suppressor and harness to reverse stress. There is no relay or gate credit for a zero setting. Physically disconnect both force poles, the key and every auxiliary or sensing path. An attached but disarmed pack can still discharge into bias.
* **After R9670 and before Q9674** F9673 feeds the R9683/D9683/C9683 bias branch and the momentary challenge. U9672 supplies BREF, a local 5 V linear bias. U9673 and U9676 create independent 3 V data for the trip and its cross-check. None supplies the host, a shared load or a coil. U9675 compares each reference with the opposite 2k/(2k + 22 Ω) divider. Either fault pulls REF_OK low. U9674 directly disables both datums on BREF loss. The four local 10 µF stores, 220 nF reference capacitors, smaller dividers and D9683 reverse block give a defined [shutdown trial](../../../verification/tap/README.md#loss-of-bias).
* **After Q9674** include the POST_P bypass C9679, PA5 divider and bleed, X9630, both main cuts and the fused cold branch with its driver and bleed. Count the dock divider, discharge resistor and head electronics when connected. R9670 precedes the split. R8400 is downstream of the main cuts, and R501, R591 and R592 cannot see the starter either. R9672 measures the separate cold return while boost continues, including its local bleed and test pulse. No second aggregate shunt. Joining its Kelvin or force pads to P2 would defeat this arrangement.
* Only S01 has a mating [J91005](../Assembly/StartPair.csv) and keyed actuator. No first pack, no startup. A remote station cannot feed the raw pair. The S4 terminal names update the proposed #78 path in [fixture permissions](../../../docs/fixture-permissions.md). J9671.2 is connected to this pack through the shunt even when parked. Both fixed terminals need individual barriers and shutters. A sensing coupon still omits every force path including these new ones.

## Key and independent trip

[TapSense](TapSense.kicad_sch) implements the thresholds in copper and resistors. J9680 is an internal ten-way terminal set on a separately locked harness. The ordinary XH housing alone cannot establish identity, first-break action or keyed custody. Encapsulate the network in the pack-specific harness, with a mechanical extraction block, a break-before-change pilot on 8–9 and separate captive identification. The pilot contacts, spring return and block still require mechanical design. A local diagnostic checks ID, the three coded voltages, post voltage, home contacts, supply state and a real shunt excursion before issuing a single edge. The two S4 keys implement only these trials.

| Physical key | Role | I set | UV to return | OV from 3 V | Independent ID | Head supply |
|---|---|---:|---:|---:|---:|---|
| H | 15 A, B24 cold or run | 0 Ω | 22.6 kΩ | 1 kΩ | 680 Ω | 1 to 10 |
| L | 10 A, B12 run only | 1.87 kΩ | 5.62 kΩ | 12.1 kΩ | 2 kΩ | 10 open |

H at a remote position reads approximately one third BREF, at the locked head two thirds. L remote reads 0.145 BREF. L at the head leaves the throw open and produces an invalid identity. Removing the plug also lowers I_SET and OV, raises UV, removes the pilot and opens the head supply. An unmatched, stale, unsupported or insufficient setting must veto the session. No 10 A B24 key or 7 A setting exists. A retired key still physically attached to the wrong battery, unreported temperature or a lower user request cannot be discovered from a resistor. Until authenticated pack custody, actual pulse/thermal permission and the independent user-setting check are implemented, **no pack is admitted**. Never count the BMS as the user limiter.

Before arm, S9672 enables Q9675 through 660 Ω from BIAS_F into PRESS_N. The resulting pulse must register on both shunts and disappear on release. Q9675 is normally off, and this path reaches neither switched output. U97002 continuously compares the signed total with I_SET and NEG and the Kelvin positive voltage with UV and OV. Its four open-drain outputs share HEALTH. This physical trip, the reference guard, reset and pilot timer dominate the common enable regardless of the station processor, diagnostic code, CAN, clock or head.

[TapPermit](TapPermit.kicad_sch) contains the diagnostic ATtiny1627, fixed logic and isolated witnesses. U97210 ANDs HEALTH, BGOOD, REF_OK and RECENT to clear U97211A on any loss. U97205 expects rising pilot edges. U97202 independently expects falling edges and can pull REF_OK low. The first verified ARM_EDGE latches POST_REQ and releases BLOCK. It takes a fresh FIRE_EDGE after full stroke to sample that post into U97211B. Releasing PRESS clears the cold latch asynchronously. COLD_REQ requires PRESS, POST_REQ, STARTED and both independent one-shots WINDOW and WIN_2. U97204 checks PRESS and READY again at the two final requests. Each latch drives its driver OV with the complementary state. Default EN is low. Loss of a current comparator is not detectable merely from an open-drain high level. Require end-to-end fault injection.

## Pin audit

The [station](TapPins.csv) and [head](../SharedHead/WitnessPins.csv) pin contracts are compared with every exported tap pin. NC entries are explicit no-connects. Full nested names distinguish local nets from the seven root signals. [Data sources and document hashes](../../../verification/tap/Data.csv) identify the manufacturer diagrams.

| References | Pin order and special cases |
|---|---|
| Q9671–4, Q9675 | Source 1–3, gate 4. The TDSON drain land 5 groups leads 5–8. The small SON has 5–8 explicitly on T3. U9670 and U9671 use common-drain orientation. The high-side disconnect source faces the output. |
| R9670, R9672 | Project pads 1,2,3,4 are I1,E1,I2,E2. Large force and small sense geometry follows Vishay 30108 pp2–3. The two values have different land dimensions. |
| D97000/1, D97010/1 | Project terminal 1 anode, 2 banded cathode. Oppose each pair. D9671 is bidirectional. |
| U9670/1 | DGATE, A, VSNS, SW, OV, EN, GND, HGATE, OUT, VS, CAP, C. Tie 3 and 4 to 10. Leave exposed pad 13 electrically floating. |
| U9672 | OUT, DNC, PG, GND, EN, NC, DELAY, IN. Pad 9 to PORT_N. No routing at 2 on the fixed version. |
| U9673/6, U9674, U97311 and U97327 | DBV references use GND, GND, EN, VIN, NR open, VREF. DBZ resets use GND, active-low reset, VDD. |
| U9675, U97002 and U97310 | DDF dual uses 1Y,1−,1+,GND,2+,2−,2Y,VCC. PW quads use 2Y,1Y,VCC,1−,1+,2−,2+,3−,3+,4−,4+,GND,4Y,3Y. |
| U97000/1 | IN−, GND, REF2, reserved **ground**, OUT, VS, REF1, IN+. Use DDF, gain 50. |
| U97200 | VQFN-24. GND 3, VDD 4, PA0/UPDI 23 unused in operation, optional center land 25 isolated. Compare the firmware table and ordered pins. Resolve the optional land and thermal layout against the exact lot before library release. |
| U97201/3/5 | S6 TSOT, TRIG, GND, SET, DIV, V+, OUT. U97201/3 are independent positive-edge −1 devices. U97205 is a retriggerable −2. DFN pin order differs. |
| U97202 | TPS3435CAEBJDDFR option C, SET0, MRn, WDI, GND, SET1, WD-EN, WDOn, VDD. Ground both SET inputs. Tie MRn and WD-EN directly to BREF. |
| U97204, U97323–26 | DCT-8, 1A,1B,2Y,GND,2A,2B,1Y,VCC. U97323 ORs LIVE-gated TRAIN with QUIET. All other devices use AND gates. |
| U97210/11, U97322 | PW logic supply 14, ground 7. HCS21 unused 3 and 11 float. HCS74 asynchronous clears 1 and 13, clocks 3 and 11. Tie unused AND inputs low. |
| U97300 | Pins 1–8 float with START_N. Join pin 1 directly to pin 3. Pins 2,7,8 return to START_N, 4 open, 5 bypass only, 6 receives the divider. Low side 9 and 15 return to P2, 10/11 are OUTN/P, 12 V5, 13 tied to 16, 14 open-drain DIAG. |
| U97312 | OPA2333 DGK, OUTA, IN−A, IN+A, GND, IN+B, IN−B, OUTB, V+. The two noninverting inputs receive AMC3330 OUTP and OUTN. |
| U97320 | ISO6742F. Pins 1–8 raw, 9–16 V5. A and B transmit POST_REQ and FRAMES. C and D return LIVE_OK and QUIET_OK. EN2 requires local STN_OK. The head qualifies the return signals separately. Pull both external lines down. |
| S9671–5 | Harness convention 1 COM, 2 NC, 3 NO. Viewed as the Omron p2 contact drawing, physical order is **COM, NO, NC**. The center terminal is logical 3. S9673 is the head seat, S9671 the separate last-make/first-break contact, S9674 and S9675 independent terminal followers. |

## Moving joint and four local pressure signals

The shared return at P2 is the **reference** for the four dedicated pressure signals. None runs on P2 as a carrier. There is no new shared rail, raw auxiliary tap, trunk wire or service socket. J9672 is the stationary potted contact insert on each station. Only S01 faces J97350. Inactive stations still require protected surfaces.

| Contact | Direction | Circuit |
|---|---|---|
| PX1 | Station to head | POST_OK via R97340. U97325 receives it at 3.3 V for U93002.9 H_POST_RX. |
| PX2 | Station to head | COLD_CLEAR via R97341. U97325 feeds U93002.10 H_CLEAR_RX. |
| PX3 | Head to station | LIVE_OUT via R97352, U97326 and U97320 to PC1. |
| PX4 | Head to station | ZERO_OUT via R97353, U97326 and U97320 to PC2. Carries a train while live and static powered quiet after opening. |

[TapWitness](../SharedHead/TapWitness.kicad_sch) measures the actual moving head terminals. The raw input floats with J91005.2 even after the contacts open. U97300 crosses to SYS5 using internal isolated bias. The opposite end U97320 crosses from station V5 to BREF. The stationary arm, head-seat and home switches stay on the pack side and require dielectric pushers. The [handoff](../Assembly/Handoff.csv) records each contact separately. Never infer pole separation, custody or safe touch from the four signals.

The two head-side inputs H_HEAD_TRAIN and R_VALID_INT must come from the independently qualified transfer logic. R97323/24 hold both low if that logic is absent. SYS5, DIAG, live terminal voltage, the held LOCK challenge and the post-transfer latch all have distinct functions in the [receiver contract](../../../verification/tap/README.md#diagnostic-controller-and-head-handoff).

## Integration decisions still required

* **#5 and #44** retain both two-pole main disconnects, source fuse, jaw supervision, per-pole signed metrology and actual precharge confirmation. Prove reverse attachment and every welded pole with separate instruments. A differential dock reading alone cannot detect a single conductive strand.
* **#49 and #83** consume the [timed interface](../../../verification/tap/README.md#diagnostic-controller-and-head-handoff). POST_OK is direct latch state, COLD_CLEAR a framed stream. The previous static interpretation is unsafe. Maintain an independent de-energized stop, active COLD_OPEN before transfer, LOCK_COLD throughout run and a no-restart latch. X9620, U93002 and the final stop circuit remain open work.
* **#55, #64 and #86** use the [fit screen](../../../verification/tap/README.md#fit-and-cost-boundary). The S4 parts count assumes the moving dock. The stops, guide system, follower insulation, PCB barriers and powered fit remain unproved.
