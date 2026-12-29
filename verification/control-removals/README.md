# Control consolidation · removal review

**Historical central station.** The calculations below compare the Control changes after `d6ce2fb` against the routed DP2 pin register. Keep JP401, JP602, R535, R546 and the starter commissioning links open. No tested hardware, approved current, purchase or power release. [Cases.csv](Cases.csv) lists the analytical examples. A failing example disproves a coverage assumption without establishing a destruction threshold.

Run from a full Git checkout using Python 3 and KiCad 9.

~~~sh
python3 -B electronics/Control/check.py --check
python3 -B electronics/Power/check.py --check
python3 -B verification/control-removals/check.py --check
~~~

The last command replays the [central assembly](../../electronics/distribution/Assembly/native.py) revision `69f3b0d` against Front XML, the [Power fixture](../fixtures/central/Power/Netlist.csv), archived [parts](../../electronics/Parts.csv) and R401 interface bindings. It compares regenerated calculations with the table. Use `--write` only after reviewing changed inputs.

The same command independently exports the current Power and Control sheets. C551–553 and D501 have moved to Power. R9670 and R502 feed U8401 and U505 through [four Kelvin leads](../../physical/Harness/Cuts.csv) H025–H028. The check follows those leads and the comparator and stop connections. The historical R401 assumptions below do not qualify this circuit.

## C01 and C02 · one input node

The Control sheet now joins J560, J562, J568, C551–553 and D501 at L_IN. J562 → J589 feeds R591/R592 and the two inductors. Removing Q561/Q562 and R501 lets the local bank discharge even after the upstream devices open. Opening the output disconnect cannot interrupt a low-side short. With a stiff source at 29.2 V, 10 µH initially gains 2.92 A/µs ignoring drops. An imposed 10 A for 1 ms adds 292 mJ, versus 48.69 mJ in the nominal bank. Establish actual turn-off of Q401/Q402 and Q9674, including drive loss, a shorted device and a failed current sensor. An uncommanded path through the front, K402, the windings and rectifiers can precharge output storage while PWM is off. A 22 Ω R414 trial at 29.2 V initially carries 1.33 A into a short. Verify pulse energy, reachable banks, contact sequencing and welded bypass before replacing #14 and #78 assumptions.

### Adverse case with both external sources already disconnected

A low-side FET remains shorted. One inductor discharges C551–553 through the shunt, the short and return. With constant L, lumped R and no parallel paths, solve L di/dt = v − Ri and C dv/dt = −i. The first maximum of i precedes the first minimum of v. Here v is the capacitor's internal voltage. The calculation checks energy conservation for R = 0 and energy decay with R. See [bank tolerances and ESR](../ripple/README.md) and the [hot leg study](../analysis/boost/README.md). The 40 and 80 mΩ total loss examples are sensitivity assumptions, including capacitor ESR. No measured damping or guaranteed interruption follows.

| Initial state | Result with D501 and alternate paths omitted | Interpretation |
|---|---|---|
| 114.2 µF, 29.2 V, 10 A, 40 mΩ | Fixed 10 µH reaches 29.6 A at 7.03 µs | The prior shifted inductance curve stops at 29.6 A. Later extrema in the table are extrapolations. The actual peak and the affected devices' pulse capabilities remain unknown. |
| 63.72 µF, 24 V, 10 A, 80 mΩ | 29.6 A at 9.26 µs | Even the two 31.36 µF low-capacitance trials plus 1 µF ceramic leave this model's domain. |
| Residual 114.2 µF, 5 V, 8 A, 40 mΩ | 16.95 A peak and −4.49 V at the first current zero | The demand for reverse swing exists even below the curve endpoint. The initial state is an imposed partial discharge, without a claim that this trajectory occurs in service. |
| Only 1 µF effective ceramic, 24 V, 0 A, 40 mΩ | 7.51 A peak and −23.53 V | A common hybrid feed loss changes the transient. Reverse paths and layout parasitics will determine actual clamping. |

**Retain D501 as a candidate.** The polarized hybrids and adjacent paths cannot be assumed immune to sustained reversal. The other phase, MOSFET body diodes and TVS devices may conduct first. D501 can limit the negative swing but cannot stop the initial positive discharge. Compare actual signed terminal waveforms with and without it, reverse ratings, hot pulse current, recovery and repetitive heat. No qualified D501 part is assigned. #6/#7/#45 must bound this fault through extinction, including nonlinear L and both stuck legs. Return to an independently driven local cut if the upstream interruption and remaining bank cannot contain the result.

## C19, C20 and C31 · current limiting

* R501 removal avoids 0.50 W at 10 A RMS. The old 5 mΩ, gain 20 and 11k/10k divider from 3.3 V gave U8211A about 15.71 A nominal pickup. Two imposed +9 A legs exceed that combined value yet each stays below even the low [IPK extrapolation](../outer-loop/Peak.csv). Opposing +12/−12 A legs cancel at R501. Neither sum nor phase protection covers every case. Check hot J589, conductors, R591/R592, switches and winding limits versus time. A blind phase pickup also compromises IPK.
* A hypothetical 18 A step at R401 from zero gives just 0.179 A equivalent after 10 µs through the 1 ms U531 input filter. Following source disconnection the reading can stay at zero throughout the local discharge. U8210 and U8403 are gone. The old filtered comparator and U8211B had unpopulated selection arms R8408 and R8405, so no qualified threshold has been displaced. The main RC comparator cannot claim a fast local trip. Retain the independent upstream protective path and [direct Q570 request](https://github.com/streydog-agent/modular-ups/blob/b539b03/electronics/Power/README.md#digital-current-command). Check shared connector and shunt heating for sustained current.
* PA4 stuck at 3.1 V corresponds nominally to 31 A at the comparator. A lower software limit alone can be defeated. Require a separately established physical battery ceiling, pack identity and protection against a false DAC reading and a shorted shunt. Verify shutdown with clocks stopped. The separate raw pickup is the remaining observation for both starter and main loads. A profile below its fixed threshold needs evidence of independent lower protection or must be refused.

## C30 · consolidate R8400 with R401

Replacing 2 mΩ × 50 with 1 mΩ × 100 preserves 100 mV/A nominal and avoids 0.20 W at 10 A RMS. U8401 and TP8401/2 require separate Kelvin departures at R401. The live [Front schematic](../../electronics/interfaces/Front/Front.kicad_sch) now uses 1 mΩ CSS4J-4026R-1L00F and follows [the Q01 convention](../metrology/Polarity.md). Pins .1 and .4 carry force current. Pins [.2 and .3](../../electronics/interfaces/Bindings.csv) feed SNS_HI and SNS_LO. The schematic change removes R8400. Verify the rated force connection and reassess U401.19, R402, TP403 and U307 on the changed element before any physical integration. A shared short across the sense exits can defeat multiple readings. Reversed polarity clips the unipolar channel. The wrong 2 mΩ shunt with A4 doubles the voltage. #44/#96 must close actual Front wiring, temperature calibration, lead loss and false-zero detection. R401 excludes starter current. The [24 V pilot example](../pack-limit/Overlap.csv) draws 3.733 A while main reads zero. Retain R9670 before the split and R9672 for separate starter return checks.

## C07 and C09 · retain export measurements pending evidence

With D504 failed short, a 0.1 V difference across 100 mΩ can initially return 1 A. This drives the nominal R502 channel to 50 mV versus U539's 100 mV threshold. Recharging local storage alone is transient. A continuing load or second fault is needed for sustained reverse power. Neither [10 A fuse](../fuses/README.md) is expected to interrupt 1 A. Verify reverse clamp, duration and actual contact interruption before deleting the comparator.

Conversely a nominal isolated 945.21 µF output bank, 3 V differential after the diode and 100 mΩ purely resistive loop yield 30 A initially, 0.0425 A²s and only 0.085 mJ in the 2 mΩ shunt. The peak alone does not prove damage or that U530 can act before the pulse ends. Check actual cable inductance, ESR, repetition, contacts and sustained bus contribution. Equal time at 0 A and 10 A gives 5 A mean and 7.07 A RMS, twice the resistive heat of steady 5 A. Establish actual ripple and hot margins under #47 before replacing U535/U536. These circuits remain inhibited by unselected upper references. No threshold or timing credit is taken.
