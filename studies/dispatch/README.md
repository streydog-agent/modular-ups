# #52 · Mixed-source current and demand screen

**HOLD.** [allocate.py](allocate.py) combines the existing [C11 current model](../../engineering/controls/current.c), [U531 observer](../pack-supervisor/) and [receiver](../../engineering/controls/receive.c). All measurements, powers and profile IDs are fixtures. Run `python3 -B studies/controls-integration/check.py --check`. Every physical request remains zero. The earlier [fixed-current study](../../l32/dispatch/) is unchanged.

## Calculation

* Codes H, M, L, X and Y represent 24, 18, 12, 28 and 31.5 V loaded lower bounds. Use recovery of 1/60 above those values, limited to 31.5 V. The Y case assumes no further recovery. Unknown or excessive recovery excludes the source. Reordering moves the entire identity. Every vacant index in [Mixed.csv](Mixed.csv) is a **cold, isolated** removal. A live loss trips all before any fresh calculation.
* Per source take the tightest independently proven battery, sag, BMS, wiring, qualified board, thermal and converter limits. Apply separate post, boost and branch mean, RMS and peak waveform bounds. Obtain the integer word and arrest estimate against the lower system, battery and optional user limits. Require arrest at or below the post cap and current below early pickup. User zero requires verified isolation. Connected zero still reserves tracking in the wrapper.
* Limit a boost command to both the C result and 1 mA below early pickup less 800 mA auxiliary and 100 mA tracking. Deduct the auxiliaries once at the post. Hold earlier command, tracking, recovery voltage, high efficiency and low branch-voltage reservations until [verified decay](../controls-integration/). A narrower new cap can invalidate the older command even when the new command is smaller.
* Solve the maximum common integer mA ceiling by bisection, clipping each path independently. The fixture uses upper conversion 1.00, lower 0.88, branch floor 46 V. Sum upper power toward the head, round each contribution up and compute current from that floor. Each traversed tee and head contributes 200 µΩ per pole, including intervening vacancies. Accumulate both-pole rise and I²R loss using cumulative upper currents. Require ≤200 mV rise including 10 mV guard, ≤64 A and ≤2,944 W. Apply a provisional additional 54.4 A ceiling rounded down from the [Supervisor minimum sensitivity](../controller-architecture/Thresholds.csv). No trip tolerance or thermal margin is thereby established.
* Lower power uses the new command less tracking, floored at zero, the lower post voltage and lower conversion factor. Subtract upper wiring loss once. Reserve the larger of 45 W and 10% of the remainder, subtract another 103 W fixed and apply 0.80 inverter efficiency. Limit useful output to 1,500 W. Only an explicit step with both that headroom and independent measured lower delivery may pass the hypothetical test.
* Require matching installed inverter and echo, readback younger than 3 ms, valid W, VA and line-current observations at the 120 V fixture, thermal and transient ratings, all taps 46–50 V and mean 47.780–48.020 V. Reject more measured W than requested, impossible VA, inadequate delivered power or an unknown setting. A real inverter needs a qualified independent codec and calibrated waveform measurements. No governor, dynamic stability or pickup capability follows from this screen.

## Results

[Steps.csv](Steps.csv) covers 946 trials over 86 cold rosters. Zero removes demand. The 450 W compact rating is absent from the setting table and is rejected at every index. A blank legacy cell means no exact historical order and vacancy match at 0.4 mΩ, 10 mV guard and 0.88 efficiency. The vector column is boost-path mA, excluding auxiliaries. All proposed vectors pass the inhibited C receiver. They still depend on the extra vetoes.

| Fixture without vacancies | Rise including guard | Useful ceiling | Hypothetical step | Legacy step |
|---|---:|---:|---:|---:|
| H M L | 22.747 mV | 239.307 W | 200 W | 200 W |
| L M H | 24.786 mV | 239.289 W | 200 W | — |
| H X Y | 29.469 mV | 371.051 W | 300 W | — |
| Y X H | 29.177 mV | 371.055 W | 300 W | — |
| 12 H then 2 L | 184.917 mV | 1,432.602 W | 1,380 W | 1,500 W |

The 14 and 16 station cases are stress calculations. Both fail the [clock sweep](../clock-validation/). The compact numerical cases also need a validated operating window and bench evidence.

[Reject.csv](Reject.csv) contains 17 rejected proposals. Three expose gaps in the standalone receiver. A 6 A thermal reduction conflicts with a retained 6.981 A arrest bound. A 600 µΩ return with 200 µΩ positive path produces 323.604 mV rise. A 40 A head cannot accept the otherwise plausible vector. The combined observer rejects all three. [State traces](../controls-integration/Transitions.csv) add command age, conflicting unloaded demand, old reservations, inverter and physical loss tests. Verify actual path resistance, loaded recovery, heating, sag, ripple, slew, recovery decay, waveform limits and meter uncertainty per serialized installation before considering any setting.

## Cross-check against retained auxiliary supplies

[Auxiliary.csv](Auxiliary.csv) replaces the earlier allowance for sensitivity. Read the [trunk](../safety-rails/Trunk.csv) at 80% efficiency, worst active corner for that count. Since it includes the clock, use the greater of the earlier 103 W or 40 W residual plus trunk. Independently apply the greater of 800 mA or the worst [battery-local draw](../safety-rails/Battery.csv) over all tested inputs at each fan multiplier. Include CSV rounding inside each bound. Recompute the word and C vector. A 3× fan case needs 1,359 mA instead of 800 mA. The H M L useful estimate falls to 228.178 W with nominal fan and 206.938 W at 3×. The compact 76.911 W trunk corner exceeds the 60 W allocation. **All 15 rows veto demand** because independent rail targets fail. Any arithmetic credit is conditional on a repeat after rail redesign and validation. Cold stores, startup and fan fault containment remain separate vetoes.
