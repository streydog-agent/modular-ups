# Automatic battery characterization

**[Engineering review #146](https://github.com/streydog-agent/modular-ups/issues/146) · inhibited schematics.** Each of the three identical stations can request a single, timed resistive load step to measure the battery and connection together. The control circuit and test vectors are for offline review. ADC capture, pack enrollment and the running firmware still need integration. Keep JP401, R97702 and every existing inhibit open. No charging, automatic retry or hardware authorization.

## Trace the load

| Drawing | Signal or component | Function |
|---|---|---|
| [Power p. 3](../electronics/drawings/Power-Schematic.pdf#page=3) | L_IN, R415, Q415, PGND | After F101, battery shunt R9670, K402 and JP401. A 5.6 Ω ±1% chassis resistor sets the load. A low-side switch connects it to the return for the pulse. |
| [Power p. 3](../electronics/drawings/Power-Schematic.pdf#page=3) | U415, D415, R97702 | A 12 V split-output driver switches Q415. Local pull-downs default it off. D415 limits drain excursions from the wire loop. The input link is deliberately absent. Verify clamping with the installed lead inductance. |
| [Control pp. 7–9](../electronics/drawings/Control-Schematic.pdf#page=7) | U8401, PC2, PC1, U530 | Measure signed current through R9670, including battery-supplied bias, and BAT_F voltage. U530 retains the independent current windows, including reverse current. A negative PC4 during a follower join has different meaning from a negative PC2. |
| [Control p. 15](../electronics/drawings/Control-Schematic.pdf#page=15) | U1802, U711 and TEST_REQ | Timed request under the existing MCU and FPGA. J7636.1 connects to J7836.1. No extra controller or chain contact. |
| [Interconnect pp. 3 and 6](../electronics/drawings/Interconnect-Schematic.pdf#page=6) | BR_TEST_REQ, TS415 | One new board connection and one normally closed temperature contact on R415 in each station. A mounting and fault test must establish actual trip time. |

## Keep the stored charge

The pulse is part of startup. **A successful pulse leaves K402 closed.** The existing capacitors stay in the circuit. There is no new discharge branch. The cold pilot and a follower start in different states.

1. Identify the pack, chemistry, series count, temperature, protection, permitted pulse energy, duration and continuous limits. Include all loads and uncertainties. Reject an unknown pack or a step beyond any applicable limit before energizing the path. A fixed resistor cannot be made safe for an undersized pack by just shortening the command.
2. **Pilot S02** verifies local storage and the bus are empty, closes K501 under the dead-bus rules, then uses R414 and the passive boost path to charge them together. Require correlated rise and measured input match before K402 pickup. During testing the inverter remote stays off, other station outputs remain isolated, and S02 holds K501. Check P1 and R502 for unwanted load movement, including auxiliary source transfer. Reject disturbed samples.
3. **Followers S01 and S03** precharge locally through R414 with K501 open. Verify K402 conduction. Keep JOIN off through the pulse. Keep other stations quiet during the measurement. Schedule the load tests before the pilot starts PWM. Stagger steps or prove simultaneous isolation including any cross-supply changes. The keyed S03 remains clock master throughout.
4. For each test, settle after PRE has cleared. Use the [Control sequence](../electronics/Control/Sequence.md) for preparation, firing and handover. Keep boost, JOIN and the load remote off during the pulse. Confirm actual current rise, no clipping or temperature loss, bounded duration, switch-off and recovery. Reject a hot or stale attempt. The FPGA timer expiring cannot establish that the current stopped.
5. After measurement and an explicit fresh run grant, S02 can raise the bus. Each follower then equalizes the remaining voltage through R503/R504 with boost off. Require maintained match and pickup evidence before releasing JOIN or enabling that converter. Only the master releases the remote after stable bus and sufficient aggregate capability. Test failure withdraws permission. Re-evaluate all residual voltages before any new cold start.

## Can the same resistor charge an empty bus?

The pair of opposing MOSFETs and **164 Ω** string across K501 conducts either way when enabled. [EmptyBus.csv](../electronics/Interconnect/EmptyBus.csv) evaluates the opposite of normal follower equalization. For an illustrative stiff 26.8 V at HV_LOCAL, initially empty 20 mF load and 250 mV comparison gap, initial current is 163 mA and the time constant is 3.28 s. A 1 mA continuous draw leaves 164 mV of steady drop. At 2 mA the gap can never reach 250 mV. These values describe a sensitivity calculation. Measure the real [remote-off input](../electronics/Inverter/Power.md#precharge-without-extra-storage), bias switchover, time-dependent leakage and actual permissible contact mismatch.

| Case | Nominal time to example gap | Limit of the model |
|---|---:|---|
| R414, 22 Ω, both banks empty and K501 already made | 2.17 s | Includes 1.05941 mF local plus 20 mF, zero load, ideal transfer. The 1 s dry timing trial would expire. |
| R503/R504, local side sustained at 26.8 V | 15.33 s | 20 mF at P1, zero load. Total string dissipation to the example gap is 7.18 J. |
| Same, 1 mA draw | 18.81 s | Assumes a constant load from the beginning of the ramp. |
| Same, 2 mA draw | No crossing | Steady gap is 328 mV. |

If the only source is the isolated 945.21 µF high-side bank at 26.8 V, ideal charge sharing with 20 mF leaves both near **1.21 V**. A source must sustain the local side to fill the bus. The 20 mF cases are comparisons, not measurements of this inverter. A constant draw above the initial available current prevents the assumed ramp. The current logic reserves JOIN for followers. Never directly close K501 between an already charged bank and empty P1. Neither the 250 mV example nor a delay qualifies contact closure.

## What to measure

The [nominal timer](../electronics/Control/Timers.csv) gives 99.61472 ms for 38 complete FPGA intervals at 100 MHz. A partial first tick shortens the pulse. A stuck command with continuing progress can exceed the window. Leave R97702 open. Pulse current varies with voltage. The [electrical comparison](../electronics/Power/Pulse.csv) uses loaded voltage across the resistor, excluding switch drop and lead resistance.

| Loaded voltage | Nominal step | During pulse | Nominal energy |
|---|---:|---:|---:|
| 12 V | 2.14 A | 25.7 W | 2.56 J |
| 24 V | 4.29 A | 102.9 W | 10.25 J |
| 26.8 V | 4.79 A | 128.3 W | 12.78 J |

Capture aligned PC1 and PC2 windows before, during and after the pulse at defined times. Divide the measured voltage drop by the measured current increase. PC1 includes the fuse, clips, shunt, leads and return drops. This is effective source resistance for the measurement interval. Establish usable energy, continuous current, BMS behavior and chemistry separately. Use only a credible upper resistance bound to **tighten** the [pack limit](../firmware/controls/README.md#evidence-and-expiry). Never extrapolate a short test into a higher rating.

At 24 V, a 10 mΩ path gives roughly 43 mV of sag or 1.63 PC1 counts. A difference between two windows, each uncertain by one count, would be unresolved. The [offline calculation](../verification/distributed/review/characterization.py) rejects this example as well as bad or stale inputs and failed current recovery. The example represents invalid or stale data with one validity flag. It does not check real timestamps or establish actual acquisition accuracy. Bound reference error, aliasing, timing, contact variation and offset over temperature.

## Qualification still required

* R415 is a candidate chassis-mounted 50 W component. Verify the supplier pulse curve, actual mounting temperature, heat accumulation and recovery between attempts. At 26.8 V and minimum resistance the 110 ms trial gives 14.25 J. A shorted Q415 or D415 can instead draw about 4.83 A continuously at that voltage, dissipating nearly 130 W. This current is well below the 20 A marking on [inline F101](../electronics/Interconnect/README.md#detachable-leads). Require an independent stop through the thermal loop, removal of PRE, K402 interruption and current extinction. Check relay weld and a short bypassing the resistor separately.
* Preserve U530 and the [reverse-feed review](relay-450.md#decisions-that-still-need-evidence). The current window can remove a command. The auxiliary leg bypasses K402 and K501. No 500 ms universal allowance was adopted.
* Verify FPGA fit and timing, actual trip delays, station sequencing, physical ADC windows and fault coverage, including an unexpected live bus. [Signoff](Signoff.csv) remains open.
