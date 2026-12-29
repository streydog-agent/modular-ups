# Direct feed and conditional electrical checks

The [NTS-450 specification](https://www.meanwell.com/Upload/PDF/NTS-450/NTS-450-SPEC.PDF) lists 450 W continuous and 91% typical efficiency at a linear 450 W load and 50 V input. The goal is 120 V, 60 Hz, saving disabled. The [148GFCI default is 110 V](../../physical/Load/Inspection.md#manufacturer-obligations). Verify the proposed front DIP 1–4 setting ON ON OFF OFF, exact suffix and regulated-source compatibility on the received unit. The main rocker is at the DC end. Voltage, transient and thermal margins require measurement. **[HOLD](../../docs/Signoff.csv)** applies throughout.

## Command and loop currents

* On [Control](../Control/Netlist.csv), R2607 is 510 Ω ±1% per station. Only the keyed station closes K2601 and K2602. At 4.71 V, allowing 1.50 V LED drop and 0.30 V for both switches and the harness gives **5.65 mA**. At 5.29 V and minimum resistance a pair short draws **10.48 mA** and dissipates 55.4 mW in R2607. No second resistor belongs at the inverter. Check both source switches at actual drive and temperature, leakage from unpowered followers, and LED voltage versus current. The 1.50 V data point is at 50 mA and 25 °C.
* With the source inactive, measure residual LED drive against the [PhotoMOS](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/8522/semi_eng_ge1b_aqy41_e.pdf) return threshold. The listed 0.4 mA minimum at 25 °C does not cover the full assembly.
* S7 uses S03 master R90100 at 806 Ω and C4 end R9115 at 2.20 kΩ, each ±1%. At 3.3 V with no extra resistance the current is 1.098 mA. The [Control sweep](../Control/Interlock.csv) at 3.15–3.45 V and 0–100 Ω additional series resistance gives **1.00445–1.15930 mA** and 0.72793–0.74425 of the master rail at the sense tap. The D2F and D4NS 1 mA reference uses 5 V. This lower voltage, the ZBE102 contact and aggregate leakage require [qualification](../../verification/distributed/review/LoadEnable.md#switch-current-and-reference-clock). A local 2.20 kΩ substitute can pass the window with a missing chain. No authority to export follows from this test alone.

## Precharge without extra storage

P1 enters F2101 and goes directly to the inverter. The OEM input is present during station precharge even with RC shorted. No external DC capacitor, auxiliary converter or load contactor remains here. The listed OFF draw of at most 1 mA and 8 s setup give no bound on inrush, partial-voltage current or input capacitance during the ramp. Check those properties with the physical unit. Verify sustained operation on removal of one source only if the remaining batteries and converters can actually supply the load.

For the relay station use the [new charge model](../Interconnect/Charge.csv) and [pickup requirements](../Control/Sequence.md). The following two paragraphs and formula preserve the earlier C1 comparison only.

The historical [C1 slope circuit](https://github.com/streydog-agent/modular-ups/blob/b539b03/electronics/Power/timing.py) samples the rising bus around 114 ms after detected flow. Its nominal window is 2.027–13.884 V. The [C3 trial](https://github.com/streydog-agent/modular-ups/blob/b539b03/electronics/Interconnect/Pilot.csv) uses illustrative input capacitances. For a constant 2.85 mA total draw and a 26.8 V step, the ideal response is

~~~text
Vbus(t) = (26.8 − 0.00285 R) × (1 − exp(−t / (R C)))
~~~

At 114.03 ms, meeting the upper limit requires at least 18.38 mF at 8.49 Ω, 20.00 mF at 7.80 Ω or 21.06 mF at 7.41 Ω. A healthy small input capacitor can therefore cause a startup rejection. Recheck the separate 90 ms observation, timer spread, real K502 make and earliest closing residual. Measure first, then revise the startup criterion to fit real current and contact constraints. The old timer alone provides no reason to add bulk.

## DC current and fuse

[Input cases](Input.csv) compare two limits of a unity-power-factor model. Average current is 450 / (efficiency × input voltage). With perfectly smooth DC the RMS current equals that average. Full transfer of sinusoidal AC power gives a 120 Hz current of the form Iavg × (1 − cos(2ωt)), RMS √1.5 × Iavg, peak 2 × Iavg. At 48 V and 91% this gives 10.30 A average and 12.62 A RMS. At 45 V and 85% it gives 11.76 A average and 14.41 A RMS. These are sensitivity cases. Switching, reactive or pulsed loads and startup can exceed them.

**F2101 and its holder remain electrically unselected.** The [fit inventory](../../physical/Load/BOM.csv) uses Littelfuse 0314020.MXP with a SCHURTER 0031.1631 holder and 0031.1613 cap as dimensional gauges. For the [314/324 20 A comparison](https://www.farnell.com/datasheets/4601088.pdf), illustrative factors of 0.75 and 0.90 give 13.50 A. This misses the 45 V, 85% case by 0.91 A. Measured RMS, pulse energy, temperature, conductor and connector limits, maximum DC voltage, prospective fault current, upstream selectivity and interrupt rating must all support the eventual selection. Increasing the fuse rating alone leaves the clearing duty unresolved.

The three [10 AWG pieces](../../physical/Load/ControlStock.csv) total 962.3439 mm of fitted copper. At the [nominal 20 °C resistance](../../physical/Load/Wiring.md#wire-only-loss-screen) of 3.631 mΩ they dissipate about 0.754 W at 14.41 A RMS. This excludes contacts, F2101, joints and the upstream stations. Include these losses and the hot-wire correction when budgeting the source. No additional storage or output rating follows from the calculation.

Low alarm is 44 ±1 V, low stop 40 ±1 V and restart 50 ±1 V. A 48 V bus may never reach automatic restart after a trip. Check startup, ripple at the actual inverter terminals, load removal, source dropout, source impedance, thermal rise and restart behavior before choosing any added capacitance. Do not infer a required storage value from alarm voltage alone.

## Factory output

[Outlet cases](Outlet.csv) use total real watts divided by aggregate power factor and factory voltage to obtain RMS current. The 116.4, 120 and 123.6 V comparison points represent a ±3% sensitivity. Both receptacles draw on the same output.

| Load at 120 V | Apparent power | RMS current | Interpretation |
|---|---:|---:|---|
| 450 W on one, or 225 W on each, unity PF | 450 VA | 3.75 A | Zero continuous nameplate margin. Delivery unproved. |
| 225 W on each, aggregate PF 0.8 | 562.5 VA | 4.6875 A | Same real load, 25% more current. Require measured peaks and thermal evidence. |
| 450 W on each, unity PF | 900 VA | 7.50 A | Exceeds continuous nameplate by 450 W. Reject as a sustained load. |

The [earlier cord and breaker loss case](https://github.com/streydog-agent/modular-ups/blob/7abdb79/electronics/Inverter/Outlet.csv) belongs to the removed output assembly. There is no downstream kit conductor to include. Measure delivered power at the factory face with the exact unit, waveform, source and cooling. Any site wiring and protection introduce separate losses. The [installation requirement](../../docs/User-Manual.md#before-installation) applies to both sockets.
