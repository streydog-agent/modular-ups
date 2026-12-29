# Control simplification after the first block diagram review

[Current KiCad drawing](../drawings/Control-Schematic.pdf) · [Before this study, including C01–C93](https://github.com/streydog-agent/modular-ups/blob/469d96c/electronics/Control/Review.md) · [Current map](Blocks.pdf) · [Original map](https://github.com/streydog-agent/modular-ups/blob/469d96c/electronics/Control/Blocks.pdf) · [Logic and test conditions](Sequence.md)

| Per station | Review drawing | This study |
|---|---:|---:|
| Control fitted parts | 374 | 267 |
| Control ICs including one MCU and one FPGA | 55 | 25 |
| SN74 packages within that count | 29 | 7 |
| Control lands | 199 | 181 |
| Control open links | 8 | 7 |
| Power fitted parts | 224 | 232 |
| Combined fitted parts | 598 | 499 |

Counts use fitted rows in [Control](BOM.csv) and [Power](../Power/Population.csv) against [469d96c](https://github.com/streydog-agent/modular-ups/tree/469d96c/electronics). The 28 fitted positions moved to Power in the watchdog study became eight with the 10 V LDO. The net savings are 99 positions per station or 297 across three. Excludes harness, inverter and mechanical equipment.

## Where each function went

| Function | Implementation | What to check |
|---|---|---|
| Gate drive power | [Power p. 10](../drawings/Power-Schematic.pdf#page=10) uses U8201 to make 10 V beside the LM5170. J570 to J670 carries the LDO power-good signal. U8200 is removed. | Never combine revisions. Check [dropout, loss of independent overvoltage indication and backfeed](Budget.md#gate-supply-margin). |
| CAN and reference clock | [Control p. 10](../drawings/Control-Schematic.pdf#page=10) uses U740 for the station's single 5 V converter. TCAN1042HGVDRQ1 uses 5 V and 3.3 V logic. THVD1452DR runs on the existing 3.3 V rail. Both reference P2. | Loss of isolation exposes both transceivers to P2 displacement. Test broken P2, dark nodes and transients. The former C1/C4 reference pair floats at every station. |
| Coded end loop | [Control p. 11](../drawings/Control-Schematic.pdf#page=11) feeds the passive loop from 3.3 V. MCU PC3 measures it and PB15 returns the decision. PB14 now reports OUT_MATCH. | The [C predicate](../../firmware/controls/interlock.h) is host-tested. Require fresh ADC results on target. A false high verdict can mask an opening. |
| Role, contacts, sequencing and fault memory | U1802 samples contacts, checks roles, stores faults, decides when to operate precharge, relays and the remote, and checks feedback. | Sampled openings can be missed. Verify input levels, bounce, timing and behavior with no FPGA configuration. |
| CMD_DIG | [Control p. 16](../drawings/Control-Schematic.pdf#page=16) takes MCU PA8 into U1802. Logic qualifies it with actual EN_PWM and observes the command after R8223. | Check the physical last pulse after permission falls. SYNC and CMD_DIG themselves can freeze. UVLO and PWM enable have a separate cutoff. |
| Characterization | U1802 times D1. U711 passes the request. PC2 measures the response. No separate one-shot. | A live controller fault can overrun the window. Keep R97702 open pending a bound on stuck-load energy. |

## Why any external logic remains

**One NAND gate** U1880 combines the hardware watchdog, reset, configuration and fast stops. It disables both banks of **one eight-channel buffer** U711, even with the FPGA clock stopped. Resistors pull released lines down. Putting that final decision inside U1802 would require the stalled device to shut itself off. Its individual output decisions already live in the FPGA.

The five other SN74 packages serve electrical interfaces. U1850 translates the live watchdog permissive to 5 V MR_OK. U1857 and U1807 receive LEG_OK, SYNCOUT and NFAULT_D. U1855 and U1856 convert six active-high trip inputs to one wired low stop. This preserves the battery trip path without waiting for software. U530 and U531 remain analog. See [direct trips](Budget.md) and [output tests](behavior.py).

U1859 is an independent edge timer. Each accepted rising edge on MCU PA9 earns a short FPGA pulse. No fresh CPU edge, or a stopped FPGA clock, means the timer expires after nominally 256 µs from the last accepted edge. This withdraws eight commands and MR_OK. It cannot verify computation, actual contact opening or current extinction. PB9 or a held START can keep the auxiliary supply powered.

## Review before removing any inhibit

* Confirm the MCU produces edges only after useful work including the current loop reading. Check worst-case scheduling, jitter, FPGA timing and I/O configuration. Live faulty logic continuing to feed the timer is an accepted limitation. No redundant processor or duplicate decision logic is proposed. Test U1859 SET and DIV opens. Per the [LTC6993 data sheet](https://www.analog.com/media/en/technical-documentation/data-sheets/69931234fc.pdf), low SET current can prolong a pulse indefinitely and DIV selects output polarity.
* U1802 pins 28, 60 and 88 observe UVLO_D, EN_PWM and TEST_REQ downstream of the buffer. Verify input-only modes and disabled pulls through configuration, reset and brownout. A short or wrong output mode can override passive pull-downs. Challenge each stuck-high output and measure actual current decay.
* Keep all [Power](../Power/README.md) and [Control](Sequence.md) inhibits. This is an unmerged schematic and simulation study.
