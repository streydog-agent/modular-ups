# Rev D numerical review

**Review outcome — Keep switching inhibited.** The calculations reproduce the reference examples and identify conditions requiring design changes or additional evidence. All V01–V38 hardware tests remain open. A positive number in a power table grants no permission to draw current.

## Three constraints to resolve early

1. **Precharge leakage matters.** For the §11 empty 200 mF bank at 32 V with 22 Ω, five time constants leave **215.6 mV** across the path. The 10 mV uncertainty allowance and 21.78 Ω minimum permit at most **88.01 mV indicated**. Even a 3 mA constant drain pushes the ideal crossing plus 100 ms hold past the 32 s timeout. Keep auxiliary and load inputs disconnected during this phase. Verify actual capacitance, leakage, bleeds, temperature, switch state and signed residual error before any bypass decision.
2. **Source order affects the useful power budget.** With 0.50 mΩ per segment and 0.40 mΩ at the head, the §40 reference order rises by **245.93 mV** at its initial upper currents. An equal fractional command reduction to 7.300 A per source brings the calculation just under 200 mV, leaving **1,343.32 W** of theoretical useful power. This value omits the uncertainty margin required for a real installation.
3. **The short-circuit cases require independent protection.** The illustrative, unprotected low-side discharge develops **437.6 mV** across 5 mΩ, above the LM5170-Q1 ±300 mV differential absolute maximum cited in §39. Hardware cutoff, signed pin protection and freewheel behavior remain open. The fixture omits the converter and therefore has no genuine Q_ISO_OK. Keep permission low pending issue 03 in the [review register](../verification/issues.csv).

## Reproducing the calculations

Run from the project root with Python 3.10 or later. The scripts use the standard library. The export replaces the generated analysis CSV files.

```sh
python3 -B analysis/test_model.py -v
python3 -B analysis/export.py
```

The 13 tests cover nominal values, invalid samples, threshold corners, leakage and timeout, step-size convergence of the RLC integration, source omission, signed current direction, missing bounds, current quantization and ordered-path limits. These tests verify the code against arithmetic expectations. They do not validate component models or safety functions.

## Instrumentation • §§06–11, 21–22

| Signal | Model input | Nominal prediction |
|---|---|---:|
| Contact pair | Two 9.98 kΩ legs and two 1 MΩ bias resistors | 0.990119 V/V |
| Differential pole | Effective differential resistance and 10 nF only | 805.3 Hz |
| Burnout challenge | 10 µA into 19.96 kΩ in parallel with 2 MΩ | 197.63 mV |
| Leakage mismatch | 1 nA through 9.98 kΩ | 9.98 µV |
| T_DIV | 10 kΩ bead, 9.98 kΩ series, 20 kΩ pull-up, 3.3 V | 1.649 V |
| Post amplifier | −32 V, 0 V, +32 V | 0.317, 1.650, 2.983 V |
| Input shunt amplifier | 1 mΩ, gain 100, 10 A | 1.250 V |
| Breaker timer | 68 nF at 85 µA to 1.2 V | 0.960 ms |
| Breaker timer with shunt | Same values plus ideal 100 kΩ parallel resistor | 1.035 ms |

The retained contact samples must bracket the challenge. The amplitude check in `model.proof` applies only to calibrated samples with prior register, edge and freshness checks. A 5 ms slot leaves **1.563 ms** after the nominal conversion, 50 µs wake-up and a 160-bit SPI allowance. Quantify oscillator spread, both isolated streams, firmware latency and analog settling before relying on this margin. A full 40 ms frame plus a 60 ms proof timeout would consume the entire 100 ms inhibition budget. Bound the last possible valid renewal and propagation delay in hardware.

The [thermistor sweep](thermistor.csv) uses the test resistances in §07. Open and short points are diagnostic stimuli. Include the actual harness and board protection resistance in calibration. Use the supplier curve for temperature. [Backup windows](backup_windows.csv) enumerate every combination of ±0.2% resistor variation, ±250 nA leakage and §21 thresholds. Results are at VS. Profile and primary start/run comparators still govern admission.

### Residual across K_MAIN

The [precharge sweep](precharge.csv) models a constant parallel drain. For source voltage V, resistance R, bank C and drain I, the residual is RI + (V − RI) exp(−t/RC). This model uses the §11 88.01 mV indicated threshold with zero realized measurement offset, while reserving the specified 10 mV error bound. The adverse +10 mV reading shifts the no-leakage time including hold to 26.57 s.

| Drain | Zero-offset crossing plus 100 ms hold | 32 s comparison |
|---:|---:|---|
| 0 mA | 26.04 s | 5.96 s left |
| 2 mA | 29.09 s | 2.91 s left |
| 3 mA | 32.13 s | Late |
| 4 mA | 65.99 s | Late |
| 5 mA | No finite crossing | Residual floor exceeds threshold |

The no-drain RC example dissipates 102.4 J in the resistor, starting at 46.55 W. Repeated stalls, the actual diode path and all reachable banks require separate models. Never infer contact closure or zero current from elapsed time.

## Converter fault screening • §§12–14, 19–20, 39

[Fault integrations](faults.csv) solve du/dt = −i/C and di/dt = (u − Ri)/L(i) to the first positive current peak. Fourth-order Runge–Kutta uses 50 ns steps and 25 mΩ series resistance. The zero-initial-current regressions repeat at 25 ns. The additional ±10 A trials are sensitivity points only. Direction is positive into the modeled discharge. A negative initial current can reverse before reaching the reported peak.

| Hypothetical unprotected loop at zero initial current | First peak | Time to peak |
|---|---:|---:|
| Upper short without D_GUARD, 39 V differential, 235 µF, 68 µH | 69.94 A | 195.70 µs |
| Same with differential L dropping to 13.6 µH above 27 A | 141.14 A | 124.55 µs |
| Lower short without Q_ISO cutoff, 31.5 V, 470 µF, 54.4 µH | 87.51 A | 245.50 µs |

The separate §20 guarded residual estimate at 100 nF and 53 V is 140.45 µJ and 2.27 A for an ideal 54.4 µH loop. A 1 µF LV_FAST reservoir at 31.5 V gives 4.27 A in the same idealized calculation. Neither value bounds a local path bypassing L501. The 5 µs cutoff target allows another 2.94 A at 32 V with 54.4 µH. Verify hot nonlinear magnetics, initial current, gate and clamp dynamics, dead bias, parasitics, signed pin stress and interruption energy in V11/V18 before any PWM. [Boost estimates](boost.csv) use 49.75 V, 68 µH and 100 kHz. Endpoint rows are stress calculations.

## Ordered source paths • §§23, 40, 46, 49

[Order summary](order_summary.csv) and [per-case vectors](dispatch.csv) cover 1, 3, 14 and 16 positions plus the four-position §46 illustration. All 91 positions of the two lower-voltage packs among 14 nodes are included, together with every single active-source omission. A dash is an isolated station with continuous through wiring. Position 1 is nearest the head. Omission 0 retains the full roster.

The model uses the loaded **H** interval 24.0–24.4 V and **L** interval 12.0–12.2 V, 10 A profile, 0.8 A other draws, 9 A command ceiling, ±0.10 A error, 5 W branch margin, 0.88 net lower efficiency and 1.00 upper efficiency. Each station must be independently eligible for those assumptions. Lower efficiency includes transport loss in the baseline, as in §40. For a tee-only lower efficiency call `evaluate(..., net_efficiency=False)` to deduct the calculated upper loss once.

The solver scales commands uniformly in integer mA under 64 A and 2,944 W at 46 V. It then repeats the search with a **200 mV** cap on total path rise. The nominal head loop is 0.40 mΩ. Each segment uses a common resistance. The loss sum includes both poles in each segment and the head once. Reserve is the greater of 45 W and 10% of the lower capacity. Subtract a further 100 W fixed cost, apply 80% efficiency and cap useful output at 1,500 W. The example omits uncertainty in segment resistance and has no thermal, transient or load-profile validation.

| Order from head | Loop per segment | Initial rise | Rescaled command | Useful ceiling | Worst single omission |
|---|---:|---:|---:|---:|---:|
| 12 H then 2 L | 0.35 mΩ | 179.68 mV | 9.000 A | 1,500 W | 1,500 W |
| 2 L then 12 H | 0.35 mΩ | 199.96 mV | 9.000 A | 1,500 W | 1,500 W |
| 12 H then 2 L | 0.50 mΩ | 245.93 mV | 7.300 A | 1,343 W | 1,258 W |
| 2 L then 12 H | 0.50 mΩ | 274.90 mV | 6.520 A | 1,189 W | 1,133 W |
| 16 H | 0.35 mΩ | 215.97 mV | 6.882 A | 1,500 W | 1,489 W |

These are steady endpoints. A spare-power claim also needs safe transition, decay, stale-command, uncertainty, voltage and transient checks. The uniform solution does not optimize individual source placement or command ratios. “Within 200 mV” applies exclusively to the mathematical example. No positive capacity is authorized without measured bounds.

**Mechanical implication.** At 64 A worst far loading across 16 positions, 646 A summed segment current and 0.40 mΩ head resistance leave just **0.270 mΩ per equal segment** before uncertainty. Replacing the entire provisional 156 mm pitch with two straight 25 mm² copper conductors at 17.2 nΩ·m gives 0.215 mΩ. This comparison substitutes wire for the entire pitch. Actual geometry includes contact bodies, bends, crimps and tee blocks. Measure the complete hot, aged loop. [Tail sensitivity](tail_sensitivity.csv) separately reproduces the 0.60 mΩ illustration with zero head resistance, including the 70 A protection boundary.

## Auxiliary, data and load limits

[Auxiliary screening](auxiliary.csv) places the normal supply at position zero and separately sweeps each possible starter location. Current is positive toward the head. Use 5 mΩ per loop as an illustrative assumption only, 11.8 V feed less 0.4 V dynamic allowance, and loads evaluated at 10.8 V. At 16 stations, the head-fed case assumes 44 W total and yields a minimum of 11.274 V. Starting at the tail with one transitioning node, 15 waiting and 12 W central gives 21.5 W plus 0.174 W line loss and minimum 11.283 V. Include measured tap drops, isolation, inrush and failures before any transfer.

The [numerical anchors](anchors.csv) also cover CAN FD payload throughput, output ripple, energy, bleed, codes and thermal estimates. Scheduled payload alone occupies 12.39% at 5 Mbit/s. Arbitration, framing, CRC, stuffing, retries and events still require a worst-case timing budget. The 120 mF ideal bank supplies 1,975 W for only 5.71 ms between 48 and 46 V. A 2,944 W residual fills the 48–50 V headroom in 3.99 ms. Recovery from 46 to 48 V at 180 mF and 220 W surplus takes 76.91 ms before additional delays. Validate crest factor, phase, ESR, headroom at remote tees and hard trip paths independently of communications.
