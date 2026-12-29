# Control electrical screens

## Signed current and voltage

Both [INA241](https://www.ti.com/lit/ds/symlink/ina241a.pdf) channels split REF1 and REF2 across V3V3_LOCAL and PGND. At 3.3 V both nominally read 1.65 V at zero, rising 100 mV per ampere. U8401 uses gain 50 on 2 mΩ R9670 and PC2 is positive on discharge, including the battery contribution to auxiliary power. U505 uses gain 20 on 5 mΩ R502 and PC4 is positive on export. A follower charging from P1 produces a negative reading. Do not rectify this signal before the polarity checks.

[Pickup.csv](Pickup.csv) computes ideal slopes and ADC poles. Each differential input has 1 Ω in each leg and 1 nF between inputs. The 100 Ω and 1 nF output network gives a 1.59 MHz RC pole. The amplifier, source, ADC acquisition, reference and wiring further limit bandwidth. At 12 bits with 3.3 V reference expect 8.06 mA per count. The four voltage buffers divide by 32.6. Their 100 Ω output into 1 MΩ plus 1 nF gives about 26.27 mV per count at the terminal. ADC quantization alone can consume a material fraction of a small relay match window. Calibrate offset and slope separately against signed load, common-mode steps, relay voltage, temperature, dead rails and timing skew.

Use synchronized DMA samples for DC, total RMS and AC RMS. Subtract the squared mean from the mean square before taking the AC square root. Reject missing, stale or clipped samples. Sampling locked to a single phase can hide ripple. Verify alias rejection, usable bandwidth and processor load before crediting a trip. Terminal signals cannot resolve opposing phase currents.

## Independent trip paths

U531 compares POST_I with PACK_SET. PA4 writes the threshold and PA3 checks it. The 10 kΩ and 100 nF set filter has a 1 ms nominal time constant. Require settled readback before arming. For a validated positive instantaneous current in amperes the nominal voltage is half the local supply plus 0.1 times that current. Include ripple, error, delay and pack acceptance. Never equate this peak comparator to an averaged current limit.

U530 separately checks both polarities and drives the hardware stop tree. With R535 and R546 open, positive thresholds default to ground and deny operation. The 1 kΩ over 10 kΩ study ratios would correspond to approximately +13.5 A. The 11 kΩ over 10 kΩ branch and 10.2 kΩ over 10 kΩ battery reverse ratios correspond to about −0.786 A and −0.163 A. An ideal 48 V mismatch across the follower's 164 Ω gives −0.293 A. Check closure spikes, parasitics, reversed packs, shunt tolerances, amplifier headroom and clearing energy before selecting any operating limits. A comparator cannot clear a welded contact or a failed auxiliary diode.

## 12 V and space

[Allowances](Allowances.csv) are planning stresses. The [Power loads](../Power/PowerLoads.csv) feed the direct capacitance and coil calculation. One K402 and one K501 require 2.0814 W in the 23 °C stress and 2.5653 W at −25 °C. The [supply ledger](Supply.csv) assigns no coil current to fan startup or line probing. It models simultaneous fan and coil demand in the overlap case. The run stress is 22.57 W keyed and 21.25 W per member at the local converter outputs. [Three stations](Reconcile.csv) total 65.07 W there or 81.34 W ahead of an assumed 80% conversion. These exclude inverter and delivered load power. Measure actual consumption, hot and cold starts, remote-off quiescent current, [capacitance](DirectCaps.csv), aux handover and derated converter performance. Layout and harness checks remain open. Summed [courtyard boxes](Size.csv) do not establish fit or packed volume.


## Enrollment pulse

The 12 V ledger includes a 5 mA U415 bias and gate pull-down trial at 12.51 V. Confirm switching transients separately. The load draws directly from L_IN. The added 330 Ω R1962 and parallel 10 kΩ pull-downs R1963 and R419 would deliver about 93.8% of the unloaded driver high at the far end. Verify logic thresholds, capacitance, power sequencing and unpowered clamp current. The open R97702 deliberately disconnects the Power input.

The [LTC6993 data sheet](https://www.analog.com/media/en/technical-documentation/data-sheets/69931234fc.pdf) identifies suffix 1 as rising-edge non-retriggerable. U1961 uses DIVCODE 5, 32,768 × 154 kΩ / 50 kΩ µs, giving 100.92544 ms nominal. Combining ±1% SET, ±3% timer and a conservative ±0.4% supply sensitivity gives a 96.53–105.41 ms trial before drift, jitter, propagation and switch turn-off. This excludes device faults. A SET open or Q415 short can prolong dissipation. Verify stuck-on survival, thermal cutoff, chassis mounting, pulse derating and battery acceptance. U530 remains independent.
