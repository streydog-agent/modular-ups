# Control electrical screens

## Signed current and voltage

Both [INA241](https://www.ti.com/lit/ds/symlink/ina241a.pdf) channels split REF1 and REF2 across V3V3_LOCAL and PGND. At 3.3 V both nominally read 1.65 V at zero, rising 100 mV per ampere. U8401 uses gain 50 on 2 mΩ R9670 and PC2 is positive on discharge, including the battery contribution to auxiliary power. U505 uses gain 20 on 5 mΩ R502 and PC4 is positive on export. A follower charging from P1 produces a negative reading. Do not rectify this signal before the polarity checks.

[Pickup.csv](Pickup.csv) computes ideal slopes and ADC poles. Each differential input has 1 Ω in each leg and 1 nF between inputs. The 100 Ω and 1 nF output network gives a 1.59 MHz RC pole. The amplifier, source, ADC acquisition, reference and wiring further limit bandwidth. At 12 bits with 3.3 V reference expect 8.06 mA per count. The four voltage buffers divide by 32.6. Their 100 Ω output into 1 MΩ plus 1 nF gives about 26.27 mV per count at the terminal. ADC quantization alone can consume a material fraction of a small relay match window. Calibrate offset and slope separately against signed load, common-mode steps, relay voltage, temperature, dead rails and timing skew.

Use synchronized DMA samples for DC, total RMS and AC RMS. Subtract the squared mean from the mean square before taking the AC square root. Reject missing, stale or clipped samples. Sampling locked to a single phase can hide ripple. Verify alias rejection, usable bandwidth and processor load before crediting a trip. Terminal signals cannot resolve opposing phase currents.

## Independent trip paths

U531 compares POST_I with PACK_SET. PA4 writes the threshold and PA3 checks it. The 10 kΩ and 100 nF set filter has a 1 ms nominal time constant. Require settled readback before arming. For a validated positive instantaneous current in amperes the nominal voltage is half the local supply plus 0.1 times that current. Include ripple, error, delay and pack acceptance. Never equate this peak comparator to an averaged current limit.

U530 separately checks both polarities and drives the hardware stop tree. With R535 and R546 open, positive thresholds default to ground and deny operation. The 1 kΩ over 10 kΩ study ratios would correspond to approximately +13.5 A. The 11 kΩ over 10 kΩ branch and 10.2 kΩ over 10 kΩ battery reverse ratios correspond to about −0.786 A and −0.163 A. An ideal 48 V mismatch across the follower's 164 Ω gives −0.293 A. Check closure spikes, parasitics, reversed packs, shunt tolerances, amplifier headroom and clearing energy before selecting any operating limits. A comparator cannot clear a welded contact or a failed auxiliary diode.

## Single 5 V supply and the loop reader

U740 supplies all local 5 V loads. [TCAN1042HGV](https://www.ti.com/lit/ds/symlink/tcan1042hv-q1.pdf) takes its I/O reference from 3.3 V. [THVD1452](https://www.ti.com/lit/ds/symlink/thvd1452.pdf) also runs on 3.3 V. The keyed stress trial totals 796 mA at 5 V and 1,451 mA at 3.3 V. Check layout, thermal limits, regulator transients, simultaneous bus faults and backfeeding from dark nodes.

R90100 (806 Ω) and the 2.20 kΩ return produce a nominal 73.19% of the local 3.3 V at PC3. The [12-bit trial](../../firmware/controls/interlock.h) accepts 2867–3112 inclusive. [Corner checks](screens.py) use ±1% resistors, 0–100 Ω extra resistance, 3.15–3.45 V and an additional ±1% of full scale for error. Minimum passing margin is 23 codes. The [loop](Interlock.csv) carries 1.004–1.159 mA. Confirm switch performance at this lower voltage. A substituted resistor can pass.

With R90101 at 1 kΩ and C9012 at 10 nF, the nominal open-end RC time constant is 18.06 µs before cable and ADC loading. Five time constants take 90.3 µs. Validate settling after key changes, input sampling, VREF+ tracking and the time to clear PB15. A working loop reader needs new samples. The [host tests](../../firmware/controls/test.c) cover every 12-bit code and every combination of key, settling and validity.

## 12 V and space

[Allowances](Allowances.csv) are planning loads. The [supply ledger](Supply.csv) combines [Power loads](../Power/PowerLoads.csv) with the simplified station. A keyed module consumes 14.70 W and a member 13.71 W in the run example. [Three stations](Reconcile.csv) total 42.12 W at the 12 V outputs or 52.65 W before a hypothetical 80% efficient auxiliary stage. The older high logic demand remains a separate 54.17 W output sensitivity. These calculations exclude the inverter and delivered power. Measure startup, quiescent current, remote-off demand and the handover between supplies.

- F740 sees about 0.68 A in the two-buck run example at 10.84 V. Charging the 88.2 µF input bank alone from 0 to 12 V in 1 ms requires 1.06 A on average. One steady-current figure cannot qualify the 2 A fuse. Check source foldback and hot fuse curves, then compare short-clearing energy with each wire. The individual Power loads are screened at 40 mA on 5 V and 110 mA on 3.3 V. A common upstream trip leaves a large gap between the normal load and available fault current.
- F1401 is a **candidate** 1 A motor fuse. The 2.76 W running and 8.28 W startup examples correspond to 0.23 and 0.69 A at 12 V. Validate locked rotor behavior, transient suppression, full-speed default with PWM open and lead faults. A stalled motor can draw too little to clear this fuse. Check both fan loss and a blocked duct under load. The nine switches stay in series. Verify the hottest switch junctions, both inductors, windings, joints and battery contacts remain within their actual limits through sensor lag and thermal overshoot.
- At 12 V and a 99 mA trial a linear regulator would dissipate 0.137 W for 10.62 V out. At 10.84 V it has only 0.22 V nominal headroom before ripple, tolerances and distribution loss. Keep U8201 for now. Its 93 µF nominal [combined output](DirectCaps.csv) requires about 0.99 A to charge in 1 ms in addition to the load. Check the real start ramp, effective capacitance, compensation, output isolation when disabled and a short on Power V10_AUX. Measure reverse current with bias off. The series eFuse is gone. The active regulator must clear a short and the voltage window can only remove permission.
- The U8200 divider screens 10.090–11.436 V at 400 mV nominal reference. A high regulator PG cannot establish the voltage after the feed. At 10.62 V the 93 µF nameplate stores 5.24 mJ. With only the two dividers and R8202, the ideal time to the lower window is about 19 ms. Drive withdrawal uses independent enable gates. A charged rail can outlast permission. Verify voltage at the LM5170 and MOSFET gates through dropout, peak gate charging and shutdown before choosing final thresholds.
- Compare [courtyard estimates](Size.csv) with actual layout and cooling clearances. The change from 5,742 to 3,631 mm² estimates component rectangles only. It establishes no enclosure or board dimensions.

## Gate supply margin

[LM5170-Q1](https://www.ti.com/lit/ds/symlink/lm5170-q1.pdf) specifies 9–12 V external VCC. UV lockout can occur as low as 7.6 V. [TPS552892](https://www.ti.com/lit/ds/symlink/tps552892.pdf) power-good detects a low rail, but its 22.5–24.5 V overvoltage threshold is above the controller rating. Keep U8200. Its output stops operation **without physically disconnecting VCC**. A broken feedback path may still overstress the IC.

The [independent calculation](../../verification/distributed/review/control.py) uses 1.188–1.212 V regulator feedback, the [TPS3700](https://www.ti.com/lit/ds/symlink/tps3700.pdf) 396–404 mV rising and 387–400 mV falling thresholds and ±0.1% arms. R8203 stays 16.2 kΩ. R8204 changes from 33.2 to 78.7 Ω and R8205 from 619 to 590 Ω. The former upper threshold could trip within 15 mV of the maximum regulated voltage and fail to reset. The revised regulated range of 10.495–10.745 V clears the worst-case low release by 284 mV and upper reset by 298 mV. Extreme trip points are 9.744 and 11.573 V. These DC comparisons exclude ripple, offset due to leakage, temperature, tolerance drift, startup and propagation overshoot.

At the upper trip and −1% resistance the Power board's R7806 would dissipate up to 61.5 mW with negligible transistor drop. Check hot derating. At the lower trip, verify the actual VCCA drop through R510 and the high-side bootstrap minimum during switching. These cases supplement the earlier bias stress in Power/Guard.csv. Check actual source limits and disconnection before accepting the simplified gate feed.

## Enrollment pulse

The 12 V ledger includes a 5 mA U415 bias and gate pull-down trial at 12.51 V. Confirm switching transients separately. The load draws directly from L_IN. The added 330 Ω R1962 and parallel 10 kΩ pull-downs R1963 and R419 would deliver about 93.8% of the unloaded driver high at the far end. Verify logic thresholds, capacitance, power sequencing and unpowered clamp current. The open R97702 deliberately disconnects the Power input.

U1802 times [D1](Timers.csv) for 38 ticks of 262,144 periods at nominal 100 MHz. A partial first tick gives about 96.99–99.61 ms before oscillator error and delays. U1859 monitors progress only. Continued progress with a stuck test output is an accepted limitation of the single-watchdog design. Validate pulse energy, stuck-on survival and pack acceptance separately. U530 remains independent.
