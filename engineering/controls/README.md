# Inhibited controller implementation

This is host-tested C11 with no drive, flash, relay, access release or CAN transmit path. The only power API returns zero. Use [test.sh](test.sh) with GCC and UBSan. [monitor.h](monitor.h) defines the sample, calibration and receipt records. Never treat these structures as on-wire packets. There is no deployable MCU or FPGA image.

## Clamp sampling

Follow the provisional [U701 mapping](../../l32/electrical/firmware_map.csv). SPI1 on PA5–7 and SPI2 on PB13–15 operate independently in mode 1 at 500 kHz. Capture PC6 and PC7 separately, including both DRDY edges. Hardware must reject an unpowered input. Off-board rail isolation, timebase, SPI completion, ADC readback and stimulus identity are explicit assumptions at the C boundary. Verify these with a scope at temperature before binding the port. Reset, brownout and watchdog must remove drive even with software halted.

[monitor.c](monitor.c) requires distinct clamp serials, version 1 calibration, measured pull-up and series resistance in ohms, C and B offsets in µV and gain corrections in ppm. The synthetic fixture uses 20,000 Ω, 9,980 Ω and zero corrections. Reject bad identity, implausible calibration, loss of external zero or failed Z conversion. Require a cold start for reinitialization. Use an external traceable zero and two known nonzero levels of each polarity per gain. Independently inject open and shorted thermistor substitutes, compare resistance and fit the supplier curve outside this module. The returned NTC is in ohms. No temperature conversion or thermal permission is implied.

Eight 5 ms slots per side follow C C B B C C T T with pairwise discard, challenge subtraction and post-proof harness scaling. Retain the original 3.067 ms nominal conversion, 50 µs wake and 320 µs for 160 serial bits. The provisional 2.80–3.45 ms falling-edge window leaves 1.23 ms for overhead after SPI at its upper edge. Require a new token, exact scheduled slot ID in µs, one valid DRDY handshake and unchanged configuration even for discarded shots. Require two good frames. Call check_age from an independent periodic task with a wrapping 32-bit µs clock. Software times out at 50 ms. Independent 50–60 ms hardware timers must remain outside this code. A frozen in-range value with forged handshakes requires physical stimulation.

## Battery draw per module

The [current calculation](current.c) uses separate limits for battery posts, boost input and output branch. Each module has its own hardware specification and battery program. **240 W is a performance target.** No 10 A input, 6 A RMS, 8 A crest or 240 W constant sets the active limits. No production board or pack is qualified.

### Hardware envelope

Supply a revisioned `BoardSpec` for the actual assembly at cold enrollment. Each path needs simultaneous continuous mean, true RMS and repetitive peak ratings already reduced for component tolerances, temperature, coordination and the lowest applicable protection pickup. Include the post path upstream of every auxiliary takeoff, boost inductor and switches, and the branch at its current sensor and interconnect. Check capacitor and switch waveforms separately where their currents differ from the measured path. A device absolute maximum or a fuse nameplate alone cannot supply these ratings.

For each path, use the observed upper bound on zero-mean ripple RMS and the largest positive excursion above mean across the proposed operating range. Compute in whole mA.

```text
mean_allowed = min(mean_rating,
                   floor(sqrt(rms_rating² − ripple_rms²)),
                   peak_rating − positive_excursion)
```

An unverified waveform, zero rating or exhausted headroom blocks a positive request. A hotter operating point can lower each allowable mean further. Use conservative bounds across startup, handoff and recovery. RMS and peak must be evaluated over the relevant component time windows. Independent interruption is still needed for instantaneous faults.

| Bound | Calculation |
| --- | --- |
| Battery | Minimum of the pack rating, BMS or independent protection limit, characterized continuous limit under present conditions and voltage sag limit. Include pack ripple and pulse constraints in the characterization. |
| Output | Multiply the allowable branch mean by the proven lower branch voltage. Use 46 V over the full bus window. A higher minimum requires proof through shutdown. Apply an additional power ceiling only when the assembly has a physical power constraint, including any existing power trip. |
| Converter | Minimum of the verified hot boost mean, the boost waveform limit and the output allowance divided by upper loaded battery voltage and upper conversion efficiency. Use 1000 permille for unity unless a tighter upper bound is proven. |
| System | Minimum of post waveform limit, permitted wiring and contact current, hot input limit and converter allowance plus auxiliary upper current. |
| Total post | Minimum of system, battery and applicable user limit. |
| Boost command | Subtract auxiliary upper current and positive tracking error once. Clip at zero and the calibrated command range. Round down to whole mA. |

`PHYSICAL_POWER` requires a positive `power_mw` derived from an independent constraint. `CURRENT_ONLY` requires an explicit verification that current, component and thermal limits cover this assembly, with zero in the unused power field. A missing mode blocks enrollment. The [output review](../../consolidation/limits/output/) must support any change to a physical guard. The modeled output allowance assumes forward transfer. Bound energy released from storage independently before crediting a transient.

### Per-battery program

At cold enrollment supply an authenticated, revisioned program associated with the station serial, pack ID and profile ID. Match it to the independent reference roster. The receiver compares values and depends on the caller for authentication, persistence and rollback prevention. No CAN command can set a rating or program.

| Policy | Meaning |
| --- | --- |
| `USE_QUALIFIED` with `programmed_ma = 0` | Apply the hardware and pack limits, with no user reduction. |
| `USER_LIMIT` with a positive value | Limit **total battery draw** to at most that value in mA. A higher value cannot override any hardware or pack limit. |
| `USER_LIMIT` with zero | Disable this pack. Keeping the other stations in service requires independent isolation of all takeoffs, zero post current and the enable bit clear. The tee still carries downstream power. |

Changing the program or hardware specification requires a new cold session. A live reduction in pack capability or revocation invalidates an unsafe pending command immediately.

Use [Rev D §§18 and 40](../../references/Battery_Module_Design_RevD.md) with the revised branch limits. In mV, mA and mΩ the sag ceiling is `I_low + floor(1000 × (V_low − max(V_profile_min, V_floor) − V_margin) / R_high)`. Reject a point below the protected floor or an observed upper current above the new limit. A voltage step can tighten the continuous limit. It cannot qualify a pack.

### Evidence and expiry

1. At cold enrollment match station, battery and profile identifiers to an independently verified [admission record](../BASELINE.md#battery-admission). Require chemistry, series count, condition, cell protection where applicable, pulse and continuous discharge data, BMS behavior and permitted wiring. A pack swap requires fresh enrollment.
2. Establish continuous capability across temperature, state of charge, health and duration. Use stable, time-aligned post voltage and total current before and after a load reduction. Bound effective resistance at matching time horizons, for example 100 ms, 1 s and 10 s. Reject moving baselines and steps inside measurement uncertainty. Never use a BMS trip as the characterization endpoint.
3. Supply an independent local `Evidence` record per station for each session and sequence. The caller must bound the interval through timeout and decay, including voltage recovery, calibration error, temperature, all auxiliary loads and any change in control range. Require matching board ID and program revision, verified fresh data, no revocation and `age_us < valid_for_us`. The caller provides these proofs, including the evidence lifetime and a trusted independent clock.
4. [receive.c](receive.c) latches rejection on stale, missing, inconsistent or inadequate evidence. Preserve the largest still-possible current, original tracking error, highest input voltage and efficiency, and lowest output voltage across command changes until decay is confirmed. A lower limit that invalidates a pending command requires independent shutdown. The software latch cannot interrupt current.

The [examples](Current.csv) and [tests](test.c) are synthetic. Board 10 reproduces the earlier illustrative 10 A path and 216 W guard. Board 11 assumes different hardware, with a 6.5 A hot branch mean at 46 V and no separate power constraint. Its 12 A pack permits an 11.1 A boost request after 0.8 A auxiliary draw and 0.1 A tracking uncertainty. Setting the pack program to 7 A reduces the request to 6.1 A. The earlier Control B comparisons in [ProfileCommand.csv](../../consolidation/boost/ProfileCommand.csv) show why the existing board cannot be assigned that range. `branch_mean_mA` reports the waveform and thermal bound before any separate power constraint. `branch_mW` reports the resulting upper allowance rounded down for display. Neither is guaranteed delivery. The archived [dispatch study](../../l32/dispatch/rating.py) retains its original assumptions for reproduction.

### Independent pack pickup

The calculation above is the pre-trip budget. Before accepting any active station, `inspect` also requires verified pack setting, watchdog, readback, auxiliary interruption and worst-case arrest evidence from outside the command frame. The highest possible pending draw must fit `nontrip_ma` and `arrest_ma` must respect both battery and user limits. These tests are separate from the board limits. The synthetic [Control C 7 A scenario](../../consolidation/limits/pack/README.md) starts with a 6.1 A arithmetic boost cap. The assumed uncalibrated trip spread leaves 5.662 A total below pickup and thus 4.762 A boost command. The receiver accepts that command in the fixture and rejects 4.763 A. Real measured bounds must replace these assumptions.

## Cold command inspection

[receive.c](receive.c) reads the 48-byte v4 command in [§38](../../references/Battery_Module_Design_RevD.md). It checks CRC-32C, exact next sequence including wrap, masks, unused slots, cold serial order, version, calibration, profile, phase and increasing session. The caller must retain the last session across reset, verify order out of band and enforce manual and dead-state proofs. A nonzero current command during unload is rejected as ambiguous. A missing acknowledgement trips. Until positive decay proof retain the larger of old and new commands at every station.

Accumulate 64-bit µW rounded up per branch with the verified upper efficiency, a 46 V trunk floor, 0.4 mΩ per loop and head, 10 mV uncertainty and 190 mV remaining rise. The 2944 W ceiling bounds head current to 64 A. [Interlocks](interlocks.py) tests separate Python cold dispatch, step readback, VA, line-current and loss vetoes. The C receiver alone cannot validate operating steps. Physical CAN timing, enrollment, periodic timeout source, status decoders, watchdog, contact proofs and disconnection hardware remain open.

## Clock

[profiles.py](profiles.py) checks the disabled cold table against the slot rule, then instantiates 136 RTL simulations with synthetic feedback of 333 ticks. Check offset, 250 ns width, delayed readiness, enrollment loss and sticky fault. The 24 ns sampling latency follows from the stimulus phase. Also run the [incident bench](../../l32/clock/phase_tb.sv). The receive card ends at CLK_RX. Still required are FPGA constraints, CDC and post-route timing, the independent watchdog, gate measurements, SYNCOUT before enable and the no-restart latch. A stalled FPGA oscillator cannot supervise itself.
