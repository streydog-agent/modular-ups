# Local bias, analog command and independent current trip

**Control B reference.** For the replacement design, thresholds and per-battery protection see [Control C](../limits/README.md). The fixed current ranges and power assumptions on this page belong to the earlier study.

[Control schematic](../control/Control.kicad_sch) · [Control PCB](../control/Control.kicad_pcb) · [Physical parts](parts.json) · [Pin audit](PinAudit.csv) · [U501](../boost/) · [Permit and latch](../phase/)

**Engineering hold.** The circuit adds 47 parts including two probe lands to Control. It requires regulated V5 and V3V3. It does not authorize fabrication, battery attachment, powering or load tests. Command estimates apply only to settled signals and the stated assumptions.

| Connection | Function | Required condition |
| --- | --- | --- |
| J670/J671 to J570/J571 | V10_AUX and PGND | Dedicated U501 supply pair. No fan, relay, precharge or general logic load. |
| J676/J677 to J576/J577 | CMD_A and AGND | Command and quiet return. The only intentional DC ground bond is R529 at U501. |
| J678 to J578 | IOUT1 | TP8201 probes through 100 kΩ. Use an isolated high-impedance instrument referenced to AGND. |
| J682 to J582 | FAST_TRIP | Active high to Q570 and local U634. A fault must latch independently of U501. |
| BIAS_OK | U8200 to permit logic | Both window outputs must release. Prove power validity and startup delay separately. |
| EN_PWM | Local JP602 output and Power J573 | U619 selects active command only while high. Keep JP602 unpopulated. |
| TP8200 CMD_PWM | 3.3 V duty input from external dispatcher | 0% means zero demand. 100% requests the analog ceiling. R8220 defaults an open wire low. |

## 10.5 V bias

U8103 implements the local converter portion of M08. [LM2733XMF/NOPB](https://www.ti.com/lit/ds/symlink/lm2733.pdf), SNVS209G §§5–6 and 8–10, uses the 1.6 MHz X variant. R8200 follows TI's 47 kΩ tie to VIN. R8201/R8202 set 1.230 × (1 + 90.9/12) + 60 nA × 90.9 kΩ = **10.553 V**. C8202 sets a 7.96 kHz feedforward zero. Keep the U8103.1–D8200–C8201–U8103.2 loop short and the FB divider at pin 3. Verify feedback pickup, SW and PGND ringing, the 40 V switch absolute limit, and loop response with the interboard wire and U501 decoupling. C8200 must retain at least 2.2 µF at VIN. Qualify C8201 for 4.7–10 µF effective at bias, including tolerance, aging and temperature. Nominal MLCC values are candidates.

* [Bourns SRN4018-4R7M](https://www.bourns.com/docs/Product-Datasheets/SRN4018.pdf) has 4.7 µH ±20%, 84 mΩ maximum DCR at 25 °C, 1.9 A at 40 °C rise and 2 A at 30% inductance loss. The KiCad pattern has two 1.50 × 3.60 mm pads on 3.05 mm centers. [Diodes DFLS1100Q-7](https://www.diodes.com/assets/Datasheets/DFLS1100.pdf) DS30497 Rev. 15-2 pp. 1–2 and 5 places its cathode on the large PowerDI123 pad 1 at V10_AUX. Pin 2 is AUX_SW. Verify hot pulse current, capacitance and reverse losses at the actual frequency. Its 1 A average rating has a 20% capacitive-load derating under the specified 60 Hz test.
* [324 bias cases](Bias.csv) use 4.75–5.25 V, 10.25–10.85 V, 50/65/80 mA, 1.15–1.85 MHz and 3.29–5.64 µH. Current follows volt-second balance with 0.2 V switch and 0.9 V rectifier drops. For a negative calculated valley, solve the zero-valley triangular pulse by diode charge balance. Peak current reaches **0.544 A**, RMS 0.271 A and duty 60.6%. The 1 A minimum switch limit in §6.5 applies through 50% duty. Verify actual margin above that duty. Estimated capacitor ripple reaches 10.77 mV before ESR, load steps and wiring.
* Loss sensitivities use 0.85 Ω switch resistance, 3 mA IQ, 10 ns per transition, flat 36 pF diode capacitance, 1.4× DCR and 210 °C/W for U8103. Estimated converter dissipation peaks at 100 mW and junction at 106 °C for 85 °C local ambient. Add up to 72 mW rectifier and 8.7 mW winding loss. Core, reverse leakage, PCB heat spreading and inrush are unverified. Request **at least 0.27 A additional V5 average capacity** at 80 mA with 70% efficiency. Budget startup and pulsed current separately. U501's [gate estimate](../boost/README.md) is 43.66 mA before bleeds, leakage and other losses.
* V5 feeds V10_AUX passively through L8200 and D8200 even without switching. The [older allocation](../../l32/electrical/intended_nets.csv) also named U404, U704, U502, U635 and fan feed F1401. Supply those separately. The 2.76 W fan alone would exceed this local budget. Preserve upstream isolation, BIAS_OPEN proof and M08 current accounting. The [earlier local budget](../../l32/checks/README.md) is 7.492 W. Adding the whole 1.24 W worst V5 input without replacing any earlier allowance gives 8.732 W or 0.840 A at 10.4 V before upstream losses. Reconcile functions already counted and reduce dispatch if auxiliary draw exceeds 0.8 A.

### Window interlock

[TPS3700DDCR](https://www.ti.com/lit/ds/symlink/tps3700.pdf), SBVS187G §§5–6, uses the DDC pinout. Pins 1 and 6 are wired open drains with R8206 to V3V3. Thin DDC and stock SOT-23-6 footprints share the 0.95 mm pitch. Check fillets against the selected production package. R8203, R8204 and R8205 feed undervoltage at pin 3 and overvoltage at pin 4.

[Window.csv](Window.csv) includes both input currents at ±25/15 nA, 396–404 mV rising and 387–400 mV falling thresholds. With **±0.1% total installed resistance error** the under-trip can occur at 10.021–10.418 V and the over-trip at 10.730–11.010 V. With ±0.35% including drift, the outer limits move to 9.973 and 11.063 V. Specify matched low-drift parts and screen assemblies. Check voltage at U501 including wire drop. The regulator estimate of 10.315–10.792 V uses the 1.205–1.255 V feedback limits specified at VIN = 3 V, 0–120 nA assumed bias and 0.1% resistors. Its range overlaps the inhibit bands. Some corners can refuse startup or reset. Verify line/load regulation and keep failed combinations inhibited.

R8204 is **442 Ω**. The previous 475 Ω candidate gave only 14 mV of undervoltage margin at the supervisor. The refreshed Control C [harness and trace calculation](Delivery.csv) adds the full V10_AUX copper on both boards, four via barrels, the installed pair and an allowance for spreading, return and joint resistance. It assumes 70 µm copper, 25 µm barrel plating and 100 °C. At 80 mA with 100 mΩ extra, the estimated 32.71 mV drop leaves **13.55 mV** before U501 VCC would cross 9.975 V at the falling threshold. The static upper margin at zero drop is 15.40 mV. Neither covers propagation delay, load steps, reference ground movement, transient currents or ripple. At the largest assumed 250 mΩ extra the lower margin is 1.55 mV at 80 mA. Measure the rails at the IC. Restrict operation to screened hardware after validation. The worst UV turn-on point is now 10.522 V, so a low-output assembly may refuse to arm.

Allow the 450 µs maximum U8200 power-up time above 1.8 V. The sheet gives typical 18/29 µs high-to-low/low-to-high delay for a different pullup, supply and overdrive. A short undervoltage or overshoot may escape this window. Power supervision, undervoltage latch, orderly rail collapse and independent energy removal remain essential.

## Analog command and shutdown

U8220 creates 2.5 V referenced to J677. U8221 switches R8221 between CMD_REF and AGND. R8222 and C8223 attenuate and integrate this duty signal. Q8220 adds R8223 to ground when U8211 detects high BOOST_IN. U618 buffers CMD_F. U619 selects either CMD_DRV or ground through R609 to the existing R610/C601 on Power. The reference and resistor ratios impose a physical upper limit even with the PWM command stuck high, assuming intact parts, valid bias and the correct fold state.

| Input case | Nominal full-scale U501.45 | Nominal boost current | Modeled maximum including 0.8 A auxiliaries | Modeled boost power |
| --- | ---: | ---: | ---: | ---: |
| Low, through 23.948 V in the envelope | 2.124 V | 8.495 A | 9.758 A | 214.52 W |
| Folded, through 31.5 V | 1.504 V | 6.018 A | 7.200 A | 201.59 W |

Nominal rising threshold is 22.20 V, falling about 21.78 V. The [threshold sweep](Trip.csv) allows a combined range of 20.33–23.70 V, including hysteresis, supply and component errors. The low-range power calculation assumes at most another **0.25 V** from sensed BOOST_IN to the profile's loaded upper voltage. Verify this discrepancy over actual traces, cables, contacts and all useful loads. Lower battery, thermal and [command](../boost/ProfileCommand.csv) limits take precedence. The hard ceilings cannot detect a stale command, failed divider, shorted U619 or wrong profile.

**Capacity consequence.** Three 24 V sources at the folded nominal ceiling supply at most about 433 W DC to their boost stages before conversion losses. A 450 W inverter nameplate does not imply 450 W available from this combination. See the [population study](Capacity.md) for alternatives.

[Command.csv](Command.csv) integrates the exact periodic RC high and low phases before C601 at 100 and 200 kHz, 220–564 nF effective C8223, seven duties and three illustrative error combinations. Full-scale transfer before the buffer is VREF × Rlower / (Rlower + R8221 + Ron). The model sweeps reference ±0.4%, attenuation resistors ±0.35%, modulator high/low resistance 0–20/0–9 Ω, Q8220 on-resistance 0–5 Ω, summing-node error ±2 µA, buffer ±3 mV and residual pin error ±5 mV. R610 uses ±1.5% and U501's nominal 170 kΩ input uses 100 kΩ to open. The positive current screen applies 20.3 mV/V, 4.935 mΩ and 0.1 A tracking reserve. Modeled RC ripple reaches 7.23 mV peak-to-peak before the extra C601 pole. Measure supply coupling, duty jitter and gain including the real shunt and wiring.

* Use a local logic source referenced to the existing control return, without externally bonding AGND to PGND. Require low below 0.3 × VCC, high above 0.7 × VCC and edges within 10 ns/V. Keep duty zero through startup, qualification, disable and reset. A disconnected input falls through 10 kΩ. A stuck input needs independent timeout supervision. No dispatcher is installed at TP8200.
* U619 discharges 12 nF through R609 and an assumed 9 Ω switch in about **6.04 µs to 1%**. R610 alone takes about 561 µs with a high-impedance source. Neither figure is an interruption time. U619 leaves upstream C8223 charged. Allow at least 9.6 ms for five slowest modeled filter time constants. Prove zero before rearming. An abrupt low-to-high source change can leave the command above the 31.5 V screen for about 3.42 ms. Prohibit hot exchange. Open the separate current path and verify a cold restart.
* Removing V3V3 can leave stored analog charge above switch supply. Neither SPDT has a qualified analog power-off isolation function here. Verify loss of either supply in either order, a floating J677 and open or shorted permits. Do not infer isolation from zero demand.
* TP8201 is a passive sense point. A 10 MΩ meter sees roughly 99% of IOUT1 through R8224. Do not tie it directly to an MCU. Product telemetry requires an input-safe, power-off-tolerant buffer.

## Independent peak detector

R8210 and R8211 take **separate taps at force pads 1 and 4 of R501**. The primary LM5170 pair remains on pads 2 and 3. The secondary channel continues to observe the shunt if either interboard Kelvin wire opens. U8210 has 20 V/V gain, grounded REF1/REF2 and grounded reserved pin 4. Its grounded output baseline detects positive current only. R8210/R8211 and C8211 have a nominal 2 ns differential RC before trace and shunt inductance. U8211 compares TRIP_I against V3V3 × 10/21, nominally 1.571 V or **15.71 A** at 5 mΩ. FAST_TRIP drives the local latch chain and Power Q570 pull-down.

[Trip.csv](Trip.csv) uses V3V3 ±5%, ±0.35% precision resistors, ±1.5% hysteresis resistor, 10 mV comparator-domain uncertainty, ±0.1% gain, ±150 µV input error, ±1.3% shunt and signed L × 32 V / 54.4 µH pickup. With extra force-path resistance ≤0.5 mΩ and ≤5 nH, pickup spans **12.71–17.52 A**. The 1 mΩ and 10 nH stress cases widen it to 11.17–18.12 A. The latter early pickup leaves only 0.28 A above the previous 10.89 A crest. Calibrate the actual force taps and check false trips at switching edges.

With 1 µF residual energy and a hypothetical 5 µs total delay from threshold through isolation, the wide sweep peaks at 21.50 A. The [27 A hot magnetic requirement](../../engineering/Protection.md) still applies. TI specifies typical 1 µs INA241 settling to 1% and 115 ns TLV9032 rising propagation at 5 V, 100 mV comparator overdrive and 15 pF. Include actual 3.3 V supply, fast wire, Q570 gate charge, U634, latch and ISO_GATE discharge in a measured end-to-end budget. **The detector does not open Q561/Q562 by itself.**

| Fault | Behavior and remaining proof |
| --- | --- |
| Open primary Kelvin wire | Secondary detector retains an independent path to the force pads. It only reacts once current reaches its threshold. Add independent prearm excitation and low-current proof. |
| Open secondary tap or shorted R501 | The positive-current channel can miss the fault. Require independent source-side shunt supervision and fail-latched isolation. |
| Open R501 body | U8210 has a ±30 V differential absolute limit. A 31.5 V separation can violate it. Qualify dedicated input protection and interruption. The Power input clamps do not protect this separate pair. |
| Reverse current or bypassed input switch | Grounded INA241 references cannot resolve reverse current. Verify independent reverse and isolation channels and the upstream M04 breaker. |
| Open BOOST_IN sample, failed Q8220 or stale PWM | Foldback can be lost. A full low-range command at 31.5 V can exceed the power cap before peak protection responds. Require independent profile and branch monitoring. |
| Bypassed, miswired or powered-down trip chain | Q570 defaults off on loss of its input. Require independent default-off permit, local latch, interruption, discharge and no automatic rearm. |

## Device evidence and reproduction

| Reference | Source and checked features |
| --- | --- |
| U8210 | [TI INA241A2IDDFR](https://www.ti.com/lit/ds/symlink/ina241a.pdf), SBOSA30D Tables 4-1 and 5-1, §§6.1 and 6.5. DDF pins 1/8 are IN−/IN+, 2 ground, 3/7 references, 4 reserved to ground, 5 output and 6 supply. |
| U8211 | [TI TLV9032DGKR](https://www.ti.com/lit/ds/symlink/tlv9032.pdf), SNOSDA3H Fig. 4-3, §§5.9–5.10 and 6.4.2.2. Dual push-pull DGK outputs 1 and 7. Inputs tolerate 0–5.5 V with supply absent. Pin 5 sees about 2.25 V at 31.5 V input. WireHands:DGK0008 uses 1.40 × 0.45 mm lands at 4.40 mm row centers and 0.65 mm pitch. |
| U8220 | [TI REF35250QDBVR](https://www.ti.com/lit/ds/symlink/ref35.pdf), SNAS809C Table 5-1 and §6.5. Ground both return pins. Tie EN to VIN. NR may float. Check 0.1–10 µF effective output and ≥0.1 µF effective input. Turn-on is 2 ms typical at 1 µF. |
| U8221 and U619 | [TI SN74LVC1G3157DCKR](https://www.ti.com/lit/ds/symlink/sn74lvc1g3157.pdf), SCES424O Table 4-1 and §§5.1, 5.4–5.5. Pin 4 connects to pin 1 when select is high or pin 3 when low. Pin 2 is AGND. |
| U618 | [TI TLV9001IDBVR](https://www.ti.com/lit/ds/symlink/tlv9001.pdf), SBOS833R Fig. 6-1 and electrical table. Use DBV with output on 1 and feedback on 4. Check common-mode crossover, output swing and capacitive load stability. |
| Q8220 | [Diodes DMG1012UW-7](https://www.diodes.com/assets/Datasheets/DMG1012UW.pdf), DS31859 Rev. 6-2 pp. 1–2 and 5. SOT323 gate/source/drain on 1/2/3. Rated ±6 V gate and 20 V drain. Maximum 0.60 Ω at 2.5 V gate, 500 mA and 25 °C. Verify switched leakage and low-current operation at temperature. |

Run from the repository root. The first command checks KiCad 9 footprint names and regenerates parts.json. The second independently checks the critical pin nets, reads the existing Power command load and reproduces the five evidence tables using Python's standard library. The third evaluates unchanged-copper populations.

```sh
python3 -B consolidation/aux/design.py
python3 -B consolidation/aux/evaluate.py
python3 -B consolidation/aux/capacity.py
python3 -B consolidation/aux/delivery.py  # after the board and wire extracts
```
