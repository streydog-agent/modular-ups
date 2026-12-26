# L501 independent review · one boost phase per source

**Keep 68 µH as the R1 comparison. It is a plausible starting value, with too little margin to certify 240 W at 24 V.** There is no universal 68 µH minimum. A **45 µH guaranteed hot** assembly is worth studying for smaller delivered powers or stronger packs with a retuned and requalified design. A nominal 47 µH part that falls to 37.6 µH fails the adverse R1 loop screen. An 82 µH part that reaches 98.4 µH fails the intact local cutoff energy allocation. Improving the current sensing and local energy paths matters more than rounding up the inductance.

**HOLD** · Independent numerical review of [Rev D](../../references/Battery_Module_Design_RevD.md), [Source R1](../../consolidation/source-integration/README.md) and [CP-L501 C01](../../manufacturing/custom-parts/Winding.md) at `b1c11a68646fb4e460deef021219561a4e2184af`. No physical tests, fitted settings, BOM changes, approval, purchasing, construction, connection, programming or power. Keep JP602, R535, R546, R8405 and R8408 open. The [Q01 shunt](../shunt-selection/README.md) and [R2 storage](../power-remedy/README.md) are separate alternatives. The results carry neither into R1.

## Why the answer changes with measurement location

The table holds the **battery posts at a loaded 24 V**, branch delivery at 240 W DC into a 48 V tap, R1 nominal carrier at 100 kHz and clean joint assumptions. The buck path is disabled. Each module has its own inductor. The effective value is 80% of nominal to compare equal fractional loss of inductance. Alternative parts have no guarantee of that retention. To separate the effect of L, all use the C01 resistance, AC winding model and core allowance. Larger and smaller windings will have different losses. [Loaded.csv](Loaded.csv) also gives nominal-L, worn-contact, BOOST_IN, other input voltages and load probes.

| Nominal → effective µH | Mean A | Ripple A p-p | Peak A | RMS A | U501 room A | U8211 room A, wide / tight | Winding W |
|---|---:|---:|---:|---:|---:|---:|---:|
| 22 → 17.6 | 11.567 | 6.995 | 15.064 | 11.741 | −2.459 | −5.919 / −3.464 | 8.39 |
| 33 → 26.4 | 11.517 | 4.664 | 13.849 | 11.595 | −1.244 | −3.705 / −1.704 | 7.55 |
| 47 → 37.6 | 11.495 | 3.274 | 13.132 | 11.534 | −0.528 | −2.393 / −0.663 | 7.21 |
| 56 → 44.8 | 11.489 | 2.748 | 12.863 | 11.516 | −0.258 | −1.898 / −0.271 | 7.11 |
| 68 → 54.4 | 11.483 | 2.263 | 12.615 | 11.502 | −0.010 | −1.442 / +0.090 | 7.04 |
| 82 → 65.6 | 11.479 | 1.877 | 12.418 | 11.492 | +0.187 | −1.079 / +0.378 | 6.99 |

At 54.4 µH, the same demand with **24 V measured at BOOST_IN** gives 11.254 A mean and 12.388 A peak. With 24 V measured at the posts, the model drops to 23.548 V at BOOST_IN and 23.421 V at LV_FAST. The 11.483 A winding mean plus 0.347 A battery-local auxiliary draw is 11.830 A at the posts. Worn joints reduce BOOST_IN to 23.048 V and raise the winding mean and peak to 11.859 and 12.995 A. Voltages are simulated, never measured here.

The clean 12.615 A estimate exceeds an extrapolated early U501 threshold by 10 mA. Allocating the unresolved losses at the input instead of the high side changes the result to 12.594 A. The sign of that margin is unreliable. At 28 and 31.5 V clean loaded posts the same goal gives peaks of 10.834 and 9.629 A. At 12 and 18 V even **lossless** delivery requires at least 20 and 13.33 A average. No choice of L can make the present 11.665 A nominal command range deliver 240 W at those voltages. The large calculated low-voltage currents in the tables are evidence of infeasibility outside the component envelope. The 10 and 32 V endpoints are stress cases. The earlier 10.4–31.5 V investigation window also needs pack sag, recovery, start and temperature evidence.

## Origin and independent calculation

[Rev D §12](../../references/Battery_Module_Design_RevD.md) specifies a **starting** 68 µH, ≥54.4 µH hot and biased, a 12 A thermal target and a separate 27 A fault target. It uses HV_LOCAL = 49 V plus 0.75 V guard drop. It does not derive a fixed ripple percentage. At 24 V and 100 kHz the specified leg gives 1.827 A p-p at 68 µH. The worst continuous-conduction ripple at 90 kHz and 54.4 µH is 49.75/(4Lf) = 2.540 A p-p, consistent with Rev D. The original fixed 10 A and 5 A assumptions are retired in [P02](../requirements/Matrix.csv).

[Power R1](../../consolidation/source-integration/Power/Power.kicad_sch) and [Control R1](../../consolidation/source-integration/Control/Control.kicad_sch) route BOOST_IN → Q561/Q562 → LV_FAST → R501 → L501 → SW1. U501 is LM5170-Q1 in analog boost with DIR, ISETD and EN2 low. In the charging interval Q502 pulls SW1 toward PGND. In discharge the current flows through Q503 or its body diode, then D503 into HV_LOCAL. D504 connects onward to the branch. The guard and OR drops are separate. This is one current-controlled synchronous boost, with neither parallel channel sharing nor reverse charging. Clock interleaving changes aggregate pulsation only.

Let A be positive winding voltage in the charging interval and B the magnitude of negative winding voltage in discharge. For two constant levels in continuous conduction (CCM), volt-second balance gives

    D = B/(A+B)         q = 1−D
    ΔI = A D/(Lf) = B q/(Lf) = (A+B)Dq/(Lf)
    Ipk = I + ΔI/2      Irms² = I² + ΔI²/12

Use differential L over the actual excursion. For a bounded, current-dependent L use the minimum differential L for the rise bound and verify the waveform. The largest Dq is ¼. In the ideal 24→48 case D = ½. At 54.4 µH the ripple is 2.206 A. With a 49.75 V leg it is 2.283 A. [Scenario.csv](Scenario.csv) separates these leg assumptions from a required mean P/(ηV) using the latter leg and 80/88/94% delivery sensitivities. [Bounds.csv](Bounds.csv) also includes 48 V and 53.25 V. These are independent stress inputs. They cannot simultaneously determine duty and efficiency without specifying the loss paths.

The [earlier winding study](../winding/README.md) uses q = ηVpost/48 = 0.44 and a 52.5 V switching span. At 240 W, 88% and 24 V this reproduces 11.364 A mean and 12.553 A peak. Its q is the **export current ratio**. PWM off-time equals that ratio only with no auxiliary diversion or net losses of charge between winding and export. The independent 49.75 V leg calculation gives 12.505 A peak at equal mean. Their small difference is already comparable to the earlier 52 mA headroom.

### Effective minima under explicit assumptions

For peak threshold T, define K = AD/(2f) and require L > K/(T−I). If T ≤ I no finite value suffices. A slope penalty C/L gives L > (K+C)/(T₀−I). For an RMS ceiling J, require L ≥ K/√[3(J²−I²)]. These bounds leave zero allowance at equality. [Threshold.csv](Threshold.csv) re-solves the complete loss balance as L changes. The following numbers are **effective µH** at 100 kHz. The first two rows use the 88% current estimate. The others use modeled losses.

| Input reference and delivered power | U501 only | U501 + 0.100 A allowance | U8211 wide | U8211 tight |
|---|---:|---:|---:|---:|
| 24→48 V ideal leg, 240 W | 48.34 | 52.57 | 144.74 | 47.46 |
| 24→49.75 V leg, 240 W | 50.04 | 54.42 | 147.45 | 48.59 |
| 24 V BOOST_IN, 240 W | 45.82 | 49.41 | 127.23 | 45.79 |
| 24 V clean posts, 226.47 W | 35.14 | 37.20 | 87.09 | 37.88 |
| 24 V clean posts, 240 W | 54.87 | 60.12 | 170.08 | 51.63 |
| 24 V worn posts, 240 W | 82.01 | 94.32 | 382.59 | 65.67 |

The 0.100 A column illustrates tracking uncertainty. It is no assigned margin. The clean-post U501-only result scales to **68.6 µH nominal** at 80% retention. Moving losses to the input gives 53.87 µH effective. For a bounded 53.25 V two-state span at 99.497 kHz, maximum Dq and 11.364 A, the same U501-only bound is 53.90 µH. That span is a sensitivity, since a 52.5 V local bus can have additional guard, body-diode and transient voltage. The wide U8211 result exceeds even the local energy ceiling. Correct the pickup uncertainty before attempting to meet it by increasing L.

TI's [SNVSAQ6D](https://www.ti.com/lit/ds/symlink/lm5170-q1.pdf) §9.2.1.2.3 recommends ripple below 80% of channel full-load DC current in its example. Applied at 11.364 A with the 49.75 V leg this alone needs only 13.66 µH effective. A chosen 20% would require 54.66 µH. Neither substitutes for peak, loop, energy and thermal checks. [Mode.csv](Mode.csv) solves discontinuous conduction (DCM) with ideal diode emulation. CCM ends at I = ΔI/2, 1.142 A for 54.4 µH or 3.529 A for 17.6 µH at 24 V and 49.75 V. Below that boundary scale D and q by √(I/Iboundary), peak by the same factor relative to the boundary peak, and leave the remaining time idle. Verify actual zero crossing, skipped cycles, bias supply and reverse current.

## Electrical and loss model

The [script](check.py) reads no previous numerical result into the new solutions. [R1 paths](../../consolidation/source-integration/Paths.csv), the [loss basis](../thermal-design/README.md), [device references](../../l32/thermal/Sources.csv) and [auxiliary distribution](../safety-rails/README.md) define comparison inputs.

* Upstream resistances before BAT_RAW are 22.82/54.82 mΩ clean/worn and 15.85/23.85 mΩ onward to BOOST_IN. Solve the local tap at BAT_RAW for 5.16 W fan and coil demand at 80% plus 75 mA idle. Include this draw only upstream. The gate converter is on retained power. The BOOST_IN-only probe omits upstream losses and battery auxiliaries.
* From BOOST_IN the common model includes Q_ISO 10.12, R501 5.065, Control copper 2.430, 1.0 additional path allowance and C01 winding 23.396 mΩ. The mutually exclusive low and high copper paths are 2.824 and 2.200 mΩ. Each CSD19536KCS uses a hot 6.4 mΩ trial. Each STPS30100ST uses the supplier conduction-loss proxy 0.475 V + 6 mΩ·I. Use 78.06/168.06 mΩ beyond D504. These are assumptions, including contact, leakage and temperature effects.
* For export j = P/48, HV_LOCAL = 48 + 0.475 + j(Rout+0.006). Calculate A and B with mean I and the applicable conduction drops. For two 172.8 ns dead bands, q = [A−2f·tdead·(1.1−0.0064I)]/(A+B). At clean 24 V posts and 240 W, HV_LOCAL = 48.895 V. The low, high and dead SW1 path voltages referred to the common return are 0.106, 49.538 and 50.564 V including copper. D = 0.53625, q = 0.46375, export ratio j/I = 0.43542. Rise and fall magnitudes are 0.422 and 0.487 A/µs, with slightly faster decay in dead time. Q502 blocks the high swing. With Q502 on, D503 can support the reverse voltage while LEG_H floats. Q503 stress depends on that floating node, parasitics and recovery. A steady 48 V label cannot establish peak VDS or diode reverse voltage.
* Solve qI = j + Pextra/HV_LOCAL. The alternative places Pextra/I in series ahead of the leg and solves qI = j. Both conserve power. Pextra includes AC resistance terms, 3.8 W core allowance, 2 × 1.4 W diode leakage stress, 0.638 W capacitor and damping allowance, 1.2 A branch AC through output resistances, and 52.5f × [Ipk·30 ns + 2·335 nC + 548 nC] switching stress. The charge values are datasheet test points, potentially pessimistic at actual load. The two loss placements are sensitivities, with no claim that they bound the real switching waveform. The winding and shunt columns are subsets of the loss total. The capacitor spectrum below is a separate sensitivity. At 24 V clean posts the 11.483 A result is near [the earlier 11.479 A](../thermal-design/Goal.csv) despite the new duty solution. Input ripple, snubbers, measured impedance, contact heating and switching overlap still need evidence.

## Protection, clock and feedback

[TI SNVSAQ6D §§7.5, 8.3.7, 8.3.14, 9.1](../../references/sources.csv) and [R1 values](../../consolidation/source-integration/Index.csv) distinguish three current measures.

1. U618 at 1.18 gain gives 4 × 2.5 × 1.18 / [1 + 109(1/10000 + 1/170000)] = 11.665 A nominal reach. The 109 Ω includes a 9 Ω switch assumption. Gain and tracking can move this. R501 derated to 0.700 W at 100 °C ambient and 5.065 mΩ gives 11.756 A RMS, conditional on the derating assumption. This single 1 W site fails the 2 W part requirement. The 12 A winding target likewise needs proof.
2. U501 IPK, R518 = 68.1 kΩ, gives 14.982 A nominal via Eq. 13. Scaling the 40 kΩ test point instead gives 16.344 A nominal. Applying 38.5–62.25 mV/V, 24.375–25.625 µA, ±0.1% R518 and ±1.3% R501 gives 12.605–22.034 A. That is **extrapolated cycle clipping**, with no guaranteed blanking or response bound credited. The 50 ns COMP delay belongs to PWM. Even 250 ns of hypothetical extra delay at 32/54.4 A/µs adds 0.147 A. The [aged shunt sensitivity](../shunt-selection/Pickup.csv) at ±2.75% moves early IPK to 12.427 A. A 5 nH sensor with the 2.098 Ω, 100 nF C521 path leaves a long-ramp equivalent error of (1−0.2098) µs × slope, 0.465 A at 32/54.4. Check both signs, transient clamps and zero crossing. No clamp credit for D512/513 under a broken lead.
3. U8211 via U8210 and separate force taps uses 3.3 V ±5%, 11/10 kΩ ±0.35%, ±10 mV comparator error, 20 V/V ±0.1% and ±0.15 mV input error. Recalculate ±Ltap·32/L at **every** L. Wide uses 0–10 nH and 0–1 mΩ. Tight uses 0–5 nH and 0–0.5 mΩ. At 54.4 µH, wide gives 11.173–18.119 A and tight starts at 12.705 A. These are error probes as in [Trip.csv](../../consolidation/aux/Trip.csv). The 32/L positive ramp is a fault sensitivity. Local normal rise is reported separately. Fast falling edges, ringing, delay and correlated errors still require checks. The tight force path is unproved.

[Clock.csv](Clock.csv) separates the 10 MHz head divided by 100 from the 100 MHz station XO. [Fixed slots](../../l32/clock/phase.v) accept 995–1005 sampled ticks. At ±53 ppm that corresponds to 99.497–100.508 kHz, with 25 ticks high. This is a digital acceptance sensitivity. A 10.04 µs [observer limit](../clock-validation/README.md) gives 99.602 kHz. Actual carrier and jitter require measurement. R516 = 40.2 kΩ ±0.1% scales free running to 89.46–109.56 kHz and common ±20% lock range to 87.65–107.36 kHz. Keep the **100 kHz synchronized design**. The 90 and 110 kHz sweeps and 67.5 kHz dip (67.10 kHz scaled) give no operating fallback. Disable both channels for clock changes, verify settling, veto loss and contain run-on. At 100 kHz a conservative 250 ns off-time plus dead time leaves Dmax ≈0.958. Verify bootstrap recharge and both actual gates.

[Loop.csv](Loop.csv) independently evaluates the [stiff-port current loop](../../consolidation/boost/README.md). Use R525/C513 = 95.3 µs, R528/C516 = 536 Ω/4.7 µF and C517 = 3.3 nF. Nominal 68 µH gives 2.985 kHz and 82.52°. The stressed case uses 80% L, 15 mΩ, gain ×1.2, half C516, one cycle delay plus 50 ns, 20 kHz extra pole and 0 nH/120 nF sense. At 100 kHz the 22/33/47/56/68/82 µH nominal cases yield phase margins 8/30/45/52/58/62° and gain margins 1.1/4.6/7.7/9.2/10.9/12.5 dB against Rev D 50°/8 dB. This average-current controller uses HV feedforward ramp slope. Peak-current-mode rules alone cannot establish sampled stability. The ideal resistive boost duty-to-output right-half-plane zero Rload·q²/(2πL) is 5.62 kHz at 24 V, 240 W and 68 µH, falling to 1.40 kHz at 12 V. It concerns the output plant. Verify the inner loop and [sampled outer loop](../outer-loop/README.md), constant-power load, DCM and cable dynamics together.

Holding Lf constant would require 121.4 kHz at 56 µH or 144.7 kHz at 47 µH, beyond the common lock interval. At the latter, the charge-loss term alone rises from 6.39 to 9.25 W and stressed phase margin falls to 38.5°. Fault slope still increases. A frequency change requires new clock, ramp, compensation, gate, thermal and EMC work.

## Fault energy and local capacitors

[Fault.csv](Fault.csv) distinguishes the **27 A fault characterization target** from normal current. For a shorted Q502, apply 32 V through a 5 µs pickup-to-isolation interval, then transfer the energy of 1 µF trapped beyond Q561/562. With µH, µs and µF,

    Imax = √[(Ilate + 32t/L)² + Cx·32²/L]

At a fixed 20 A latest target, 27 A requires ≥25.604 µH. Recalculating the wide pickup with slope yields 30.67/26.20/23.49/22.46/21.50/20.73 A for the six hot minima in table order. The smallest also exceeds the 20 A late target. Moving 470 µF beyond cutoff gives 96.39 A even at 54.4 µH. Verify isolation, D501 freewheel, D503 blocking, D502 clamp and separate [open-guard failures](../boost-stage/README.md). An intact guard with 100 nF residual gives 2.27 A zero-initial reverse LC at 53 V and 54.4 µH. The local switch discharge loop can bypass L501.

For a lost sink with dump unavailable, [R1 cutoff](../../consolidation/source-integration/README.md) assumes 27 A, a **different 2 µs** interval, intact 557.6 µF bulk and 0.650 V aggregate edge allowance.

    Vmax = √[(50.5899908 + 27t/C)² + (L·27² + 1·32²)/C] + 0.650

This permits ≤89.821 µH for 52.5 V. At 81.6 µH the winding stores 29.743 mJ, the result is 52.396 V at 2 µs and 52.539 V at 5 µs. Opening R580 disconnects C502. With 13.21 µF nominal ceramics and zero delay or trapped charge, 81.6 µH already gives 84.04 V before edge allowance. Even 26.4 µH fails. A qualified independent dump and [split-path containment](../../reviews/architecture/README.md) remain necessary. The normal nuisance pickup conflict at 48 V also persists.

[Capacitor.csv](Capacitor.csv) uses the 49.75 V, 88% current fixture. If all triangular ripple enters the input capacitor, Iac = ΔI/√12 and ΔVpp = ΔI/(8fC). R1 has only **C551 marked 2.2 µF**, with no C501. At 24 V and 54.4 µH this gives 0.659 A and 1.30 Vpp versus 6 mV with the historical 470 µF. At 17.6 µH it becomes 4.01 Vpp. Source impedance, bias, ESR and resonance can dominate.

With constant downstream draw equal to mean guard current, output ripple RMS is √[DqI² + qΔI²/12]. It changes only from 5.70 to 5.85 A over the same reduction. Integrating the falling pulse into 400 Fourier harmonics and dividing by branch admittances gives R580 loss of 0.436/0.518 W for 20/40 nH at 54.4 µH, versus 0.45 W derated at 125 °C. The split uses 656 µF with 18.396 mΩ total, six equal ceramics totaling 4.7 µF at 3 mΩ and 1 nH, and 10 nF at 20 mΩ and 2 nH. Circulating currents can exceed the applied AC. This simplified isolated AC calculation omits finite edge shape, line ripple, D504 blocking and coupling. Retain the [full R1 results](../../consolidation/source-integration/Ripple.csv).

## Can C01 achieve 68 µH?

[Core.csv](Core.csv) reconstructs the 22-turn centreline from straight lengths and tangent arcs. Its 2,130.190 mm length and 2.381 mm² rounded strip give 15.43 mΩ bare at 20 °C and 20.28 mΩ at 100 °C. The 17.80/23.40 mΩ terminal targets leave about 2.37/3.12 mΩ for tabs, joints and tolerances. Bend strain, insulation, assembly and thermal clearance remain unproved.

* Required AL = 68,000/22² = 140.50 nH/turn². Using [TDK B66335 N87](../../l32/thermal/Sources.csv), Ae = 354 mm² and AL₀ = 6,400 nH, the ideal equivalent gap is µ₀Ae(1/AL−1/AL₀) = 3.097 mm. Five 0.690 mm gaps need effective gap area ×1.114. No fringing gives 61.18 µH, ×1.1124 gives 67.90 and ×1.25 gives 76.09. The central estimate is plausible. The catalogue 2 mm gap at AL 292 does not validate a split gap or extrapolation below the 180 nH saturation-fit floor.
* C01 separately calls for 64.6–71.4 µH small signal and 54.4–81.6 µH differential under bias, history and temperature through 27 A. A low initial 64.6 must retain 84.2% to stay above 54.4. At constant 81.6 µH and 27 A, LI/(22·351 mm²) = 285 mT. The 320 mT catalogue point at 100 °C, 10 kHz and 250 A/m cannot guarantee the slope. Measure linkage, residual flux, local saturation and returned energy ∫i dλ.
* At 100 °C and 100 kHz copper skin depth is 0.240 mm. A two-layer foil estimate gives fundamental Rac/Rdc ≈15.1. Summing 100 harmonics yields 0.153 W AC at the 24 V clean 240 W point and 1.461 W for the reduced 17.6 µH proxy. Add DC copper and the 3.8 W allocation from an **ungapped** 100 mT test. Neither core loss under bias nor gap heating is qualified. Check against the [C01 inspection plan](../../manufacturing/custom-parts/Inspection.csv), including 8 W total, 100 °C hot spot, retained support and measured calorimetry.

## Three independent sources and one 450 W inverter

The [dispatch trial](../dispatch/allocate.py) uses 116.9115 W fixed, including 76.911 W [retained trunk](../safety-rails/Trunk.csv), 0.0005 W rounding and 40 W residual. It includes the clock once. The earlier 103 W trial and the 119.911 W replacement retaining all 43 W of earlier overhead are separate sensitivities. Local fan and coil draw is counted at the battery only. At 80% inversion, 450 W needs 679.412 W DC before trunk wiring loss. A 10% reserve on available DC raises the arithmetic requirement to 754.902 W. Equal contributions would average 226.47 W running or 251.63 W capability, versus 221.83/246.48 W under 103 W. The inverter's 91% typical at 50 V is a separate sensitivity. There is no validated 450 W command.

[Intercept.csv](Intercept.csv) solves the first crossing among nominal command, U501, U8211, shunt and winding RMS estimates. [Application.csv](Application.csv) adds these **partial** intercepts without forcing equal sharing. It subtracts 0.4 mΩ per cumulative two-pole seam plus head. At 68 µH with wide pickup the 24/18/12 V case gives 210/153/96 W and 459 W net. The 24/28/31.5 V case gives 210/248/284 W and 742 W net, still 13 W short with reserve. Battery characterization, calibration, branch crest and RMS, cooling, retained rails, recovery, OVP and step limits can veto every row. No 240 W clip or invented pack ceiling is used. The [coupled study](../coupled-validation/README.md) checks additional constraints under different voltages and assumptions.

[Phases.csv](Phases.csv) adds raw guard pulses before local filtering. Three identical 24 V, 8 A examples at 54.4 µH have 4.024 A AC each, whether aligned or staggered. Aggregate AC falls from 12.07 to 3.99 A at 0/333/667 ticks. Leaving a slot vacant gives about 4.63 A. No cancellation credit applies to a local winding. Loss deficits are instantaneous comparisons before wiring. **Any live loss requires independent all-stop and lockout**, with no redistribution, renumbering or ride-through. Cold reassessment retains fixed slots. A 1,500 W goal at 80% conversion needs at least 1,875 W before head loads and reserve. Expansion requires separate source, clock, trunk, inverter and protection qualification.

## Reproduce offline

From the repository root run `python3 -B studies/inductance-recheck/check.py --check`. In a standalone copy run `python3 -B check.py --standalone --check` inside this folder. Standalone skips only source comparisons against R1, the phase core and C01 axis. Remove `--check` to regenerate this folder's 13 CSV files. Tested with CPython 3.12.14 standard library. The script checks 3,810 rows, power and volt-second balances, DCM continuity assumptions, integrated triangular and pulse moments, negative controls, cutoff failures, source identities and recovery of earlier comparison values. It neither runs a switched transient simulator nor supplies qualification data.
