# R2 · Distributed source storage and local shutdown

**HOLD · Engineering comparison only.** No purchase, fabrication, stencil, population, energized test, operating current or power is released. This independent two-board variant of [R1](../../consolidation/source-integration/) addresses the [split reservoir and missing input bank](../../reviews/architecture/). It preserves the proposed 47.78–48.02 V mean band and 52.5 V absolute local ceiling. The 27 A winding crest is a fault calculation. Every battery and station still requires measured admission limits. This work establishes no wattage rating.

The new reservoir survives one open capacitor in a selected calculation. It **fails** the same shutdown calculation at the catalogue endurance corner. The input layout restores the nominal 470 µF but intersects the J105B keepout in all ten positions. The continuous ripple loop still spans the two cards. Do not combine these files with frozen assembly outputs, the separate shunt variant or a different housing.

| Native project | Change on the existing outline | Key review |
|---|---|---|
| [Power](Power/Power.kicad_pro) · 68 × 56 mm · four layers | Remove R580 and C502. Place eight 120 µF, 63 V hybrids on B.Cu with two plated vias per pole into HV_LOCAL and PGND. Rework both dividers and the B sense path. | [Schematic](Power/Power.kicad_sch) · [Board](Power/Power.kicad_pcb) · [One-open limits](Health.csv) |
| [Control](Control/Control.kicad_pro) · 70 × 106 mm · six layers | Add ten 47 µF, 50 V hybrids at BOOST_IN upstream of Q561/Q562. Pair In3 BOOST_IN with In2 PGND and use short B.Cu links. Keep C551. | [Schematic](Control/Control.kicad_sch) · [Board](Control/Control.kicad_pcb) · [Input paths](Input.csv) |
| [K01 overlay](Installation.FCStd) | Eighteen exclusion solids, two relocated shelves and one **requested** float envelope. Compare against [Deployed](../../compact-kit/Deployed.FCStd) station 1. | [Conflicts with K01](Clearance.csv) · [Requested envelope](FloatRequest.csv) · [Parts delta](RFQ.csv) |

## What changes on a fault

R1 can lose the whole polymer through a single R580 termination. R2 places C7901–08 directly between the D503 cathode bus and local return, in parallel with C504–09 and C524. Losing one can or either of its two terminals leaves the other seven. A common copper break, common return failure, open D503 or loss of the decay loop can still defeat this. A shorted can receives discharge from the others. No branch fusing, reverse tolerance or containment has been demonstrated.

R2 removes CAP_P. J7825 and J7827 now have separate positive paths to HV_LOCAL, paired with PGND at J7826 and J7828. This **breaks [I1](../../consolidation/interfaces/Pins.csv)**. Reissue Tee J7825/J7827/K90007, Disconnect U90140/U90141 pin 14 and SourceZero R90278/R90297 against the new domain. Retain physical separation between direct normally closed discharge and independent proof. Prove both polarities, loss of each connection, stuck supply and trapped isolated cans. An open terminal can leave one can charged even when bus proof reads zero. Bus measurement cannot certify each disconnected can. Require inaccessible containment and a per-can safe-state method before service.

### Cutoff with dump unavailable

Use [R1's charge bound](../../consolidation/source-integration/CutBudget.csv) with latest trip D including overdrive, full crest I through delay t, then intact decay after independent feed isolation. No other load or ceramic credit. In µF, µH, µs, A and V,

    Vmax = sqrt((D + I t / C)² + (L I² + Cx × 32²) / C) + edge
    L = 81.6     I = 27     Cx = 1     t = 2     edge = 0.650
    D = 50.7314105 at the selected divider tolerance

The assumed Cx after cutoff contributes 0.512 mJ in addition to the winding's 29.7432 mJ. Verify all downstream charge, stray inductance, feed extinction, current overshoot and edge allowance independently. No PWM-only interruption credit. [Rejection](Rejection.csv) also solves ideal LC transfer from a 31.5 V source until isolation, then complete freewheel, and checks energy balance.

| Connected bulk | Cut time | LC plus edge | Full crest bound | Room to 52.5 V |
|---|---:|---:|---:|---:|
| 8 × 96 µF | 2 µs | 52.195 V | 52.221 V | +279 mV |
| 7 × 96 µF | 2 µs | 52.310 V | 52.340 V | +160 mV |
| 7 × 96 µF | 5 µs | 52.381 V | 52.459 V | +41 mV |
| 7 × 67.2 µF | 2 µs | 52.703 V | 52.746 V | −246 mV |
| All lost, 13.21 µF residual probe | 2 µs | 86.728 V | 87.746 V | Failure |

[Health](Health.csv) inverts the equation for capacitance and current. For this particular 2 µs and 650 mV allocation the lower confidence bound **after losing one** must exceed 575.133 µF. Before a break, subtract the largest possible departing unit and all measurement, temperature and between-check deterioration allowances. With 120 × 1.2 × 1.3 = 187.2 µF for that unit, the aggregate must exceed 762.333 µF before those allowances. Alternatively screen each unit above 117.375 µF initial to allow a 30% decline in seven survivors, then account for any additional uncertainty. A 900 mV edge needs 742.466 µF after the break. The 470.4 µF corner permits only 24.260 A by energy in this model. That sensitivity does not resolve normal pickup.

A candidate interlock would estimate C from a bounded isolated charge increment with four-wire voltage measurement, separately measure pulse resistance and high-frequency impedance, and account for parallel ceramics, connected loads and cable. Require a valid independent lower bound before admission and continued independent supervision in operation. A stale result, lost continuity or unbounded drift must inhibit. No such monitor or response chain is implemented. Peak voltage, ESR, ripple sharing and service isolation each need their own proof even if C passes.

### Independent diversion

[Duty and sink calculations](Diversion.csv) give a minimum **6.009 mJ** energy deficit at 470.4 µF even with 2 µs cutoff. Diversion must occur before the crest. At that capacitance and 27 A, the full-current charge deadline from D to 51.85 V is 19.49 µs with no further reserve. Retain the independent 2 µs response objective. A path able to take all current above 48 V needs hot total R ≤ 48/27 = 1.778 Ω, with startup inductance and transfer time accounted separately.

R1 B-channel Q7801 and RD7801/2 at J7823/4 give a candidate 1.605 Ω hot path with two 3 Ω +5% resistors and 30 mΩ extra, or 29.91 A at 48 V. One open leaves 3.18 Ω and 15.09 A. If relying on diversion where cutoff alone fails, provide two independently complete paths or redesign the storage. At full upper storage and 100 µs of bounded 32 V × 27 A feed, the dump budget reaches 2.203 J including winding and residual, up to 1.156 J in the hotter resistor and 967 W initially. Qualify the surviving element for the full event. No credit for an indefinite feed, D504 reverse fault, common supply or unqualified MOSFET linear operation. Check pulse curves, thermal recovery, body isolation, gate-drive rail collapse and current transfer.

[Commutation](Commutation.csv) independently time-integrates a load-loss circuit with no D504 load, bulk and ceramic RLC branches, a finite linear current-transfer fraction q, optional 150 nH dump path and winding extinction event. The lossless switching port injects qI and sees qV. The 512 µJ allowance is folded into initial winding current. The 100 ns, 4.7 µF, 672 µF case at 2 µs cutoff reaches 51.658 V and extinguishes in 44.48 µs. The longer path sweep reaches 52.350 V. This model computes its own edge and does not add the separate 650 mV allocation. Solver event checks include stored energy, supplied work and dissipation. Neither this simplified transfer nor the analytic bound resolves transistor charge, clamp recovery, nonlinear magnetics or actual common inductance.

## Normal voltage and detector tolerance

Both channels use 324 kΩ + 267 kΩ over 30.9 kΩ, T = 2.5 × (1 + 591/30.9) = **50.315534 V**. This value applies only to this storage variant. At installed ratio ±0.05%, reference ±0.1%, comparator ±7 mV, bus error ±100 mV and 5 mV extra late overdrive, earliest / latest are 50.000518 / 50.731411 V. These are assumed budgets including life. Independent surface-mount parts do not guarantee matching.

[Pickup](Pickup.csv) intersects the normal peak at the 48.02 V head endpoint with the cutoff bound, before extra modeling uncertainty. The nominal threshold must exceed the lower endpoint and stay at or below the upper one.

| Case | Normal peak | Allowed nominal T | Assessment |
|---|---:|---:|---|
| Seven at 96 µF, 100 mΩ branch, selected ratio | 49.948 V | 50.263–50.477 V | 52.7 mV to earliest pickup |
| Same, opposing ±0.1% parts | 49.948 V | 50.334–50.405 V | Trial too low |
| Same plus opposing 10 ppm/K over 75 K | 49.948 V | Empty | No threshold |
| Aged and cold impedance probe, selected ratio | 50.143 V | Empty | Both limits fail |
| Long, mismatched low ESR, selected ratio | 50.441 V | Empty | Excess ripple and voltage |

At opposing ±0.1% plus 100 K the latest trip reaches 50.900 V and [required C](Health.csv) rises to 676.350 µF. A selected trip requires acceptance of *both* mounted channels across temperature, bias, aging and ground movement. [Divider](Divider.csv) targets 100 pF across the full upper arm and 1912.621 pF effective across the lower, including input and pads. Both RC products are 59.1 µs. A 1 pF top error on a 5 V step can consume 47.54 mV, and 20 nA bias consumes 11.82 mV. The same mismatch on a 50 V step fails. Retain immediate protection at precharge and rail transitions. No blanking. Prove the R1 retained latches, fast direct paths, redundant rail loss veto, floating cutoff drive and full timing including the 0.50 µs uncertainty allocation.

[Envelope](Envelope.csv) reuses the [#47 periodic complementarity solver](../reservoir-ripple/) with individual hybrid and ceramic impedances, 0.6 V D504 knee, 120 Hz forcing and the same 576 [network and phase rows](../../consolidation/limits/reservoir/Harmonics.csv) per bank and head endpoint. [spectrum.py](spectrum.py) scales duty inversely with head voltage, keeps the commanded winding means and tests 12 banks × 2 endpoints. Screen 512 samples and repeat the union of the top four per metric for five metrics at 1024 samples ([440 refinements](Refinement.csv)). The 33.2 mV grid movement in open_100 consumes much of the apparent 52.7 mV. No global extremum or convergence guarantee. [Window](Window.csv) uses the remaining seven for cutoff even for intact normal probes and includes an optimistic 2.5 mV offset comparison.

The open_100 case uses 8 nH and 30 mΩ per device plus 3 nH and 2 mΩ shared. The open case caps branch R at 70 mΩ as a sensitivity only. Cold probes multiply ESR by the catalogue 100 kHz impedance ratio while holding C fixed. That extrapolation, the combined aged/cold probe, 120 Hz loss estimates and equal current sharing are unqualified. The long case uses 12 nH shared and a mismatched unit. One device reaches 2.208 A frequency-adjusted at 48.02 V. D504 blocking occurs in the aged/cold probe. Verify mounted complex impedance, resonances, field coupling, normal steps, all relative clocks and actual device temperatures.

## Both input poles and the separated return

[Hot sheet matrices](Matrices.csv) solve positive and return networks separately using saved fills, traces, nominal 70 µm layers except 35 µm on Control In2/In3, 25 µm barrels and ideal terminal interfaces at 100 °C. [Diagonal loop comparisons](Copper.csv) at 0.25 and 0.15 mm grids expose discretization. At the finer grid C7951–60 to Q561.5 / J563.1 span 1.659–2.873 mΩ per pair. Power C7901–08 to D503.2 / Q502.3 span 2.576–3.301 mΩ. These clipped DC solves omit mutual inductance, skin and proximity effects, attachment resistances, via variation, hot spots and gate/sense coupling. The input returns share via groups. A common fracture can remove multiple units. **Neither pole has a demonstrated low-impedance path all the way to the converter.**

[Input](Input.csv) drives the parallel banks at the Control reference pair. The incoming [W01](../source-wiring/Lengths.csv) M560/M561 add 1.799 mΩ to a swept 10–85 mΩ, 0.5–4.5 µH source. C551 is probed at 1 µF effective. Each input hybrid has separate RLC including mismatch and selected opens. M08 to L501, M05 to SW1 and M06 back to J563 add 8.563 mΩ in the switching loop. M06 alone is 220.84 mm and 5.213 mΩ. Impose 100–500 nH additional common loop inductance as sensitivity. This omits the series switches, shunt and local Power paths. The table uses the 300 nH far case, ten at 37.6 µF, 100 kHz. The 0.637 A probe is a sine of the same RMS as 2.206 A pp triangular ripple. The larger probes are separate displacement tests.

| RMS | Control pair pp | Including W01 pp | M06 resistive RMS | M05/06/08 AC loss |
|---:|---:|---:|---:|---:|
| 0.637 A | 9.5 mV | 0.338 V | 3.3 mV | 3.5 mW |
| 6 A | 89 mV | 3.182 V | 31.3 mV | 308 mW |
| 8 A | 119 mV | 4.243 V | 41.7 mV | 548 mW |

The loop needs a paired low-inductance outbound and return route and an impedance sweep including clamp leads, bridges, cutoff, shunt, controller and battery dynamics. Avoid moving bulk downstream of Q561/Q562. The 1 µF residual assumption would fail. [Path](Path.csv) separately imposes 6 and 8 A on the Power matrix. At 8 A with one missing and one mismatched, C7901 reaches 1.852 A equivalent at 100 kHz and **2.370 A at 67.5 kHz** against 2 A. Individual impedance and frequency matter.

## Charge, discharge and short faults

[Charge](Charge.csv) uses upper sensitivities of 1.2 × 1.3 per hybrid plus 2.64 µF on Control and 16 µF for other local shunts. Reconcile all remaining capacitance and forward paths against [bank states](../bank-states/) before use. The independent stores reach 735.84 µF at 32 V (0.377 J) and 1513.6 µF at 52.5 V (2.086 J) per station. JP401 remains open. Admission, current limiting and de-energization of BOOST_IN are unresolved.

* The [22 Ω ±1% proposal](../input-protection/) into an empty store at 32 V permits 1.47 A initially. A stall dissipates 47 W, exhausting a 200 J pulse budget in 4.25 s absent cooling. Require independent polarity, slope, energy and thermal abort, contact proof and signed residual. At 22.22 Ω and 1 mA leakage the input-only 78.01 mV proxy plus 100 ms dwell takes 0.204 s.
* Three stations plus 50 mF and all three input paths reach 56.748 mF. The illustrative leakage sum of 3.007 mA exceeds the 1 mA allocation before other loads. This uses rated capacitor limits after two minutes plus both dividers at 32 V and the prior standing allowance. Actual early leakage is unknown. At 4 mA the residual is unreachable. Fourteen local banks plus 160 mF reach 181.190 mF or 191.492 mF with all inputs, exceeding the 180 mF comparison. Redesign staged isolation, precharge and independent proof, including accidental common paths.
* [Isolation](Isolation.csv) evaluates normally closed bleed candidates to 0.5 V. A local 10 kΩ ±1% alone takes 71.15 s with no feed and fails at 50 µA backfeed. A 6.8 kΩ alternative takes 48.38 s at zero feed and 60.38 s at 50 µA. Neither is authorized. Keep mechanical interlocks until all isolated stores are directly proven safe.
* [Short](Short.csv) integrates isolated series-RLC discharge with arbitrary path probes, no battery, arc or clearing credit. At 5 mΩ and 10 nH the input / local probes reach 4.05 / 7.65 kA with 56.7 / 198.5 A²s by 5 µs. These ideal sensitivities expose a hazard even with upstream fuses open. Determine minimum ESR and fault-loop L, reverse swing, external battery and trunk feeds, let-through, interrupt rating, hot copper and joint limits, containment and branch isolation. A slow external interrupter alone cannot contain a local short.

## Physical and sourcing checks

[Position](Position.csv) uses local u,v in mm. Power maps to X = 77 − u, Y = 107 + v, seat Z = 88.85 and extends down. Control maps to X = 8 + u, Y = 25 + v, Z = 15.65 and extends up. Positive pad 1 lies toward decreasing u when local_sign is +1. Check [pad coordinates](Pads.csv), polarity, filled vias, stencil, bottom-side reflow retention, inspection and pressure relief. STEP models are simplified nominal shapes. The FCStd uses maximum exclusion boxes and separate near-land allowances. No certified creepage, vent or vibration clearance follows from a clean DRC.

* The Power array replaces old C502, R580, their stale land/vent proxies and S23/24/25 hardware in the overlay. Four tab footprints Q502/Q503/D503/D504 lose their NPTH mounting holes to clear new pads below. Preserve insulated clamp pressure, no through stud. Requalify S26, support, dielectric, force and thermal interfaces. [Original](Original.csv) shows two S22 shelf intersections. Moving the rear pair +9 mm in Y leaves 0.50 mm at the rear rail, just 0.05 mm after a 0.45 mm scalar allowance.
* The input cans use Ø6.3 × **7.7** mm standard bodies, 8.0 mm maximum L plus 0.15 mm solder. They reach Z = 23.8 mm. Existing J105B float and termination reserve begins at Z = 22 mm. Each has 1.8 mm interference and 83.232 mm³ overlap. In Clearance the distance column saturates at zero on contact. [FloatRequest](FloatRequest.csv) separately limits the reserve to Z ≥ 25 mm only over X 58–77, Y 47–96, leaving 1.20 mm or 0.75 mm after the same scalar. This is a connector design request. Require demonstrated termination fit, float, vent escape, insulation, motion and assembly tolerance. Existing geometry fails. No enclosure or packing credit.
* The overlay compares new solids with nearby K01 station members within a 2.5 mm bounding-box screen, excluding stale aggregate R1 land proxies. It does not regenerate the full housing, wire installation, tool sweeps or tolerances. Reconcile revised W01 strain relief, trapped terminals, adjacent insulation, all three stations and the full pack.

[RFQ delta](RFQ.csv) is an internal worksheet. No requests have been sent. The [Nichicon GYF catalogue](https://www.nichicon.co.jp/english/series_items/catalog_pdf/e-gyf.pdf) CAT.8100N pp. 1–2 gives standard Q geometry, ±20% at 120 Hz and 20 °C, ESR maxima at 100 kHz and 20 °C, rated ripple at 100 kHz and 125 °C, and rated leakage limits at 20 °C after two minutes. Frequency factors are 0.15 / 0.40 / 0.75 / 1 at 120 Hz / 1 kHz / 10 kHz / ≥100 kHz. The 4000 h at 125 °C endurance check after restoration to 20 °C permits ±30% initial C and 200% specified ESR. The 100 kHz impedance ratios at −25 / −55 °C are 2 / 2.5 versus 20 °C. None establishes actual mounted life. Verify codes, recommended lands, reflow, traceability and mechanical tolerances with the manufacturer.

[Vishay TNPW e3](https://www.vishay.com/docs/28758/tnpw_e3.pdf) document 28758, revision 10-Apr-2026 pp. 1, 3–4 supplies the proposed B/Y tolerance and TCR codes. Confirm exact parts and availability. C0G matching remains open. Source PDF SHA-256 digests in the same order are

    71f1419f74916555d79bc248b0fe9ea4f62f7a7e7f7bb41df534351a379d2726
    6f0508c568cb355aaf2accdd33fe3a780d3ea5ef207c4c9a71839a8acadc33a5

[Cost](Cost.csv) prices only 30 input and 24 output hybrids for three stations at illustrative unit prices and screening yields. At USD 2 / 3 and full yield this is USD 132 or +83.73 over the 3 × (4 + 12.09) comparison. At 50% yield the screening lot costs USD 264. Add 16 net placements per station, divider selection, mechanical and safety changes, inspection and validation. No quote, supply or substitution is established.

## Thermal and auxiliary dependencies

[Heat](Heat.csv) revisits the [thermal study](../thermal-design/) at 24 V and 11.364 A with the original lumped copper allowance retained on-board, [C01](../../manufacturing/custom-parts/Loss.csv) 7.331 W at its 100 kHz stress point, W01 straps including an 8 A AC reserve, changed banks, 64 A seam stress and alternative auxiliary allocations. These stress contributions need not coincide. At 30 °C inlet plus 5 °C recirculation, 5 CFM and assumed h = 55 W/m²K, clean body estimates are 66.15 °C with 8.732 W auxiliaries and 73.53 °C with 6.45 + 13.638 W. The latter reaches 61.16 °C even at 9 CFM and h = 90. Winding and can estimates use assumed 4 and 50 K/W local rises. Resolve losses, sharing, duct performance, blocked flow, thermal lag, sensing and trip margins with actual hardware.

[Rails](Rails.csv) keeps all [secondary loads](../safety-rails/Loads.csv). At 5 mΩ joints and 0.12–0.55 V OR drop the I1 three-station steady demand is 74.01–76.91 W against 60 W. Hypothetical zero-minimum-load converters at 90% give 50.91 W in the favorable steady case, still 10.20 W per station against 2 W. A 1.25× startup probe reaches 63.68 W and the higher OR drop loses tail headroom. Repartition retained loads, size supply and trunk, and prove isolated startup/failure sequencing without removing independent protection. Expansion requires a separate budget.

## Reproduce offline

Run `bash studies/power-remedy/check.sh` from the repository root. Tested with Debian KiCad 9.0.2, stock footprints, system Python with pcbnew, FreeCAD Part, NumPy and SciPy. Keep the relative tree, including R1, K01 and sibling study inputs. The script regenerates both KiCad variants into temporary storage, checks ERC, DRC, parity and connectivity for regenerated and stored boards, compares schematics and electrical object signatures, checks [inherited pin positions and counts](Native.csv), recomputes the sheet matrices, reopens the overlay and replays the numerical tables. The KiCad checks reported zero findings. The mechanical and design failures above are expected results. The comparison does not prove feature identity for every drawing object or byte identity of CAD containers.

Preserve [five DNP links](Inhibit.csv) with stencil suppression and the separate upstream JP401 open. Single R501, open Kelvin exposure, D502, dump pulse capability, independent guard supplies, local proof, I1 allocation and manufacturing checks remain unresolved. Reassess the altered fills, clearance, sense returns, heat and mechanical stack against the [board requirements](../board-rules/) and [assembly review](../../manufacturing/pcba/). Require independent review and a controlled instrument plan before any change of stage.
