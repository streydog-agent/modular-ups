# Power for each battery station

**Engineering HOLD.** Open [Power.kicad_pro](Power.kicad_pro) and its [24-sheet hierarchy](Power.kicad_sch) for [C1 review](https://github.com/streydog-agent/modular-ups/issues/111). S01, S02 and S03 use identical population. S02 is the appointment pilot and S03 holds the upstream key in this study. The [B8 contract](../../verification/distributed/review/Contracts.md) and [phase correction](../../verification/distributed/phase/README.md) apply. No approved PCB, measured operating range, firmware image or energized configuration exists.

**Keep JP401, R97700, R97701, R90188, R90190 and R90198 physically open.** JP401 interrupts LV_IN → L_IN. R97700 denies raw post authorization. R97701 denies both active paths to the S0 release. R90188 prevents K501 and K502 commands. R90190 and R90198 separately inhibit each export driver. No fitted link, bypass copper or test lead may close these gaps. Retain [Control's](../Control/README.md) eight listed inhibits, including JP602 and R31319 and every [system inhibit](../../verification/distributed/review/Contracts.md). Preserve [Signoff](../../docs/Signoff.csv) through review.

[Feature-by-feature recommendations](Review.md) · [Schematic PDF](../drawings/Power-Schematic.pdf) · [Decision issue #142](https://github.com/streydog-agent/modular-ups/issues/142)

## Follow the energy path

| Native pages | Decision and consequence |
|---|---|
| 02–05 RawIn, Launch, RawBias, RawSense | After the external fuse and manual two-pole S0, Q9673 admits correct polarity. R9670 senses the guard feed and downstream current. D9668 and D9683 steer the detached start and local guard supplies. A separate driver holds the undervoltage release. R9670 is blind to a fault before its own pad and to FIRE current. Keep independent source protection. |
| 06–09 Acquisition, RawLatch, Barrier, Auxiliary | Accept a late FIRE stroke only after an observed released state. Keep the two short cold exceptions separate. After acquisition require a returning edge and sustained permit. Isolate raw telemetry and the 12 V source. The reverse eFuse FET and U9640 limit the auxiliary branch. A failed power switch still needs S0 and fuse evidence. |
| 10 Front, 12 Input | K8101 and K8102 are separate positive and negative poles. U401 and opposing Q401/Q402 manage the main input. R401 has independent departures to U401 and Control. K401 and R414 limit local charge. K402 bypass requires the direct gap check. C551–553, D501 and D506 now lie after the open JP401 on Power. No L_IN cable. |
| 11 Boost, 13 Legs | Preserve the native dual-channel LM5170-Q1, its local bias, bootstrap, timing, shutdown and compensated loops, with the [corrected sense and clamp network](../../verification/distributed/phase/README.md). U5801/2 see signed phase currents even when those currents cancel at R401. U5803 plus U5804 can request nFAULT without a processor. |
| 14–16 Export, IsolatedDrive, Coils | D504 → R502 → opposed pair A → K501 or K502 with R503/R504 → both field fuses → opposed pair B → P1. Either electronic pair must interrupt the relevant direction. Both isolated drivers are independent of the six TPL7407 sinks. No hot mechanical interruption credit. One welded pole does not become two contacts because it has doubled leads. |
| 17–18 Voltage, Residual | Separate low-impedance ADC buffers keep fast HV sensing independent of VINX and SS. Two direct differential receivers observe K501. Each requires its own Kelvin departures. Equal voltage cannot prove an open or closed pole. [Limits](Limits.md) gives the near-closure transfers and overload exclusions. |
| 19–21 Permission, Timeout, Slope | Hardware permits and timers gate the actual coils and export chains. Reject stale input, overlapping precharges, late first flow and wrong rise. A missing clock, unsafe raw source or lost permission must also stop upstream. [Sequence](Sequence.csv) covers ideal Boolean behavior only. |
| 22–24 PoleTest, ExportTest, DeadTests | [C3 challenge](../Interconnect/README.md) adds limited DC and signed precharge tests, timed follower equalization and protected cold measurement departures. Both export pairs remain in series. |

### Digital current command

PA8 is **20 kHz** at a 160 MHz timer clock, TIM1 ARR 7999. U701.42 → U1854.4 qualified by EN_PWM at .5 → .6 → R8223 → J676/J576 → R611 → U501.42. R610 defaults ISETD low and R607 defaults the common enables low. The separate J575 slot is **100 kHz**. OPT high gives 180° between phases. J581 returns SYNCOUT. J577 is the Kelvin AGND companion. R529 is the on-board AGND/PGND tie.

Use 125 × CCR1/8000 A as a **combined nominal mean** only. The high-profile 540 study ceiling gives 8.4375 A and only 4.219 mV equal-leg mean. S02's initial ceiling is 160 after all [startup predicates](../../verification/distributed/review/Start.csv). R591 and R592 are 1 mΩ CSS4J with 1 → 4 force, 2 toward CSB and 3 toward CSA. R528/628 are 976 Ω, C516/616 68 nF nominal targeting 66 nF effective, C517/C520 200 pF and C601 9.1 nF. The R518 15 kΩ trial grants no independent peak bound. The 470 nF differential capacitors match only the proposed ESL case. Check the actual transfer, minimum pulses, loop stability, shunt impedance, thermal derating and demagnetization before assigning any command.

[Command.csv](Command.csv) rejects the obsolete 1568 count and the 1568/1600 waveform. They yield 24.5 A and 122.5 A respectively. A held-high receiver can preload almost 125 A equivalent during the 12–28 ms supervisor delay. The nominal decoder can cross 8.4375 A from zero in 60.4–66.8 µs. After the high clears, even reaching that ceiling takes 2.33–2.58 ms by the ideal model. These are decoder equivalents. No winding-current or guaranteed response claim follows. Keep zero before alternate function selection. C5 must validate period, envelope, commanded and observed edges before and after gating, stale-high and retained decoder state, hardware veto and fresh cold rearm. An input short after the monitor can defeat the digital comparison.

### Native overvoltage shutdown

U501.9 uses R519 68.1 kΩ, C525 22 pF and the internal pull-up. [Guard](Guard.csv) retains the 51.75–55.03 V sensitivity with the **typical** 3 MΩ and ideal VINX tracking. [Previous native tests](../../verification/overvoltage/Native.md) cannot qualify the relocated tank or edited loop. Keep independent PA1/COMP1 via U312 for Control's hardware clear. R580 and R581 separately connect C502. Both returns, links, D503 and the parallel D507 need independent physical paths to survive a single open tap. D504 alone blocks the external bus. Check shorted and hot rectifiers, common taps, reverse current and the [stored-energy failures](../../verification/distributed/phase/README.md).

### Restart behavior

OVPA can stop both channels and drain SS without asserting nFAULT. SS can retry below its release point with EN still high. EN itself holds SS down, so using SS as a static permission would also block a normal start. A filtered branch reading after D504 cannot prove an internal trip. Keep both enables inhibited and demand a latched independent veto and full revalidation after any loss. No credit for a local retry lockout.

### Loss of logic power

J7801 receives protected V5 from Control. R7810 bleeds SYS5, R5812 pulls U7803.3 low on a missing MR_OK and the open CT gives 12–28 ms after both inputs recover. MR_OK precedes DRIVE_OK. Q7803 must sink R7806 before Q7804 and Q7805 release nFAULT and both enables. Loss of SYS5 with V10_AUX live must reassert both clamps. The two clamps share BLOCK. A stuck node, backfeed or a short pulse remains a hazard. With 1.8 µF nominal direct capacitance and R7810 alone the threshold takes roughly 95–167 µs after severance, far longer than the former 100 nF comparison. Test actual transient loads, rail order, open returns, MR leakage and UVLO resets.

### Scope and population

[Population](Population.csv) counts 797 references. Of these **674** are fitted board items and **3** are chassis resistors terminating on Power. [BOM](BOM.csv) therefore has 677 candidates per station, 2031 across three. The 114 land-only entries are 94 wire lands, 18 probe references and two mounting positions. Six are explicit DNP. No placeholder part is counted as a purchasable item. [Packages](Packages.md) records unresolved land patterns and candidate-level ordering evidence.

The former Power table had 105 fitted rows. Current Boost still has 105, with changed pickups and values. The original C1 additions included 203 on the eight raw and bias sheets, 36 for Front/Input, 24 for signed phase veto, 49 for Export/IsolatedDrive/Coils, 84 for Voltage/Residual and 90 for Permission/Timeout/Slope. A comparison against the old Power table alone includes functions moved from other boards. Do not add old shared tap, bridge, disconnect, sensing or local tank populations a second time. C3 adds 86 fitted items including the U8101 common clamp. There are still six power relays and four opposed export FETs. A programmable replacement for the independent cold guard or direct shutdown logic would require renewed loss-of-processor and rail-failure evidence.

See [the board and field boundary](Boundary.md), [power and timing challenges](Limits.md), [physical candidates](Packages.md) and the [test inputs](../../verification/fixtures/central/Power/README.md). Reviewers should trace each pin in [Pins](Pins.csv), each board pad in [Pads](Pads.csv), and former PCB dispositions in [Netlist](Netlist.csv). The [DP2 copper](Power.kicad_pcb) is historical. [LayoutGap](LayoutGap.csv) reports 496 discrepancies with capped categories. Independent set counts give **682 added, 51 removed, 35 changed and 80 unchanged** references. A zero layout-only DRC says nothing about this candidate. No PCB synchronization.

## Replay

Use KiCad 9 with the standard footprint libraries installed. The tested CLI is 9.0.2. From the checkout root run

```sh
python3 -B electronics/Power/draw.py --check
python3 -B electronics/Power/check.py --check
python3 -B verification/distributed/phase/check.py --check
python3 -B verification/distributed/review/check.py --check --ports electronics/Power/Endpoints.csv
```

[Boost](Boost.kicad_sch) is edited directly. [draw.py](draw.py) renders the other sheets, root, C1 symbols and sixteen candidate land patterns from the adjacent Python sources. Regenerate with `draw.py` and then `check.py --write` after reviewed changes. The normal check exports both live projects, requires zero Power ERC errors and warnings, independently checks selected pin maps, rejects 71 mutations, exercises 48 nominal logic cases, compares all exports and reports historical board divergence in a temporary copy. The diagnostic `--power-only` skips Control and cannot establish integration. No PDF or temporary CAD copy is needed for replay. For this C1 commit the default peer check needs C2's new native Control tree. It will correctly fail against the earlier single-sheet peer. The local check runs independently.
