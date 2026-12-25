# L3.3 feasibility decision

**Keep L3.2 at 10 A total average input per battery.** The proposed 15 A option is technically plausible as a separate redesign. A modest parts premium would be acceptable. The decisive issue is the amount of circuit, thermal and safety work required, even if the parts were inexpensive. The study preserves the 10 A hardware and software limits.

This study uses [modular-ups at 267a37f](https://github.com/streydog-agent/modular-ups/tree/267a37f) and a compact kit with three sources. It addresses the trade behind [issue 2](https://github.com/streydog-agent/modular-ups/issues/2). It does not close the issue or qualify a product. All physical power permissions remain zero.

## What the kit would gain

| Loaded batteries | Existing 10 A | 15 A with existing input power budgets | 15 A plus precision regulation, optimistic |
| --- | ---: | ---: | ---: |
| 24, 18 and 12 V | 216 W → 200 W | 288 W → 200 W | 353 W → 300 W |
| Three at 24 V | 312 W → 300 W | 312 W → 300 W | 425 W → 300 W |

Each cell shows the modeled AC budget and then the highest existing selectable AC step. HML and HHH in Kit.csv identify the two rows. The first column reproduces L3.2. Both hypothetical columns assume the inputs can be requalified for the higher current. The last one also assumes close regulation at up to 235 W per source, with no extra path loss or error beyond the simplified budget. Real results may be lower.

The controller model uses 103 W of head demand, 80% inverter efficiency and a reserve of 45 W or 10% of total delivered DC, whichever is larger. Even three perfect 240 W branches give only 0.80 × (720 × 0.90 − 103) = **436 W AC** before any further derating. Sustaining 450 W under those rules takes 739.4 W DC, or 246.5 W apiece. The existing service table also has no 450 W step. Raising the battery limit alone cannot deliver that rating with three branches.

## Why a small parts change is insufficient

| Check | Existing circuit or model | Consequence |
| --- | --- | --- |
| Input breaker | U401 with R401 = 1 mΩ, R402 = 50 Ω and R412 = 43 kΩ gives about 13.95 A nominal | Rework the trip budget, tolerances, fuse coordination and fault energy before claiming 15 A continuous. The pickup is an estimate, not a measured cutoff. |
| Boost command | R501 = 5 mΩ gives 4 A/V. A 14.1 A command requires 3.525 V. U618 uses the filtered 3.3 V rail. | Even an ideal buffer gives at most about 13.07 A through R609/R610, ignoring internal loading. Rescaling affects peak protection, measurement, compensation and calibration. |
| Average power and RMS | M12 can trip as early as 220.33 W or 4.649 A RMS. | A 235 W operating target leaves 5 W to the absolute ceiling. The existing uncertainty exceeds this. Resolve measurement and feedback separately from input current. |
| Winding and bulk storage | At 18 V and full 15 A battery draw, the 100 kHz, 46 V screen gives 14.21 A RMS and 15.29 A peak through L501, with 3.32 A RMS on the hotter can. | Compare with the 12 A thermal design point, provisional 12.8 A low peak pickup and 2.86 A per can. Requalify or change these parts, or derate. |
| Heat | The same 18 V composite case reaches 30.96 K rise against a 30 K target at assumed 5 CFM. | Verify duct performance or revise cooling and derating. At any fixed path resistance, 15 A dissipates 2.25 times the heat of 10 A in that path. |

The 6 A RMS, 8 A peak and 240 W mean targets apply to the high-voltage output. The low-voltage inductor and battery wiring carry different currents. J104 and the two output fuses do not set the battery input limit.

## Smaller alternative considered

At a loaded 24 V and assumed 88% conversion, 235 W needs 11.13 A boost current plus 0.8 A auxiliary allowance. Covering both sides of ±0.10 A tracking requires about **12.13 A** of total input capacity. A 12.5 A trial could cover this one point in current alone. At 22 V it needs **13.14 A**, and at 24 V with 80% efficiency it needs **13.24 A**. A nominal 24 V label cannot establish the loaded voltage.

At 24 V, 235 W and 100 kHz with a 48 V bus, the hotter bulk capacitor models at 2.71 A RMS. At 22 V it reaches 2.93 A, above the study's 2.86 A screen. At 24 V and the 90 kHz, 46 V corner the excess is only 0.011 A against a conservative frequency-adjusted screen. That small difference calls for measurement. It is not proof of component failure. The 12.5 A option still needs new protection and qualification and leaves only about 5 W above the next 300 W AC step in the optimistic mixed-pack case.

## Cost exposure

The checked population and component tables contain no comparable unit prices. There is no support for a specific dollar premium or a claim that a large price jump is inevitable. Separate the parts expense from the engineering effort.

- **Potentially inexpensive** — changing the current-setting network and breaker programming at the existing component count.
- **Unpriced per station** — a revised custom winding, bulk capacitor solution, precision sensing, any more capable input protection and connectors. All three stations repeat those costs.
- **Integration work** — thermal validation, interference checks, ripple and loop analysis, fault selectivity, shutdown and calibration tests. This work remains even if the existing core, fan and case can be reused.

As a sizing check, adding just one identical 470 µF can per station would add three parts to the kit. Under the same worst-case reachable-storage assumption, the sixteen-source upgrade would rise from 178.304 to 187.328 mF against the 180 mF precharge screen. This is one possible mitigation, not a required part change. It illustrates why a low component price alone does not settle the decision.

## Evidence and reproduction

- [TI LM74930-Q1, §7.3.4, equation 3](https://www.ti.com/lit/ds/symlink/lm74930-q1.pdf) and [TI LM5170-Q1, §8.3.5.3, equation 7](https://www.ti.com/lit/ds/symlink/lm5170-q1.pdf)
- [Schematic population](https://github.com/streydog-agent/modular-ups/blob/267a37f/l32/electrical/population.csv), [pin connections](https://github.com/streydog-agent/modular-ups/blob/267a37f/l32/electrical/intended_nets.csv), [component screens](https://github.com/streydog-agent/modular-ups/blob/267a37f/l32/thermal/Parts.csv) and [guard limits](https://github.com/streydog-agent/modular-ups/blob/267a37f/l32/protection/Limits.csv)
- [Control and heat assumptions](https://github.com/streydog-agent/modular-ups/blob/267a37f/l32/checks/README.md) and [baseline dispatch](https://github.com/streydog-agent/modular-ups/blob/267a37f/l32/dispatch/Dispatch.csv)

Run `python3 -B screen.py /path/to/modular-ups` from this directory with NumPy. The script reads the pinned checkout and writes four CSVs alongside itself. Kit.csv compares configurations. Power.csv separates auxiliary current, conversion and tracking. Stress.csv uses the L3.2 inductor and composite thermal model with a separate single-station harmonic calculation for the 52/48 capacitor split. Storage.csv checks the illustrative third can.

For the targeted 235 W rows, output refers to the filtered branch point before ripple covariance. The 18 and 12 V stress cases assume an actual 14.2 A boost draw plus 0.8 A auxiliary load. They are deliberately outside the operating policy. The heat screen superposes a 6 A output RMS stress, 100 mΩ contact, 64 A trunk and 0.650 K/W assumed cooling. The 67.5 kHz case is a clock disturbance sensitivity. The 24 V, 186.95 W comparison row uses the high tracking edge of the existing command, while the kit figures use lower delivery estimates. None of these values is a measured rating or validation of a modified chain.
