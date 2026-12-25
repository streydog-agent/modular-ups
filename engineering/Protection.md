# Protection and heat review at 10 A

**Keep issues #5, #6, #7 and #12 open.** The routed cards expose several additional failure modes. Keep fabrication, connection, powered tests, precharge and live removal inhibited. No hardware was tested. These calculations leave the 10 A average total per battery, 9 A boost command limit and all lower profile limits intact. The branch must separately meet 6 A RMS, 8 A repetitive peak and 240 W mean. A commanded power of 240 W would consume the protection reserve.

[Reproduce the additional screens](analysis/protection.py) with `python3 engineering/analysis/protection.py` after [the sweep](analysis/sweep.py). [Numerical results](analysis/Protection.json) use the current [guard scenarios](analysis/Guard.csv) and integrated [thermal cases](../l32/checks/Airgate.csv). The sensitivity cases carry no operating permission.

## #5 · Battery disconnect and fault coordination

Two separate disconnects must work. [M04](../l32/electrical/intended_nets.csv) controls the source entrance upstream of precharge. The new [InputCutoff card](../boards/power/README.md) implements the opposed M05 Q501 devices and R501 downstream of C501. It cannot replace U401 or interrupt stored energy in the local bus or head.

* U401 is the LM74930-Q1 with common-source Q401/Q402, R401 = 1 mΩ four-wire, R402 = 50 Ω, R412 = 43 kΩ, C405 = 68 nF and R413 = 100 kΩ. The [TI data sheet](https://www.ti.com/lit/ds/symlink/lm74930-q1.pdf) SNOSDF6 §7.3.4 gives 12 × 50 / (43,000 × 0.001) = **13.95 A nominal** timed pickup. Shunt dissipation is 0.10 W at 10 A DC. The breaker protects equipment. Battery-profile enforcement must separately include bias and starter loads outside the monitored path.
* Accounting for R413, the constant-current charge estimate is −RC ln(1 − Vtrip / IR), starting discharged. It gives **1.072 ms** at 82.3 µA net and 1.2 V, or 1.035 ms at 85 µA. An illustrative ±10% capacitor and ±1% resistor with 1.1–1.4 V, 97 µA fast and 65 − 3.15 µA slow give 0.736–1.922 ms. This brackets alternative sink assumptions. Residual charge, gate discharge, device behavior and fault history need measurement. The high retry charging asymptote 3.5 µA × 101 kΩ = 0.354 V is below 1.1 V, consistent with the §7.3.5 latch concept. Verify latch retention, EN cycling, false resets and rail collapse independently.
* With ISCP tied to C, combining TI comparator limits with the Rev D ±1% shunt and 50 ppm/K over 60 K gives **17.18–22.29 A** for CS− above 3 V and **16.29–24.32 A** below 3 V. This omits installation errors. The 5.5 µs maximum short-detection delay applies to the stated 100 mV step and 4.7 nF test load. It cannot stand in for complete interruption latency or Q501 turnoff.
* Keep the U401 RTN pad electrically floating on every layer, SW open and GND connected. Verify actual CS+ Kelvin return against the TI figure and layout, pump capacitance under bias, reverse-polarity survival and cable clamp limits. Measure worst available pack fault, protected stub length, F_SRC DC interrupt rating, wire withstand, transistor linear SOA, let-through and repeated pulses. The Rev D 15 A source fuse class remains a candidate.
* K401/R414 precharge and K402 bypass need signed residual, independent current and contact proof. With 21.78 Ω minimum, 4.5 mA and 10 mV uncertainty, measured magnitude must be ≤88.01 mV for 100 ms. The [16-position upgrade proxy](../l32/checks/Precharge.csv) reaches 178.304 mF and 31.57 s at 3 mA drain. At 4 mA the 78.01 mV adverse true target is unreachable. Count every additional reservoir actually reachable from the charging path and require independent open-bleed proof.

## #6 · Boost, magnetic assembly and changed fault path

[Power layout details](../boards/power/README.md) identify the physical remap and notched rail that clears the nominal dock volumes. Q561/Q562 share ISO_SRC. Their 10 kΩ gate bleed cannot deliver the required fault turnoff. Prove floating gate sink action, single-device shorts, gate limits, D501 freewheel and reverse current detection at R501. C551 belongs **upstream** of this pair.

With 32 V, 54.4 µH and an assumed independent 20 A pickup, the linear ramp is 0.588 A/µs. [The previous cutoff model](../l32/protection/Qiso.csv) adds all remaining LV_FAST capacitor energy to L501. Solving the same model backward for the 27 A hot target gives the following limits. Delays include detection, filtering, logic and turnoff.

| Downstream capacitance | Current at 10 µs | Time to 27 A |
|---:|---:|---:|
| 1 µF | 26.24 A | 11.30 µs |
| 3.2 µF | 27.02 A | 9.96 µs |
| 10 µF | 29.29 A | 5.53 µs |

Moving the 2.2 µF input bypass downstream onto a 1 µF allowance would already exceed the screen at 10 µs. Require measured parasitics and saturation curves. The LM5170 peak-limit extrapolation of 12.8–21.7 A also needs a measured hot bound. Do not rely on nominal ordering of the trip paths.

[Winding candidate](../l32/thermal/Parts.csv) uses 22 turns, two layers of 11, 2.0 × 1.2 mm rectangular copper and a custom gapped N87 E55 at 140.5 nH/turn². Require ≥54.4 µH incremental hot under load, 12 A RMS winding capability and 27 A saturation validation. At 81.6 µH and 27 A the 351 mm² minimum section gives 285 mT, close to the 320 mT catalog scale at 100 °C. At 24.31 mΩ hot the winding alone dissipates 3.50 W at 12 A RMS. Validate gap distribution, 24.2 mm winding height, 29.4 mm depth before restraint, proximity/fringing loss, insulation and thermal contact.

Measure switching overshoot, dead time, recovery and clamp energy across the split board, external L501 and long TO-220 leads. A failed synchronous switch can drive reverse current. Verify D503 isolation independently of D504. A local pair at +20% stores 1.55 J at 52.5 V. [Prospective discharge](../l32/protection/Faults.csv) spans much shorter L/R than the PV-10A10F catalog curves. F501 and F1101 see different feed directions. Require measured clearing, selectivity and semiconductor survival with both feeds. K501 lacks independent mirror proof and cannot clear this fast fault.

## #7 · Guard uncertainty and injection

[The routed guard and interlock](../boards/guard/README.md) preserve the integrated trip values. The 40 forced 90 kHz cases below span 46–50 V and two impedance corners with trimmed correction. Each column gives the adverse result over ten rows per forced power. Positive margins measure distance to the earliest predicted pickup.

| Forced W | Peak margin A | RMS margin A | Power margin W | Trial tighter RMS margin A |
|---:|---:|---:|---:|---:|
| 208 | 1.273 | +0.051 | +12.05 | +0.202 |
| 216 | 1.148 | −0.114 | +4.05 | +0.037 |
| 235 | 0.545 | −0.542 | −15.02 | −0.391 |
| 240 | 0.467 | −0.645 | −20.02 | −0.494 |

Keep existing profile reductions and withhold any marginal operating point. Tightening the **additional** RMS conversion allowance from ±5.5% and ±5 mV to ±3% and ±3 mV would narrow predicted pickup from 4.649–5.966 A to 4.800–5.770 A with unchanged dividers and threshold. The 37 mA trial margin at 216 W is small. Require measured transfer including temperature, missed harmonics, aging and common-mode events. Keep the original bound until proved. No transfer improvement here makes 235 or 240 W a safe command.

The following independent test matrix requires later authorization, with the power train physically absent and all outputs inhibited.

| Challenge | Observation and acceptance evidence |
|---|---|
| Differential shunt transfer, both polarities, open and shorted sense legs | Record calibrated stimulus, U505 output and independent reference. Check 0.25 V bias outside the TI reference rejection test span. Determine installed L/R before choosing C530. |
| Each peak, reverse, RMS and affine power channel separately | Check both sides of the [corner windows](../l32/protection/Limits.csv), overdrive, delay, release, pulse width and drift. Capture TP1216–1219, TP1220–1222 and TP1204. Exercise true RMS at equal mean with changing crest factor. |
| Stuck or missing sensor, reference and rails in either order | Require failed pre-arm and an independent inhibit. Bound backfeed through R539/R540 and comparator inputs. Shared shunt and reference remain common causes. |
| Missing clock or battery, stuck clear, repeated request after loss | Compare against [paired states](../boards/guard/sequences.csv). A repeated request can erase CK_LOST. Require U612 stored fault and independent U617 inhibition before any rearm. |

These are verification requirements. No deployed self-test injector, external timing proof, arm permission or stimulus isolation has been qualified.

## #12 · Installed flow and hot joints

The [integrated cooling study](../l32/checks/README.md) accounts for restrictive duct geometry. The 9GA0412P6G001 fan and converted coil bring local bias to 7.492 W. Composite Q reaches 41.858 W. At 30 °C inlet, 5 CFM and 55 W/m²K the predicted rise is 27.19 K with 64.59 °C relay local, 84.34 °C FET, 79.27 °C diode and 80.54 °C magnetic. At 3 CFM and 40 W/m²K, rise reaches 34.69 K and relay local 72.09 °C. Both fail. Stall also fails.

The first 9.6 mΩ pair already exceeded 20 mΩ before copper. The revised InputCutoff uses trial SQJQ112E devices and 70 µm copper. At twice the trial 2.53 mΩ resistance per device, with R501 and the estimated hot copper, the path needs about 1.923 W at 10 A. Only 77 mW remains of the 2 W budget for joints, ripple and omissions. Even a further 1 mΩ at 10 A eats 100 mW. Preserve the original Q thermal allocation, verify conduction loss including M04 and test actual joints before claiming any margin. This sensitivity assumes balanced layers and excludes altered airflow, hot spots and wiring.

Require ≥5 CFM measured through-flow, ≤0.65 K/W installed, ≤30 K rise and all individual limits. Target ≥6 CFM and ≤0.60 K/W. Verify ≥3 h through equilibrium with hot neighbors, worn interfaces, elevated inlet, blocked channels and recirculation. Instrument the first loaded seam, both jaws, holders, K501, winding, semiconductor interfaces and each can. A 0.25 mΩ added joint at 64 A drops just 16 mV but dissipates **1.024 W** locally. Set warning and hard-trip margins from measured resistance drift, local temperature and sensor lag. Challenge fan stall and blocked flow separately. A tachometer alone cannot prove cooling. Validate M14 independent flow, thermal and presence inhibits on rail loss before any powered release.
