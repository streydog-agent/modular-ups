# Inhibited firmware and timing

**Engineering HOLD · 0 units · 0 J.** Keep all [intentional opens](../physical/Interface.md#ownership-and-milestones) unpopulated. Each station has eight on Power and seven on Control. The three stations repeat these 15 references at **45 sites**. No programming, battery connection or power is authorized. All test signals are synthetic. The software has no command path to physical equipment.

Read the [distributed sequence](../electronics/Control/Sequence.md) for the present U701 and U1802 roles. The STM32G474 Control and Supervisor diagnostics below replay the earlier central system. R8405, R8408 and the U2202 Supervisor belong to those fixtures. The current kit has no central Supervisor. Its execution timing and independent shutdown still require evidence.

| Area | Source | What to review |
| --- | --- | --- |
| Current limits and fault latches | [Controls](controls/README.md) | [Receiver](controls/receive.c), [host tests](controls/test.c), [calculation examples](controls/Current.csv) |
| CAN FD, cold roster and transfer | [Network](controls/network/README.md) | [Frames](controls/network/Frames.csv), [schedule](controls/network/Timeline.csv), [deadline faults](controls/network/Deadlines.csv), [receipt](controls/network/receipt.c), [transfer replay](controls/network/Transfer.csv) |
| Historical STM32G474 diagnostics | [Boot](mcu/boot.c) and [self-tests](mcu/checks.c) | [Pin assignments](mcu/Pins.csv), [synthetic readbacks](mcu/Readback.csv), [emulation cases](mcu/Emulation.csv) |
| Two-phase timing | [Clock and interlocks](sync/README.md) | [Station RTL](sync/station.v), [disabled outputs](sync/phase_hold.v), [board connections](sync/Bridge.csv), [P40 incidents](sync/P40Incidents.csv), [pulse faults](sync/Adverse.csv) |

![Historical nominal phase slots for three stations](sync/Timing.svg)

## Verify from the repository root

Run the portable checks on Linux with Python 3.11+, a POSIX shell, GCC with UBSan, and `diff`. Keep Python assertions enabled. No third-party Python packages are needed.

```sh
sh firmware/verify.sh host
```

This runs the C11 receiver and diagnostic tests, compares both historical MCU pin assignments to the exported tables in [electronics](../electronics/), checks the original inhibit links, and verifies 65,536 nominal requests, 44 witness trials, 76 pulse faults and 136 recorded launch profiles. The host test uses [recorded timing](sync/Phases.csv) and [exported pad data](../electronics/Pins.csv). It also checks 3, 4 and 6 station schedules, CAN FD age and sequence, 6,289 AC pre-arm challenges and all individual dwell sample faults. Changes to native schematics, layouts or RTL require the full replay.

```sh
sh firmware/verify.sh
```

The full replay checks [distributed timing and watchdog connections](sync/boards.py) against the live Control, Power and station loom. Separately it reads the historical Control, Power, Supervisor, SharedStation and ClockHead projects, checks the [probe coordinates](mcu/Access.csv), generates a discrete model from the actual pads, simulates launches, 18 fault incidents and a separate two-leg observer, and checks logic size and inhibited defaults. It runs Cortex-M4 network fixtures and 324 transfer cases with the [plant model](../verification/outer-loop/README.md). To isolate either area, use `python3 -B firmware/sync/check.py --check` or `python3 -B firmware/controls/network/check.py --check`.

Use the versions in [Tools.csv](Tools.csv) and a full Git checkout for the native replay. The [Arm fixture](arm_fixture.py) retrieves only the historical C, headers and linker script needed for each test at `ed542db` and verifies the original records byte for byte. It then tests the working sources under the same flags. The portable check needs no Git history.

* Install KiCad CLI and matching `pcbnew` 9.0.2. The default interpreter for KiCad is `/usr/bin/python3`. Set `KICAD_PYTHON` to use an alternative interpreter with matching bindings.
* Put `arm-none-eabi-gcc`, `arm-none-eabi-objcopy`, `iverilog`, `vvp`, Yosys and ABC on `PATH`. Use Icarus 12 and Yosys 0.52 with its data files. Set `IVL_PATH` only for an unpacked Icarus installation that needs an explicit module path.
* Use the Arm GNU compiler package with libgcc and matching binutils. The Python environment for host tools needs `unicorn==2.1.4` for the Cortex-M4 simulations. Compiler changes may alter the recorded instruction counts.

## MCU boundary

The [MCU check](mcu/check.py) builds each inhibited diagnostic twice in separate temporary directories and compares the bytes. Each revision must match all 26 synthetic readbacks and 36 instruction-level tests. No programming image is stored in the tree. There is no probe interface or hardware readback.

The [historical traces](mcu/Emulation.csv) reproduce on `ed542db`. The [PathSpec traces](mcu/PathEmulation.csv) include the configurable path checks introduced in `1b61712`. On reset, U701 increases from 391,815 to 417,135 instructions and U2202 from 392,125 to 417,912. Each diagnostic grows by 120 bytes. The stack low-water mark moves from 2,384 to 2,992 bytes below SP. The bad CRC runs also take longer. All other recorded fault traces and all exit states agree. See the separate [network preparation comparison](controls/network/README.md#pathspec-comparison). Neither fixture runs the distributed watchdog service loop or demonstrates real-time operation.

In the historical trial Control U701 and Supervisor U2202 use the same diagnostics with separate 64-pin contracts. Each test uses the internal 16 MHz clock assumption, checks the simulated identity and reset registers, and writes only to a mailbox and the stack. Each exit records zero permitted watts. The emulator checks for unexpected writes. A passing result cannot establish silicon timing, isolation, independent shutdown or calibration.

The [station logic](sync/station.v) uses disabled defaults. Even a configured dry P40 trial keeps CK_PHASE_OK low. [phase_hold.v](sync/phase_hold.v) separately holds both logical outputs low. The [LPF](sync/station.lpf) assigns seven pins. The proposed [observer](sync/observer.v) has no fitted pin assignment. Physical timing, vendor fit and hardware fault coverage remain open.
