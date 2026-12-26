# #46 · Independent local overvoltage interruption

**HOLD · offline proposal** · [Reproduction, inputs and test gates](../coupled-validation/README.md) · [Model](protection.py)

**Keep 52.5 V as an absolute design ceiling at HV_LOCAL.** Under the stated assumptions one compact dump channel and a separate 2 µs cutoff channel each contain the 27 A case. Margin with failed dump is just 104 mV. There is no fitted guard, proven timing, qualified absorber or verified edge bound.

## Reproduction and limits

Recompute every [original row](../../consolidation/limits/reservoir/Rejection.csv) using C in farads and 81.6 µH. With D504 open, gate² = pickup² + 2 Vpost I t / C and final = Vpost + √[(gate − Vpost)² + LI²/C]. For 557.6 µF, 31.5 V, 51 V pickup, 10 µs, 27 A, magnetic energy is 29.743 mJ. Input adds 8.505 mJ before stopping plus 44.478 mJ as current decays. That exceeds the 43.284 mJ available to 52.5 V. Peak is **53.831 V**. With zero input throughout, 52.035 V. At 12.6 A connected, 51.722 V. None includes ringing.

[New 216-case sweep](Isolation.csv) · [Transient envelope](Transient.csv) · [Pulse duty](Pulse.csv) · [Divider](Divider.csv)

The protection calculation now bounds charge by **full output crest** during delay. Set V₀ = latest detector voltage including overdrive and sense errors. Before diversion V₁ ≤ V₀ + I t/C. With both battery and bulk isolated, V₂² ≤ V₁² + (LI² + Cx·32²)/C, Cx ≤1 µF trapped after Q_ISO. For connected rectification replace V₁ and V₂ by their differences from post voltage and omit Cx. Add a separate terminal transient allowance. Invert the same inequalities for latest delay. Negative time means even zero delay fails. This assumes current including overshoot held below the stated crest and intact D501/D503 decay paths. See [shorted leg](../boost-stage/).

| Fault at 27 A, 557.6 µF, 81.6 µH | Required delay | Result including 650 mV edge | Decision |
|---|---:|---:|---|
| Independent dump takes all current | 2 µs | 51.337 V | First-pickup charge bound. Conditional on ≥29.91 A sink while above 48 V |
| Dump open, verified storage isolation | 2 µs | 52.396 V | 4.187 µs latest. 5 µs misses |
| Only PWM suppressed with post connected | 5 µs | 54.068 V | Reject |
| Feeder welded and sustained source into clamp | unbounded | unbounded temperature | Reject. Independent interruption before pulse duty expires |
| Both cut and dump fail | unbounded | unbounded | Reject |

## Proposed fragment on each station

```text
Tap A at D503 cathode • Tap B at ceramic bus • each has its own PGND Kelvin return
 A ─ compensated divider ─ comparator A ─ retained trip A ─ independent Q_ISO sink
 B ─ compensated divider ─ comparator B ─ retained trip B ─ driver and dump
                  both trip contacts → local enable kill, front cut, head stop
 HV_LOCAL ─┬─ 3 Ω pulse ─┬─ drain QD  source ─ PGND
           └─ 3 Ω pulse ─┘       gate ← 2.2 Ω ← driver, 10 kΩ G-S pull-down
```

Propose two separate TLV3201DBVR comparators, two separate REF5025EID references and two SN74HCS74PW retained latches ([TI documents, package and pin references](../../l32/protection/Sources.csv)). Divide HV_LOCAL into each non-inverting input. Reference on inverting input. Assert high on fault, invert with dedicated SN74LVC1G04DBVR to asynchronous active-low preset. Keep clock and D low. Independent hardware must prevent simultaneous preset and clear and block clear until both stores and contacts prove safe. Separate channel supplies, rail-loss veto, missing-trip loop supervision and stop-dominant logic are required. No reset from MCU, clock recovery or nFAULT clearing. Add direct fast OR paths around storage delay to both shutdown sinks with isolation between rails. A power fault on one must not clamp the other. Inhibition is local, upstream and communicated to both stop receivers. Never source a 5 V signal into Control C.

For channel B screen [TI UCC27511DBVR](https://www.ti.com/lit/ds/symlink/ucc27511.pdf) at retained 10.5 V, IN+ from trip, IN− low, short separate gate charge and discharge traces, 100 nF plus 2.2 µF local, [CSD19536KCS](../../l32/thermal/Sources.csv) 100 V low-side and two parallel [Bourns PWR263S-35-3R00J](https://www.bourns.com/docs/product-datasheets/PWR263S-35.pdf) 3 Ω ±5% D²PAK candidates. New driver and resistor are quote targets with ordering, pinout and pulse curves unverified offline. Obtain written pulse/overload evidence or replace. Keep accessible tab isolation. Preliminary area per source is 2 × 14 × 18 mm for resistors, 14 × 24 mm for QD and two 17 × 14 mm detector/logic allocations. About 1,316 mm² before driver, routing, insulation and supplies. No packing credit. On the same Power PCB consider a compact 100 V FET footprint only after gate/SOA review. Do not add a third board.

Threshold = 2.5 × (1 + 190.7/10) = **50.175 V** (102 kΩ + 88.7 kΩ top). Total reference ±0.1%, effective resistor ratio ±0.05%, comparator ±7 mV give earliest 49.961 V. Add 5 mV input overdrive and 100 mV bus-referred sense error for latest 50.590 V. These are requirements, including temperature, aging and overdrive-dependent propagation. Normal peaks plus uncertainty must remain below earliest trip. The [20 nH damped stress](../reservoir-ripple/Mounting.csv) reaches 50.035 V before additional rail drift. Exclude this setting until regulation, phase, bias and impedance resolve nuisance pickup. Do not raise the threshold.

Two 200.7 kΩ dividers per station can defeat [precharge](../bank-states/Leakage.csv). Prefer 40× impedances (7.628 MΩ top, 400 kΩ bottom) if guarded summing nodes can be certified. Equalize RC with 100 pF across the full top arm, effective 1,907 pF bottom including comparator and pad capacitance. At +1 pF top and 2 nA total adverse bias a fast 5 V step uses 62.6 mV of the 100 mV allocation. At 20 nA it fails. Require mounted impulse tests from zero, 5 V steps and all rail histories. The 763 µs time constant forbids uncompensated operation. No OVP masking during precharge. Use independent verified supply before attaching any feed. If leakage or response is unproved the divider cannot be used.

## Timing and diversion after pickup

Allocate 0.25 µs detector after overdrive, 0.25 µs direct logic, 0.35 µs driver/pair transfer, 0.65 µs MOSFET and current commutation, 0.50 µs uncertainty. Test each chain end-to-end with the other defeated. No CAN, ADC polling, relay, or typical nFAULT filter in this budget. For the 650 mV edge ceiling measure the entire excess of terminal over modeled storage voltage, including ESR, damping strip, shared copper, L·di/dt, probe uncertainty and energy released at dump turnoff. The [20 nH path](../reservoir-ripple/) alone gives 2 V at 100 A/µs. Even 12 + 15 mΩ at 27 A could drop 729 mV if the current is all polymer. Ceramics and loop shape must actually contain it. The 1.5 V rows fail cutoff. Do not combine independent component peak allowances as if each had the full 650 mV.

With one healthy channel use the worst 1.605 Ω including 30 mΩ hot switch and wire. Above 48 V it sinks more than 27 A. With both resistors active, demand ≤36.84 A at 52.5 V before resistor drift and open-circuit recovery. A failed-open resistor leaves insufficient current, requiring the other cutoff. Hold dump commanded through isolation and decay. At a 100 µs feeder interruption bound, 1,147.6 µF, 27 A and 31.5 V, require ≥1.697 J total and ≥0.891 J in the hottest resistor, starting at up to 967 W per element. With one resistor open, require the remaining element to carry the entire pulse. Verify turn-on linear SOA, repetitive energy, clamp-open, weld, tab short and D504 backfeed. A shorted D504 can connect the entire bank. This local absorber cannot absorb that energy. Require branch interruption independently.

Provide independent retained supplies until confirmed isolation plus at least 10 ms for discharge dynamics, and retain custody and voltage proof through service. A clamped, replenished or unknown node remains locked. Confirm below 0.5 V independently, no rebound or thermal restart. A missing supply forces shutdown before loss of the guard. Both supplies lost or timer expired without proof denies all credit. For #14, #21 and #29 capture V₀ at each Kelvin pair, Vlocal pins, QD drain/gate, Q561/562, L501, D503 and both stop paths. Fail the design on any component limit, unmeasured dynamic interval, >2 µs path, unexpected restart or >52.5 V anywhere. No powered test authorized.
