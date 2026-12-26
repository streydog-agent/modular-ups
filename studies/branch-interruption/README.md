# #8 · Two-ended DC interruption and trapped energy

**HOLD · offline proposal** · [Reproduction, inputs and test gates](../coupled-validation/README.md) · [Model](branch.py)

**Both feeds require protection.** Even a 5 µs command cannot limit a shorted capacitor to the normal branch rating. [Duty](Duty.csv) evaluates the 1.1476 mF source at 52.5 V and 50/160 mF bank at 50 V with independent 25/70/100 mΩ and 0.1/1 µH loops. [Persistent](Persistent.csv) treats smaller maintained currents separately. [Physical path](../../consolidation/limits/output/Path.csv) and [system boundaries](../../engineering/DC.md) govern.

```text
C502+ → D504 → J553 → R502 → S_A → K501 → F501 → BUS_TAP → J104.1 → F1101 → S_B → TEE_P
C502− ← J554 ← monitored return isolation K_R ← J104.2 ← W1107 ← TEE_N
```

S_A and S_B are proposed separately monitored fast bidirectional cutoffs, absent today. Place S_A as close to the local feed as practical and S_B on the tee side. K_R is an additional return disconnect. Preserve independent pre-isolation voltage references on both sides. Do not create a return through shields, control grounds, contact proofs or sense pairs.

| Short or break | Source contribution | Bank contribution and required response |
|---|---|---|
| Across C502, D503/504 anode | Direct discharge bypasses branch fuse. Stop converter and contain first pulse passively | Intact D504 blocks. Shorted D504 allows full reverse path via both fuses. Trip both ends |
| D504 cathode through R502, before S_A | Local discharge bypasses S_A and F501. Isolate input and physically segregate unprotected stub | Reverse through S_B, F1101, F501 and closed K501. Trip by independent reverse and bus collapse |
| S_A through K501 to source side of F501 | S_A only | Both fuses, S_B and contact path |
| Far side of F501 to near side of F1101 including J104 | S_A and F501 | S_B and F1101. Two independent fault loops |
| Tee side of F1101 | Both fuses and S_A | S_B if fault is downstream from it. True tee fault bypasses both branch fuses from head. Require F2101 and each contributing feed interruption |
| Open fuse, broken tee, missing return or lost contact | C502 remains a separate live island, D504 blocking can hide it. Inhibit drive on loss | Stop all neighbors. Prove both sides and each isolated segment before release. Never continue on one force pole |
| D503 short and upper FET short | Local storage feeds winding through fault. No branch fuse in this loop | D504 short also admits bank. Apply independent input and both-end isolation and passive containment |

## Fault calculation and correction

Use the two roots s₁,₂ of Ls²+Rs+1/C=0 and i(t)=V(exp(s₁t)−exp(s₂t))/(L(s₁−s₂)). Verify ∫Ri²dt against removed capacitor energy through first zero or decay. At a common bolted short, integrate **the simultaneous sum** through the assumed delay. At 70 mΩ and 0.1 µH each, local peak is 708.6 A at 5.92 µs, 22.59 A²s. The 50 mF head alone can supply 892.86 A²s. At 25 mΩ and 0.1 µH, combined current reaches 2,872 A at 5 µs with 18.58 A²s before turnoff. Opening then must absorb the remaining lead energy, arc and continuing supply. A provisional adiabatic comparison uses √(∫i²dt)/115 mm² for a hypothetical copper/PVC conductor. Verify actual starting temperature, insulation constant and heating at joints, foil and contacts independently. No clearing or selectivity assumed. Add real cable impedance, fault arc, unequal loops, every surviving source and feed replenishment before qualification.

[Eaton PV-10A10F](../../l32/protection/Sources.csv) has a 13 A minimum breaking current and 7/70 A²s at 1,000 V. No approval follows for 48 V capacitive clearing. Below 13 A require active interruption for both polarities including slow reverse and failed voltage regulation. Candidate at each end is an opposed pair of [CSD19536KCS](../../l32/thermal/Sources.csv) with floating gate sink, local signed fast comparator, independent upstream voltage-collapse and dI/dt detection, clamp and latched trip. The direct short probes exceed plausible single-pair duty. **Reject this pair as the sole short breaker** until a current-limiting element or tested breaker provides verified turnoff SOA and dc arc evidence. U539 reverse pickup is 0.681–0.823 A only under the assumed errors. At 5 µs and 0.1 µH, even ideal pickup cannot stop the first peak. Require separate sensing below pickup and allow no reverse transfer to batteries.

For #29 require two independent weld and bypass proofs per force path. Use linked mirror indication plus isolated signed voltage/current injection with the opposite path proven open, repeat in both directions. The [5 V / 220 Ω proof example](../../engineering/DC.md) requires bounded short current ≤25 mA and ≤2 s including tolerances. Require positive observation of a live stimulus, its removal and decay. Defeat coil drive, bypass a pole, open one fuse, fail the stimulus, short the monitor and break return singly. Ambiguous feedback, a dead stimulus or unequal proof latches off. Verify <0.5 V and no rebound at every island, no reclose after recovery. A later fault laboratory needs independent energy limits, rated enclosure, arc controls, isolated high-bandwidth probes and measured current through extinction. No live tests authorized.
