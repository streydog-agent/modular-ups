# Keyed S03 load command

[Station interface](LoadEnable.md) · [Control timing](../../../electronics/Control/Sequence.md) · [Offline replay](master.py) · [Native net check](inverter.py)

**Proposed contract for the three-station study.** The keyed station owns the reference and bus command. The inverter has no processor or communication session. The local logic witness defaults to TRIAL=0. No target firmware, positive power setting or operating permission is supplied.

1. Verify a single key, the passive interlock, clock feedback, three compatible stations and fresh local source checks. Reject unknown or repeated participants. S01 is nearest the load. Verify the roster and CAN command at each MCU. A CAN ACK alone cannot prove a station was ready.
2. Send a station-only D2 grant before export. The reply's permitted flag means pre-grant eligibility, independent of downstream PERMIT. S02 exercises the pilot precharge with S3 off. The inverter DC terminals are already connected. Verify first flow, residual, transfer and actual ramp before joining followers.
3. Check S01 U701 PA2 against the commanded plateau, each node's export evidence and the sum of absolute PC4 branch currents. A flat low bus, opposing currents, one stale reply or a changed target must not count as a steady bus. Bound cable drops, ADC errors, unmeasured appliance draw, useful source capacity and response age before setting real thresholds.
4. Only S03 may receive a D3 local grant. U1802 requests S3 only with valid export and permission. Followers continue with D2. The startup idle test ends when the load is applied. Validate continuous regulation separately. Withdraw on loss and require a cold restart.
5. The [revised Control sequence](../../../electronics/Control/Sequence.md#spi1-battery-test-and-inverter) uses SPI1 directly between MCU and FPGA. PA10 marks a fresh grant before PB0 selects the FPGA low. A short status read cannot renew the grant. Apply the D0–D3 test, recovery and run rules from that sequence.
6. At nominal 100 MHz the 160,000-cycle trial expires after 1.6 ms. With the provisional 1.5 ms cadence only 100 µs of nominal spacing margin remains. The 80-clock transfer at 5 MHz takes 16 µs. Confirm arbitration, MCU processing, clock tolerance, jitter, synchronization, worst stale output and time to actual current extinction. A missing final message must be safe.

The [host replay](master.py) uses synthetic values including 48 V, 0.1 V error, 30 mV spread, 50 mA summed idle current and eight samples. These test ordering only. Capacity and live regulation are inputs. The old load ADC, separate RUN timing tests and inverter bank qualification no longer apply. Re-run mixed-source stability, load rejection, reverse flow and battery loss on the revised plant. The physical inhibits remain open.

The host models the D2/D3 path for a previously qualified source. It checks the SPI pin assignments, mode bits, lease and load guards in [Control](../../../electronics/Control/history.v). At `7079565` the seven-bit prefix `0x69` admitted D2 and D3. The [characterization modes](../../../docs/characterization.md) now share a six-bit prefix `0x34` with those two. Bit 33 of the stored inverse distinguishes test from run. D1 must never enable the inverter. The [Control bench](../../../electronics/Control/history_tb.sv) checks D0 through D3, pulse recovery, a follower receiving D3, stale grants and expiry in simulation. The extra `--history` check needs the original Git commit.

~~~sh
python3 -B electronics/Control/check.py --check --full
python3 -B electronics/Interconnect/check.py --check
python3 -B electronics/Inverter/check.py --check
python3 -B verification/distributed/review/master.py
python3 -B verification/distributed/review/master.py --history
python3 -B verification/distributed/review/inverter.py
~~~
