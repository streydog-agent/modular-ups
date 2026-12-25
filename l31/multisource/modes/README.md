# Coupled source modes and impedance

**Keep the system inhibited.** At a fixed PWM response time, carrier phase disappears from the continuous-conduction average. Free-running and interleaved sources therefore share the same calculated low-frequency poles. Synchronization receives no stability credit. These results require sustained forward conduction at D504. Switching ripple, diode dropout, beats, asynchronous sampling, nonlinear protection and the battery-loss trajectory require separate checks.

## Results at 48 V

[Equilibria](Equilibria.csv) holds the AC demand constant. Slot 1 is nearest the head. Omission 0 means intact. An omitted source is proved isolated, its C502 is disconnected and its station still passes trunk current. Every case uses the stated **loaded** post voltages, so no prediction of pack state over time follows from comparing two equilibria.

| Roster, head first | AC W | A per battery | Sampled pole radius | Crossover Hz | PM | Upper GM |
|---|---:|---:|---:|---:|---:|---:|
| A · HML | 200 | 7.365 | 0.98036 | 13.61 | 70.77° | 19.87 dB |
| B · HHHML | 450 | 7.381 | 0.98027 | 12.99 | 69.56° | 20.44 dB |
| B · M isolated | 450 | 8.962 | 0.98039 | 13.18 | 69.54° | 20.32 dB |
| B · L isolated | 450 | 8.365 | 0.98044 | 13.23 | 69.63° | 20.27 dB |
| C · 12H then 2L | 1,500 | 7.193 | 0.97982 | 12.05 | 69.58° | 21.20 dB |
| C · any H isolated | 1,500 | 7.793 | ≤0.97987 | 12.09 | ≥69.54° | ≥21.17 dB |
| C · either L isolated | 1,500 | 7.481 | ≤0.97989 | 12.11 | ≥69.61° | ≥21.15 dB |

All three A omissions and all three B losses of H exceed 9 A and have no nominal equilibrium in this model. B without M leaves just 0.038 A for tracking, below the 0.10 A allowance. B without L fails the reserve screen. The entire 450 W case is hypothetical and lacks a limiter step. See [ordered capacity checks](../checks/Roster.csv). [Coupled](Coupled.csv) reports all 19 mathematical operating points, including B without M.

**A differential oscillation can hide in the total current.** In C, the branches at 13 and 14 swing 178.94° apart at 2,950 Hz with 0.982 amplitude ratio. Only 1.81% of the summed magnitudes appears at the head. This mode decays at 10,831/s with damping ratio 0.505. A neighboring mode at 2,949 Hz has the same branches moving together. Isolating one L removes the opposing pair. [Modes](Modes.csv) gives continuous poles with the supervisor held fixed from 500 Hz to 20 kHz, one row per conjugate pair. Cancellation is |Σj|/Σ|j| and effective participation is (Σ|j|²)²/Σ|j|⁴. Nearly repeated poles can exchange eigenvector shapes under small perturbations. Compare simultaneous branch and inductor current measurements.

## Sensitivities

* [Spread](Spread.csv) repeats physical slots in triples of 54.4/68/81.6 µH, 15/25/60 mΩ and 1.2/1/0.8 gain. The half-cycle PWM lag uses 90/100/110 kHz free or 100 kHz locked. Across 19 paired comparisons the change in minimum oscillatory damping ratio is below 0.00049. This tests clock-dependent delay only. A separate stress uses 54.4 µH, 15 mΩ, gain 1.2, a full 90 kHz cycle of lag plus 50 ns, a 20 kHz sense pole and 376 µF C501/C502 at 5/60 mΩ. Minimum damping falls to 0.388.
* [Timing](Timing.csv) varies transport, filtered post-voltage adaptation, notch and load dynamics. LP gives the inverter CPL a 200 Hz pole. LC adds a series 150 µH / 4 mΩ line for A/B or 200 µH / 16.5 mΩ for C feeding 4.7 mF with 5 mΩ ESR. Both trial filters are stable against a stiff sending voltage. All 271 tests with 20 Hz feedforward have radii below one. At 2 ms transport with 120 Hz feedforward, eight tests grow. In intact B with 2 mΩ bank ESR and both notches, the LC mode grows at **+5.13/s near 203 Hz**, versus −14.96/s at 20 Hz feedforward. The 3 ms cases represent an expired command.
* [Boundary](Boundary.csv) deliberately selects 3.8 mΩ between two calculated ESR thresholds. With 2 ms transport, notches and 120 Hz feedforward, B moves from −0.234/s intact to +0.155/s after L isolation, near 203 Hz in both cases. The zero-damping boundary moves from 3.72 to 3.85 mΩ. With 20 Hz feedforward both decay at about 20/s. This tuned counterexample shows why the assembled impedance matters. The assumed ESR and inverter response are unmeasured.

## Model and checks

The basis is [Rev D §§14, 16–17, 40, 49](../../../references/Battery_Module_Design_RevD.md), the prior [current-loop study](../../stability/control/README.md) and [path model](../../stability/switching/README.md). Each station has its own battery and harness, 470 µF C501 and C502 with 20 mΩ ESR each, 68 µH / 25 mΩ current plant and compensation states. Trial source impedance before C501 is R0 + Rh + sLh + Rp/(1+sτ).

| Pack | Loaded V | R0 / Rh / Rp mΩ | τ ms | Lh µH |
|---|---:|---|---:|---:|
| H | 24 | 10 / 15 / 5 | 10 | 0.5 |
| M | 18 | 30 / 20 / 10 | 20 | 2 |
| L | 12 | 60 / 25 / 15 | 30 | 5 |

Use P = 100 + Pac/0.8, q = 0.88 Vpost/48, I = P/(48 Σq), and mean delivery qI. Set Vleg to the DC tee voltage plus 1.75 V. Calibrate the residual input drop Vpost − (Rh + RL)I − q Vleg at each equilibrium and hold it constant for perturbations. For control effort u = −Vleg δq, local voltage vo and branch export j, the incremental equations include

```
L di/dt = vin − RL i − q vo + u
iout = q i − (I/Vleg) u
vo = (ESR502 + 1/(s C502)) (iout − j − d)
vo − 1 vbus = (Rpath + s Lpath) j
```

Each path matrix element includes the head (0.40 mΩ, 20 nH) and min(slot i, slot j) segments (0.35 mΩ, 20 nH each). Diagonals add 20 mΩ and 100 nH for D504 and branch wiring. The 3 kHz comparison uses 0.0024 times the impedance of 534 Ω in series with 5.10 µF, paralleled by 3.3 nF. Include 1 µs command filtering, 10 MHz sense and 4 MHz gm poles, and a second-order Padé approximation to 5.05 µs nominal delay.

Use a flat CPL baseline with the 100 W auxiliary term separate from sensed inverter current. Banks are 32/120 mF at 8.127/2.438 mΩ. Exponentiate the full plant for an exact 1 ms zero-order hold. One additional tick transports the common current command. Use Kp = 2π·12 times nominal C (40.8/136 mF), Ki = 2π·2.4 Kp, forward Euler integration and

```
δIcmd = [(P/48² − Kp) N vbus + integral + F N iline] / Σq
```

N is the DC-normalized digital 120 Hz notch with pole radius 0.94. F is a bilinear 20 Hz low pass. Post tracking optionally subtracts (0.88 I/48) F ΣδVpost in the numerator. The common command cut includes voltage multiplication and current feedforward. Signed gain changes in dB reach the unit circle in either direction. A fixed command leaves a slow positive CPL pole in this loss model. Only the complete sampled state matrix establishes the reported closed-loop poles.

[Impedance](Impedance.csv) and [Matrices](Matrices.csv) use local current draws d with Z = −δvo/δd. The sampled response uses tick-held draws and voltages immediately after each tick from 0.1–500 Hz. The continuous 100 Hz–20 kHz calculation holds commands fixed. With diagonal local closed-current-loop admittance Ys including C502 and external path matrix Zp including the shared head impedance, S = (Id + Zp Ys)⁻¹ and Z = S Zp. The minimum return-difference singular value over the nominal held grid is 0.9975. This finite-band diagnostic cannot certify stability. With Q = Id − 11ᵀ/n, the largest singular value of Q Z Q reaches 26.94 mΩ sampled and 30.89 mΩ held. Full matrix norms refer to simultaneous local perturbations, with different scaling from a single BUS48 driving-point impedance.

Run `OPENBLAS_NUM_THREADS=1 python3 -B modes.py` here with NumPy and SciPy. It replaces eight CSVs, checks frequency-domain matrices against state solves, verifies both gain boundaries against sampled eigenvalues, and checks power balance and stability assertions. All dynamics are small-signal around mean power. Verify actual parasitics, loop timing, individual impedances, periodic operation, saturation and load rejection independently.
