# #17 · Integrated cold observer

**HOLD · no transmitter, drive or authorized watt.** This experiment combines [clamp acquisition](../acquisition/), [U531 receipts](../pack-supervisor/), [cold CAN](../cold-session/), [dispatch](../dispatch/), [phase checks](../clock-validation/) and [C11 supervision](../../engineering/controls/). In the host experiment every source remains physically off. All purported readings, signed-off identities and acknowledgements are synthetic. [Target binaries](../../firmware/kit/) run a smaller, one-shot self-test only.

## Reproduce

Run `python3 -B studies/controls-integration/check.py --check` at the repository root with Python 3.12, a C11 compiler and UBSan. Omit `--check` only to regenerate the 17 CSVs in this group. [host.py](host.py) compiles the unchanged C sources and static assertions for every exchanged structure size and member offset in a temporary directory. [check.py](check.py) also runs the original host, interlock and pickup regressions. Baselines include 448 acquisition injections, 63,303 limit cases, all 384 individual command bit flips, a 4.509 kW overflow attempt, 2,047 stop combinations, 80 inverter comparisons and five pickup tests. The complete offline verification including RTL and firmware is in [verify.sh](../../firmware/kit/verify.sh).

## State contract

| State | Required evidence | Transition |
|---|---|---|
| COLD | Deliberate edge, all contacts open, energy proven dead, fault clearance, greater session, physical order, acknowledged indices, healthy through-poles, calibration and limit matches | Fail to LATCHED on any omission. Synthetic cold validation ends 90 ms into fixture time |
| OBSERVING | Two valid clamp frames per station, 1,200 U531 cycles, current matching off-state receipt, valid preflight status and diagnostic, independent safety proofs and maintained identity | Accept an in-memory comparison only. Recheck first command and periodic age even without any packet. No contact movement or demand output |
| LATCHED | Any bad identity, event, supply loss, missed proof, time reversal, excessive age, disagreement, invalid vector, stale echo, lost station or physical break | Remove hypothetical demand, latch both receivers and preserve prior reservations. Restoration of the signal cannot clear the stop. A fresh observer needs an independent cold reset and later session |

[integration.py](integration.py) compares board, station, profile, pack, calibration and both clamp IDs, programmed current and policy revision, MCU firmware, count, position, phase slot, image and feedback expectation, installed inverter and all fixed board ratings. Phase constants and labels in the fixtures have no approval. A 14-station case uses step five and keeps empty slots in place. Simulated long-chain safety votes are deliberately forced healthy for adverse arithmetic trials. The [line model](../clock-validation/) vetoes both 14 and 16 in the actual proposal. Independent [rail vetoes](../dispatch/Auxiliary.csv) likewise remain in force.

[Transitions.csv](Transitions.csv) gives 176 state observations. The first time column is the attempted observation, the second the last processed tick. The initial 7 A fixture accepts 4,762 mA and rejects 4,763 mA. Its reduction to 1,000 mA holds the 4,862 mA upper reservation. A hypothetical 2 ms measured decay interval, an unchanged vector and an echo sampled after that interval are all required. The 20 ms heartbeat and 21 ms measurement permit reduction to 1,100 mA at 111 ms on the fixture clock. Prove a longer dwell if required. C inspection runs on a copy. No pending receipt is committed until the extra path, tap, hardware and readback checks pass.

A 2,999 µs old first command expires one microsecond later. An isolated clamp expiry at 130 ms trips despite timely command and heartbeat. Trials cover missing acknowledgements, restart and rollback, proof loss with attempted restoration, stale identity, user reduction, bus-off, inverter mismatch, clock loss, absent or shorted supervisor and every single station or pole removal at 1, 3, 14 and 16 positions. No automatic restart, load pickup, slot compression or recovered-demand credit exists.

## The issue-time gap

Control R1 U611 forms POWER_OK from RAILS_OK, CLK_RST_N and RET_OK. HARD_OK additionally needs independent EXT_OK, WD_ALIVE and CMD_ALIVE. U604 sees WD_KICK at PA4. U605 sees CMD_FRESH at PA10. Both are retriggerable rising-edge inputs, idle low. Future strobes require the entire independent protection chain, an on-time task completion or newly validated command, respectively, and no latched event. No repeated service from a cached frame, timer free-run, debugger or stalled code. Both signals remain passive in review.

[Watchdogs.csv](Watchdogs.csv) sweeps 44 cases. Model SN74LVC1G123 with **assumed** K = 0.9–1.4, 0.1% R and 100 nF nominal C. Round earliest timeout down and latest up. At a 1 ms issue period and delivery from 0 to D, retrigger margin is earliest − 1,000 − D and expiry margin is deadline − latest − D, all in µs. Use [CAN priority blocking](../cold-session/Timing.csv) for D. No pulse, logic, task, instrument, temperature or clock uncertainty is included beyond the specified sensitivities.

| Channel and one-retry case | C spread | Timeout µs | Retrigger µs | Expiry µs |
|---|---:|---:|---:|---:|
| U604 R771 30.1 kΩ, local 5 ms deadline, D = 0 | ±5% | 2,570–4,430 | 1,570 | 570 |
| U605 R774 18.2 kΩ, 3 ms deadline, D = 426 | ±5% | 1,554–2,679 | 128 | **−105** |
| Same R774 | ±2% | 1,603–2,602 | 177 | **−28** |
| Unfitted 16.5 kΩ | ±5% | 1,409–2,428 | **−17** | 146 |
| Unfitted 16.9 kΩ | ±5% | 1,443–2,487 | 17 | 87 |
| Unfitted 17.2 kΩ | ±5% | 1,469–2,531 | 43 | 43 |
| Unfitted 17.2 kΩ | ±2% | 1,515–2,459 | 89 | 115 |

A late command may refresh R774 too long. U604 also misses 5 ms by 62 µs at ±20% C. The 17.2 kΩ alternative balances this illustrative command envelope but two retries already exhaust it. **Retain R1 on HOLD.** No RC substitution here establishes a safety bound. Require independently bounded electrical component data and qualification, measured PVT and accumulated jitter. Use a separately clocked issue-time supervisor with a verified release schedule and unique session and sequence. Deduct queue, delivery and shutdown latency before the 3 ms deadline. Withdraw EXT_OK and demand directly if the source issue window, age, strobe origin or deadline is uncertain. A wire timestamp is absent in V4. An independent time reference or a reviewed protocol revision still needs implementation. Neither timer substitutes for fast current, voltage or gate protection.

## Outstanding evidence

* #26 requires the exact inhibited assembly, identity, raw calibration, isolated captures, monitor injection, unpowered and partial-power defaults.
* #27–29 require proof of contact separation, open and short faults in each chain, retained energy and brownout, independent power cut, slew, actual gate phase, post and branch waveforms, timing and interruption at each qualified corner.
* #30 must bind the measured limits, firmware and calibration to the exact article. No numerical fixture here supplies that admission.
* #31–32 require a valid chain-specific line and CAN timing case, independent loss detection, anti-restart, measured decay, mixed-source sharing, live transients, load rejection and every single removal. Signed identity, an atomic nonvolatile session floor, physical timestamps, a trustworthy status codec, real-time scheduling and a qualified inverter readback path are absent.
