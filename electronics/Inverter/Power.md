# Direct feed and conditional electrical checks

The [NTS-450 specification](https://www.meanwell.com/Upload/PDF/NTS-450/NTS-450-SPEC.PDF) lists 450 W continuous and 91% typical efficiency at a linear 450 W load and 50 V input. Use the 148GFCI candidate at 120 V, 60 Hz, saving disabled, DIP 1–4 ON ON OFF OFF. Confirm the exact variant, switch interpretation and regulated-source compatibility. Voltage, transient and thermal margins require measurement.

## Command and loop currents

* On [Control](../Control/Netlist.csv), R2607 is 510 Ω ±1% per station. Only the keyed station closes K2601 and K2602. At 4.71 V, allowing 1.50 V LED drop and 0.30 V for both switches and the harness gives **5.65 mA**. At 5.29 V and minimum resistance a pair short draws **10.48 mA** and dissipates 55.4 mW in R2607. No second resistor belongs at the inverter. Check both source switches at actual drive and temperature, leakage from unpowered followers, and LED voltage versus current. The 1.50 V data point is at 50 mA and 25 °C.
* With the source inactive, measure residual LED drive against the [PhotoMOS](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/8522/semi_eng_ge1b_aqy41_e.pdf) return threshold. The listed 0.4 mA minimum at 25 °C does not cover the full assembly.
* S7 uses master R90100 and end R9115, both 2.20 kΩ ±1%. A 4.71–5.29 V source with 0–100 Ω total series resistance gives **1.037–1.214 mA**. Nominal END_SENSE is half the master rail at zero extra resistance. The [master comparator check](../Control/screens.py) checks the 45–55% window. See the [contact evidence](../../verification/distributed/review/LoadEnable.md#switch-current-and-reference-clock). Qualify the low-level contacts and summation of leakage. A plausible resistor value alone gives no authority to export battery power.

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

**F2101 and its holder are unselected.** A [20 A Littelfuse 324](https://www.farnell.com/datasheets/4601088.pdf) at illustrative application and temperature factors of 0.75 and 0.90 gives 13.50 A. It misses the adverse case by 0.91 A. Select against measured RMS, pulse energy, enclosure temperature, actual wire and connector limits, maximum DC voltage, available fault current, upstream selectivity and interrupt rating. Upsizing without checking clearing duty would leave that decision unresolved.

Low alarm is 44 ±1 V, low stop 40 ±1 V and restart 50 ±1 V. A 48 V bus may never reach automatic restart after a trip. Check startup, ripple at the actual inverter terminals, load removal, source dropout, source impedance, thermal rise and restart behavior before choosing any added capacitance. Do not infer a required storage value from alarm voltage alone.

## Protected outlet

[Outlet cases](Outlet.csv) approximate the breaker as 4 W at 6 A, equivalent to 111 mΩ, plus 0–60 mΩ for both cord conductors and ends. At unity power factor, 116.4 V and 30 mΩ added cord resistance, 450 W at the appliance yields **447.89 W at the outlet**. A 450 W outlet would require 452.13 W from the appliance in this case. No sustained overload credit is assumed. Verify the delivered target with the actual branch, load waveform, cooling and appliance.
