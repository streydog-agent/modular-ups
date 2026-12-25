# Control phase and hard enable logic

**HOLD for offline review.** JP602 is an unfitted 0603 position. Its two nets are separate. PWM_DRV only reaches that position. R8309 on Control and R607 on Power hold EN_PWM low. The FPGA default profile synthesizes both outputs low. No programming image, operating approval or automatic restart is provided.

The [parts list](parts.json) drives the Control generator. This revision replaces the preliminary M18 TQFP concept with a [MachXO2-1200HC-6SG32I](https://www.latticesemi.com/view_document?document_id=38834) and implements the [existing phase core](../../l32/clock/phase.v) through [station.v](station.v). Each station has a fixed cold-programmed slot. Missing batteries leave vacancies. The common 100 kHz broadcast comes from the controller. The local 100 MHz oscillator times delays and pulse widths. No station drives the broadcast.

## Physical wiring

| Part or pad | Control signal | Connection |
|---|---|---|
| X1801.3 → U1802.4 | XO_100M | PL9A, PCLKT3_0 |
| U1801.3 → U1802.5 | CLK_RX | PL9B, isolated broadcast receiver |
| U1802.12 → R1801 → J675 | CLK_TX_S → SYNCIN | PB9B, 33 Ω series to U501.40. U1803.2 observes this node on Control |
| J681 → U1807.1/.6 → U1802.11 | SYNCOUT → CLK_FB | PB9A, buffered U501.41 |
| U1802.13 → U617.1 | CK_PHASE_OK | PB11A, registered qualification, 2.2 kΩ pull-down |
| U612.5 → J672 and U1802.14 | UVLO_D | PB11B, standby permission to U501.10 |
| U1806.2 → U1802.20 | CLK_RST_N | PR5D, local supervisor |
| J674 → U1807.3/.4 | NFAULT_D → DRIVE_OK | U501.27 through Schmitt input |
| J673, J682 | EN_PWM, FAST_TRIP | U501.39 and the independent trip path to Q570 |
| TP8310 through TP8313 | TMS, TCK, TDI, TDO | U1802 pins 29, 30, 32, 1. Use local PGND and V3V3 sense under isolation |

Lattice [pin table](https://www.latticesemi.com/view_document?document_id=39442), QFN32 column, and [BSDL](https://www.latticesemi.com/view_document?document_id=51664) establish the pin order. The [package drawing](https://www.latticesemi.com/view_document?document_id=213) has a 5 × 5 mm body, 0.5 mm pitch and 3.4–3.6 mm exposed pad. The footprint uses a 3.45 mm center pad 33 on PGND. Check its stencil, thermal vias and land pattern with assembly engineering. Retain JTAG, leave unused configuration ports inactive and verify programmed weak pulls in the actual tool. U1803 uses WireHands:DCU0008 with TI DCU lands 0.85 × 0.30 mm and 3.1 mm row spacing.

## Permission sequence and vetoes

The cold sequencer and roster authority remain external. They must check the image, position, count, measured feedback timing, physical polarity, all power rails, branch isolation, gate state and safe discharge before authorizing a new cycle. The logic inputs take local V3V3 CMOS levels referenced to PGND. Allocate at least 0.5 mA source and sink, high within 0.2 V of the rail and low below 0.2 V. Keep inputs inactive through unpowered, partial-power and service states. No 5 V control inputs are allocated.

1. Clear system faults under independent isolation. POWER_OK at TP1207, HARD_OK at TP1304 and ENROLLED at TP8314 each default low. INPUT_LOSS at TP1311 defaults high. BR_CLEAR must return low. A high BIAS_OK and released CLK_RST_N are required. The earlier U634 OR chain combines FAST_TRIP, BRANCH_TRIP, CK_LOST and INPUT_LOSS as FAST_PLUS.
2. U507 requires all four high permissions, CLK_RST_N, inactive BR_CLEAR and inactive FAST_PLUS. Only a subsequent rising edge on AUX_ARM at TP8315 can set U612 channel 1 and raise UVLO_D. This path does not depend on nFAULT or the returning clock. The [LM5170-Q1](https://www.ti.com/lit/ds/symlink/lm5170-q1.pdf) §§8.3.2, 8.3.14 and 8.3.16.1 describe standby with outputs disabled. R521 at 10 kΩ suppresses the internal MOSFET failure check. Standby then takes about 300 µs. R522 and R524 park the breaker pins. The loss of that failure check requires independent protection.
3. U1802 waits 131072 oscillator ticks (1.311 ms) before cold phase acquisition. A sampled UVLO_D loss consumes the attempt until local reset. After 64 launches for settling and 16 qualifying returns, U617 combines registered CK_PHASE_OK, independent CK_WD_OK and CLK_RST_N into CLK_OK. No return in standby keeps permission low. FB=333 in tests represents a 3.30 µs proxy including subsequent capture latency. Physical calibration is mandatory.
4. RUN_OK requires UVLO_D, CLK_OK and DRIVE_OK. A rising edge on RUN_ARM at TP8316 sets U612 channel 2 only with RUN_OK. A subsequent PWM_REQ edge at TP1351 stores CLK_OK and HARD_OK qualification in U631. PWM_DRV requires that held proof, the request and the U612 run latch. A PWM_REQ drop alone temporarily inhibits output and leaves permission stored. A system disarm must also withdraw HARD_OK. Keep request and arm strobes separate and away from clear transitions. Check pulse widths, recovery, hold and asynchronous races on hardware.
5. Clock loss clears the run latch directly and U632 reports CK_LOST while proof is held. Loss of any U507 condition clears standby and run. NFAULT_D alone clears run, and can leave standby high. The outer sequencer must withdraw HARD_OK and lock out fresh arms on faults. A BR_CLEAR, a local brownout or a new image cannot be allowed to clear the independent system trip. Validate all-source shutdown under battery removal.

## Evidence and open checks

Run from this directory with Python 3, Icarus Verilog and Yosys 0.52 including ABC. The optional IVL_PATH variable selects the Icarus backend directory.

```sh
python3 -B design.py
python3 -B screen.py
python3 -B verify.py --board
bash ../../l32/clock/simulate.sh
```

Use `--board --pins-only` for the quick comparison against the exported [board nets](../review/Nets.csv). [verify.py](verify.py) builds discrete gates and registers from package pin numbers and the existing U631–U634 nets. [station_tb.sv](station_tb.sv) drives the RTL with ideal feedback, ordinary zero-delay logic and a retriggerable watchdog model. [Incidents.csv](Incidents.csv) covers 18 single incidents plus repeated starts in the testbench. A zero is a combinational or asynchronous response in the model. It carries no real timing guarantee. Tested feedback loss after a valid pulse dropped PWM_DRV in 9.79 µs. Oscillator stoppage high dropped it in 27.095 µs and can stretch the last SYNCIN pulse beyond specification. An independent shutdown must tolerate this and possible free running.

[Synthesis.csv](Synthesis.csv) shows 89 flip-flops and at most 262 LUT equivalents counting two per CCU2D in the sampled nonblank profiles. The part offers 1280 LUTs. Yosys did not apply [station.lpf](station.lpf). Complete vendor pin, bank, configuration, placement, routing, CDC, reset release, 100.01 MHz timing, power and output edge checks before considering a programming image.

[Limits.csv](Limits.csv) distinguishes logic timing, line decay and voltage estimates. The fast trip gate path screens at 380 ns before U501's typical 2 µs enable filter. HCS values use 2 V delay maxima as sizing proxies at 3.3 V. Check loaded VOH and VOL especially U612 driving 10 kΩ UVLO with a 2.6 V rising limit. The available 0.535 V includes output drop and ground displacement. No 3.3 V timing or loaded drive guarantee is inferred from the 2 V and 4.5 V rows. Confirm EN1, UVLO, nFAULT, command discharge and gate turn-off independently with real wiring and worst load. Clock supervision cannot replace current or voltage protection.

* [U1807](https://www.ti.com/lit/ds/symlink/sn74lvc2g17.pdf) tolerates the weak nFAULT pull-up and slow edges. At high rail the SYNCOUT margin is only 159 mV using interpolation of rising thresholds. Require guaranteed thresholds or redesign after tolerance review. Include receiver leakage in the R521 signature test. A broken SYNCOUT wire alone floats the receiver. Test false feedback, idle bias, cross-coupling and the actual gate phase. The 100 kΩ NFAULT_D pull-down gives a 14.6 µs open-wire example for 50 pF. Check Q570 leakage and actual line capacitance.
* [U1803](https://www.ti.com/lit/ds/symlink/sn74lvc1g123.pdf) with 18.2 kΩ and 1 nF screens at 15.4–27.0 µs only for assumed K = 0.9–1.4. Prove 12–30 µs timeout, continuous retrigger and absence of spurious pulses across temperature and tolerances. It sees local SYNCIN. A broken link can disconnect U501 despite a valid local train. A plausible wrong phase or coincident free-running return can pass. Verify detector coverage before claiming synchronism.
* [X1801](https://abracon.com/Oscillators/ASEseries.pdf) requires 3.135–3.465 V, 15 pF maximum load and up to 25 mA. Include ±3 ppm first-year aging in addition to ±50 ppm. [U1806](https://www.ti.com/lit/ds/symlink/tlv809e.pdf) A29 has a 130–270 ms reset delay and 2.93 V threshold. Its falling response can take 50 µs under the specified overdrive. Independent POWER_OK must cut permissions before V3V3 exits valid range. Budget rail ramp and hold-up. Use the [Lattice checklist](https://www.latticesemi.com/view_document?document_id=39095) Tables 3.1 and 6.1. Eight 100 nF capacitors and one local 4.7 µF reservoir are present. The recommended additional two 10 µF core capacitors and 10 µF per active bank need power-distribution review and integration.
* Gate references include [U507](https://www.ti.com/lit/ds/symlink/sn74hcs21.pdf), [U612 and U631](https://www.ti.com/lit/ds/symlink/sn74hcs74.pdf), [U617](https://www.ti.com/lit/ds/symlink/sn74hcs11.pdf), [U1805](https://www.ti.com/lit/ds/symlink/sn74lvc2g04.pdf), [U632](https://www.ti.com/lit/ds/symlink/sn74hcs08.pdf) and [U634](https://www.ti.com/lit/ds/symlink/sn74hcs32.pdf).
