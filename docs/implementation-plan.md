# Distributed 450 W kit implementation plan

[Kit review](../physical/Review/README.md) · [Interfaces](interfaces.csv) · [Handoff](handoff.md) · [Roadmap](roadmap.md) · [Release decisions](Signoff.csv)

**Offline engineering review · HOLD.** The design on `design/distributed-450` includes routed boards, installed wiring, a complete case and an offline [review package](../physical/Package/README.md). Keep the schematic functions and [all inhibit positions](../physical/Interface.md#ownership-and-milestones) unchanged. Independent technical and safety review remains open. No purchasing, physical work, programming or power.

## What travels in the case

Three interchangeable battery stations, one removable 450 W inverter and dock, a passive end key, six covered clips and their leads, all internal cables, guards, restraints, tools, hardware and case. Only the batteries are excluded. Aim for 450 W continuous standalone AC at 120 V, 60 Hz from three eligible batteries, strictly below 20 L packed and USD 1,500–2,000 including PCB fabrication. Size has priority over weight.

Each station contains one Power board and one Control board with one MCU and one FPGA. From the load to the key, **S01** reports the near-end trunk voltage, **S02** starts the dead bus and **S03** provides the clock and the only bus voltage regulator. Stations differ by position, pilot selection and the end key. Keep the [wiring](../electronics/Interconnect/README.md) identical.

The upstream end is farthest from the inverter. Extension for more runtime would add stations cold, move the key to the new far end and preserve the same power goal. Requalify the roster, limits, phase schedule, interconnect, cooling and pack separately for every longer chain. Require a fresh manual start. No live insertion, automatic leader replacement, survivor increase or uninterrupted-transfer claim.

## Reassign every head function

The [earlier allocation](../verification/distributed/systems/README.md) records the central functions. Use the [two-relay design](relay-450.md), [installed interfaces](../physical/Interface.md) and [native drawings](../electronics/drawings/README.md) for the present implementation.

| Function | Current owner | Evidence still required |
|---|---|---|
| Wake and supply | Each station uses its own fused battery and P1 legs, one 12 V converter and local rails. The dock adds no processor or supply. | True off and surge, cold wake, handover, START held, failed diode, dead station, broken P2 and reverse charge below fuse pickup. |
| Clock and phase | Only the keyed FPGA drives via S11/S12 through the cap onto C2/C3. Every station receives it, including S03. Fixed terminations at cap and inverter. | One driver during reset, ambiguous keys, missing terminal, timing loss, common-mode excursion on P2 and a stopped processor. |
| Authority and sharing | S03 coordinates CAN FD and checks fresh station replies. Each MCU enforces its local limits. Its FPGA accepts ordered SPI grants and times out independently. | Stale or partial rounds, expiry under load, false progress, target resource fit, real timing, minimum bus energy and stable regulation. |
| Load and AC | S03 controls U9122 through S3/S4. F2101 feeds the intact inverter directly. Both factory GFCI sockets share one output. No added capacitor bank. | First flow, broken remote permitting ON, source loss, measured output and the [installer's duties](User-Manual.md#before-installation) including branch protection for both sockets. |
| Wiring and service | Permanent P2 for eligible floating packs. Two series station fuses, separate inline F101 at each positive lead and passive S7/S8 loop. | Guards, continuity and insulation with second faults, live tail before F101, hot contacts, wetting, DC interruption and [closed-cover proof](requirements.md#fuse-service). |

## First proof from a dead bus

These are verification objectives. The inhibited assembly cannot perform this sequence. Use the [Control sequence](../electronics/Control/Sequence.md) and [master contract](../verification/distributed/review/Master.md) for signal names and exclusions.

1. **Wake.** At zero bus voltage trace battery current through R9670 and F9671. START can wake U9652. PB9 can sustain it. A live P1 later supplies F9673 even with K501 open. Count bias once at the actual source. Verify 12 V, 5 V, 3.3 V and the local 10 V gate supply, including a stale BIAS_OK on J570/J670.
2. **Validate the chain.** Require eligible packs, the cold roster, role contacts, interlocks, calibrated local measurements and one keyed sender. S7 traverses both station latches at every position, then seat, lock, stop and R9115 to S8. A bridged contact can mask a fault. The passive loop never establishes P2 continuity.
3. **Establish timing.** Trial 100 kHz at 40% duty from the 100 MHz FPGA clock, station delays of 0, 333 and 667 ticks and 250 ns SYNCIN. Verify phase feedback including each second leg, alignment, jitter and actual last pulse. One U1859 watchdog per station handles loss of MCU or FPGA progress. The owner accepts the residual risk of a wrong decision with valid heartbeats.
4. **Start and join.** S02 requests K501 only with a proved dead bus and empty storage. Hold the inverter off and require a correlated rise through R414 before K402. A new [characterization pulse](characterization.md) holds the pilot output closed and each tested follower output open. Verify recovery and keep the charge. Followers use R414 locally, then R503/R504 with switching off. Maintain [match through pickup](../electronics/Interconnect/Pickup.csv). Refuse transfer if uncertainty or leakage precludes proof.
5. **Grant export and load.** Verify readiness and steady bus using S01 PA2, signed branch currents and the roster. D2 permits station operation. Only S03 may receive D3 for the inverter. Verify DC behavior with the actual appliance and external AC measurements. A controller indication cannot establish AC state.
6. **Withdraw.** Bound pending commands through actual current extinction. Check one failed source or phase, leader loss, load rejection, regulator stability, output overshoot, welded contacts and passive reverse paths. Verify a latched stop and a fresh manual start. Do not depend on a final message from a failed leader.

## Physical design and remaining decisions

The owner selected `7abdb79` for offline layout. The [freeze comparison](../physical/Fabrication/README.md#electrical-change-boundary) accounts for package corrections and two owner changes. The [Mueller leads](../physical/Case/Clamps.md) use a separate holder and sealed splice. The [inverter](../electronics/Inverter/README.md#schematic-freeze) ends at the factory face. All 2,144 surviving numbered pins retain their original networks.

* **Power.** The [three-source trial](../physical/Review/README.md#450-w-sensitivity-at-three-equal-gross-shares) at 95% boost requires 16.215 A at each 12 V post or 8.023 A at each 24 V post. The first exceeds K402 carry and holder and fuse guidance. Both need proven pack limits, losses, hot RMS, fault protection and airflow. The 240 W DC branch goal cannot set a trip or continuous rating.
* **Boards.** Use only the [Power](../physical/Power/README.md), [Control](../physical/Control/README.md) and [Inverter](../physical/Inverter/README.md) layouts under `physical`. Reconcile copper, thermal interfaces, 31 board leads per station, assembly order and JLCPCB stack and process acceptance. The [fabrication review](../physical/Fabrication/README.md) covers seven boards.
* **Sheet metal and fit.** Check [station](../physical/Station/Manufacture.md), [harness](../physical/Harness/Handoff.md), [dock](../physical/Load/Manufacture.md) and [case](../physical/Case/Travel.md) together. Qualify forming, tolerances, actual parts, joint travel and the loaded closed gauge. The [19.8114336 L allowance](../physical/Case/Outside.csv) leaves only 1.23354 mm to the strict limit at maximum width and depth. Verify the [GFCI face and ventilation](../physical/Load/Inspection.md) against the exact variant.
* **Cost.** The [29 December register](../physical/Purchasing/README.md) covers 200 of 261 stock articles. Partial fitted USD 2,721.69 becomes USD 5,791.04 at listed purchase quantities. Resolve 53 missing and eight short offers and 38 unpriced scopes including PCB fabrication and assembly. Compare supplied cut lengths against whole reels once. [A4](https://github.com/streydog-agent/modular-ups/issues/102) still needs a complete independent reprice. Earlier [shared-rail estimates](../verification/cost/README.md) use different hardware.

## Delivery sequence

1. Reproduce the [offline package](../physical/Package/README.md), [system checks](handoff.md#reproduction) and adverse cases on the same inputs. Retain limits and failures with the revision, tools, commands and manifest.
2. Close the independent [schematic](https://github.com/streydog-agent/modular-ups/issues/116) and [routed hardware](https://github.com/streydog-agent/modular-ups/issues/122) reviews. Resolve battery and appliance qualification plans, firmware binding and timing, mechanical and supplier uncertainties. Return every failed assumption to both interface owners. Keep the affected function inhibited.
3. Audit the [complete package](https://github.com/streydog-agent/modular-ups/issues/127) including supplier-accepted processes, cost, calibration, inspection, programming and staged test evidence. No installable firmware or approved test procedure exists yet.
4. Obtain separate independent [stage decisions](Signoff.csv) for any physical activity. Inert fit, a serialized lot, limited instruments, single station, emulator chain, mixed batteries and AC validation each need their own scope and evidence. Any future release must identify the exact supported configuration and rollback.
