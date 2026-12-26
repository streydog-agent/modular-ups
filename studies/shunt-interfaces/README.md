# #44 · Four-terminal shunts and force paths

**HOLD · offline proposal** · [Reproduction, inputs and test gates](../coupled-validation/README.md) · [Model](shunts.py)

[Drawing](SH-LF-02.svg) · [Endpoint table](Terminals.csv) · [Current and pulse screens](Duty.csv) · [Two-part alternative](Parallel.csv)

![Shunt and leadframe](SH-LF-02.svg)

## Device record and circuit disposition

[Vishay Dale 30108, 11 December 2023, pp. 1–3](https://www.vishay.com/docs/30108/wsk2512.pdf) · [review hash](../../l32/thermal/Sources.csv). Lead-free EA reel and ±0.5% D codes by the part-number table. Requote and confirm orderability. All package maxima are **6.604 × 3.434 × 0.889 mm** before solder, 0.5–5 nH family. The terminals are identified by geometry. Numbers below are our mapping to the supplier's I and E designators.

| Reference | Proposed supplier code | T and solder dimensions a / l | Thermal coefficient | Status |
|---|---|---|---|---|
| R8400, R502 | WSK25122L000DEA, 2 mΩ | 2.21 ±0.254 mm, 3.30 / 1.65 mm | ±250 ppm/K | One per SH-LF-02 |
| R501 | WSK25125L000DEA, 5 mΩ | 1.19 ±0.254 mm, 2.29 / 3.68 mm | ±35 ppm/K | **Fails ≥2 W requirement** |
| R501A and B engineering substitution | WSK2512R0100DEA, 10 mΩ each | Same T1.19, two separate sites | ±35 ppm/K | Re-layout and new sensing required |

For both land families b = 3.30, c = 0.76, d = 0.51, e = 1.70 mm per supplier drawing. The force land is a × (b − c − d), the Kelvin land e × c. [Control C](../../consolidation/limits/Control/Control.kicad_pcb) has 2.29 × 2.03 mm force pads but **1.40 × 0.76 mm Kelvin pads**. Review the 0.30 mm reduction and overlap at maximum tolerances, solder fillets, current constriction, paste and common copper. Hold drawing approval.

Power is 1 W each through 70 °C ambient with linear derating to zero at 170 °C. Duty uses nameplate plus positive tolerance and TCR at ambient. Verify actual element temperature separately. At 100 °C and 12 A R501 estimates 0.725 W vs 0.700 W and a nominal upper intercept of 11.79 A RMS. At 125 °C the 2 mΩ part can err by 3% before amplifier errors or aging. Do not silently assume ±2.25%. At 1 A/µs, 5 nH adds 5 mV, equivalent to 2.5 A or 1 A. The supplier's pulse figure is illustrative. Require a written pulse envelope for startup, repetitive peaks, dump, and interruption ∫i²dt. The p.3 load-life limit includes an additive 0.5 mΩ term, large compared with both values. Test drift and set replacement criteria.

## Physical proposal for #22, #56 and #70

Two SH-LF-02 units per station including one shunt each. No extra PCB. Allow a keyed, flame-retardant insulating carrier and supported tinned copper leadframe, 5 × 0.6 mm outgoing bars, stepped lands and isolated Kelvin fingers. Require drawing and insulation review of the stamping, plated step transitions, solder wetting, overmold stress and supported joints. A crossing on the concept drawing is insulated, never a shared force joint. Use separate controlled reflow of the mounted component before cable attachment, with local heat sinking and strain clamps on insulated sections. No cable weight or bending moment through the WSK terminals.

Local exits relative to the centre are in Terminals.csv. Proposed centres in station mm are R8400 (47,30,49) and R502 (73.5,142,48). Reserve 15 mm minimum force bend radius or replace with a formed, supported link validated to the actual bend process. R502 needs the formed route. Two 1 mm OD matched insulated sense leads exit +Y with ≥6 mm centre bend, then twist away from commutation nodes and anchor separately. Inspect from +X before closure. Seat at −X. Two 2.5 mm bands centred at Z ±10 apply 4–8 N each toward −X to the shell only. Screen 20 N cable tug and ≤0.5 N residual at each supported tab. These are test proposals. Verify creep, dielectric barriers, latch sweep, gauge and all-up tolerance. The [new Control pads](../../consolidation/limits/fit/PadAccess.csv) are still bare. TP1202/3 are front 1.5 mm probe pads, requiring wire retention or new serviceable lands.

* Split the old K8101.2 net at RAW_IN before every BAT_RAW tap. [Intent](../../l32/electrical/intended_nets.csv) includes R305, Q401, U402, U403, two probes and former M08 U8103. **Never connect BAT_RAW to the new U8103.1**. [Current PCB](../../consolidation/review/Index.csv) calls that pin AUX_SW and powers U8103.5 from V5. Supply conversion upstream of V5, all standby loads, voltage dividers and field test feeds require reconciliation. Include jaw K/J/V sensing upstream, leakage and bypass uncertainty independently. Omit starter.
* R8400 and R502 logical 1/2/3/4 correspond to I2/E2/I1/E1. R501 physical 1/2/4/3 follow that same order. R501.2 → J566/J580 → R572 → U501.35 CSB, .3 → J567/J579 → R571 → U501.36 CSA. See [wire lengths](../../consolidation/review/Kelvin.csv). The R8210 and R8211 secondary taps come from force nets .1/.4 and share the element. Include added copper and ESL. Reject unintended force pickups, crossovers and upstream auxiliary bypasses. The script mutates polarity, ties sense to force and injects an upstream load. Qualification also requires actual open and short tests.

## R501 alternatives

No supplier-confirmed single 5 mΩ, ≥2 W four-terminal replacement is in the offline library. Requote that class with guaranteed land map, TCR and hot pulse data. Retain the 5 mΩ transfer or rederive command, IPK, force trip and loop compensation. A conventional two-terminal 2512 is ineligible.

The two 10 mΩ alternative gives nominal 5 mΩ and 2 W total nameplate only with equal loading. Use two T1.19 courtyards, each 8.76 × 3.8 mm, on mirrored force splits. The incremental material cost is two quotes for the 10 mΩ part minus one 5 mΩ quote plus buffers, proof, placement and rerouting. No price basis is available offline. At 12 A, ±0.5% initial part tolerances and 0–0.5 mΩ unequal force paths give up to 0.38 W in one element and ≈2.94% error sensing just one. Separate high-impedance sums of both differential voltages reduce this ideal error to ±0.5%. Do not short Kelvin terminals together. A lost branch can double the transfer, and an open element or failed sum can also conceal total current. Require independently monitored sharing, common-mode survival, matched delay, bidirectional calibration and full [loop retest](../boost-stage/). A parallel pair does not meet a single-part ≥2 W specification without an approved design change.
