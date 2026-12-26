# Supervisor R0 architecture and handoff

**Exploratory revision for #59, #60 and #61. HOLD.** The independent architecture review, physical library freeze, protection proofs and manufacturing decision remain pending. No board, adapter, power device, test fixture or image is approved for purchase, connection or use. Every proposed population keeps the output links open.

[Native controller project](../../consolidation/controller/README.md) · [Functional allocation](Allocation.csv) · [Mechanical constraints](Mechanics.csv) · [All lands](Ports.csv) · [External mates](Mating.csv) · [Supplies](Bias.csv) · [MCU](MCU.csv)

## System boundary

The 80 mm head occupies X = −80 to 0 mm. The first source starts at X = 0. Preserve 86 mm per station, the separate coded tail and independent supporting feet. The removable compact NTS-450-148 is the 450 W class appliance. The NTS-1700-148 plus a separately guarded 14-can pod is an expansion study for 1,500 W. Neither nameplate selects an operating setting. Do not assign a fixed battery-current or per-source wattage ceiling. Use measured admission, calibrated tracking, stored energy, thermal limits, droop, reserve and independent trip bounds. Pending approvals the permitted output is zero.

```mermaid
flowchart LR
    H[J106 chain] -->|P1| F[F2101 and R2101]
    H -->|P2 isolated from AUX_R| G[BUS_RET]
    F --> B[BUS48]
    B --> C[6 individually fused cans, local dumps]
    B --> BR[Independent brake and NC common dump]
    B --> L[R2102 and K2101]
    L --> I[Inverter fuse, K2401, K2402/R2401 or K2403]
    I --> A[Shrouded J401 and external AC assembly]
    B -. cold J406 .-> X[Separate pod, upgrade only]
    B --> R[Run feed, shunt, isolation and transfer]
    T[Independent retained startup] --> R
    R -->|P3 P4| H
    R --> P[Protected bias islands]
    P --> S[Supervisor R0]
    S -->|J2205| CLK[Front-entry ClockHead]
    P -->|separate J3805| CLK
    CLK --> SC[Isolated phase sidecar]
    H <-->|CAN FD| S
    H --> W[Two floating coded windows]
    W --> D[Independent stop lanes]
    E[Dual NC stop and monitored contacts] --> D
    S --> D
    D -. two omitted links .-> H
    D -. eight omitted links .-> K[External DC, dump and AC hardware]
```

[Allocation.csv](Allocation.csv) reconciles all 251 inherited H03, S01 through S11 and S18 references with physical partitions or exclusions. A legacy identifier is scoped to its sheet. For example, the old S01.U2102 was a brake function. Supervisor.U2102 is a digital isolation barrier. Never merge by reference alone. S03, S01.U2106, S02.U2204 and the field starter stay absent. Keep the installed timing board out of the front-entry variant. S18 supplies a reference to fixed phase slots. The STM32 owns the roster and outer loop.

## Hardware and priorities

| Partition | R0 implementation | Outstanding evidence |
|---|---|---|
| H03 and S05 | Separate paired bus and return from the inlet. F2101 and four-terminal R2101 precede storage, load and isolated auxiliary taps. Take S05 through F2501, normally open K2501 and 5 mΩ R2501. | Bidirectional fuse curves, weld and pole feedback, retained transfer, cooling and measured AUX allowance. The candidates in [Bias.csv](Bias.csv) have no confirmed placement. |
| S01 and S09 | The [external KiCad study](../../consolidation/controller/boundaries/Field.pdf) shows six fused LLS1K682MELB candidates, individual NC 1 kΩ bleeds, 10 MΩ permanent branches, a 220 Ω common dump, measured collector and load current, separate fast brake and shrouded test points. | Verify manufacturer suffix, ripple, restraint, vent clearance, branch isolation, residual feed, positive discharge proof and access custody. |
| S02 | STM32G474RET6, MCP3204, INA241A3, ISO7741 and ISO7720F. Keep acquisition, voltage loop and communication out of the direct comparator paths. | Calibration, clipping detection, watchdog independence, real-time timing and deterministic simultaneous measurement remain open. |
| S04 and S08 | Series load and inverter cuts are separate. J401 stays DC. J404 has 12 isolated low-energy pairs. J405 carries only retained monitor power. | No approved line monitor, breaker, isolated codec, telemetry adapter, factory restart prevention, outlet, earthing or AC package. Never use the remote contact as shutdown proof. |
| S06 and S07 | Separate NC stop paths, retriggerable missing-edge detectors, positive proof inputs, two arm/start latches, dual pickup history, two isolated RUN transmitters and independent series barriers. | Electrical feedback requires real contacts, guarded proof stimuli and independent fail-low timeouts. Measure end-to-end latency. |
| S10 and S11 | The compact blank is mechanically keyed and requires positive proof. The expansion needs opposing fuses, disconnect, dead checks on every side, reverse-feed inhibition and its own 14 discharge paths. | No swap under power. No approved pod carrier, thermal budget, isolation or profile codec. |
| S18 | [Front ECO](../../consolidation/head/README.md) at J3804/J3805, J3801 sidecar and dedicated end termination. A 1.6 mm pocket retains 2.4 mm of floor. | Validate adhesive restraint, jacket clearance, insert tooling, isolation, EMI, flex and timing. Expanded timing remains unresolved. |

Each ground is a routing constraint. HEAD_RET, BUS_RET, AUX_R, RUN_R_A and RUN_R_B are five different supervisor domains. CLK_R_ISO, DOCK_R, HEALTH_R, MON_RET and POD_RET are separate external circuits. Never use the housing, a scope, USB or the cable shielding to close an open return. The supervisor has no USB interface. Revalidate the complete chain for each lost P1 through P4, including reverse paths through the transceivers.

## Quantified screens

- At 3.3 V nominal the ADC has 805.7 µV per count, 16.162 mV per bus count and 80.57 mA per collector or load count. It scans channels instead of acquiring them simultaneously. At 500 kbit/s, four 24-clock frames require 192 µs before software gaps. Timestamp and bound each channel separately. The input divider's 9.50 kΩ Thevenin resistance and 1 nF capacitor form a 9.50 µs pole. Verify settling, charge sharing, residual aliasing and the required anti-alias filter. A 120 Hz software notch cannot correct sample aliasing. The voltage ratio is **20.06**.
- [Thresholds.csv](Thresholds.csv) sweeps the two rail corners ±1.5%, worst-sign independent divider arms ±0.1%, 5 mV comparator allowance, combined current offset ±7 mV, ±1% shunt and ±0.5% gain. These are hypotheses to test. A former 47.5 kΩ R2162 reached 61.3735 A or 3,222.11 W at 52.5 V. The selected 48.7 kΩ gives a nominal 56.923 A and a 54.407–59.514 A interval. The upper corner gives 3,124.51 W without dynamic overshoot. The lower corner can curtail the historical 64 A trunk envelope. A separate physical source power bound is still required. Verify comparator response, reference error, hot drift, shunt ESL and load crest separately.
- Voltage cutoff spans 50.172–52.148 V in this probe. The upper corner has only 0.352 V of headroom to the 52.5 V maximum. A separate field comparator targets 50.725 V with 2.5 V nominal reference, 95.3 kΩ + 97.6 kΩ over 10 kΩ. At 52.5 V, four parallel 3 Ω elements would initially dissipate **3,675 W** total. Qualify minimum resistance, failed branches, pulse energy, independent backup, hysteresis, switch SOA and retained bias before crediting a brake. R5016 stays open. Each source also needs its own fast local containment.
- Two 200.6 kΩ supervisor dividers alone consume 0.319 mA at 32 V. The BRAKE divider adds 0.158 mA. The 1 MΩ permanent head and six 10 MΩ local paths add 0.051 mA before capacitor leakage. Cross-check the [bank study](../bank-states/) and include existing estimates only once. A failed NC release presents a much larger load. Timing alone never proves a dead island.
- The [coded-loop sweep](Codes.csv) uses a 67.7 mV LM334 current model with 0.33%/K slope, a ±6% sensitivity and the monitor's 2 MΩ shunt. Three temperatures and five contact conditions per code give 90 probes. Six intended-code corners fail their windows. The simplified wrong-load, open, short and challenge cases all reject. Refine or replace the transconductance source. The 5 V reference, relay and optocoupler errors, cable contamination, wetting, broken supply rails, stuck outputs and challenge timing have no coverage in this DC study. Challenge each lane with power inhibited, then prove the normal path again.
- The 3 W TMR candidates and 100 W class run module are electrical starting points. Place, count and derate them together with fuses, transfer protection, monitor loads, E-stop and driver clearances. No measured allocation fits all of them yet. Four 5 V secondary load screens plus the CAN leg draw approximately 3.15 W before conversion and exclude the clock, loops, brake, display and contactor loads. The head allocation and run converter are open requirements, not measured capacities.

## Review and handoff

Run `/usr/bin/python3 -B studies/controller-architecture/audit.py` from the repository root. [Inputs.csv](Inputs.csv) identifies inherited sources. [Mating.csv](Mating.csv) gives the original external mating pin functions without pretending to qualify connector inserts. [Ports.csv](Ports.csv) tabulates the 88 terminals and probe points, in installed cabinet-relative millimetres referenced to X = −70, Y = 45. [Mechanical integration](../../housings/controller/) owns the enclosure. #23 owns full conductors, #69 the supplier exports and #72 target integration.

Treat #9, #13, #14, #16, #17 and #53 as unresolved constraints on the isolated #60 study. #19, #20 and #63 have no signed release to #61. No engineering issue, automated result or file in this directory grants stage approval.
