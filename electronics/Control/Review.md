# What changed on Control

[See the electrical block diagram and index](Blocks.pdf) · [Open the 18-page schematic](../drawings/Control-Schematic.pdf) · [Original findings and C01–C93 numbering](https://github.com/streydog-agent/modular-ups/blob/78e63e4442185d608aebd06f2fd721e76d1c9de4/electronics/Control/Review.md)

The station now uses the microcontroller to decide how much current to request, the timing chip to order the steps, and a short hardware path to stop them. A fan fault by itself no longer blocks the station. A hot clamp or an open thermal switch still does.

| Per battery module | Before | Now |
|---|---:|---:|
| Fitted Control parts including passives | 736 | 374 |
| ICs including the one MCU and one FPGA | 139 | 55 |
| SN74 logic packages, included above | 83 | 29 |
| Bare lands and test points | 274 | 199 |
| Deliberately open links | 8 | 8 |
| Control drawing including index | 28 | 18 |
| Power and Control fitted positions together | 960 | 598 |

The difference of 362 parts per station, 1,086 in the three-station kit, comes from comparing the [previous](https://github.com/streydog-agent/modular-ups/blob/78e63e4442185d608aebd06f2fd721e76d1c9de4/electronics/Control/BOM.csv) and [current](BOM.csv) KiCad exports. It includes all replacements. The earlier OR packing proposal is obsolete. The figures exclude the separate harness, fan and inverter. See the [revised kit ledger](../Interconnect/Kit.csv).

## Follow a signal through the new design

The IDs in this table belong to the original review. The page numbers refer to the revised drawing. Each item names the remaining qualification work where the design depends on measured behavior.

| IDs | Pages | Result |
|---|---|---|
| C01–C04 | 2 | U701 measures voltages and signed currents. U711 buffers the three field observations. Internal status now comes back over SPI. U712 and the extra monitor bus are gone. Check reset, PA8 idle, boot straps and debug takeover. |
| C05–C08 | 3 | U1802 owns the phase slots, roles, startup and grant expiry. Removed obsolete proof outputs and pulls. Keep configuration bias, an oscillator, reset and external low defaults. [RTL and limits](Sequence.md). |
| C09–C11 | 2–3 | With the two jaw ADCs gone, SPI1 is dedicated to the MCU and FPGA. U708, SPI2 wiring and both jaw ready handshakes disappear. The return pin carries STATUS_P. Frame timing and MCU integration remain open. |
| C12–C15 | 4 | F740 feeds both existing bucks. Preserve separate U781 and U782 on the two board feeds. A large buck can sustain far more current than the small loads or their wires normally draw. Use their fault outputs on RAILS_OK. Check actual fuse clearing and both cable faults. |
| C16–C17 | 5 | One enabled U8201 supplies the gate rail. Removed U8202 and its controls. LIVE requests bias through open R91701. A linear replacement has little headroom at the low input corner. Reverse current, output capacitance, shutdown decay and short behavior require bench evidence before release. |
| C18–C20 | 5 | F1401 feeds the 12 V fan directly. Unused fan leads are insulated separately. Removed the electronic switch, tach timer and airflow bias. Check stall current, startup and wire protection. |
| C21–C24 | 4–6 | The 5 V and 3.3 V windows sense the protected feeds once. Buck power-good, switch faults and 12 V supervision remain. A separate gate voltage check still sees the drive supply. Removed U724, U734 and the airflow reference monitor. Validate rail loss and rise order. |
| C25–C30 | 7–8 | Keep both signed shunt amplifiers, MCU-set lower battery trip, U530 and direct STOP_N. The output and battery limits remain separately selectable. R535 and R546 stay open pending hardware, battery, reverse-current and clearing limits. A fuse rating cannot set either threshold. |
| C31–C33 | 9 | Four voltage taps and the ambient thermistor remain. Removed U532 and its passives with airflow measurement. Divider tracking, ADC range and acquisition time still matter during pickup. |
| C34–C39 | 10–11 | Keep the physical key gate, isolated CAN and synchronized differential clock. The FPGA retains the role. C1 on the clock connector provides one static reference window, with one isolated LINK_OK indication. K1812 follows the key. This circuit cannot prove a deliberate low–high–low self-test. |
| C40–C42 | 10–11 | Removed the switched CAN and clock resistance tests. R725 biases U707 recessive at reset. Use fixed end resistors and test the assembled links. A good clock or CAN frame cannot prove the correct impedance. |
| C43–C45 | 12 | Keep the keyed remote command, the passive end loop and both switch poles. The lead station may request inverter operation after authorization. The loop senses continuity only. |
| C46–C48 | 13, 18 | Keep the stop and all nine normally closed thermal contacts, physical seat, pilot and deliberate reset. Retired J7608 and J7614 monitor taps and the panel lamp. PANEL_N still serves the stop switch. |
| C49–C56 | 14 | U1859 monitors FPGA progress. One arm latch, the fast current path, reset, configuration and local sensor vetoes can stop the station without waiting for software. Startup timing, role history and lost-permission memory moved into the FPGA. |
| C57–C62 | 14–15 | Probe exclusion is gone. Sequence relay requests once in the FPGA, with external gating for permission, mode and voltage match. Early current and voltage progress, matching and actual pickup are distinct MCU observations. Equal voltages alone cannot establish contact closure. R8619 stays open. |
| C63–C66 | 16 | Grant order and completion move to the FPGA. U1852 retains an attempt until reset. U1961 bounds the nominal request near 101 ms. Leave PRE, JOIN, load and drive off during the test. Require measured current, recovery and a fresh command before proceeding. Keep stored charge on success. |
| C67–C72 | 17 | The FPGA tracks clock acquisition, loss and PA8 ordering. Physical return-edge watchdog, enable interlock, PA8 gate and open JP602 remain. Verify first and last pulse widths and the longest clock-loss shutdown. |
| C73–C80 | 18 | One quad comparator watches the two insulated jaw thermistors. The two isolated converters, per-tooth ADCs, challenge switches and extra leads disappear. The shared battery pulse measures the whole path. It cannot identify a bad tooth before that joint heats up. Validate electrical insulation, heating and sensor attachment. |
| C81–C83 | 13, 18 | Keep complementary pilot contacts and physical seat. Both clamp signals have direct veto and MCU observation. There are no sampled clip frames left to time out. The roster must enforce one pilot. |
| C84 | 5, 13, 18 | The air velocity sensor, cable and comparator are gone. Temperature decides withdrawal. Check blocked duct and stalled fan with real device temperatures, including both inductors and the interval after shutdown. |
| C85–C93 | 10–11, 18 | Removed all three pulse injectors, windings, calibration branches, sampler logic and the common source. Preserve the permanent P2 return, isolated clock reference and an open R31319 in the permission path. A reference check cannot exclude a parallel return. Require installed continuity, isolation and fault testing before removing the hold. |

## Evidence to use before layout

- [Pin-level checks](checks.py), [external gate trials](behavior.py), [FPGA bench](history_tb.sv) and the [independent replay](../../verification/distributed/review/control.py) exercise the actual connections and conditional examples. The board cannot run with the eight open links.
- [Temperature cases](../Interconnect/Temperature.csv) include a short, an open and a detached bead. A detached bead can still report a plausible temperature. [Return cases](../Interconnect/Reference.csv) show a broken reference can look healthy through accidental bonds. These cases limit the claims the new circuit supports.
- [Measurement and rail budget](Budget.md), [board boundary](Boundary.md) and [station wiring](../Interconnect/README.md) separate circuit values from supported operating limits. Preserve all [release holds](../../docs/Signoff.csv).
