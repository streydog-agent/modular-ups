# #15 · Two floating clamps and the head meter

**Host fixture only · HOLD.** Run `python3 -B studies/controls-integration/check.py --check` from the repository root. The [C11 acquisition code](../../engineering/controls/monitor.c) consumes the emulated peripherals in [clamps.py](clamps.py). These test serials and readings have no physical validity. The [inhibited MCU build](../../firmware/kit/) makes no peripheral writes.

## Control R1 contract

| Path | U701 pads | Control boundary in order |
|---|---|---|
| P | PA5–7 AF5 SPI1, PB0, PC6 EXTI6, PB10, PC8, PGND | J7501–08 carry SCLK, DOUT, DIN, CS_N, DRDY, DIAG, PULSE and return |
| N | PB13–15 AF5 SPI2, PB12, PC7 EXTI7, PB11, PC9, PGND | J7511–18 follow the same order |
| Proof | PB4 MON_PROOF_OK via U712, PB7 MON_HARD_OK, PC13 MON_FAULT_N | J7608 PROOF_OK and J7613 EXT_OK require independent fail-low sources |
| Expiry | PA4 WD_KICK to U604, PA10 CMD_FRESH to U605 | [Combined timing](../controls-integration/Watchdogs.csv) includes late delivery failures |

The two headers end at logic-side boundary pads. Control R1 lacks the two complete isolated ADS1220 front ends, independent raw-temperature paths and frame timers. Per [Rev D §§06–08,22](../../references/Battery_Module_Design_RevD.md), assign one ISOW7741 per island with 5 V input and 3.3 V VIO. Keep VISOOUT and VISOIN local, VSEL to its own GND2, each floating return separate. Use dedicated fail-high DRDY isolation, independent undervoltage and reference proof and independent fail-low raw TEMP_OK. Verify startup, fault injection, leakage and alternate returns. Never land a raw jaw on a J75xx logic input. Reverse physical AIN0/1 order on N. DIAG stays low outside an isolated test.

Reset leaves software passive. R782/R783 pull CS_N high. R780/R781 and R708/R709 hold proof and challenge signals low. Check differential pull behavior through every power order, both isolation directions and UCPD dead-battery loading. Reject low, stuck or extra DRDY transitions. Before simultaneous capture, independently initiate one side with the other idle under an isolated fixture and verify only the addressed capture responds. The simulator models that observation as a channel map. Two coincident active edges cannot prove which sensor sent them.

## Timing and freshness

[Slots.csv](Slots.csv) records two distinct ADC timebases, calibration IDs, 24-bit signed data, register readback, explicit START time and retained tokens. Use mode 1 in the future port. At the proposed 100 MHz peripheral clock an ordinary STM32 SPI divider cannot yield exactly 500 kHz. The conservative model uses /256 or **390.625 kHz** on two independent engines. One 5 ms slot allows 112 serial clocks before conversion ends, 64 after, two 20 µs service gaps, 0.2 µs interchannel offset and a 2.800–3.450 ms START-to-fall interval including wake. This includes a 24-bit stale drain, WREG, two RREGs and the 24-bit data read. At the upper edge the slow side finishes by 3.941 ms. Require two rising returns after separate falls, one per channel. The identity trial and power-on reset precede token zero. Prove all CS timing, wake, ADC settling and isolation delays at speed and temperature.

Use a fresh Z and traceable external zero, then two C C B B C C T T frames, discarding first shots. Require bracket agreement within 5 mV, contact magnitude below 55 mV, B from 100 to 310 mV and the corrected challenge step from 145 to 250 mV before reporting contact drop. Display the harness correction only after proof. Reject expiry at 50,000 µs counted conservatively from the last T slot start, including wrap. [Incidents.csv](Incidents.csv) adds 62 side-specific trials including accepted endpoint timings. Power, reference and raw temperature proof failures are synthetic inputs. A perfectly repeated in-range signal with convincing handshakes requires physical challenge.

Each side needs a separately powered 50–60 ms retriggerable frame timer. [Expiry.csv](Expiry.csv) allows one last valid frame after a persistent opening just as the retained B slot begins. With a 3.990 ms completion allowance and a 60 ms timer this leaves **16.010 ms** to inhibit gates within 100 ms. This relies on the next retained B detecting the opening. A bridged contact, missing return or forged challenge invalidates that assumption. Inhibit independently and keep both timers out of firmware authority.

## #26 injection and uncertainty

[Uncertainty.csv](Uncertainty.csv) uses worst signs after calibration. Allocate 20/100 µV residual offset and 10/50 µV noise for C/B, 1 nA imbalance through 9.98 kΩ, 500 ppm residual gain and quantization plus 2 µV integer allowance. At 1 mV the trial bounds are 957–1,043 µV before harness correction. Independent challenge-minus-bracket error must include both terms. For T take ±0.0005 in ratio, ±20 Ω pull-up and ±10 Ω measured series uncertainty. The 3,020 Ω and 27,348 Ω endpoints fail after uncertainty. Reject overlap with a boundary. Obtain a supplier curve and mounted thermal calibration before temperature inference. No corrected temperature shifts a raw comparator threshold.

Under separate #26 approval use two traceable, floating simulators. Capture every slot and both sides for each lead open, short, swap, reset, lost reference, invalid register and missing rail, including just after a retained shot. Record both polarities at zero and at least two nonzero values per gain, two temperature extremes and an interior point, fixture ID, uncertainty and UTC expiry in [Calibration.csv](../../firmware/kit/Calibration.csv). Repeat zero at the jaw end. A missing record, unbounded warmup, drift outside allocation, missed fault or any permit blocks progression.

## Supervisor R0

[head.py](head.py) and [Head.csv](Head.csv) exercise U2103 MCP3204 mode 0 through U2101. CH0 scales by 20.06. CH1 and CH2 use half-rail bias and 10 mV/A, CH3 uses 250 mV/A. With the same slower clock, four 24-bit transfers plus 2 µs gaps take 253.76 µs of 500 µs. CH0 is already 190.32 µs old at the fourth read. Store distinct timestamps. Reject clipping, rail/reference disagreement, duplicate or out-of-order channels, stale scans and forbidden polarity. The examples are quantization checks. Validate reference loading, aliasing, channel skew against real slews, summed and load signs, synchronized sample windows and the outer loop before using the meter for dispatch.
