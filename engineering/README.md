# Phase 1–4 engineering record

**Decision — keep the 10 A baseline. Hold prototype release.** [View the boards](../boards/README.md) · [Electrical study](analysis/README.md) · [Second review](Review.md) · [Verification](Verification.md) · [Staged decisions](Signoff.csv)

The nine local boards establish specific placements and routes. The full product still needs the battery front end, converter drive, complete hardwired stop and sensing, control processor, protected supplies, collection and braking, inverter interfaces, interconnects and mechanical qualification. The [source evidence index](../TRACEABILITY.md) remains authoritative for the earlier open actions.

## 1 · Requirements and safety

| Work item | Evidence and disposition |
|---|---|
| [#1](https://github.com/streydog-agent/modular-ups/issues/1) · [Reconcile Rev D with the L3.2 operating and service limits](../engineering/BASELINE.md) | Recorded D01–D11 and the three populations. Retained cold loss tests and disabled accessories and field starter. Requirements approval remains open. |
| [#2](https://github.com/streydog-agent/modular-ups/issues/2) · [Define the 10 A power budget and eligible batteries](../engineering/BASELINE.md) | Retained 10 A average at the battery. Published a provisional 100 ms window and 56 voltage, loss and derating sensitivities. No measured pack or BMS profiles are admitted. |
| [#3](https://github.com/streydog-agent/modular-ups/issues/3) · [Define independent safety reviews and staged test permissions](../engineering/GATES.md) | Mapped F1–F5 to shutdown and fixture evidence. The staged register records zero energy and a manufacturing hold. No signatures or tested energy bounds exist. |
| [#4](https://github.com/streydog-agent/modular-ups/issues/4) · [Make the design checks reproducible from a clean checkout](../engineering/Verification.md) | Added a quick regression, clean rebuild, evidence hashes, stale-artifact and swapped-DRDY tests. Physical and human reviews remain separate. |

## 2 · Circuits and fit

| Work item | Evidence and disposition |
|---|---|
| [#5](https://github.com/streydog-agent/modular-ups/issues/5) · [Validate the 10 A input disconnect and fault coordination](../engineering/Protection.md) | Routed an opposed-switch disconnect and four-terminal R501. The hot 70 µm copper estimate leaves just 77 mW at 10 A. M04, polarity, surge, SOA and fault-rating tests remain open. |
| [#6](https://github.com/streydog-agent/modular-ups/issues/6) · [Qualify the boost stage and magnetic design against switching faults](../boards/power/README.md) | Routed the switching leg and two-can card. The notched PCB clears both nominal dock keepouts. The 11 mm leads, magnetic, driver, switching stress and clamp behavior need qualification. |
| [#7](https://github.com/streydog-agent/modular-ups/issues/7) · [Reduce current and power measurement uncertainty without weakening trips](../engineering/Protection.md) | Routed M12 and replayed 208, 216, 235 and 240 W across 46–50 V. A forced 216 W output misses earliest cold RMS pickup by 114 mA. Keep the lower input budgets and qualify the full transfer. |
| [#8](https://github.com/streydog-agent/modular-ups/issues/8) · [Coordinate branch fuses, reverse blocking and welded-contact detection](../engineering/DC.md) | Mapped two-ended stored-energy faults, fuse exposure and welded-contact tests. Candidate disconnects lack sufficient independent contact proof. Clearing and coordination remain unqualified. |
| [#9](https://github.com/streydog-agent/modular-ups/issues/9) · [Close the bank, leakage, discharge and brake energy budgets](../engineering/DC.md) | Enumerated 469 segment and leakage cases. Unscreened maximum storage reaches 181.504 mF. The proposed 22 kΩ local discharge takes 117 s. Review the 10 kΩ alternative and prove the switched path and brake. |
| [#10](https://github.com/streydog-agent/modular-ups/issues/10) · [Prove the dock geometry with a dead two-station coupon and coded cap](../engineering/Review.md) | Integrated the receiver and both physical tail cards. The 0.1 mm rear clearance at ClockHead fails a 0.2 mm lead trial. Obtain supplier mating views and demonstrate inert fit, force, travel and continuity. |
| [#11](https://github.com/streydog-agent/modular-ups/issues/11) · [Validate clamp reach, hinge travel, restraint and the loaded case](../boards/README.md) | Recorded four sets of board positions against the existing kit. The proposed loaded gauge is 19.968 L. Straight bulk leads foul C502. Resolve those exits before a loaded case and clamp trial. |
| [#12](https://github.com/streydog-agent/modular-ups/issues/12) · [Measure the duct, fan and hot-joint protection margins](../engineering/Protection.md) | Updated the hot-path and joint sensitivity for the revised disconnect. Retain the airflow and rise targets pending duct, fan-stall and fault measurements on both poles. |
| [#13](https://github.com/streydog-agent/modular-ups/issues/13) · [Complete the inverter dock and independent AC isolation design](../engineering/DC.md) | Separated compact and upgrade input, setting, stop and discharge evidence. No 450 W setting was added. Remote behavior, isolation, bonding and guarded docking are unqualified. |

## 3 · Controls and review

| Work item | Evidence and disposition |
|---|---|
| [#14](https://github.com/streydog-agent/modular-ups/issues/14) · [Implement the hard shutdown chain and always-available safety supply](../engineering/GATES.md) | Routed the M13 logic subset and simulated 2,047 unhealthy input combinations. Repeated PWM requests can erase local clock history. Independent trip storage, safety supplies and final inhibit hardware remain mandatory. |
| [#15](https://github.com/streydog-agent/modular-ups/issues/15) · [Implement the acquisition, calibration and diagnostic firmware](../engineering/controls/README.md) | Added inhibited C11 acquisition and calibration records for both jaw streams. The host test injects 448 token faults plus challenge, bracket and thermistor failures. MCU timing, isolation and watchdog proof remain open. |
| [#16](https://github.com/streydog-agent/modular-ups/issues/16) · [Implement and validate isolated phase generation and lock supervision](../engineering/analysis/README.md) | All 136 RTL profiles passed with synthetic feedback. Routed the master, tap and tail. Unequal installed lengths missed 15 ns in all 14- and 16-station cases. The three-station screen passed. FPGA timing and real gate tests remain open. |
| [#17](https://github.com/streydog-agent/modular-ups/issues/17) · [Implement cold enrollment, CAN supervision and source-aware dispatch](../engineering/controls/README.md) | Added receive-only CAN v4 inspection with 384 single-bit error tests and old/new current reservations. Tested 80 step and inverter combinations. Physical timeouts, enrollment and full CAN/actuator integration remain open. |
| [#18](https://github.com/streydog-agent/modular-ups/issues/18) · [Recheck coupled-loop stability and battery-loss transients at 10 A](../engineering/analysis/README.md) | Swept 740 dispatch cases, 219 averaged pole cases and 584 ripple cases. Thirty valid free-phase envelopes cross earliest RMS pickup and 34 lack positive-current proof. Nonlinear removal and measured impedance remain open. |
| [#19](https://github.com/streydog-agent/modular-ups/issues/19) · [Hold the independent 10 A schematic and architecture review](../engineering/Review.md) | Completed an automated second review of nine layouts. Documented new fault, termination and DFM findings. No independent human system or product-layout approval was granted. |

## 4 · PCB layout and prototype decision

| Work item | Evidence and disposition |
|---|---|
| [#20](https://github.com/streydog-agent/modular-ups/issues/20) · [Release verified symbols, footprints and electrical design rules for layout](../boards/README.md) | Matched nine local captures to KiCad layouts. All native checks passed within the card boundaries. Retain the original transfer hold pending vendor, package, stack and rule review. |
| [#21](https://github.com/streydog-agent/modular-ups/issues/21) · [Place and route the source input and boost power board in KiCad](../boards/power/README.md) | Published InputCutoff, BoostLeg and BulkBank with 43 footprints and no open local connections. Complete the driver, L501 terminals, fuse, R502 and downstream disconnect. Resolve bulk wire exits and the roof gap. |
| [#22](https://github.com/streydog-agent/modular-ups/issues/22) · [Route the sensing, guard, controller and phase electronics](../boards/guard/README.md) | Published the M12 guard and M13 logic cards plus the clock receiver. The U505 Kelvin paths measure 6.2485 and 6.3314 mm. ADC isolation, full MCU/CAN and drive-inhibit integration remain open. |
| [#23](https://github.com/streydog-agent/modular-ups/issues/23) · [Route head, bank, dock and inverter interface assemblies](../boards/clock/README.md) | Routed ClockHead, ClockTap, ClockTail and Service. The head wires fail rear clearance. Collection, safety supply, brake, bank switching, monitoring and inverter/pod interfaces remain incomplete. |
| [#24](https://github.com/streydog-agent/modular-ups/issues/24) · [Integrate routed assemblies in FreeCAD and publish a component atlas](../boards/README.md) | Published native FreeCAD and STEP placement, four configuration tables, interactive component and net lookup, and a 27-page atlas. Eleven added termination trials fail. Component bodies are proxies and production fit remains open. |
| [#25](https://github.com/streydog-agent/modular-ups/issues/25) · [Review PCB safety, manufacturability and prototype test readiness](../engineering/Review.md) | Phase 4 review disposition is HOLD. No serialized lot, parts order, fabrication, assembly or powered test is approved. Complete the hardware, wiring, safety and manufacturing actions before resubmission. |
