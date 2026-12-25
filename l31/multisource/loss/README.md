# Single-source loss at maximum case load

**L3.1 latches off on loss.** Freeze increases, remove permissions independently, verify isolation and decay, and require a new cold evaluation and deliberate reset. No live removal, automatic transfer or restart is authorized. The simulation assumes a lost battery contribution drops instantaneously to zero with its housing, through poles and bank intact. An open main pole, a separated bank or an uncontained fault needs a different circuit model. See [supervision](../../controls/README.md), [dispatch](../../dispatch/README.md) and Rev D §§17, 23, 38, 40–42 and 49.

## How fast must the trip act?

[Shutdown](Shutdown.csv) and its [finer replay](FineShutdown.csv) estimate opposite orders of events at the head. Actual timing, arc extinction, residual energy and hardware response remain unknown. These are **first crossings with no intervention**, with no design allowance. Stay clear of them including all detection, opening and decay times. A 3 ms command timeout alone is already longer than two of the modeled droop intervals.

| Case, AC load | All drive lost, full load to 46 V | H lost, remaining power held, full load to 46 V | L lost, all load rejected, remaining power held to 48.9 V | Same rejection to 49.8 V |
|---|---:|---:|---:|---:|
| A · HML, 200 W | 5.27 ms | 12.19 ms | 3.65 ms | 8.88 ms |
| B · HHHML, 450 W stress | 2.02 ms | 9.44 ms | 0.85 ms | 3.28 ms |
| C · 12H then 2L, 1,500 W | 2.73 ms | 38.92 ms | 1.15 ms | 3.96 ms |

The first two columns use a 47.52 V reference. The last two use 48 V, remove even the fixed load and hold survivors at their instantaneous delivered power. L loss leaves most power flowing. At 48.48 V the initial peaks in B and C already exceed the 48.9 V brake target at **48.968 and 48.916 V**. A reaches the brake within 0.93 ms of the same rejection. The 49.8 V head screen reserves 200 mV for remote rise. The 51 V trip column extrapolates past earlier limits for sensitivity only. For constant positive surplus P, integrate from the terminal voltage immediately after rejection to the threshold with `Δt = C [(V²−V₀²)/(2P) + ESR ln(V/V₀)]`. The held case grants no credit for the departing source and excludes energy still stored in converters. Size independent protection against verified maximum residual power as well.

## What if survivors could take over?

[Capacity](Capacity.csv) screens mean power first. At 9 A per source with −0.10 A error, delivered capacity is 0.88 × sum of surviving loaded volts × 8.9 A. The raw AC reduction covers the mean deficit alone. The post-loss step also deducts the greater of 45 W and 10% reserve, then 100 W fixed cost, applies 80% and rounds down to a Rev D setting. The chain, protection and thermal checks remain separate. **450 W has no limiter setting.**

| Lost | A post-loss step | B post-loss step | C post-loss step |
|---|---:|---:|---:|
| H | 0 W | 300 W | 1,500 W |
| M | 100 W | 300 W | — |
| L | 100 W | 300 W | 1,500 W |

* In the [fine sweep](Fine.csv), even with immediate proof at the next sample and nominal tracking, A first reaches 46 V in 16.17, 27.90 and 103.44 ms after H, M and L losses at the low reference. B loses H and reaches 46 V in 28.15 ms. Those four deficits persist even at +0.10 A tracking. A 9 A plateau signals lost regulation.
* B losing M can supply 665.28 W at nominal tracking against 662.5 W mean demand. At −0.10 A it can supply only 657.888 W. Even a 200 ms run can miss eventual failure. Losing L leaves 704.88 W on the lower bound, insufficient with reserve. Reducing to 300 W also needs coordination. In the slow case at 48 V, immediate reduction after L loss can overshoot 48.9 V while the filtered feedforward and delayed commands catch up.
* C has reserve. Its low-reference minima after H and L losses are 47.009 and 47.040 V with immediate proof and base controls. Under the slow case with 25 ms extra freeze, H loss gives 46.305 V and a cycle mean near 47.43 V at 100 ms. With the reference centered at 48 V, the same case gives 46.796 V minimum and recovers the cycle mean band by 44 ms. This calculation alone cannot justify transfer.

## Reproduce and read the tables

Run `OPENBLAS_NUM_THREADS=1 python3 -B loss.py` with NumPy. [Initial](Initial.csv) uses the last 25 ms of 500 ms closed-loop run-up. The minimum banks are 32/32/120 mF with 8.127/8.127/2.438 mΩ ESR estimates. The mean at a 47.52 V reference is already about 0.5–1.1 mV below the strict lower limit, so these rows measure edge sensitivity. Load is `100 + AC/0.8 × (1 + cos(2π120t + phase))` watts. Head voltage solves `V² − Vc V − ESR (Psrc − Pload) = 0` on the high branch. Integrate C with midpoint current and exact average of each first-order actuator over each substep. Identical units within each voltage class share one state by symmetry. PWM phase has no term here, so both carrier strategies have the same low-frequency results. Position effects, switching, input impedances, local thresholds, battery sag and brake dynamics require separate checks.

[Transfer](Transfer.csv) repeats the [sampled PI study](../../stability/control/README.md) with scheduled gains, 120 Hz notch, 20 Hz filtered load-current feedforward, 1 ms hold and 25 ms tracking antiwindup. Allocate equal battery amps using a trial 92% nominal command map and loaded H/M/L at 24/18/12 V. Apply 64 A and 2,944 W bounds, individual 9 A ceiling, upward slew and downward mA quantization before transport. Actual delivery uses 88% net. The base has 3 kHz actuators, 1 ms transport and zero tracking bias. The slow stress uses 2.4/3/3.6 kHz, 2 ms, −0.10 A and 0.5 A per update upward. The plus stress uses 3.6/3/2.4 kHz, 1 ms and +0.10 A. Base and plus permit a full-range step. These are trial values.

The transfer comparison assumes fresh commands throughout. Pending commands remain in flight. From the first post-loss sample freeze increases for 0/3/10/25 additional ms until assumed proof. Then permit reallocation and either continue AC or step instantly to the calculated setting while retaining fixed load. The latter is an artificial change in demand, never a live limiter instruction. Actual load shedding would interrupt service.

Each of 504 rows covers 24 loss angles and five offsets into the 1 ms hold including both sides of the sample. Zero degrees means peak demand. The 200 ms sweep uses 41.67 µs steps. First 46 V samples end individual trials. A blank crossing means none observed. A blank minimum or mean means at least one trial ended before that metric was accepted. Critical angle and offset identify the earliest 46 V crossing or deepest dip. Peak and saturation columns are separate extrema. Recovery uses trailing one-cycle means every ms from 9 to 200 ms. Last entry is the first such sample after which every trial stays in 47.52–48.48 V through the end, blank if unresolved. Disregard extrapolations after brake or protection would act.

[Trace](Trace.csv) samples five H-loss examples every 1/6 ms at peak demand just after sampling. H/M/L watts are class totals. Doubling phase and time resolution on selected cases changed first 46 V transfer samples by at most 0.063 ms and surviving minima by less than 5 mV. All-drive-off crossings changed by at most 0.021 ms. These finite grids give estimates without a continuous worst-case guarantee.
