# Boost switching ripple at the load ceiling

**Hold power admission.** A smooth 48 V reading can hide a branch peak over 5 A. At 300 W, one plausible layout leaves just **9.7 mV** to nominal brake pickup at the high mean without an effective ceramic bypass. A faster edge consumes that margin. At 1,500 W the baseline linear model predicts OR-diode cutoff for some phase combinations. The results below are sensitivities to unmeasured parts and geometry.

## Where the current flows

[Rev D](../../../references/Battery_Module_Design_RevD.md) §§12–17, 19, 40–41 and 49, the [population](../../electrical/population.csv) and [intended nets](../../electrical/intended_nets.csv) place C501 on BOOST_IN before Q_ISO and C502 at HV_LOCAL **between D503 and D504**. Both 470 µF parts and 68 µH L501 remain on hold. R502 measures current after D504. There is no intentional LEG_H reservoir. Each module has one active phase.

For the [dispatch examples](../../dispatch/README.md) use equal mean inductor current I = (100 W + AC W / 0.80) / (0.88 ΣVpost). H and L use loaded 24 and 12 V. This balances the mean load continuously, before command rounding. **450 W from three H requires 10.456 A each**, beyond the 9 A command cap. Four H with the compact bank is a hypothetical stress case. No 450 W limiter step exists.

The table uses 48 V, 90 kHz and 54.4 µH. H and L rows give the farthest member of each group. C501 assumes smooth battery current. C502 assumes smooth branch export. The network below relaxes the second assumption.

| AC W | Sources | I each, A | L501 A p-p / peak A | C501 / C502 A RMS | C502 charge / ESR mV p-p |
|---:|---|---:|---:|---:|---:|
| 300 | 3 H | 7.497 | 2.50 / 8.75 | 0.72 / 3.75 | 43.7 / 175 |
| 450 | 4 H | 7.842 | 2.50 / 9.09 | 0.72 / 3.92 | 45.7 / 182 |
| 1,500 | first 12 H | 7.193 | 2.51 / 8.45 | 0.72 / 3.60 | 41.9 / 169 |
| 1,500 | last 2 L | 7.193 | 1.75 / 8.07 | 0.50 / 2.99 | 29.2 / 161 |

[Legs](Legs.csv) includes 100 kHz / 68 µH and separate 46 and 50 V stress points with H/L at 24.4/12.2 V and I = 9.00 + 0.10 A. These extremes intentionally include zero bus margin and assume the 0.10 A tracking error applies to the mean. Check its bandwidth and the battery profile independently. Across those points L501 reaches 10.40 A peak. Without input filtering the post could see **11.20 A** including 0.8 A other draw. With perfectly smooth export C502 reaches 4.57 A RMS, about 0.42 W at an assumed 20 mΩ. Verify C501 sharing against measured battery, lead and input-filter impedance. The 88% net assumption cannot replace the unity upper efficiency in the §40 protection budget.

### Pulse calculation

* [Magnetics](Magnetics.csv) reproduces the §12 lossless check with duty D = 1 − LV_IN / 49.75 and ΔI = LV_IN D / (L f). The maximum at 90 kHz and 54.4 µH is 2.540 A p-p.
* For the load study, assign aggregate loss to an effective input voltage q Vleg. Set delivery fraction q = 0.88 Vpost / Vbus, Vleg = Vtee + 1.00 V path allowance to HV_LOCAL + 0.75 V for D503 and Vtee from the §49 DC ladder. This preserves volt-seconds and q I Vbus = 0.88 Vpost I. The inferred duty 1 − q depends on where losses occur. ΔI = q (1 − q) Vleg / (L f).
* D503 passes a linear ramp from I + ΔI/2 to I − ΔI/2 during q of each cycle, then zero. C502 RMS² = q (1 − q) I² + q ΔI²/12. Charge ripple is q I (1 − q)/(f C) since the ramp stays above q I. C501 RMS = ΔI/√12 and charge ripple = ΔI/(8 f C). ESR terms use the current swing through each capacitor and are separate from charge ripple.
* [Pulses](Pulses.csv) integrates the overlapping ramps analytically. At 300 / 450 / 1,500 W the raw sum before local storage peaks at **26.25 / 36.38 / 117.50 A**. AC RMS with delivery edges aligned is 11.26 / 15.69 / 47.54 A. Independent, uniformly distributed phases give 6.50 / 7.84 / 13.18 A RMS. The latter gives no guaranteed cancellation with free-running clocks.

## Propagation to the head

[Network](Network.csv) uses the same 90 kHz corner here. All parasitics are trial values. The reference omits unquantified ceramic bypasses and uses 20 mΩ and 10 nH series with each C502, 20 mΩ and 100 nH for each conducting D504 branch including R502, then 20 nH per paired segment and head with the §49 example 0.35 and 0.40 mΩ respectively. The six head cans share 32 mF. In the upgrade each of twenty cans has 6 mF with fourteen behind a 2 mΩ / 100 nH pod path. Each can has assumed HF ESR 12 mΩ and ESL 15 nH, with 2 nH common bank inductance. The inverter draws no switching-frequency current here.

| AC W at 48 V | Layout | Branch min / max A | Head AC A RMS independent / aligned | BUS48 mV p-p | Peak HV_LOCAL V |
|---:|---|---:|---:|---:|---:|
| 300 | reference | 1.53 / 5.01 | 0.76 / 1.29 | 141 | 50.70 |
| 300 | ceramic bypass | 1.54 / 5.01 | 0.77 / 1.32 | 23 | 49.34 |
| 300 | 40 ns edge | 1.53 / 5.01 | 0.76 / 1.29 | 355 | 53.15 |
| 450 | reference | 1.42 / 5.43 | 0.75 / 1.43 | 156 | 50.79 |
| 1,500 | reference, invalid across phases | −0.25 / 5.54 | 0.61 / 1.36 | 147 | 50.79 |
| 1,500 | buffer trial | 0.56 / 4.51 | 0.32 / 0.70 | 15 | 49.32 |

The 300 W aligned case alone reaches only 4.19 A at a branch. Relative phase can increase this to 5.01 A at position 2. Compare actual R502 filtering and comparator delay with the 5 A / 240 W limits. The ceramic bypass cuts the 300 W voltage spikes but leaves the peak branch current near 5.01 A. The fast case exceeds the 52.5 V local target. A predicted nonpositive branch minimum flags an invalid continuous D504 assumption. Discard all-phase predictions on these rows pending a nonlinear diode model. Station 13 triggers this at 1,500 W. Negative values do not describe real reverse conduction.

* A triangular smoothing kernel of full width 100 ns multiplies harmonic k by sinc²(k f × 50 ns), using normalized sinc. This is a trial commutation edge. The fast case uses 40 ns. The high_Z case changes C502 to 376 µF / 60 mΩ / 20 nH. The short_path case quarters branch, segment and head inductance. The bypass trial puts one effective 4.7 µF / 3 mΩ / 1 nH ceramic across C502 per §12. The buffer trial adds a second identical 470 µF path in parallel with both. C502 results are per bulk path. The additional 6.65 mF nominal across fourteen stations requires new precharge, layout, leakage, stability and fault-energy checks. No BOM change is proposed for release.
* For each harmonic, solve (Zlocal + Zpath) Ibranch = Zlocal Ipulse. Path entry i,j includes Zbank + Zhead + min(i,j) Zsegment and the diagonal adds Zbranch. Superpose each source contribution separately. RMS bounds sum individual RMS values. Peak envelopes sum individual extrema, so extrema for different quantities may occur at different phases. Power bounds multiply separate maxima. [Refinement](Refinement.csv) doubles 4,096 samples per cycle to 8,192 for reference, fast, bypass and buffer cases. BUS48 p-p shifted by up to 1.05%. Numerical agreement does not establish a physical HF bandwidth. The model compares phase combinations at the same frequency. Clock drift, nonlinear mixing and line resonances need separate validation.

[Combined](Combined.csv) overlays switching extrema on the [existing sinusoidal 120 Hz screen](../../analysis/Ripple.csv) at fixed mean, ignoring modulation and interaction. With its higher ESR estimates at 48 V the reference yields 0.801 V p-p at 300 W and 1.146 V p-p at 450 W. The 40 ns case at 450 W reaches **1.382 V p-p**, above 1.2 V. At 48.48 V mean the compact 300 W peak goes from 48.890 V to 49.016 V with the faster edge. The ceramic bypass gives 48.821 V at 300 W and 48.985 V at 450 W. Even the buffered 1,500 W example reaches 48.927 V, above the nominal 48.9 V brake pickup. Confirm actual inverter emission, parallel ceramic impedances, propagation, commutation, component tolerances, protection bandwidth and worst beat phases before drawing any operating limit.

Run `python3 -B switching.py` with NumPy from this directory to replace the six CSVs. Checks include DC power, direct first-harmonic quadrature, overlapping pulse integrals, network voltage balance, bank current sharing and aligned extrema inside the phase envelope. Keep the relative path to the previous ripple study.
