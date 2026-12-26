# #73 handoff · Device identity, programming and calibration

**Review plan only. All articles on HOLD.** No stage, adapter, write, power-up or hardware procedure has been approved. The two review binaries never enable outputs. U1802 has no device image. Do not substitute a development board, an earlier pin map, a simulated profile or a convenience jumper.

## Stage control

| Decision | Work product needed before any dependent operation |
|---|---|
| Through #25 | Offline rebuild, selected assembly revision and serialized lot authorization. Approve the actual isolation diagram, adapter drawings, power limits, measurements and recovery procedure separately. No probe operation in this package |
| #26 | Only the approved instrument population may be considered. Preserve all omissions. Inspect first. A separate written scope must name each permitted device, image and protected bench operation. A source absent from the instrument population has no programming step |
| #27 | Bind actual board, population, firmware and raw calibration identities to tested interlock and fault proofs. No gate or power test can use an assumed positive observation or this firmware |
| #28–29 | Require an independently reviewed, separately released test configuration for any contained source or fault work. Include calibrated phase witnesses, clamp challenges, local cutoffs, slew limits and actual shutdown timing |
| #30 | Freeze evidence for the exact single assembly before replication. Any replacement, slot move, FPGA profile, option, calibration, software or pickup change invalidates affected evidence and requires review |
| #31–32 | Revalidate every serial and physical position in the approved chain. Require fresh cold commissioning, interlocks, idle and loaded timing, bus traffic, loss and load-rejection evidence. No automatic restart or live reassignment |

Preserve the five [Control openings](../../consolidation/source-integration/Population.csv) JP602, R535, R546, R8405 and R8408. Confirm JP602 separates PWM_DRV from EN_PWM and independently check R8309 and Power R607. Keep [Supervisor R0](../../consolidation/controller/) R2627, R2628, R3120–23 and R3220–23 absent and Field R5016 open. Record microscopy and isolated continuity evidence. A physical short, uncertain DNP or unverified independent barrier blocks connection. Remove all battery, bank, load, inverter and inter-board power paths and verify absence of residual energy and alternate feeds. Isolate service grounds, shields and instruments. An approved fixture would have to bound available power independently and hold inhibit throughout reset, absence of application code and tool failure.

## Adapter review

[Access.csv](Access.csv) gives absolute KiCad coordinates in mm, viewed from above with X to the right and Y down. Use the actual lands and an asymmetric keyed jig with mechanical stops, pin-by-pin continuity, short detection and independently verified clearances. A land is not a header. The candidate STM32 tooling is an STLINK-V3SET with B-STLINK-ISOL and STM32CubeProgrammer. Actual hardware compatibility, isolation rating, software version and pin translation require separate review. Use target-sensed 3.3 V logic only, with probe supply outputs disconnected. Prevent phantom power through every signal. No probe should join HEAD_RET, PGND, BUS_RET, AUX_R or an isolated clamp reference.

| Device | Contact order and orientation | Notes |
|---|---|---|
| U2202 | F.Cu J2201 pins 1–6, X 125.5 to 134.5 at Y 80, pitch 1.8 | Rectangular pin 1 HEAD_3V3 sense, SWDIO, HEAD_RET, SWCLK, NRST, HEAD_RET |
| U701 | F.Cu TP7301–05, X 145.9, Y 83.8 to 91.2, pitch 1.85 | SWDIO, SWCLK, NRST, V3V3 sense, PGND |
| U1802 | B.Cu TP8310–13, X 133.5 to 141.0 at Y 76.4, pitch 2.5 | Mirror X when looking from below after flipping on a vertical axis. TMS, TCK, TDI, TDO. Separate isolated local V3V3 sense and PGND required. No clock or data drive approved |

Use SWD only on PA13/PA14 with dedicated NRST for the STM32 proposal. Avoid full JTAG and SWO because PA15, PB3 and PB4 overlap other functions. Reserve independent local JTAG for a future qualified Lattice Diamond Programmer and compatible isolated interface. Retain FPGA JTAG access. Do not issue boundary-drive tests, set protection fuses, disable recovery or infer safe pin states while erased. No U1802 program, checksum or readback can be accepted until [vendor fit, timing and independent gate evidence](../../studies/clock-validation/) are reviewed.

## STM32 option and clock record

Check [DS12288 Rev 6](https://www.st.com/resource/en/datasheet/stm32g474re.pdf) tables 12–13 and [RM0440 Rev 9](https://www.st.com/resource/en/reference_manual/rm0440-stm32g4-series-advanced-armbased-32bit-mcus-stmicroelectronics.pdf) §§2.6, 3.7.8, 7.4, 47.6 and 48 against the actual die revision and errata. Verify LQFP64 marking, silicon family 0x469, flash 512 KiB, package code 0 and all three UID words. A single family identifier cannot distinguish the boards.

Read and archive all option and protection registers **without changing them**. The diagnostic requires `(FLASH_OPTR & 0x3cd907ff) == 0x3cc904aa`. This selects bidirectional PG10 NRST (11), nBOOT0, nSWBOOT0 and nBOOT1 high with PB8 physically low, dual bank enabled, alternate boot bank disabled, software-selected WWDG and IWDG, BOR level 4 and RDP level 0 (0xaa). This is an expected pattern for the review fixture. No option provisioning routine exists. Check unmasked bits independently. Block a mismatch. Do not erase to clear protection or alter option bytes, security, OTP, bank layout or reset pins. Unexpected ROM boot is possible on an empty device. External barriers must work with blank, corrupt or incorrect code.

Both review roles require the HSI16 reset selection and prescaler. WWDG or IWDG reset flags stop boot. No watchdog reset or refresh path exists in the image. Future timing studies assume PF0 external bypass, PF1 unused. Control X701 16 MHz divided by 4 and Supervisor HSE8 8 MHz divided by 2 would each yield 4 MHz, multiplied by 50 and divided by 2 for a 100 MHz trial. Validate regulator range, flash wait states, AHB/APB, timer doubling, FDCAN clock, oscillator tolerance, clock loss, brownout and reset order before any future port. No PLL change occurs here.

Check UCPD dead-battery loading after reset. High PA9 or PA10 can activate approximately 5.1 kΩ pull-downs on PB6 or PB4. These touch local proof, permit or UI functions. Observe all rail orders. Verify recessive TX with PA12 high, CS_N high, every active-high power request low and all floating proofs treated invalid. On U2202 enforce external inhibition of PB13 LIMIT_CMD and external fail-low behavior plus freshness on PB14 LIMIT_ECHO and PD2 INV_PROOF. U701 PA4 and PA10 strobes stay absent. The [command timer](../../studies/controls-integration/) fails the late-arrival example.

## Proposed acceptance sequence for an individually approved diagnostic

1. Open an independent copy of [Traveler.csv](Traveler.csv) and [Devices.csv](Devices.csv) for the actual approved variant. Bind PCB and station serial, UID or IDCODE, board revision, position and count, zero-based fixed phase slot, image version and SHA-256, actual measured feedback, board and pack limit revisions, program word, inverter identity, both clamp IDs, calibration and previous session floor. The compact placeholders are never enrollment credentials. For count 14 use slot = 5 × (position − 1) modulo 14, otherwise position − 1. The long chain remains excluded.
2. Verify authorization, approved probe/tool versions, power-domain isolation, hard stops, contact order, all applicable DNPs and two-person identity comparison. Under the approved procedure use connect-under-reset and read identification and options before any write. Stop on uncertain identity, prior nonblank contents, read protection, unsafe reset or missing evidence. Preserve existing data and acquire separate approval for recovery.
3. The approved traveler would have to identify one exact binary from [Artifacts.csv](Artifacts.csv), origin 0x08000000 and full length. No automatic run, bank swap, mass erase or option action. Require a blank check and independent verify after any authorized transfer. Freeze access on interruption. Obtain a separate full 524,288-byte dump from flash base. Keep the probe report, option snapshots, hashes, operator, witness and UTC. No transfer command is provided here.
4. The following **file-only** examples compare existing dumps. Choose the role from independently verified board identity. Recheck the trusted manifest and compare every byte including the erased tail. A swapped but self-consistent image can pass its own startup on either MCU. Independent board-role checks are essential.

```sh
python3 -B firmware/kit/readback.py U701 path/to/source-full.bin
python3 -B firmware/kit/readback.py U2202 path/to/head-full.bin
```

5. Before any separately approved diagnostic reset, verify all hard barriers again. Demand a fresh [mailbox](README.md) showing the exact role, UID, matching CRC, self-test 0xff, HOLD and zero permission. Capture silent interfaces, absent strobes and zero drive across reset, fault and loss of service. Repeat under isolated observation after probe removal. A missing or stale record, wrong options, unexpected signal, data mismatch or independent fault means quarantine. Do not retry into an energized path.

## Calibration and recovery

[Calibration.csv](Calibration.csv) contains blank channel records. Keep raw signed readings and unrounded timestamps, reference standards, calibration interval, test temperatures and raw-file digest in an approved external immutable archive indexed by PCB serial and UID. Include fixture and instrument IDs, UTC limits, profile and version, uncertainty, pass limits, independent reviewer and disposition. The HOLD builds store no profile, credentials, calibration or session in MCU flash. Any future storage scheme must reject partial writes, duplicates, expired data and rollback and preserve the independent stop through power loss.

* Use the [two-clamp acquisition plan](../../studies/acquisition/) with independent floating standards, addressed DRDY challenge, external zero and documented C/B gains, offsets, lead series, pull-up and raw temperature proof. Check the four U2103 channels for polarity, reference, clipping, gain, skew and time alignment.
* Correlate calibrated post and branch currents at zero and multiple signed points with physical shunts and ADC taps. PC2 and PA3 have 10 kΩ/1 nF tees and PC4 receives a 22 kΩ/22 kΩ divided BR_I. Verify settling, reference and scale error. Compare TP8403–05 to the independent [U531 envelope](../../studies/pack-supervisor/). Raw protection must remain independent of all firmware corrections.
* Keep [phase](../../studies/clock-validation/) timing results bound to actual oscillator, board, wire order, count, slot, loading, independent timebase and captures. A synthetic FB of 333 is inadmissible. A missing instrument or failed measurement blocks enrollment.

On a failed update, unsafe boot or inconsistent ledger preserve the fault, remove power under the approved shutdown procedure and quarantine the article. Retain the pre/post records. Recovery requires separately authorized isolated access under reset with the exact reviewed inactive artifact for that assembly, full comparison and reinspection. Never restore old session floors, stale profiles or a previously active image automatically. Recalibrate and repeat affected stage reviews before reuse.
