# #57 · Cold identity and memory-only CAN FD

**HOLD.** [network.py](network.py) models [Rev D §38](../../references/Battery_Module_Design_RevD.md) and the [L3.2 field map](../../l32/electrical/can_v4.csv). Run `python3 -B studies/controls-integration/check.py --check` at the root. No network device, driver or transmitter is involved.

## Session transaction

1. Keep all sources isolated, brake and loads inhibited, stored energy proven dead and independent faults latched. Scan from head to cap. Compare every counted position, including vacant battery slots, against the expected physical roster and [integrated identity](../controls-integration/). Reject a missing or extra pole proof. A live disappearance stops the entire chain.
2. Model a directed query of the next zero and one branches of a 32-bit serial prefix tree. Only an occupied prefix responds, with a common response for that prefix. Poll through every occupied leaf, including siblings that prove empty. The injector knows the number of responders and detects duplicate leaves. A real bus can alias electrically identical replies. Independent physical inventory and an approved collision procedure are essential. Do not infer order from sorted identifiers or CAN arbitration.
3. Require the deliberate cold edge, fault clearance, a greater nonzero uint32 session and an ordered, exact list of session, zero-based index and factory ID acknowledgements. An old, absent, duplicated or reordered acknowledgement blocks enrollment. Record the session floor before any future use. Exhaustion requires service. The simulator uses an in-memory ledger. The wire format and persistent transaction for enrollment remain open.
4. Require fresh preflight status and diagnostics for each index. Begin commands at sequence 1, accept only the next sequence modulo 65,536. Any failed check latches the stop. The CAN ACK bit alone cannot identify the recipients. Require an independent observed acceptance and periodic per-index echoes. No inferred decay or load redistribution. A battery vacancy in a **new** approved cold roster may retain a station and its fixed slot. A broken through-pole bars the chain.

## Packet fixtures

[Wire.csv](Wire.csv) stores raw bytes in hexadecimal and decoded decimal fields in wire order excluding the trailing CRC. Every multibyte field is little endian. CRC-32C covers all bytes before the final uint32, reflected polynomial 0x82F63B78, initial and final XOR all ones. The C11 and Python calculations agree. All 1,728 individual bit flips across six fixtures are rejected. This check supplies no authenticity.

| ID | Bytes | Release | Interpretation |
|---|---:|---|---|
| 0x040 | 48 | 1 ms | Session, sequence, enable, unload, 16 unsigned boost mA, version 4, flags zero, CRC. Any nonzero unloaded request fails. The first three vectors cover 4,762 mA, +1 mA and a conflict |
| 0x180 + i | 32 | 20 ms | Status per field map. Proposed sequence echoes the latest command. Require increasing uptime, fresh stamp after that command, valid temperatures, voltages, direction, state 1, proof bits 0xff and no fault |
| 0x280 + i | 24 | 100 ms | Diagnostics per field map with independent next sequence starting at 0. Require valid rail, tee and four temperatures, latch 0 and validity 0x0f |
| 0x080 + i | 16 | At most once per 100 ms for the budget | Proposed stop-only event, uint32 session, uint16 sequence, uint16 reason, uint32 reserved zero, CRC. Even an undecodable event stops the observer |

The status echo, state bits, preflight limits and event format are study assumptions. Freeze them before porting. Independent local inhibition takes precedence during bursts. Event rate limiting cannot delay local action. The simulator supplies sample and issue timestamps independently. V4 carries no such timestamp. Bound transport, clock error, source queueing and replay before relying on age. A fresh reception can still hold an old reading.

[Expiry.csv](Expiry.csv) tests one microsecond below, exactly at and one above each threshold for 1, 3, 14 and 16 stations. Expire commands at 3 ms from issue, held status at 60 ms, diagnostics at 300 ms and oldest unconfirmed command group at 60 ms. A new status sample must arrive under 3 ms old and echo the latest issued command. Reject future times and duplicate samples. Counter wrap, invalid session, stale echo, reverse current, lost proof and bus-off are separate controls.

## Service time

At 1 Mbit/s arbitration and 5 Mbit/s data with BRS, reserve 40 nominal bit times including stuffing and tail. Add the ceiling in µs of (5 control bits + 8 × bytes + one dynamic stuff bit per four bits rounded up + 36 CRC, count and fixed-stuff bits) / 5. This gives 145, 113, 97 and 81 µs respectively. Each failed attempt is charged as a full 145 µs frame plus 23 µs recovery. Reserve one non-preemptible 113 µs blocker. With one retry the priority bound is 426 µs. This finite error model excludes sustained error flags, overload and controller stalls. Any exceeded bound must stop service.

[Timing.csv](Timing.csv) models a 200 ms synchronous burst with a prior blocker and an event per index each 100 ms. Airtime is a 100 ms average with a strict 60% ceiling. Echo and sample columns separately flag adverse delay under simultaneous release. At 16 stations with one retry per command, **43.188%** average still admits **4,782 µs** status delay. Even three simultaneous stations can exceed a 1 ms echo period at 1,008 µs. Two retries at 16 consume 59.988% with no useful engineering allowance. Three fail utilization at every tested count.

[Shaped.csv](Shaped.csv) replays 400 command periods per case. Release status for index i in millisecond i of every 20, diagnostics in i of every 100 and reserve event time in n+i of every 100. Sample after the command. No carry-in, bounded retry count 0 or 1, synthetic test traffic only. Peak service reaches **523 µs**. Injections outside these windows, obsolete echoes and late commands must fail closed. The [hardware watchdog study](../controls-integration/Watchdogs.csv) still rejects the fitted 18.2 kΩ one-retry expiry example.

At #31–32 require measured end-to-end delay, transceiver grade, both end terminations only, isolation and protected AUX_R return, each seam and stub, arbitration loss, repeated errors, independent cutoff, removal at each slot and bus-off. Preserve the [phase exclusions](../clock-validation/). A passing load estimate admits no physical roster.
