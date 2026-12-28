# Starting from the first battery

> **Centralized reference.** This document records an earlier design. Use the [distributed plan](implementation-plan.md) and [current roadmap](roadmap.md) for new work. Earlier issue numbers, circuit settings and action lists are historical.

[Carrier PCB](../electronics/Carrier/Carrier.kicad_pro) · [Controller](../electronics/distribution/SharedHead/SharedHead.kicad_pro) · [Repeatable station](../electronics/distribution/SharedStation/SharedStation.kicad_pro) · [Dock in FreeCAD](../mechanical/Startup.FCStd) · [Test results](../verification/start/README.md)

**Engineering hold.** This design review covers startup without an external supply. It includes native schematics, the routed converter carrier and a mechanical fit study. Several circuits are still specified by function. The power selector and its controls have no released PCB or firmware. The electrical results are simulations. Keep R2504 and the [other inhibits](requirements.md#auxiliary-power) open. No fabrication, assembly or powered work.

Apply [the evidence rule](requirements.md#evidence-for-decisions) to both ends of the transfer. Earlier simulated deadlines and voltage bands do not set acceptance criteria.

## How the first position works

The head alone has the matching connector J91005 and actuator. All three battery stations have the same keyed J9671, spring-return START button, shunt, fuse and protected switch. The first position is defined by the joint with the head. Moving a station to that position requires no configuration change to its parts. A missing battery there prevents cold startup. There is no automatic selection or fallback to another raw battery.

![Startup dock and power carrier](../mechanical/views/Startup.png)

The [two startup contacts](../electronics/distribution/Assembly/StartPair.csv) are independent of the six through conductors. K9671 opens both poles ahead of the head. The starter takes energy upstream of K8101 and K90008, so opening the main contacts alone does **not** isolate the starter. R9670 measures total draw before it divides. A keyed, battery-specific limit has to work before any software or shared rails wake. The 8.575–11.093 A DC range calculated for U91101 cannot by itself guarantee compliance with a 10 A battery profile.

## Sequence and permissions

| Step | Energy path and required evidence |
| --- | --- |
| Cold | Head key, held button, valid profile, correct polarity and independent proof of open run switches. S01 supplies J91005 through F9671, K9671 and the cutoff. |
| Charge | Precharge after cold-path admission. Derive dwell, permissible residual and timeout from inrush, contact ratings, actual capacitance, thermal pulse capacity and battery draw. Verify bypass before enabling the primary. |
| Bias and timing | One Cincon supplies 12 V. Sequence the 5 V, 3.345 V and 10.62 V stages. Establish the 100 kHz reference and verify the three clock slots before enabling a boost stage. Stage each fan before the contactor coils. |
| Raise BUS48 | The supervisor picks one qualified boost stage and regulates the bus with AC off. That stage may draw from a different battery. Keep both its fixed phase slots. Prove the loaded handoff window and dwell using the actual source, converter and stored energy. |
| Transfer | Pre-arm the guarded bus path with the electronic selectors open. Interrupt both cold poles. Prove isolation and zero current before commanding either run pole. Bound the allowable break by the weakest loaded hold-up path and switching uncertainty. The same converter and oscillator continue throughout. |
| Recover | Recharge through the 3.3 Ω pulse path with current limited by the source, wiring, switch and resistor pulse capability, including bypass. Establish a deadline from measured recovery and thermal exposure. Release START and verify physical disconnection and discharge. Recover the 48 V regulated bus, then admit remaining modules one at a time. Only permit the inverter with adequate headroom and all proofs. |

At transfer, the head must actively verify COLD_OPEN while the starter is powered. Releasing the button removes power from X91100. The head must then require fresh evidence from X9672 on the 5 V rail and keep LOCK_COLD asserted even if someone presses START again.

Any failed proof, bad timing, clock loss or loss of the operating source must withdraw permission and latch shutdown. A single MOSFET short can defeat reverse blocking in one direction. Independent off-state tests, including for the return switches, remain necessary. See [switch states and failures](../electronics/distribution/Selector.csv) and [electrical design](../electronics/distribution/SharedHead/README.md#input-transfer).

## Why this converter and capacitor bank

The former 36–75 V brick could not start from an 11–31.5 V pack. The [Cincon CQB100W8-36S12N](https://www.cincon.com/productdownload/Datasheet-CQB100W8-series.pdf) accepts 9–75 V, supplies 12 V at up to 8.3 A and defaults off with its negative remote enable open. The separate primary return keeps startup current out of P2 while the battery is disconnected. The two sense pins terminate at their respective secondary power pins. U2501 on the board and U91001 on the system drawing refer to the same device.

The input bank uses four Panasonic EEU-FS1K181 capacitors. At 720 µF nominal, the minimum 576 µF exceeds Cincon’s 470 µF recommendation before aging. Increasing capacitance supports the converter during the break but increases the energy demanded from the bus during recharge. A 4 × 220 µF trial left just 90 mV of bus margin. The selected bank leaves 386 mV in the same modeled envelope. Two 1,200 µF output capacitors support the controls during the line change. Actual capacitance and impedance across temperature and life, including the converter input filter, need measurement.

![Calculated converter input, bus voltage and source current](../verification/start/Transfer.svg)

## What the tests establish

* **First battery only.** For a loaded 11 V first pack and 80 mΩ starter loop, cold operation and bus ramp overlap require up to 9.24 A at the posts. If the same source supports the transfer and starts the next fan, the budget reaches 11.07 A. The proposed admission logic rejects a 10 A profile in that case. Rates depend on the actual pack, boost stage and path. See [five source voltages](../verification/start/Source.csv).
* **Heterogeneous kit.** With an 11 V S01 and an 18 V S02, both with 10 A profiles, S01 alone supplies startup. S02 brings up the 48 V bus. [The split trial](../verification/start/Split.csv) gives respective peaks of 7.68 A and 6.61 A through pickup of the next fan. AC remains off. Neither trial establishes available inverter power.
* **Handoff.** The [timed model](../verification/start/Transfer.csv) holds the converter at or above 9.609 V and the bus at or above 46.386 V in the selected transfer trials, rounded to millivolts. The separate output-capacitor screen gives 11.04 V at the far 12 V tap for a 50 µs total interruption. These predictions require a timely boost response and a controlled line transition. A synthetic clock test checks digital timing with powered logic. It cannot establish that a real converter, PLL or supervisor will remain in range.
* **Mechanical envelope.** The startup features fit the nominal 314 × 282 × 224 mm packed model at 19.835 L. The [upper dimensional stack](../mechanical/reports/Case.csv) still exceeds 20 L. The [mechanical review](../mechanical/Startup.md) identifies the remaining routing, thermal and connector qualifications.

## Qualification before hardware release

1. Resolve the autonomous current cutoff, profile selection, isolated proofs, gate drivers, discharge, keyed contact hardware and firmware timing. Keep every starter off on reset. Do not rely on a fuse to enforce a battery profile.
2. Measure both hot resistance and startup current. At 85 °C the [routed primary](../verification/shared/Carrier.csv) alone consumes 4.27 mΩ. Allowing 20 mΩ common including R9670, 5.66 mΩ for R91101, and eight 3.5 mΩ switches at a trial 1.5× factor leaves only 8.07 mΩ of the 80 mΩ path for contacts, fuse and other copper. [120 mΩ trials](../verification/start/Challenge.csv) test sensitivity.
3. Qualify cold and hot pulse behavior. R91206 sees approximately 411 W peak and 1.30 J in the nominal transfer envelope. Check resistor pulse curves, MOSFET linear safe operating area, input slew and branch interruptions, including stuck bypass and shorts. The source model assumes ideal reverse blocking.
4. Verify the Cincon thermal path. Page 6 of its datasheet shows natural convection alone is inadequate at the staged peak near room temperature. At 80% assumed efficiency the maximum 73.68 W stage produces 18.42 W loss. At 45 °C ambient a 105 °C case limit requires at most 3.26 K/W case to ambient if sustained. The [modeled contact](../mechanical/reports/StartupThermal.csv) cannot establish the enclosure temperature.
5. On an authorized prototype, capture both selector currents, main pack currents, input and output voltages, distant rail minima, contact proofs, clock, phase returns, gates and reset together. Require no backfeed, retrigger or phase change. Repeat under low line, worst temperature and impedance, battery removal, reference loss and controller brownout. [Acceptance limits and adverse cases](../verification/start/README.md) remain open until measured.
