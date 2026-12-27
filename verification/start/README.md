# Module 1 cold start and bus takeover

**Engineering HOLD · 0 units · 0 J.** These calculations test the proposed [head](../../electronics/distribution/SharedHead/README.md) and [station](../../electronics/distribution/SharedStation/StartTap.kicad_sch). The gate sequence is an offline test oracle. The circuits have open inhibits. No physical transfer, clock measurement, battery qualification or operating firmware exists.

**Result.** The modeled sequence can carry the controls through a two-pole input transfer. The tightest bus case leaves **386 mV above 46 V**. This depends on a temporary 48.3 V charge target, fast measured boost response, controlled input recharge and uninterrupted converter enable. Beginning at exactly 48.0 V would consume about half that margin. The 11 V pack also needs sufficient current. It can power startup controls while another synchronized station charges the bank.

![Two limiting voltage traces and the bus current trace](Transfer.svg)

## Cold sequence

1. Require the first physical position, a fresh hold-to-start press, correct polarity, keyed profile, independent battery protection and separately verified available post current. No cold source exists downstream. Keep both main battery poles open pending checks. [Positions](Positions.csv) permutes three serials, eight battery masks and four candidate plug locations. Only 24 of 192 combinations select a starter. Other links require mechanical exclusion. The software model cannot detect a miswired lead.
2. Charge the isolated primary input through 12 Ω ±5% with the Cincon held off. Start 100 ms **after** cold FET admission. Include controller insertion delay and gate rise separately. Verify residual ≤300 mV, prove the protected bypass, then enable the converter. Keep all taps off until its output is proved. [Precharge](Precharge.csv) includes 12 mA off current and 5 mA for all input leakage, bleed and guards. The worst residual is 221 mV rounded up. A 25 mA idle case fails. At 31.5 V budget at least 87 W initial and 0.448 J in the resistor for this RC pulse. Qualify a stalled or shorted path separately.
3. Sequence the lower rails. Keep all three logic and protection loads allocated. Establish the 100 kHz head clock, acquire fixed slots with both PWM enables held off, and prove the [phase returns and first-cycle protection](../../firmware/sync/README.md). Start just the first selected boost station's fan. Prove airflow, then permit coil pickup. The order holds that branch to 0.695 A nominal against a 0.95 A inherited minimum trip. Simultaneously picking up the fan and both drivers gives 1.095 A and is rejected.
4. Precharge the head bank via K401 and R414. Require independent residual, convergence and current direction checks before K402. Ramp one synchronized boost into the bank. Hold the temporary target **48.2–48.4 V for at least 100 ms** with other sources, inverter and accessories off. Bound the entire manual hold by 30 s.
5. Open both cold electronic poles. Verify zero current and isolation on both before admitting either run pole. Complete the dead interval within 50 µs. The head clock and primary enable must stay asserted. Limit the run path to 9–11 A, rise within 5 µs, through 3.3 Ω ±5%. Bypass the resistor at 10–12 V difference between the head bus and converter primary voltages with the limiter still active. Require ≤300 mV path drop and loaded run proof within 20 ms. A lost proof latches off both paths. Never fall back to a still-connected raw source.
6. Release the keyed press and prove mechanical isolation, zero cold current, discharge and a healthy run feed. Keep the same phase roster. Wait for 48 V recovery under the ordinary regulator before picking up further stations one at a time. Check total available power separately before any AC request.

[Sequence](Sequence.csv) removes one required event proof at a time and tests skipped states and latched failure. It also rejects either static COLD_OPEN level without a fresh X9672 report after release, and a second press during or after the transfer. The [policy fixture](policy.py) also challenges a missing pulse, six ticks of phase displacement and unsafe rail errors. These checks assume truthful, independent feedback. Validate stale and forged feedback, wire breaks, welded contacts, body diodes and failed supplies in hardware. Through continuity, full roster, inrush, shutdown and discharge tests remain mandatory.

## Load and source budget

The [load calculation](loads.py) reads [Demand](../shared/Demand.csv). Each child rail uses 80% efficiency. The [stages](Stages.csv) add 2 W total for extra logic, wiring, driver and switch losses. Verify this allowance, including the 0.20 V worst 12 V path drop. The trial keeps each head and station actuator allowance. Only the inverter coils and the switched fan and coil groups are deferred. The fan number denotes activation order. During transfer the first fan and coils are at steady demand.

| Condition | 12 V stage output | Current at 11.49 V |
|---|---:|---:|
| All controls awake | 54.90 W | 4.78 A |
| First fan pickup | 63.24 W | 5.50 A |
| Handoff | 60.12 W | 5.23 A |
| Third fan pickup | 73.68 W | 6.41 A |
| All pickups at once, excluded | 96.72 W | 8.42 A |

[Cincon CQB100W8-36S12N, pp. 1–3](https://www.cincon.com/productdownload/Datasheet-CQB100W8-series.pdf) specifies 9–75 V operation, 8.8 V maximum UVLO turn-on, 8.3 V maximum turn-off, 12 V at 8.3 A and 8,300 µF maximum external load at full resistive load. Use 9 V as the operating floor. **80% converter efficiency is a trial.** Published 88.5% at 36 and 48 V does not establish efficiency at low line. The 14 A input maximum does not prove a lower cold-path limit sufficient. The proposed 5.6 mΩ ±1% shunt at 48.5–61.5 mV screens to 8.58–11.09 A. A battery rated 10 A needs independent hardware profile protection on the aggregate path.

[Load ramps](LoadRamps.csv) use I = C × ΔV / Δt with +20% capacitance. The 12 V direct bank alone can reach 2,880 µF. The model defers other loads and then charges the 5 V, 3.345 V and 10.62 V banks individually. One additional 1 mF switched example is a sensitivity. Prove installed capacitance including the converter's permitted load, prebias, charging of local stores and actual current slew. The turn-on and load-step data do not bound an input handoff or active-load startup.

[Source](Source.csv) uses loaded post voltages. Near 11 V with 80 mΩ full starter loop, the worst cold input is 7.608 A. The 20 mΩ common post path also carries concurrent boost and 75 mA of local reserve. The main path adds 30 mΩ after the split. The model solves the higher root of V² − Vsource × V + R × P = 0. A pack sagging below its qualified floor must be excluded.

* The [precharge screen](../../docs/specification.md#11-precharge-and-first-connection) uses R414 at 22 Ω ±1%, a 55 mF reachable trial, 1 mA leakage and an 88 mV residual with 100 ms dwell. At 4 mA, leakage prevents proof. Nominal head and local values come from [Storage](../fuses/Storage.csv). Check reachable bulk, tolerances and parallel loads. The 12 W boost ramp assumes ≥60% efficiency and allows 3 V forward loss before ramp. Two extra seconds cover cold admission, clock, guard and settling in this timing example. Prove actual deadlines.
* The 11 V single-source trial reaches 9.237 A combined during ramp. After takeover, the 85 W support and next fan checks assume ≥75% conversion from the loaded boost input to the head. A conservative 12 A drop budget leaves 10.4 V at the converter. The post allowances reach **10.972 A for support and 11.073 A for the next fan**. A 10 A pack fails this admission screen. The 12 A comparison is conditional on independently qualified hardware, usable calibrated range and battery profile. It does not set a board limit. Apply the [current and ripple controls](../../firmware/controls/README.md) including tracking uncertainty to every intermediate state. Reject unqualified profiles before initial pickup.
* [Split roles](Split.csv) keeps module 1 at 11 V solely on the raw start pair. Its main poles stay open. The head selects an 18 V pack in station 2 as the first booster at its existing 333/833 tick positions. With two hypothetical 10 A profiles, the respective peak post demands are **7.683 A and 6.611 A** including the next fan pickup. The same one fan, one coil group and handoff energy apply. Admit the first battery for normal boost only after verified transfer and separate checks. A 7.5 A starter allowance is insufficient in this trial. There is no secondary cold source.

## Transfer calculation and margins

[Model](model.py) integrates the two capacitor banks by midpoint rule with a constant-power input, 60 mΩ run path, 20 mΩ trial ESR at each bank and ideal reverse blocking. For a capacitor voltage E and input current I, the pin voltage solves V = E + ESR × (I − P / V). Each step checks the power balance against the change in stored energy. Replays compare 2 µs nominal steps against 0.5 µs on selected corners, using ≤0.5 µs through limiter turn-on.

[Transfer](Transfer.csv) evaluates 69 operating points. The input bank has four EEU-FS1K181 180 µF parts at ±20% (576–864 µF). Include an extra high case at 884 µF for parasitics and uncharacterized module input capacitance. Minimum bus storage is 80% of 40.8 mF. Maximum trial is 55 mF. The [failures](Faults.csv) stop at the first violation. A longer 150 µs dead interval breaches the 9 V floor. A 10 ms boost lag combined with a 120 mΩ starter loop, excessive input capacitance or lower efficiency can pull the bus under 46 V. A 3.9 Ω path with a 5 V bypass threshold can stall.

| Modeled constraint | Tightest sampled result |
|---|---:|
| Minimum converter input | 9.609 V |
| Minimum bus at the head | 46.386 V |
| Loaded run path within 300 mV | 10.924 ms |
| Run resistor burst | 411 W and 1.304 J |
| Remaining path including the limiter | 129 W and 0.218 J |
| Total path pulse | 1.441 J |
| Charge recovery bound under continued support | 489 ms |

[Bank comparison](Sensitivity.csv) uses the same 11 V source, 80 mΩ cold path, 9 A run limit and switch timing for both options. Reducing nominal capacitance from 880 to 720 µF lowers the minimum primary input from 9.734 to 9.609 V during the open interval. Less recharge raises the minimum head bus from 46.090 to 46.386 V at the high capacitance corner. With a 10 ms lag the new bank leaves just 27 mV at the target path resistance. Keep the 2 ms response requirement.

[Additional contact resistance](Challenge.csv) raises the starter loop from 80 to 120 mΩ at 11 V, leaving the common 20 mΩ unchanged. Cold input demand rises to 7.862 A, combined post draw during the boost ramp to 9.465 A and the minimum converter input falls to 9.265 V. The low-capacitance case reaches 8.111 A at the converter pins during transfer. With 884 µF the minimum bus reaches **46.339 V**, 339 mV above the trial floor. Treat 80 mΩ as a design target until complete hot and aged loop resistance, impact on the pack and switch heating have been measured. A 120 mΩ result gives too little margin for any blanket acceptance.

Require first-boost current support after 2 ms total lag or less. The trial steps to 85 W / 48.5 V with a first-order response of 2.214 ms, based on R8221 at +0.1% and C8223 at a trial +20%. This is a **required response**. Command slew, current tracking, plant dynamics, communications and feedback control remain unproved. After 20 ms the recovery estimate uses the remaining charge to 48.05 V and available current above P / 45.7 V. Reduce support as regulation resumes. Check bus overshoot and all local voltages. No margin is assigned for unmodeled impedance, inductive spikes or load steps. Verify controller response, cable drop, limiter stability, resistor pulse curves, hot linear MOSFET safe operating area, short-circuit timing and cooling before accepting these operating points. Different corners set the maxima.

**The 12 V output is a separate test.** Stack 1% set error, 0.2% each line and load, 0.02%/K for 80 K and the full 150 mV ripple allowance. This gives 11.49–12.51 V. [Hold](Hold.csv) assumes the entire 2,400 µF output bank loses 20%, 20 mΩ ESR and no converter output for a hypothetical gap. With constant power plus ESR heating, a 50 µs blackout leaves 11.043 V at the far tap. The calculated gap budget is 103.6 µs. The high-side margin to the inherited coil monitor is only 46.6 mV. The actual converter must stay enabled across the multi-millisecond input ramp. The datasheet load-step result cannot guarantee this response.

Check simultaneous bus voltage, both input poles, converter pins, inductor currents, all four remote rails, clock returns, PWM and reset during transfer. The [selected lower-rail DC windows](../../electronics/distribution/SharedHead/Windows.csv) leave just 14.26 mV on the tightest side of the driver rail. An illustrative 10 mV additional excursion fits, 20 mV does not. Confirm continuous CLK_A/B, U501 sync, phase order and both physical gate pairs. No PLL change is requested. A credible stop must survive rail loss without software credit.

## Replay

From the repository root run `python3 -B verification/start/check.py --check`. Use `--write` only after reviewing assumptions. This read-only comparison requires Python 3.11+ with assertions enabled. It does not connect to any hardware.

For an additional hardware-description-language simulation use `python3 -B verification/start/check.py --check --rtl` with [Icarus 12](../../firmware/README.md). The [testbench](transfer_tb.sv) instantiates three copies of [station_dp](../../firmware/sync/station.v) and uses the hypothetical profile, stable bias and reset, ideal common reference and synthetic calibrated returns. It tests phase offsets, edge intervals, pulse widths and retained proof over 2,000 periods per slot from cold-path break through the 20 ms input recharge test. It then removes reference, bias and feedback on separate stations and checks for lost proof and inhibited automatic reacquisition. No rail waveform drives this digital fixture. Measure real continuity and PLL behavior independently.

An optional [numerical cross-check](crosscheck.py) runs with `python3 -B verification/start/crosscheck.py` and SciPy (tested with 1.17.0). It solves the current balance independently, uses an adaptive DOP853 integrator and locates the bypass threshold as an event. Both limiting corners agree with the primary study to within 1 mV. With the slow response and high resistance, the primary calculation stops on crossing 46 V. Continuing the same idealized trajectory without a protective trip gives 45.973 V. This corroborates the crossing only. A real shutdown changes that trajectory.
