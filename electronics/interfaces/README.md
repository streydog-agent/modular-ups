# Electrical interfaces

> Use the [Control endpoint map](../Control/Endpoints.csv) and [assembly changes](../distribution/Assembly/README.md) for the current candidate. Terminals.csv compares to the old PCB. Never use its Tee RET10 connections to supply J7451 or J7453. They now require protected V5 and V3V3 respectively.

> [AC1 cold dock](../dock/README.md) updates Collector, Guardian, Inverter and the compact overlay. The integral factory GFCI trial has **no active AC permission**, no monitored external AC separation and no qualified dead proof. J405 has changed voltage and keying. Keep the old contactor and meter assumptions out of the AC1 population.

**Earlier circuit study at `b4948e2`.** The [shared-rail handoff](../distribution/README.md) supersedes these supply, return and harness assignments. The original files support regression checks and the review variant. Carrier is updated in place. For its five rear lands use the [current handoff table](../distribution/Assembly/Handoff.csv). Do not use J2500, J2501 or the old HeadBias input circuitry.

**Engineering HOLD.** These schematics document the unresolved functions around the [six board projects](../README.md). No purchasing, fabrication, assembly, programming, battery connection or powered work is approved. The inherited endpoint study predates the two-phase conversion. Verify every change to the source harness and protection arrangements before relying on it.

The [Carrier](../Carrier/Carrier.kicad_pro) is the sole routed board in this 21-partition register. The 20 schematic-only projects below describe external or unfinished functions. Keep each project file beside its schematic. KiCad 9 uses the project to resolve the local symbol library during electrical rule checks. The Pod sheet has zero compact population. No electrical connection to an expansion bank is approved.

| Scope | Open a KiCad project |
|---|---|
| Controller | [Collector](Collector/Collector.kicad_pro) · [HeadBias](HeadBias/HeadBias.kicad_pro) · [Bank](Bank/Bank.kicad_pro) · [Brake](Brake/Brake.kicad_pro) · [Loops](Loops/Loops.kicad_pro) · [Panel](Panel/Panel.kicad_pro) · [Guardian](Guardian/Guardian.kicad_pro) · [Inverter](Inverter/Inverter.kicad_pro) · [Meter](Meter/Meter.kicad_pro) · [HeadZero](HeadZero/HeadZero.kicad_pro) |
| Station | [Tee](Tee/Tee.kicad_pro) · [Front](Front/Front.kicad_pro) · [Raw](Raw/Raw.kicad_pro) · [Station](Station/Station.kicad_pro) · [Disconnect](Disconnect/Disconnect.kicad_pro) · [Cooling](Cooling/Cooling.kicad_pro) · [SourceZero](SourceZero/SourceZero.kicad_pro) |
| Clamp sensing | [JawP](JawP/JawP.kicad_pro) · [JawN](JawN/JawN.kicad_pro) |
| Expansion only | [Pod](Pod/Pod.kicad_pro) |

## Auxiliary power

See the [four native child sheets, review plots and electrical handoff](Auxiliary.md) for separate head supplies, the floating tee gate driver, local fan supply and contact inhibit. This earlier design retained 23 packaged converters in the SCWN and UWS families. The two station PCBs and their synchronization paths are unchanged.

## Station fuses

Open [Disconnect](Disconnect/Disconnect.kicad_pro) in KiCad 9 and enter [Fuses](Disconnect/Fuses.kicad_sch), sheet 2. The [A4 plot, p. 6](../drawings/archive/StationInterfaces-Schematic.pdf#page=6) follows one station from K501.2 through J104.1 to Q90009.2. Each dashed outline is a panel holder. Its contacts share the numbered ends of the removable link. Only the link conducts between them. FC501 and FC1101 are separate mechanical BOM symbols with no extra pins.

| Front view | Link | Solder holder | Slotted cap | Axis X / Z, mm |
|---|---|---|---|---|
| Left, source | F501 | FH501 | FC501 | 32.5 / 28.5 |
| Right, tee | F1101 | FH1101 | FC1101 | 61 / 28.5 |

Both shoulders seat at Y = 8.5 mm in the [station model](../../mechanical/Source.FCStd). Each position requires one of each item below. A holder alone omits the carrier and fuse.

| Part | Selected component | USD each |
|---|---|---:|
| Link | [Littelfuse 0314010.MXP](https://www.farnell.com/datasheets/4601088.pdf), 3AB fast ceramic, 10 A, 125 VDC | 1.42 |
| Body | [SCHURTER FEC 0031.1631](https://www.farnell.com/datasheets/3975272.pdf), rear solder tabs | 5.06 |
| Cap | [SCHURTER 0031.1613](https://www.farnell.com/datasheets/3975271.pdf), slotted, 6.3 × 32 mm | 4.72 |

The [price and protection study](../../verification/fuses/README.md) supports **$22.40 per station** and **$67.20 for three stations**. The inherited 14-station column scales the same rounded unit prices to $313.60 for comparison only. These subtotals exclude the cover, seals, leads, installation and spares. [Envelopes](Envelopes.csv) reserves 56.5 × 22 × 22 mm per installed holder. The nested cap and cartridge dimensions add no second space claim in [PartitionFit](PartitionFit.csv).

### Contact assignments

| [Run](Breakout.csv) | From | Net | To | Rear tab in installed orientation |
|---|---|---|---|---|
| T14 | K501.2 | OUT_F | FH501.1 | Upper, deep contact |
| T15 | FH501.2 | BUS_TAP | J104.1 | Lower, cap contact |
| T16 | J104.1 | BUS_TAP | FH1101.1 | Lower, cap contact |
| T17 | FH1101.2 | TEE_F | Q90009.2 | Upper, deep contact |

The tab numbers are project assignments. Verify deep and cap continuity independently against supplier samples before accepting the keyed orientation. Keep the R321 and U90139–U90141 sense points and D90009 clamp on the nets shown in [Signals](Signals.csv). This earlier design placed J104.2 on TEE_N behind K90011. The shared design removes K90011 and bonds J104.2 to P2 through W9601. Moving J101 higher preserves PORT_P and PORT_N. The S07 lamp strip remains a mechanical allowance with no new electrical assignments.

The [modeled runs](../../mechanical/reports/FuseRuns.csv) use 16 AWG stranded copper in a 3 mm jacket with individual 4 mm outer sleeves on T14 and T17. Their nominal 51.85 and 8.00 mm centerlines exclude joint and dressing allowances. The source can feed a fault on T14 and the bank can feed a fault on T17 upstream of the nearest link. Keep those leads separate, short, booted and anchored.

Verify the solder joints, insulation, vibration life, bend radius, fault energy and fast interruption in both directions. K501, J104 and the tee terminations remain provisional. Require independent cutoff below fuse pickup and demonstrate that prospective bank discharge stays within the interrupt rating before any powered trial.

### Cold service only

The hinged cover has a captive screw and two face seals. There is no cover interlock. OFF, an open K501 or a blown link cannot prove isolation. A future service procedure must isolate and secure all battery, auxiliary and bus feeds, discharge stored energy and independently prove both sides of each link dead, including isolated returns. A failed R580 can leave C502 charged. Keep all existing inhibit, discharge and pole checks.

**Protected test access remains open.** U90140 and U90141 monitor BUS_TAP and TEE_P but neither directly monitors OUT_F or TEE_F. U90139.4 sees OUT_F only. With a link open or the tee switch off, ZERO_A and ZERO_B cannot establish that both rear feeds are dead. Resolve independent, current-limited verification at each contact and its applicable return before service release. Keep unfused probes out of the bay.

After verified isolation, a technician could release the captive screw and the selected cap with a flat-blade screwdriver, then withdraw the carrier and link through the front. The boards and cooling stay in place. Investigate the fault, use only the specified link, restore the cap and seals, then verify containment before any separate restart decision. Never open under load, bypass a fuse or infer an enclosure rating from the holder. The engineering hold remains in force.

### Replay

The [project checks](../check_projects.py) export a fresh KiCad BOM and XML netlist to a temporary directory. They compare the six items, contact assignments, sense points and harness connections with the interface registers and the [station inventory](../../mechanical/reports/Source.csv). The fuses are on page 6 of the complete station interface volume. Use the [drawing workflow](../drawings/README.md) to regenerate it.

## Trace a connection

1. Find a board land in [Terminals](Terminals.csv). J3804.1 is the explicit CLK3_H to HEAD_3V3 alias. Use the board, station instance and refdes together.
2. Use [Pins](Pins.csv) for the net name and [Signals](Signals.csv) for its endpoints. A dash marks a no-connect. X98xx bundles repeat labels across the functional sheets. Review symbols can use provisional pin numbers. Compare them with actual hardware before assigning any contact.
3. Trace external ports in [Handoff](Handoff.csv), [Bindings](Bindings.csv) and [Breakout](Breakout.csv). These describe logical connections. They do not determine wire lengths, strain relief, ratings or the physical route.

## Remaining scope

[Assemblies](Assemblies.csv) and [Parts](Parts.csv) separate compact and expansion populations. Apply the [exclusions](Exclusions.csv) to avoid counting hardware twice. [Envelopes](Envelopes.csv) and [space estimates](PartitionFit.csv) include unplaced functions. Keep JP401, R2504, R5016, the ten omitted Supervisor links and the five source inhibits open.

Run `/usr/bin/python3 -B ../check_projects.py` here for KiCad electrical rule, board parity and pin map checks. [Sheet results](Audit.csv) include the label witnesses. [Supporting board results](BoardChecks.csv) cover Supervisor, ClockHead, Tail and Carrier. The [source results](../Native.csv) cover Power and Control. Passing those checks establishes no operating rating or build authorization.
