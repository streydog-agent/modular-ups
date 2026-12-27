# Independent local overvoltage protection · #46

**HOLD. No build, power, service or restart permission.** The [B1 component proposal](../../electronics/bridge/README.md) replaces the former common-dump, single-link circuit. Keep all previously defined inhibits open. Missing current arbitration, interrupted freewheel paths, a welded dump, overvoltage of a shared feeder, hot dynamic error, terminal access and installed timing remain release blockers.

## Design boundary

The [#51 transients](../loss-timing/README.md), [#47 ripple](../ripple/README.md), [#45 winding limits](../magnetics/Station.md) and [#50 outer loop](../outer-loop/Interface.md) constrain the electrical proposal. Require at most 50.10 V in normal service, on-board rising trips at 50.25 ±0.11 V and recognition with 20 mV comparator overdrive by 50.81 V on HV_LOCAL. Bound delay **from that point** to actual falling winding current, including the driver veto, to 1 µs. The power terminal target is 52.40 V, reserving 0.10 V before the 52.50 V containment ceiling. Distinguish this interval from the much faster independent 180 ns phase-current limit.

Neither the 17 A aggregate test nor its two 13.70–14.20 A phase pickups permits intentional 30 A operation. The analysis also tests two independent 15 A winding initial conditions during a failed handoff, with a continued 31.5 V source. The old 5 µs scalar gate limit, common 3 Ω driver and unverified 35 W body cannot receive credit at this exposure. A positive result for one trajectory gives no assurance about layout parasitics, leakage, input disconnection or energy exhaustion on repeat exposure.
