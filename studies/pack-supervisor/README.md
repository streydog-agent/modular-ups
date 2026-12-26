# #48 · Independent U531 receipt

**HOLD · simulation only.** [supervisor.py](supervisor.py) wraps the [Control C integer word and error model](../../consolidation/limits/pack/) without changing it. Run `python3 -B studies/controls-integration/check.py --check`. The state machine consumes proposed measurements and supplies synthetic bounds to the inhibited C11 receiver. It has no output interface. The independent supervisor, continuity stimulus, absolute reference monitor and separate all-load cutoff still need hardware.

## Cold sequence

| State | Required independent observation | Result |
|---|---|---|
| New observer | New increasing session, deliberate reset, opened and isolated paths, external zero post current, valid serial, board, pack, profile, calibration, user program and policy revision | Reject unknowns, cap disagreement, an invalid word or an arrest bound above the lower of battery, system and user limits |
| SETTLE | Hold everything off. Verify independent rails, reference, external cutoff, protected slew, both Kelvin legs and intact shunt. Observe every TP8403 cycle and TP8404 off reading | Wait at least 12 ms after the last stable prerequisite. No timer credit for a missed cycle |
| OBSERVED | TP8405 and all observations remain inside bounds. Observe the same fixed setting and fresh identity at every refresh | Only a synthetic nontrip and arrest receipt is available. HARD_OK and authorized W remain zero |
| LATCHED | Missing cycle, reset, new pack, reduction, bad readback, contact change or lost proof | Withdraw independent EXT_OK, request all-load isolation, remove demand and retain the fault externally. No restoration on recovered input. Require a new cold proof |

This is a preconnection model. It continues to challenge the off-state evidence even while a host calculation evaluates a hypothetical vector. A future loaded observer needs separate, qualified live-current windows, independent asynchronous interruption and actual contact feedback. No software task can replace the hard latch.

At U701 PA9 the proposed TIM1 CH2 period is 1,000 counts at 100 MHz. TP8403 is observed at the switch input. Bound every cycle to 99–101 kHz and effective duty to the selected word ±2 counts with ±2 ns capture error inside each period and high-time check. Reject no edge after 10,101 ns. A malformed edge needs immediate independent action. A stuck-high average can approach 2.5 V. A stuck-low decay does not prove isolation. Use an unrelated timebase and an independent absolute standard for BR_REF, 2.500 V ±2.5 mV, retaining 0.25 mV inside the limit for instrument error. Require a fresh matched receipt strictly younger than 3 ms. These are proposed challenge allocations.

TP8404 observes POST_AVG before R721. Require independent zero-current proof in addition to the hypothetical −0.5 to +19.5 mV off-state observation. A shorted shunt can look like zero. TP8405 observes PACK_SET before R722. Require measured voltage ±0.5 mV wholly inside the selected envelope. PC2 POST_ADC and PA3 SET_ADC each add a 10 kΩ / 1 nF tee. MCU readback alone cannot prove independent calibration, shunt integrity or absence of shared reference errors. Check bipolar current externally. The R1 J7613 EXT_OK path to U611 must go low directly on failure even if both software strobes continue. Challenge a shorted permission line and a welded disconnect individually. The present pad contract cannot establish coverage of either.

## Boundary evidence

[Settling.csv](Settling.csv) starts C537 at 2.51 V, uses the maximum RC proxy and integrates both PWM intervals of 1,200 cycles. At 11.990 ms there is no receipt. At 12.000 ms the nominal low endpoint is 615.685 mV. For a 7 A synthetic total limit, word 247 bounds the setpoint to 594.612–640.467 mV and pickup to 5.663–6.711 A. Arrest is 6.981 A. Word 248 would permit 7.007 A and fails. Reserve 1 mA below early pickup. Deduct 800 mA of auxiliaries and 100 mA tracking once. The [integrated receiver](../controls-integration/Transitions.csv) accepts 4,762 mA and rejects the next mA in memory.

The arrest estimate assumes a settled starting point, positive mean slew ≤50 A/s, 1.212 ms maximum post RC, 20 mV overdrive and a further 100 µs to arrest. For the 5.662→10 A step, RC time to overdrive plus that latency rounds up to **514 µs**. The 7 A ceiling is breached immediately. If slew cannot be bounded, refuse the path before connection. A faster independent limiter must contain the entire post draw including all takeoffs. Test U531 pickup both directions, the separate boost and overvoltage trips, contact opening, auxiliary extinction and common reference failures at #27–29. [Faults.csv](Faults.csv) retains 25 negative controls. An ideal simulated veto supplies no physical protection evidence.
