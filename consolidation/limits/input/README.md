# Battery-side current audit • engineering hold

**Continuous installed current remains undetermined.** Specify the admissible battery profile, source voltage at load, auxiliary draw, ambient, duty history and airflow before solving for a current. The screen below uses no preset battery, output or wattage cap. It calculates where separate constraints would first bind. It grants no fabrication, power or battery-connection approval.

## What is in series

Trace against [Rev D §§04–05, 10–11 and 39](../../../references/Battery_Module_Design_RevD.md), the [upstream net intent](../../../l32/electrical/intended_nets.csv) and [population holds](../../../l32/electrical/population.csv). Distinguish those upstream intentions from the two routed boards.

* **Post to port.** [BU-111](https://www.muellerelectric.com/product_files/1046/DS-BU-111-%40.pdf) lists 50 A and isolated jaws. Only the force jaw carries power. J senses its metal before the fuse. K and V use the other jaw, whose NTC cannot establish the force contact or crimp temperature. Test worn, small and oxidized posts, low spring pressure, the boot, tug loads and paired return. Each additional milliohm at 10 A dissipates 100 mW locally. The [packing curves](../../../l32/mechanical/packing/Cable.csv) give 0.9892 m for the two H01-1 centerlines including boots. Actual stripped conductor length, gauge, jacket rating and bundled ampacity are unproved. Compare Rev D's starting 12 AWG, 5.2 mΩ/m, 2 m loop. At a hypothetical 100 °C copper temperature these two lengths dissipate 0.676 and 1.367 W at 10 A before terminations.
* **Port to reservoir.** F101 at the positive clip needs DC breaking capacity against the actual battery, hot time-current curves, holder rise and let-through coordination. Verify both J101 poles, K8101 contacts and the negative return. On the positive side Q401/Q402, R401 and K402 carry steady load. K401 and 22 Ω R414 are for precharge only. None has a verified assembled thermal limit. U401 LM74930-Q1's 50 Ω, 43 kΩ, 1 mΩ seed gives about 13.95 A nominal breaker pickup. [Fault calculations](../../../engineering/analysis/Protection.json) screen 16.29–24.32 A low-voltage short pickup, 17.18–22.29 A high-voltage short pickup and 0.736–1.922 ms timer extremes. The timer applies to overload, separately from the fast short response. Qualify SOA during the full interruption transient, reverse clamps, welded contacts, TVS energy and fuse backup. A source-specific independent trip remains necessary.
* **Reservoir to winding.** [Control C](../Control/Control.kicad_pcb) J560 → Q561/Q562 opposing SQJQ112E → R501 → J562 → external L501 → [Power](../../power/Power.kicad_pcb) J551. J552 returns through J563 to J561. D501 across LV_FAST to return is a 100 V SMC placeholder. Verify flywheel surge, sustained current, repetitive energy, D502 clamp and the missing ISO_GATE shutdown drive. [J551/552 exits](../../mechanical/Links.csv) have modeled minimum sections 0.786 and 0.960 mm² and 0.894 mΩ summed hot resistance. Their exit geometry does not qualify the rest of the winding leads, solder, insulation, terminals or return.
* **Current accounting.** Use total post current for cable, fuse, battery/BMS and contact limits. R401 excludes starter and monitor loads. R501 measures the winding. Derive each branch RMS from its own waveform including C501 ripple and precharge. Loss probes upstream assume DC equal to boost average for comparison only. Add measured auxiliary current at the appropriate taps. The [bias allocation](../../aux/README.md) illustrates 8.732 W / 10.4 V = 0.840 A before upstream losses with possible double counting.

## Where constraints intersect

[Envelope.csv](Envelope.csv) sweeps 10.4–31.5 V and three conversion scenarios. Following the [earlier stress model](../../../l32/thermal/thermal.py), q = η Vloaded / Vbus approximates rectifier duty, with triangular winding ripple Δ = q(1−q) × 52.5 V / (54.4 µH × f). These are stress probes with separate leg-voltage headroom, not measured efficiencies. For average winding current I, use peak I + Δ/2 and mean square I² + Δ²/12. Table entries are **lowest sampled average winding currents in A** for each independent intercept before dynamic margin. Different columns can represent different cases.

| kHz | U8211 broad | U8211 tighter | U501 low | L501 thermal target |
| --- | ---: | ---: | ---: | ---: |
| 67.5 clock dip | 9.386 | 10.918 | 10.818 | 11.956 |
| 90 | 9.833 | 11.365 | 11.265 | 11.975 |
| 100 | 9.967 | 11.499 | 11.399 | 11.980 |
| 110 | 10.076 | 11.609 | 11.508 | 11.983 |

* **Command versus protection.** The [continuous range](../README.md) reaches 11.665 A nominal at U501. Measure the loaded transfer and errors across temperature and gate all requests against the simultaneous post, boost, output, battery and thermal constraints. The previous two-range command circuit and fixed power estimate have been removed from Control C.
* [U501](../../boost/) R518 = 68.1 kΩ extrapolated from TI's 40 kΩ test gives 12.605–22.034 A instantaneous sensitivity. The nominal equation differs. [U8211](../../aux/Trip.csv) picks up as early as 11.173 A for the full parasitic sweep or 12.705 A for ≤0.5 mΩ and ≤5 nH, as late as 18.119 A overall. Treat as pickup sensitivities. Filtering, PWM edge noise, blanking, latch latency, amplifier saturation and gate discharge must be measured. Independent force taps survive an open interboard Kelvin lead, but both channels depend on R501. Prove open, shorted and reversed sense faults and independent upstream interruption. Protect the absolute differential limits even during open-shunt faults.
* [Fault.csv](Fault.csv) screens a stuck conducting leg at 32 V. With constant minimum L, add Vt/L during delay, then transfer trapped capacitor energy losslessly. At 18.119 A pickup, 5 µs and 1 µF this gives 21.50 A. If the full 470 µF reservoir remained connected its energy alone equals 94 A in this linear model. Segregate C501 upstream of the isolator. Verify actual trapped capacitance, source replenishment and saturation before crediting the 27 A transient magnetics target.
* **Reservoir.** C502 is one 820 µF, 80 V KEMET APL90A821LH080 on HV_LOCAL. The [new model](../reservoir/README.md) resolves circulating currents at the switching harmonics and checks local rejection after removal. The pulse current in Loss.csv is the input to this network with fixed DC export. It cannot establish an RMS ceiling for C502. The last two columns of Envelope.csv are ripple probes at the indicated temperatures, in capacitor amperes, separate from winding intercepts. C501 on the input still needs ESR, ripple, surge, inrush and source-impedance validation.

## Heat and copper

[Loss.csv](Loss.csv) varies average winding current independently. Use the [component source index](../../../l32/thermal/Sources.csv), [thermal assumptions](../../../l32/thermal/) and [Control C check](../CopperC.csv). At 24 V, η = 0.88, bus 50 V, 100 kHz and 10 A average as a probe the calculations give the following.

* R501 dissipates 0.509 W at 5.065 mΩ. **Resolve the rating mismatch.** Rev D calls for ≥2 W. Routed value “5m WSK2512” lacks a full order code. [Vishay 30108](https://www.vishay.com/docs/30108/wsk2512.pdf) lists 1 W at 70 °C. The conditional 1 W column excludes hot derating, PCB and pulse limitations. Check exact variant and Kelvin lands.
* At twice the 2.53 mΩ switch assumption the disconnect pair dissipates 1.017 W. Including R501 and 4.115 mΩ strip estimate gives 1.939 W. The previous 2 W allocation has no measured thermal basis. Verify gate bias and hot resistance.
* L501 custom E55 N87, 22 turns, 2.4 mm², 2.5 m and 24.31 mΩ at 110 °C gives 2.442 W copper. Add the historical 3.8 W core and AC allowance only as a sensitivity. Validate gap, fringe, hot inductance, insulation and winding temperature. Flux probe uses 81.6 µH and 351 mm². The 12 Arms target requires test.
* Q502/503 CSD19536KCS pair yields 0.643 W conduction and 8.580 W switching sensitivity, using doubled 3.2 mΩ, 60 ns overlap, catalog charge probes and two 172.8 ns dead times. Gate drive 0.306 W belongs in auxiliary accounting. D503 STPS30100ST yields 3.661 W including 1.4 W leakage allowance. Verify ringing against 100 V devices, reverse recovery, thermal interfaces, blocked fan and enclosure airflow. These estimates omit downstream losses and must not be added again to a fixed-efficiency prediction.

[Sampled copper paths](Copper.csv) use saved four-layer KiCad fills and tracks, a 1 A square-grid sheet solve, 70 µm copper at 100 °C and 25 µm via plating. [Control C](../CopperC.csv) reproduces the original input copper at reported precision. The Control path sums to 2.459 / 2.414 mΩ at 0.25 / 0.15 mm grids. Power alternates the low-side and rectifying paths, weighting their losses by 1−q and q. The partial solve excludes downstream return spreading. Cropped planes, rectangular pad approximations, equipotential terminals, approximate vertical stack and omitted solder, RF and heating effects preclude a guaranteed bound. Confirm with four-wire measurements and thermal imaging.

## Determining the usable current

1. Obtain profile-specific discharge, BMS, post and temperature bounds. Characterize loaded post voltage versus current, SOC and time. Use independent monitoring of jaw drop, harness drop and both contact temperatures.
2. Derive continuous thermal intersections from measured loss and mutual thermal resistance at the hottest intended operating condition. For a single isolated joint with hot resistance R and effective thermal resistance θ, the idealized current is √((Tlimit−Tlocal)/(Rθ)). Shared heating and variable R require iteration. No measured θ exists here. Check interruption independently of that thermal result.
3. Refer all winding, post and output constraints to one simultaneous operating point. Deduct worst measurement, tracking, ripple and load-step errors exactly once. Account for post-to-stage drop before converting current to watts. Reject any requested point with an unknown essential bound until qualified, including removal or loss of synchronism. Preserve independent overcurrent and overvoltage hardware.

Reproduce from this directory with saved filled boards, KiCad pcbnew, NumPy and SciPy.

```sh
/usr/bin/python3 -B copper.py
/usr/bin/python3 -B screen.py
```
