# Air passage and heat rejection

**HOLD · geometric and sensitivity checks only.** Keep each station’s low-Y face open to cool air and the rear fan blowing out towards +Y. Separate exhaust from adjacent intakes and the inverter. Remove every travel cover and the carrying case before use in any future approved test. The three deployed stations need independent air paths. The packed model has no operating mode.

## Where the air can pass

[Airflow](airflow.py) takes triangles from the saved [native assembly](Station.FCStd), checks their provenance and unions solid occupancy at cell centres. It keeps the stationary fan frame, hub and ribs, excludes rotating blades and restricts Y181.8…201.8 to the Ø21…37.9 annulus at X64 Z27. The only admissible inlet and exit are the rounded slots. The search domain is X2…124, Y0.5…203.5, Z1.5…56.5 mm. No credit for upper leakage, screw openings, gaps round the rotor frame or a path through the hub.

* [Flat areas and projections](Sight.csv) use 3.90 wide slots with 1.93 corner radii. The 16 front slots total 1,021.34 mm² and seven rear slots 841.86 mm². Sampling the cut faces at 0.25 pitch returns 1,014.31 and 844.25 mm². Uninterrupted rays through the intake to Y10 leave 939.44 mm² and to Y20 leave 872.19. At the exhaust, projection through the fan leaves 510.38 mm². Air can turn, so these projected areas only probe obstruction.
* [Connectivity](Ventilation.csv) requires face-adjacent 0.50 mm cells in a common component from front to rear. [Cross sections](SectionsAir.csv) include side branches and pockets of that component. Inside Y10…181.8, the minimum connected section falls from 4,836.5 mm² for the mechanical assembly to 4,599.5 with the cards, 4,505.0 with the loom, and 4,092.75 at Y124.75 after adding maximum component envelopes. The rear opening merits particular attention. Adding a one-cell keepaway on all sides of every air cell, including diagonals, still leaves a through component. This erosion probe cannot resolve thin obstructions, loose labels, cables that escape restraint or fan recirculation.
* A path can bypass a hot surface. Check individual flow round the four fin-mounted sensors, both coils, the upright spreader, C502, the P2 body, both FECs and all clamp lands in [Supports](Supports.md). The inlet probe belongs in fresh air away from radiated and conducted heat. Preserve the reserved pressure vent volume above C502.

## Pressure and temperature sensitivity

The [B1401 catalogue](Sources.csv) shows the 9GA0412P6G001 at 12 V, 100% PWM, 16,000 r/min and 2.76 W. **0.42 m³/min free delivery and 318 Pa shutoff are opposite endpoints.** Intermediate points in `CURVE` are manual readings of the example graph. A ±10 Pa vertical shift explores reading sensitivity. Neither this spread nor the graph captures unit, speed, voltage or temperature tolerances. The [wiring](../../electronics/Interconnect/Pins.csv) leaves PWM and tach isolated. Confirm the purchased fan’s open-input behaviour, startup and fault response independently. Even 0% commanded in the table gives a different 3,800 r/min, 0.10 m³/min and 17.9 Pa. No sensed rotor speed is assumed.

[Cooling](Cooling.csv) intersects that interpolated 100% curve with a trial pressure law. For Q in m³/min and each section A in mm², velocity is Q × 10⁶ / (60 A) m/s. Sum K ρ v² / 2 over the Y10 projection, minimum interior with envelopes and exhaust projection. Use ρ = 1.15 kg/m³ and the same illustrative K at each section. These coefficients deliberately vary. There is no measured resistance, leakage term or fan/guard interaction model. Restrict a half-open end by halving its projected area only.

The hottest [Power subtotal](../Power/Evidence/Heat.csv) is 21.097 W at B12 S03. Use the alternative 26.667 W boost-loss probe in its place. Add the [keyed auxiliary ledger](../../electronics/Control/Supply.csv) at 80% brick efficiency with all input counted as heat, including the fan. This gives 44.938 W at run or 49.693 W at run_trial. It stresses one station. Boundaries can overlap, and connectors, field wiring, the separate load and contact hot spots need their own loss accounts. The [Power demand review](../Power/Review.md) already flags B12 above carry and fuse values. **These are adverse arithmetic cases only.** Divide heat by ρ × 1,005 J/(kg K) × Q / 60 for a perfectly mixed bulk rise.

| Trial at unshifted curve | K each | Flow m³/min | Loss Pa | Run rise K | Higher rise K |
|---|---:|---:|---:|---:|---:|
| Clear, low resistance | 0.5 | 0.371 | 55 | 6.3 | 7.0 |
| Clear | 1.5 | 0.292 | 103 | 8.0 | 8.8 |
| Clear, high resistance | 4 | 0.199 | 127 | 11.8 | 13.0 |
| Intake half obstructed | 1.5 | 0.235 | 111 | 9.9 | 11.0 |
| Exhaust half obstructed | 1.5 | 0.188 | 140 | 12.4 | 13.8 |
| Both half obstructed | 1.5 | 0.178 | 151 | 13.1 | 14.5 |

With either end plugged or a stopped rotor, forced flow is set to zero. There is no calculated equilibrium temperature or allowable run time. The mixed rise omits gradients, junction-to-case resistance and contact quality. It cannot set a component limit, ambient rating or trip threshold.

## Required independent evidence

In a separately authorized, guarded programme, first characterize the actual fan, slot safety, lead restraint, pressure drop and leakage in all three dock positions using unpowered mockups and an independent air source. Reject intake of exhaust. Capture inlet and outlet traverses, rotor speed, pressure taps, local smoke or tuft patterns and sensor bias. Compare assembled results to both projections. Establish minimum credible air delivery over density, supply, mounting, contamination and production variation. Confirm every heat interface and temperature sensor against independent references before any dissipative trial.

Require an approved loss map and limits for windings, terminals, switches, pads, insulation, the capacitor and every junction. Use isolated surrogate heat and an independent shutdown for blocked, stopped, reversed, clamp-loss, hot-neighbour and failed-sensor trials. Include steady state, transients and post-stop heat soak. Document peak local temperature, delay, uncertainty and margin to each limit, including the time to remove energy and cool down. No credit for the proposed protection chain until validated. Leave operation and release on HOLD.
