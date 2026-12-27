# Battery tap S3 · #78

**Design hold. Zero units, zero electrical energy.** The same three tap sheets appear in every station. They replace the S2 functional symbols X9671 and X9672. Open [SharedStation.kicad_pro](SharedStation.kicad_pro) or the [four-page print](../../drawings/SharedStation-Schematic.pdf). R97700 and R97701 are physical **DNP** breaks in the two positive switch enables. Keep their paste and population absent. Do not bridge either one. The drawing is a component-level review, with package selections but no qualified footprints, routing, harnesses, software image, contact tooling or safety release.

The [desk checks](../../../verification/tap/README.md) include adverse cases, failed margins and placement estimates. [Parts](Parts.csv) counts the two contact systems by individual silver terminals. Add the [housing and plug hardware](Hardware.csv) and exactly one [captive key](Key.csv) per eligible pack. No new board. The head still supplies all four shared rails. The pack-side interrupter needs its own private bias while those rails are absent.

## Trace the paths

[StartTap](StartTap.kicad_sch) sits immediately inside J101. The two J101 power-output declarations represent the external fused battery. The raw negative has no deliberate DC connection to P2 through this circuit.

```text
J101.1 → Q9673 → DIR_P → R9670 → PRE_P → Q9674 → POST_P
                                                    ├→ X9630.1 → K8101 → K90008 → boost
                                                    └→ F9671 → Q9671 → Q9672 → K9671.1–2 → J9671.1
J101.2 → PORT_N  ────────────────────────────────────┬→ X9630.2 → K8101 → K90008 → main return
                                                    └→ R9672 → K9671.3–4 → J9671.2
```

* **Ahead of R9670** count the protected jaw, harness and upstream sensing, D9671, Q9673, U9670 including its charge pump, C9670 and both Kelvin loads. The first body diode admits correct-polarity bias. Reversal blocks that diode, leaves the guard unpowered and exposes the A pin, gate, suppressor and harness to reverse stress. There is no relay or gate credit for a zero setting. Physically disconnect both force poles, the key and every auxiliary or sensing path. An attached but disarmed pack can still discharge into bias.
* **After R9670 and before Q9674** F9673 feeds the R9683/C9683 bias branch and the momentary challenge. U9672 supplies BREF, a local 5 V linear bias. U9673 and U9676 create independent 3 V data for the trip and its cross-check. None supplies the host, a shared load or a coil. U9675 compares each reference with the opposite 10k/(10k + 110 Ω) divider. Either fault pulls REF_OK low. The independent U9674 reset covers loss of BREF.
* **After Q9674** include the POST_P voltage divider and bleed, X9630, both main cuts and the fused cold branch with its driver and bleed. Count the dock divider, discharge resistor and head electronics when connected. R9670 precedes the split. R8400 is downstream of the main cuts, and R501, R591 and R592 cannot see the starter either. R9672 measures the separate cold return while boost continues, including its local bleed and test pulse. No second aggregate shunt. Joining its Kelvin or force pads to P2 would defeat this arrangement.
* Only S01 has a mating [J91005](../Assembly/StartPair.csv) and keyed actuator. No first pack, no startup. A remote station cannot feed the raw pair. The terminal migration follows the proposed #78 path in [fixture permissions](../../../docs/fixture-permissions.md). A sensing coupon still omits every force path including these new ones.

## Key and independent trip

[TapSense](TapSense.kicad_sch) implements the thresholds in copper and resistors. J9680 is an internal ten-way terminal set on a separately locked harness. The ordinary XH housing alone cannot establish identity, first-break action or keyed custody. Encapsulate the network in the pack-specific harness, with a mechanical extraction block, a break-before-change pilot on 8–9 and separate captive identification. The pilot contacts, spring return and block still require mechanical design. A local diagnostic checks ID, the three coded voltages, post voltage, home contacts, supply state and a real shunt excursion before issuing a single edge. The two S3 keys implement only these trials.

| Physical key | Role | I set | UV to return | OV from 3 V | Independent ID | Head supply |
|---|---|---:|---:|---:|---:|---|
| H | 15 A, B24 cold or run | 0 Ω | 22.6 kΩ | 1 kΩ | 680 Ω | 1 to 10 |
| L | 10 A, B12 run only | 1.87 kΩ | 5.62 kΩ | 12.1 kΩ | 2 kΩ | 10 open |

H at a remote position reads approximately one third BREF, at the locked head two thirds. L remote reads 0.145 BREF. L at the head leaves the throw open and produces an invalid identity. Removing the plug also lowers I_SET and OV, raises UV, removes the pilot and opens the head supply. An unmatched, stale, unsupported or insufficient setting must veto the session. No 10 A B24 key or 7 A setting exists. A retired key still physically attached to the wrong battery, unreported temperature or a lower user request cannot be discovered from a resistor. Until authenticated pack custody, actual pulse/thermal permission and the independent user-setting check are implemented, **no pack is admitted**. Never count the BMS as the user limiter.

Before arm, S9672 enables Q9675 through 660 Ω from BIAS_F into COLD_N. The resulting pulse must register on both shunts and disappear on release. Q9675 is normally off, and this path reaches neither switched output. U97002 continuously compares the signed total with I_SET and NEG and the Kelvin positive voltage with UV and OV. Its four open-drain outputs share HEALTH. This physical trip, the reference guard, reset and pilot timer dominate the common enable regardless of the station processor, diagnostic code, CAN, clock or head.

[TapPermit](TapPermit.kicad_sch) contains the diagnostic ATtiny1627, fixed logic and isolated witnesses. U97210 ANDs HEALTH, BGOOD, REF_OK and RECENT to clear U97211A on any loss. The first verified ARM_EDGE latches POST_REQ and releases BLOCK. It takes a fresh FIRE_EDGE after full stroke to sample that post into U97211B. Releasing PRESS clears the cold latch asynchronously. COLD_REQ also requires PRESS, POST_REQ, STARTED and the independent one-shot WINDOW. Each latch drives its driver OV with the complementary state. Default EN is low. Loss of a current comparator is not detectable merely from an open-drain high level. Require end-to-end fault injection.

## Pin audit

The [ordered pin contract](TapPins.csv) is compared with every exported tap pin. NC entries are explicit no-connects. Full nested names distinguish local nets from the seven root signals. [Data sources and document hashes](../../../verification/tap/Data.csv) identify the manufacturer diagrams.

| References | Pin order and special cases |
|---|---|
| Q9671–4, Q9675 | Source 1–3, gate 4. The TDSON drain land 5 groups leads 5–8. The small SON has 5–8 explicitly on T3. U9670 and U9671 use common-drain orientation. The high-side disconnect source faces the output. |
| R9670, R9672 | Project pads 1,2,3,4 are I1,E1,I2,E2. Large force and small sense geometry follows Vishay 30108 pp2–3. The two values have different land dimensions. |
| D97000/1, D97010/1 | Project terminal 1 anode, 2 banded cathode. Oppose each pair. D9671 is bidirectional. |
| U9670/1 | DGATE, A, VSNS, SW, OV, EN, GND, HGATE, OUT, VS, CAP, C. Tie 3 and 4 to 10. Leave exposed pad 13 electrically floating. |
| U9672 | OUT, DNC, PG, GND, EN, NC, DELAY, IN. Pad 9 to PORT_N. No routing at 2 on the fixed version. |
| U9673/6, U9674 and U97311 | DBV references use GND, GND, EN, VIN, NR open, VREF. DBZ resets use GND, active-low reset, VDD. |
| U9675, U97002 and U97310 | DDF dual uses 1Y,1−,1+,GND,2+,2−,2Y,VCC. PW quads use 2Y,1Y,VCC,1−,1+,2−,2+,3−,3+,4−,4+,GND,4Y,3Y. |
| U97000/1 | IN−, GND, REF2, reserved **ground**, OUT, VS, REF1, IN+. Use DDF, gain 50. |
| U97200 | VQFN-24. GND 3, VDD 4, PA0/UPDI 23 unused in operation, optional center land 25 isolated. Compare the firmware table and ordered pins. Resolve the optional land and thermal layout against the exact lot before library release. |
| U97201/5 | S6 TSOT, TRIG, GND, SET, DIV, V+, OUT. Use the positive-edge −1 and −2 variants respectively. DFN pin order differs. |
| U97210/11, U97322 | PW logic supply 14, ground 7. HCS21 unused 3 and 11 float. HCS74 asynchronous clears 1 and 13, clocks 3 and 11. Tie unused AND inputs low. |
| U97300 | Pins 1–8 float with PRESS_N. Join pin 1 directly to pin 3. Pins 2,7,8 return to PRESS_N, 4 open, 5 bypass only, 6 receives the divider. Low side 9 and 15 return to P2, 10/11 are OUTN/P, 12 V5, 13 tied to 16, 14 open-drain DIAG. |
| U97320 | ISO6742F. Pins 1–8 raw, 9–16 V5. A and B transmit POST_REQ and FRAMES. C and D return LIVE_OK and QUIET_OK. EN2 requires PROOF_OK. Pull both external lines down. |
| S9671–5 | Harness convention 1 COM, 2 NC, 3 NO. Viewed as the Omron p2 contact drawing, physical order is **COM, NO, NC**. The center terminal is logical 3. S9673 is the head seat, S9671 the separate last-make/first-break contact, S9674 and S9675 independent terminal followers. |

## Integration decisions still required

* **#5 and #44** retain both two-pole main disconnects, source fuse, jaw supervision, per-pole signed metrology and actual precharge confirmation. Prove reverse attachment and every welded pole with separate instruments. A differential dock reading alone cannot detect a single conductive strand.
* **#49 and #83** consume the [timed interface](../../../verification/tap/README.md#diagnostic-controller-and-head-handoff). POST_OK is direct latch state, COLD_CLEAR a framed stream. The previous static interpretation is unsafe. Maintain an independent de-energized stop, active COLD_OPEN before transfer, LOCK_COLD throughout run and a no-restart latch. X9620, U93002 and the final stop circuit remain open work.
* **#55, #64 and #86** use the [fit screen](../../../verification/tap/README.md#fit-and-cost-boundary). The existing case does not accommodate the S3 mechanism. Keep the moving-dock alternative separate from this schematic.
