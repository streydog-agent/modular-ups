# #72 · Inhibited review artifacts

**HOLD. No physical programming, assembly or energy authorization.** Two STM32 diagnostics run entirely on synthetic data after reading identity and reset registers. A separate U1802 RTL top drives both logical outputs low. There is no FPGA configuration file or switching firmware. See [programming and calibration records for #73](Programming.md).

## Artifact register

| Target | Inputs | Review product | Boundary |
|---|---|---|---|
| Control R1 U701, STM32G474RET6 | [U701](../../consolidation/source-integration/U701.csv), [L3.2 pin map](../../l32/electrical/firmware_map.csv), [boot](boot.c), [checks](checks.c), [linker](memory.ld), [C11](../../engineering/controls/) | [U701-HOLD-1.1.bin](U701-HOLD-1.1.bin), 6,608 B, CRC-32C 663c5281 | PGND, HSI16 only, 16 MHz PF0 allocation |
| Supervisor R0 U2202, STM32G474RET6 | [MCU](../../studies/controller-architecture/MCU.csv), [actual pads](../../consolidation/controller/Pins.csv), same C and linker | [U2202-HOLD-1.1.bin](U2202-HOLD-1.1.bin), 6,616 B, CRC-32C 9ade075e | HEAD_RET, HSI16 only, 8 MHz PF0 allocation |
| Control R1 U1802, LCMXO2-1200HC-6SG32I | [Package](../../studies/clock-validation/Package.csv), [station locations](../../consolidation/phase/station.lpf), [R1](../../consolidation/source-integration/Nets.csv) | [phase_hold.v](phase_hold.v), fixed low RTL only | PGND, separate 100 MHz local oscillator, vendor fit missing |

[Inputs.csv](Inputs.csv) records 58 principal source, component, native design and model digests. [Artifacts.csv](Artifacts.csv) contains binary hashes, roles, version, pin-contract CRC and origin. [Devices.csv](Devices.csv) assigns one head and three hypothetical station pairs. Counts and zero-based slot labels are a compact desk layout only. Every article lacks an assigned serial, UID, valid calibration and approved stage. No entry constitutes a device readback. [Pins.csv](Pins.csv) contains all 128 MCU pad assignments. The allocation column describes the proposed design. The review makes zero pin writes.

## Rebuild from an unmodified checkout

Use a Linux x86-64 environment with the tools in [Tools.csv](Tools.csv). No probe, serial permission, vendor IDE, network or connected board is used by the tests. Do not enable Python optimized mode. From the repository root run the following complete comparison.

```sh
sh firmware/kit/verify.sh
```

The script calls these commands. Set KICAD_PYTHON to the Python executable with the matching pcbnew bindings if needed. Some Debian builds print repeated image-handler registration messages on stderr.

```sh
python3 -B studies/controls-integration/check.py --check
python3 -B firmware/kit/build.py --emulate
/usr/bin/python3 -B firmware/kit/topology.py
python3 -B firmware/kit/records.py
python3 -B studies/clock-validation/check.py --check
```

The host run compiles temporary UBSan tests, reproduces 17 simulation tables and checks earlier controls. The board run exports KiCad XML in isolation and checks actual pad nets, DNP barriers, selected bias parts, clock traces and [probe locations](Access.csv). It expects 224/809, 15/63, 374/1,037 and 137/324 footprints/numbered pins on Supervisor, front-entry ClockHead, Control and Power respectively. It compares **81, 25, 195 and 15 selected pins** across those designs. Net agreement alone cannot qualify a conductor, assembly or accessible fixture. The RTL run copies earlier sources and benches into a temporary tree and feeds them the R1 export. Two expected HAZARD lines document real coverage gaps. See [clock and witness analysis](../../studies/clock-validation/).

To intentionally regenerate the local MCU products in a separate review tree use `python3 -B firmware/kit/build.py --write --emulate`, then the topology and records commands above with `--write` appended. Run the whole comparison again and review the diff including hashes. Avoid blessing a mismatch by regenerating the expected files in the validation copy.

### Tool provenance

* This run used CPython 3.12.14 for host checks and a separate system Python for KiCad CLI and pcbnew 9.0.2+dfsg-1. Use a dedicated Python environment with `python3 -m pip install unicorn==2.1.4`. The host also needs Bash, a POSIX shell, diff, GCC 14.2 with libubsan, the C standard headers and ordinary build utilities.
* ARM tools come from the Debian [gcc-arm-none-eabi pool](https://deb.debian.org/debian/pool/main/g/gcc-arm-none-eabi/) and [binutils-arm-none-eabi pool](https://deb.debian.org/debian/pool/main/b/binutils-arm-none-eabi/). Use the exact amd64 filenames and SHA-256 values in Tools.csv with their Debian runtime dependencies. The freestanding link needs libgcc from the compiler package. It uses no HAL, Cube firmware, RTOS or newlib. Place arm-none-eabi-gcc and arm-none-eabi-objcopy on PATH together.
* The logic tools are Debian amd64 iverilog 12.0-2+b1 (including vvp), yosys 0.52-2 and yosys-abc 0.52-2. Install their data files and shared libraries. If locally extracting with `dpkg-deb -x`, preserve each package hierarchy, add its usr/bin to PATH and set IVL_PATH to the unpacked usr/lib/x86_64-linux-gnu/ivl. On a normal installation leave IVL_PATH unset. Yosys must locate its own share data and ABC.
* The private workspace also has an unpacked, untracked environment at `/workspace/scratch/ups-kit-tools/env.sh`. In this workspace only, use `source /workspace/scratch/ups-kit-tools/env.sh && sh firmware/kit/verify.sh` from Bash. No external tool binaries are in this directory. Diamond and physical programming tools were not used.

## MCU execution boundary

[build.py](build.py) compiles each Cortex-M4, Thumb, soft-float GNU11 freestanding image twice in fresh directories, compares bytes, fills gaps with 0xff and appends CRC-32C to the final aligned doubleword after the END1 marker. The temporary ELF has a placeholder and is discarded. The binary starts at 0x08000000. A 128-word vector table and a 32-byte descriptor precede code. The descriptor at offset 0x200 contains HOLD, version 0x00010001, numeric role, tag over the role-specific pin CSV including header, HSI frequency, allocated HSE frequency, disabled profile and zero authority. [readback.py](readback.py) compares a local full-size dump against the expected build, descriptor, vectors, digest, CRC and erased tail. [Readback.csv](Readback.csv) records 26 cases, including a recomputed CRC with wrong payload. CRC is an error detector. Independent external artifact custody remains essential.

[boot.c](boot.c) masks ordinary interrupts, reads device registers, checks its own descriptor and CRC and executes stack-only fixtures. It never configures GPIO, clocks, ADC, SPI, timers, CAN or flash, never refreshes a watchdog and cannot load profiles. All exits record zero permission and wait. The synthetic diagnostics cover CRC, dual clamps, missing external zero, freshness expiry, invalid profile, 4,762 / 4,763 mA, 3 ms old commands and failed pickup readback. Both roles deliberately run the same fixture. Neither acquires a real channel.

[Emulation.csv](Emulation.csv) records 36 instruction-level cases under Unicorn 2.1.4. With simulated factory registers both roles reached HOLD and self-test mask 0xff. The reset paths executed 391,815 and 392,125 instructions respectively through the first wait. At an illustrative one instruction per HSI16 cycle these counts correspond to 24.49 and 24.51 ms. There is no cycle-accurate or worst-case timing claim. The complete boot test is unsuitable for a cyclic service deadline. Stores touched a maximum of 2,384 bytes below SP 0x20008000 in addition to the mailbox. The linker permits only the first 32 KiB of SRAM1 and no initialized global data. Emulation rejects every store outside the stack allocation and mailbox. It cannot prove silicon reset, option defaults, timing, debugger behavior or analog response.

The 56-byte mailbox at 0x20000000 holds 14 little-endian uint32 values in order. State, role, silicon ID, flash KiB, package, three UID words, RCC_CSR, FLASH_OPTR, RCC_CFGR, CRC, tests and allowed watts. HOLD is 0x444c4f48. Error codes 1–8 denote device, UID, options, watchdog reset, clock, descriptor, CRC and self-test. Code 10 is the exception trap. Treat every unrecognized, unchanged, stale or partial observation as a failure. A trap can precede mailbox initialization. A startup CRC cannot protect against a corrupted reset vector executing first. Hardware inhibition must precede all processor activity.
