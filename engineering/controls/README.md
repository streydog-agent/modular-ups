# Inhibited controller implementation

This is host-tested C11 with no drive, flash, relay, access release or CAN transmit path. The only power API returns zero. Use [test.sh](test.sh) with GCC and UBSan. [monitor.h](monitor.h) defines the sample, calibration and receipt records. Never treat these structures as on-wire packets. There is no deployable MCU or FPGA image.

## Clamp sampling

Follow the provisional [U701 mapping](../../l32/electrical/firmware_map.csv). SPI1 on PA5–7 and SPI2 on PB13–15 operate independently in mode 1 at 500 kHz. Capture PC6 and PC7 separately, including both DRDY edges. Hardware must reject an unpowered input. Off-board rail isolation, timebase, SPI completion, ADC readback and stimulus identity are explicit assumptions at the C boundary. Verify these with a scope at temperature before binding the port. Reset, brownout and watchdog must remove drive even with software halted.

[monitor.c](monitor.c) requires distinct clamp serials, version 1 calibration, measured pull-up and series resistance in ohms, C and B offsets in µV and gain corrections in ppm. The synthetic fixture uses 20,000 Ω, 9,980 Ω and zero corrections. Reject bad identity, implausible calibration, loss of external zero or failed Z conversion. Require a cold start for reinitialization. Use an external traceable zero and two known nonzero levels of each polarity per gain. Independently inject open and shorted thermistor substitutes, compare resistance and fit the supplier curve outside this module. The returned NTC is in ohms. No temperature conversion or thermal permission is implied.

Eight 5 ms slots per side follow C C B B C C T T with pairwise discard, challenge subtraction and post-proof harness scaling. Retain the original 3.067 ms nominal conversion, 50 µs wake and 320 µs for 160 serial bits. The provisional 2.80–3.45 ms falling-edge window leaves 1.23 ms for overhead after SPI at its upper edge. Require a new token, exact scheduled slot ID in µs, one valid DRDY handshake and unchanged configuration even for discarded shots. Require two good frames. Call check_age from an independent periodic task with a wrapping 32-bit µs clock. Software times out at 50 ms. Independent 50–60 ms hardware timers must remain outside this code. A frozen in-range value with forged handshakes requires physical stimulation.

## Cold command inspection

[receive.c](receive.c) reads the 48-byte v4 command in [§38](../../references/Battery_Module_Design_RevD.md). It checks CRC-32C, exact next sequence including wrap, masks, unused slots, cold serial order, version, calibration, profile, phase and increasing session. The caller must retain the last session across reset, verify order out of band and enforce manual and dead-state proofs. A nonzero current command during unload is rejected as ambiguous. A missing acknowledgement trips. Until positive decay proof retain the larger of old and new commands at every station.

Use integer µW, unity upper delivery, 46 V, 0.4 mΩ per loop and head, 10 mV uncertainty and 190 mV remaining rise. The 2944 W ceiling bounds head current to 64 A. [Interlocks](interlocks.py) tests separate Python cold dispatch, step readback, VA, line-current and loss vetoes. The C receiver alone cannot validate operating steps. Physical CAN timing, enrollment, periodic timeout source, status decoders, watchdog, contact proofs and disconnection hardware remain open.

## Clock

[profiles.py](profiles.py) checks the disabled cold table against the slot rule, then instantiates 136 RTL simulations with synthetic feedback of 333 ticks. Check offset, 250 ns width, delayed readiness, enrollment loss and sticky fault. The 24 ns sampling latency follows from the stimulus phase. Also run the [incident bench](../../l32/clock/phase_tb.sv). The receive card ends at CLK_RX. Still required are FPGA constraints, CDC and post-route timing, the independent watchdog, gate measurements, SYNCOUT before enable and the no-restart latch. A stalled FPGA oscillator cannot supervise itself.
