# Electrical interfaces

**Engineering HOLD.** These schematics document the unresolved functions around the [six board projects](../README.md). No purchasing, fabrication, assembly, programming, battery connection or powered work is approved. The inherited endpoint study predates the two-phase conversion. Verify every change to the source harness and protection arrangements before relying on it.

The [Carrier](../Carrier/Carrier.kicad_pro) is the sole routed board in this 21-partition register. The 20 schematic-only projects below describe external or unfinished functions. Keep each project file beside its schematic. KiCad 9 uses the project to resolve the local symbol library during electrical rule checks. The Pod sheet has zero compact population. No electrical connection to an expansion bank is approved.

| Scope | Open a KiCad project |
|---|---|
| Controller | [Collector](Collector/Collector.kicad_pro) · [HeadBias](HeadBias/HeadBias.kicad_pro) · [Bank](Bank/Bank.kicad_pro) · [Brake](Brake/Brake.kicad_pro) · [Loops](Loops/Loops.kicad_pro) · [Panel](Panel/Panel.kicad_pro) · [Guardian](Guardian/Guardian.kicad_pro) · [Inverter](Inverter/Inverter.kicad_pro) · [Meter](Meter/Meter.kicad_pro) · [HeadZero](HeadZero/HeadZero.kicad_pro) |
| Station | [Tee](Tee/Tee.kicad_pro) · [Front](Front/Front.kicad_pro) · [Raw](Raw/Raw.kicad_pro) · [Station](Station/Station.kicad_pro) · [Disconnect](Disconnect/Disconnect.kicad_pro) · [Cooling](Cooling/Cooling.kicad_pro) · [SourceZero](SourceZero/SourceZero.kicad_pro) |
| Clamp sensing | [JawP](JawP/JawP.kicad_pro) · [JawN](JawN/JawN.kicad_pro) |
| Expansion only | [Pod](Pod/Pod.kicad_pro) |

## Trace a connection

1. Find a board land in [Terminals](Terminals.csv). J3804.1 is the explicit CLK3_H to HEAD_3V3 alias. Use the board, station instance and refdes together.
2. Use [Pins](Pins.csv) for the net name and [Signals](Signals.csv) for its endpoints. A dash marks a no-connect. X98xx bundles repeat labels across the functional sheets. Review symbols can use provisional pin numbers. Compare them with actual hardware before assigning any contact.
3. Trace external ports in [Handoff](Handoff.csv), [Bindings](Bindings.csv) and [Breakout](Breakout.csv). These describe logical connections. They do not determine wire lengths, strain relief, ratings or the physical route.

## Remaining scope

[Assemblies](Assemblies.csv) and [Parts](Parts.csv) separate compact and expansion populations. Apply the [exclusions](Exclusions.csv) to avoid counting hardware twice. [Envelopes](Envelopes.csv) and [space estimates](PartitionFit.csv) include unplaced functions. Keep JP401, R2504, R5016, the ten omitted Supervisor links and the five source inhibits open.

Run `/usr/bin/python3 -B ../check_projects.py` here for KiCad electrical rule, board parity and pin map checks. [Sheet results](Audit.csv) include the label witnesses. [Supporting board results](BoardChecks.csv) cover Supervisor, ClockHead, Tail and Carrier. The [source results](../Native.csv) cover Power and Control. Passing those checks establishes no operating rating or build authorization.
