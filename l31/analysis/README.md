# L3.1 offline power-stage screens

Run `python3 dynamics.py` with NumPy. No rated output, successful precharge or safe handling follows from a passing row.

## The bank changes with the inverter

The new physical comparison component is [Nichicon LLS, 85 °C](https://www.nichicon.co.jp/english/series_items/catalog_pdf/e-lls.pdf) LLS1K682MELB. PDF SHA256 `b42b5946a7e8f416008b0e3da33ba0141af31bf0c16a6ec1b464fa09b37ac30f`. See the outline and 80 V (1K) table. Each 6,800 µF can has a 30 × 50 mm body. Maximum sleeve diameter is 31.5 mm, length 52 mm, terminals 4.5 mm. FreeCAD reserves these body maxima and approximate mounting zones. The head has a 0.5 mm vertical sleeve gap and just 4.05 mm to the recessed wall at vent centers. The carrier edge is relieved near the rear latch. Prove supports, vent clearances, terminals, sealing and electrical spacing separately.

| Quantity | Compact | Upgrade |
|---|---:|---:|
| Installed bank cans | 6 | 6 + 14 |
| Nominal bank | 40.8 mF | 136 mF |
| Initial ±20% part tolerance alone | 32.64–48.96 mF | 108.8–163.2 mF |
| Proposed measured window | 32–50 mF | 120–160 mF |
| Sum of catalog leakage limits | 13.26 mA | 44.20 mA |

**The compact range is a proposed change to Rev D §16.** A09 remains blocking. Test the total effective capacitance including reachable nodes, aging and temperature. Enforce 180 mF maximum at startup. The upgrade may miss its range at delivery. A compact high corner leaves little capacity for distributed storage. Require positive ID, discharge and measurements before each new configuration. Keep all rosters inhibited.

[Precharge](Precharge.csv) screens 32 V and 22.22 Ω. The true drop must meet 78.01 mV with the worst positive 10 mV indication error and the 10 mV uncertainty guard. The indicated limit is 88.01 mV using 21.78 Ω. With constant drain I, drop is IR + (32 − IR) exp(−t/RC). Include 100 ms hold. At 180 mF and 1 mA the result is 25.50 s. Even 4 mA prevents completion. Infinity denotes failure. The 2.21 mA per-can limit applies after five minutes at rated voltage and 20 °C. Actual startup leakage at 32 V is unknown. Characterize total leakage, change parts or independently review a revised precharge circuit. Preserve the proof threshold.

[Residual charge](Residual.csv) assumes 51 V initially and a single ideal dump resistor. Measure every segment and rebound separately before release. A missing proof must keep access locked.

## Dynamic and thermal checks

[Ripple](Ripple.csv) uses an unbuffered 60 Hz sinusoidal load. Compare 2 mΩ against ESR estimated from loss tangent 0.20 at 120 Hz divided by angular frequency and minimum part-tolerance capacitance. The 8.127 and 2.438 mΩ estimates exclude wiring, aging and temperature. Equal ripple-current sharing is idealized. The 5.27 A per-can rating requires its specified conditions. A 48.48 V mean at 1,500 W can exceed brake onset. Verify the installed waveform against both brake thresholds or reduce output.

[Steps](Steps.csv) starts at 47.52 V. The source supplies 100 W until the specified delay, then instantly supplies the listed capacity. AC demand adds P/0.8 × (1 + cos(2π120t + φ)). Integrate capacitor energy analytically. Apply an estimated ESR drop on discharge using the 46 V current bound. Stop at the first return to starting energy. Test 48 initial phases at 25 µs spacing in time. Report worst voltage, latest return and a separate ideal 46 V recovery calculation using mean demand. [Refinement](Convergence.csv) doubles phase and time resolution for two reference cases at 2 mΩ. Closed-loop settling, nonlinear loads, inrush and stability remain open. The 450 W step is a hypothetical four-source test only.

[Rejection](Rejection.csv) screens the energy from 48.9 to 49.8 V. At 32 mF this is 1.421 J. A 2,944 W residual fills the window in **483 µs** before uncertainties. Require bank-specific limits on residual power and duration, including loss of the J406 path. The 0.75 Ω and 100 J values are assumptions. No protective timing has been established.

[Middle](Middle.csv) solves three coupled heat nodes. Each has roof conductance h × 0.02947 m² plus 1/R for other walls. Adjacent coupling and head coupling are 0.16 W/K. Add 1.5 W bias per module and 0.42 K/W from stage to body. At 200 W each, 88% efficiency and 15 K head rise the calculated middle case rises by 29.0 K with strong spreading, 54.2 K in still air and 97.6 K with obstruction. Effective paths are assumptions. No temperature rating follows.

[Trip](Trip.csv) models one through pole. The illustrative 85 °C limit loses 5 K reserve, 3 K error, 7 K gradient, 2 K post-trip rise and adiabatic heating over lag plus 0.1 s at an assumed 3 J/K. Replace these with the weakest signed material limit, actual heat paths, lag and fault energy before setting any trip. Review [inverter flow](../mechanical/interfaces/Air.csv) and [contact losses](../mechanical/interfaces/Pole_stress.csv) together. V37 and L05 remain open.
