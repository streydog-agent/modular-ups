# BUS48 interaction and 120 Hz ripple

**Keep L3.1 inhibited.** The proposed PI gains clear a simple constant-power load screen. Inverter dynamics and command limits can change the conclusion. The 450 W row is a four-source stress case outside the limiter settings. The other cases represent possible steady settings only. No operating point is released.

Run `python3 -B port.py` with NumPy in this directory to regenerate all five CSV files and run the numerical checks. The assumptions follow [Rev D §§14, 16–17, 23, 40–41](../../../references/Battery_Module_Design_RevD.md), [bank options](../../analysis/README.md) and [roster floors](../../dispatch/Omissions.csv).

## Middlebrook screen

At 48 V with minimum effective C, estimated bank ESR, 1 ms transport, 5 kHz inner pole and 200 Hz constant-power load (CPL) pole, the aggregate port gives the following results. Frozen feedforward (FF) keeps the nominal command and removes its incremental current term.

| AC and roster | DC draw | DC incremental input resistance | Max ratio, FF frozen | Max ratio, 20 Hz FF | Frequency of latter | Min distance to −1, 20 Hz FF |
|---|---:|---:|---:|---:|---:|---:|
| 300 W, 3H | 475 W | −4.85 Ω | 0.0684 | 0.0400 | 17.1 Hz | 0.960 |
| 450 W stress, 4H | 662.5 W | −3.48 Ω | 0.0954 | 0.0556 | 17.1 Hz | 0.944 |
| 1,500 W, 12H + 2L | 1,975 W | −1.17 Ω | 0.0852 | 0.0464 | 15.8 Hz | 0.954 |

[Ports](Ports.csv) compares the plant models, gain and filtering choices. [Traces](Traces.csv) contains complex impedances in Ω and dimensionless minor-loop ratios. The [864 combinations](Corners.csv) use 46 V (stress) and 48.48 V, both C endpoints, two ESR estimates, 1–3 ms transport, frozen/20/120 Hz FF and 20/200/2,000 Hz or flat CPL. The maximum ratio is **0.1087 (−19.28 dB) at 7.56 Hz** for 450 W, 46 V, 32 mF, 2 mΩ, 3 ms, frozen FF and flat CPL. The 3 ms cases test a boundary where stale commands must already be denied. At 5% of both PI gains with frozen FF, all three reference loads instead produce a growing mode with two right-half-plane (RHP) poles. Impedance separation in dB differs from controller gain margin.

### Port definition and return ratio

Take positive incremental load current i leaving BUS48 and voltage perturbation v. Keep load-current sensing active for the injected port current. The default cut groups all `P = Pac/0.8 + 100 W` into the measured load. To bracket the separate S05 path, `separate_100W` moves all fixed draw to an untracked source-side CPL with `Ga = 100/V²` and uses only the inverter conversion term at R_LOAD. Otherwise Ga is zero. Actual idle allocation and metering need verification.

```
G = P / V²                             Yb = s C / (1 + s C Rbank)
D = exp(−s td) (1−exp(−s T))/(s T) / (1+s/ωinner)     T = 1 ms
K = Kp + Ki/s                          F = N/(1+s/ωFF) or 0
δPcmd/V = F i + (G−K) N v              δIsrc = D δPcmd/V − G v
A = Yb + G(1−D N) + D N K − Ga         Zs = −v/i = (1−D F)/A
Yin = −(G−Ga)/(1+s/ωinv)               M = Zs Yin = Zs/Zin
```

The aggregate proportional gain is 2π × 12 × nominal C, in A/V. Integral gain is 2π × 2.4 × Kp in A/(V·s). The 40.8 and 136 mF banks use (3.076, 46.389) and (10.254, 154.629) respectively. Angular frequencies are 2π times Hz. Zero CPL frequency in the files denotes a flat negative admittance. N is unity except for an illustrative continuous notch `(s²+ω₀²)/(s²+sω₀/3+ω₀²)` with ω₀ = 2π × 120. It filters both voltage paths and the current FF. The separate sampled study uses its own digital implementation.

A fixed battery-current command with fixed pack voltage and efficiency delivers approximately fixed power. Its incremental bus current is −G v. With §17 measured-voltage multiplication, that slope cancels at low frequency through D. Omitting the multiplier leaves G in A instead of G(1−D N). An ideal commanded bus current removes the term altogether. With PI and FF disabled, matching constant powers leave a neutral energy balance, while constant bus current into a CPL produces negative damping. The comparison rows retain active PI.

The usual sufficient screen requires individually stable partitions and `max |M| < 1`. For a stronger check the script counts clockwise windings of `A/(Yb+K)` and `1+M`. The reference Yb+K has stable zeros by its positive second-order coefficients. Its integrator cancels the pole at the origin in the normalized ratio. Adding standalone load RHP poles and the second winding to the source count gives the coupled RHP count. A positive-frequency grid spans 10 µHz to 100 kHz with conjugate symmetry for the mathematical contour. Frequencies beyond the 500 Hz sampling Nyquist limit only close the averaged model. ZOH and transport are continuous frequency responses, with no sampling images, quantization, sensor lag, controller clipping or switching dynamics. Counts apply to this model only.

### Why measured inverter impedance matters

[Filters](Filters.csv) adds an illustrative series R + sL feeding a capacitor with 5 mΩ ESR in parallel with a 200 Hz CPL. Use `Yin = Ylocal/(1+(R+sL)Ylocal)`. The conversion budget includes lead loss, so the local CPL slope uses `I0/(V−I0 R)`, where I0 = Pac/(0.8 V). The 100 W overhead is separate. The study checks the standalone filter poles, repeats the resonance scan at 0.010 and 0.005 Hz spacing and solves for the nearby complex zero of Zs + Zin.

| Hypothetical filter at 48 V | Transport | FF pole | Peak ratio | Coupled mode, real part | Frequency |
|---|---:|---:|---:|---:|---:|
| 300 W, 150 µH, 4 mΩ, 4.7 mF | 2 ms | 20 Hz | 4.50 | −15.75 /s | 201.8 Hz |
| Same | 2 ms | 120 Hz | 6.06 | **+9.30 /s** | 204.5 Hz |
| 1,500 W, 200 µH, 16.5 mΩ, 4.7 mF | 1 ms | 20 Hz | 15.02 | −13.98 /s | 160.9 Hz |
| Same | 3 ms | 120 Hz | 16.03 | **+1.12 /s** | 161.4 Hz |

The compact bank here is 32 mF / 2 mΩ and the upgrade is 120 mF / 2.438 mΩ. Both partitions alone are stable in these four examples. A ratio above unity can coexist with either sign of damping. Positive real parts indicate growth. These are sensitivity cases without supplier filter data. Obtain complex input impedance and loaded transfer measurements for the actual inverter, docks, bank paths, harnesses and each roster before relying on the result. Confirm any damping provision under aging, temperature and operating-mode changes.

## Periodic current and voltage

[Ripple](Ripple.csv) applies an unbuffered 120 Hz load-current phasor `id = Pac/(0.8 V)` in parallel with the simple aggregate Yin. Then `v = −Zs id/(1+M)`, `i = id + Yin v`, and bank RMS is `|Yb v|/√2`. The passive comparison uses `2 id/|Yb|`. Equal sharing and the 120 Hz loss tangent estimates of 8.127 or 2.438 mΩ exclude wiring, heating, aging and higher harmonics. The script checks current balance for every row.

At **48.48 V mean**, minimum capacitance, estimated ESR and 1 ms transport, the unclipped calculations give the following values.

| AC | Vpp, FF frozen | Vpp, 20 Hz FF | Crest, 20 Hz FF | Peak power requested vs floor, 20 Hz FF | Crest with 120 Hz notch |
|---|---:|---:|---:|---:|---:|
| 300 W | 0.720 | 0.819 | 48.889 V | 593 / 564 W | 48.805 V |
| 450 W | 1.074 | 1.223 | 49.091 V | 837 / 752 W | 48.967 V |
| 1,500 W | 0.950 | 1.081 | 49.021 V | 2,527 / 2,444 W | 48.916 V |

The 20 Hz FF improves low-frequency impedance separation but its delayed 120 Hz response raises ripple. Each requested peak exceeds the guaranteed delivery floor. Actual clipping depends on available power and dispatch. The 16H roster has the same lumped impedances at 1,500 W with a lower 2,291.77 W floor. Check the separate sampled and limited response before drawing conclusions about crests. At 47.52 V the corresponding 20 Hz FF estimates are 0.835, 1.247 and 1.103 Vpp with 6.99, 10.44 and 34.44 A RMS total bank current. At 1,500 W this corresponds to 1.72 A RMS per can and 2.89 W of bank ESR loss at 120 Hz alone.

The upper mean leaves only 0.42 V to brake pickup, tighter than half of the 1.2 Vpp limit. Even ideal rejection at exactly 120 Hz leaves the minimum 450 W stress and 1,500 W banks crossing both 48.9 and 48.4 V. Evaluate measured line drift, actual buffering, protection tolerances, saturation, tap rise and rejection together. Keep the brake independent. The linear phasor model predicts impending threshold crossings and cannot simulate repetitive brake action.
