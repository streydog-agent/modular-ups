# A1 · From a dead bus to the protected outlet

**The central reference cannot start this chain.** Its clock driver and both RUN sources live at the head. Moving them unchanged to a bus-powered inverter would require a live bank before the first export. The proposed order below removes this circular dependency. It does not prove a circuit can execute it. [All holds](../../../docs/Signoff.csv) apply, including zero operating authority and all omitted links.

[Function table](Allocation.csv) · [Dependencies](Dependencies.csv) · [Interface register](../../../docs/interfaces.csv) · [Issue #99](https://github.com/streydog-agent/modular-ups/issues/99) · [Reference 26fc20b](https://github.com/streydog-agent/modular-ups/tree/26fc20b35c18c2f14d08493c9752dbcb4cdce60b)

## Proposed allocation

Use three identical Power + Control stations. Preserve the [old harness numbering](../../../electronics/distribution/Assembly/Trunk.csv) so that S01 is nearest the inverter and S03 is upstream. For this example S03 controls the voltage loop and clock, S02 pilots and S01 follows. All three must qualify. A verified cold vacancy or longer chain needs its own roster and limits.

~~~text
  passive cap      S03 leader         S02 pilot        S01           removable inverter
  local key  →  role contacts        no key            no key       passive end codes
  CAN term  ╞═════ CAN FD ═══════════ CAN FD ═════════ CAN FD ══════ end term + isolated data
  CLK term  ╞═════ TX + RX ═══════════ RX ═════════════ RX ═════════ end term
                 RUN A/B ───────────► vetoes ─────────► vetoes ────► local watchdogs
                 loop test ◄──────── health and dock contacts ──────► stop poles + codes
  blind wells      ↑ pack 3            ↑ pack 2        ↑ pack 1
  no contact       P1/P2 ═════════════ P1/P2 ═════════ P1/P2 ══════ F2101 → R2101 → bank
                                                                     ├─ protected bias
  per station                                                        ├─ brake and drains
  fused pack → S0 → J101 → Q9673 → R9670 → Q9674 ┬→ isolated bias     └─ R2102 → K2101 ±
                  raw return stays with pack     └→ K8101 ± → K90008 ±          ↓
  switched main → R401 → precharge/main → boost → R502 → fused P1    F2401 → K2401 → A/B
  local PGND ── W9601 ── P2 ────────────────────────── NT91001 star   PRE / MAIN → J401
  raw PORT_N never through a signal or the case                       appliance → AC cuts → load
~~~

- **Cap and station wiring, #101 and #113.** Put a mechanically unique cap on the far station’s outward face. Its contact code acts locally, with no through strap granting authority. Prove presence of the opposite end independently, even with all its supplies absent. Trial the existing HEALTH and DOCK pairs (J93011 S7–8 and S9–10) with isolated leader excitation, monitored series contacts, distinct passive responses at the inverter and one positive-opening stop pole in each loop. Relocate the old [Tail codes](../../../electronics/Tail/parts.csv) as trial loads only. A short, wrong resistor, copied code or broken segment must not look like valid topology. Neither code proves P2 continuity, a dead bank, or permission to energize the appliance.
- **Leader and links, #101 and #107.** Move RUN A/B to the sole leader on S3–6. Prove positive pulse reception in each station and locally at the inverter. Keep S1/2 for isolated CAN H/L and S11/12 unused. Remove P3–6 and the former through 5 V at J1801/2 pin 1. Trial one local floating supply shared by the CAN and clock line sides with pin 4 as floating reference. The old U707 uses PGND. An ISO1042 is a candidate replacement. U1801 pins 5 and 6 are grounded in the [old netlist](../../../electronics/Control/Netlist.csv). A new fail-disabled DE/DI path is required. Keep receiver enabled for loopback on pins 12/13 via J1801/2 pins 2/3. The FPGA must qualify its own physical return. Trial the former 120 Ω end values at cap and inverter for both pairs, pending cable and loading checks. Verify pair-only operation with a broken reference, common mode, cable loss, reset, loading and hot insertion exclusion. A unique logical roster alone cannot prevent driver contention.
- **Bias and shutdown, #100 and #104.** Each pack supplies a protected local 12 V tree and derived logic and gate rails. The raw guard and any launch circuit have their own local return. Main isolation and the isolated supply barrier must both survive a dead transceiver, grounded service lead and lifted P2. Count R9670 once for all downstream current. Include separately C9678, reverse controller and launch currents ahead of it. Keep protection on both poles and the separate R401, phase and R502 observations. Full off must isolate every load including the raw guard.
- **Inverter, #106 and #114.** Retain one bank before the DC cuts with six nominal 6,800 µF candidates. At 48 V these alone store 47.00 J by ½CV². The pilot must also cover every dark load, loss and connected capacitor. Give no credit to a dark brake or a commanded-open drain. Keep SUM at R2101, separate LOAD at R2102 and the voltage pickup at the protected bank. Count the inverter bias on SUM exactly once. Keep the energized DC port distinct from the upstream bank and verify each separated island. A factory remote wire open can request operation. Require monitored AC disconnection, independent limiting, actual downstream dead proof and permanent protective bonding. [AC1](../../../electronics/dock/README.md) lacks decisive proofs. No suffix, replacement circuit or positive load is approved.

The trial preserves all three hardware sets, with one active leader, one passive cap and one separately powered inverter endpoint. There is no extra station processor. Allow leader-only drive and test loads at **every** eligible position and isolate the load-end CAN side. No area, heat, fit or quantity savings follow from retired names. Record exact fitted deltas in C, then price after #116 under #102.

## Dead-bus dependency graph

[Dependencies.csv](Dependencies.csv) gives every AND input, its observation and its owner. A `?` names an external assumption for testing. None is granted by this table. Each arrow means “requires the preceding proof” and confers no timing or energy margin.

~~~text
  manual impulse + qualified pack → S0 → guarded post → local rails (no firmware)
       ├─ external P2 test + windows → RET_OK → POWER_OK after FPGA configuration
       ├─ passive cap and opposite codes + closed stop and custody → end identity
       └─ actual wake contacts + independent heartbeat before timeout → local proof
  all three + powered stations + fresh session → unique leader → CLK_RX at every station
  CLK_RX + local deliberate pilot grant + passive all-open proof → limited front charge
    → pack threshold verified + INPUT_LOSS clear → fresh clear while disarmed
    → bounded RUN A/B pilot permits + zero commands → AUX_ARM → UVLO
    → SYNCOUT + independent watchdog → CLK_OK → fresh RUN_ARM → PWM_REQ at zero
    → limited pilot on local bus feedback → charged bank → inverter bias → fresh remote data
    → matched transfer within one regulator → synchronized followers → delivery proof
  delivery + separate inverter reset and start + guarded DC and AC proofs
    → DC cuts → PRE → MAIN → release PRE → appliance validation → deliberate AC close

  loss or independent trip ┬→ local UVLO and PWM veto + upstream battery and wake cuts
                           ├→ independent DC and AC withdrawal at the inverter
                           └→ containment until actual current extinction
  all paths extinguished → isolated drains + independent residual and rebound checks
    → cold and locked, no restart edge
~~~

**Failed starts.** With reset held and the inverter dark, the only possible progress in the proposed graph is a bounded hardware wake and passive checks. No held wake, clock driver, front connection, pilot or load. After station boot the pilot can reach bank charge with an unresponsive inverter. A hard timer and charge bound must end that interval without another attempt or a final CAN command. They are missing. #106 must test a short, live diode paths before PWM, a late endpoint and a pilot distinct from the leader. If a pilot cannot send valid local samples to the leader at a safe rate, reject it. Do not add a second voltage loop.

| Old or proposed circular dependency | Required disposition |
|---|---|
| Release coil powered only behind its open S0, or Q9674 waiting for downstream V5 | Validate an independent manual impulse and a hardware-only acquisition window. Require local keepalive before expiry, no rearm after loss. |
| U90094 requires OVPG_A/B even with removed converters. POWER_OK already uses RET_OK. | Retire old windows only after independently proving every P2 segment even at zero current and monitoring real local rails. Straps and feedback fail. |
| S01 held press prevents TAP_PARK. Static PX2 does not satisfy the head frame receiver. | Delete starter crossing and T4 together. U97320.3→14 and .4→13 feed J7620/21, then U1808 and FPGA 45/47 with ISO_POST_OK and WAKE_PROVED. Trial EDGE_KEEP and LOCAL_PERMIT via .12→5 and .11→6. Verify fails low, loss timing and no cold self-latch. |
| CLK_OK before UVLO, or U1801 strapped in receive mode | Prearm on TP1805 CLK_RX. Require post-enable feedback and independent veto, including first-lock timeout. Keep TP1305 CLK_OK for running checks only. |
| Inverter provides early ID frame, RUN, Guardian SAFE_ARM or bank feedback. Endpoint bias requires MAIN. | Passive ID and separate limited pilot rights from the leader. No bypass of inverter guards. Feed endpoint before K2101. Delay load permissions until after validated transfer. |

Loss anywhere invalidates the entire fixed roster. The shutdown graph has no firmware, communication, power-restoration or leader input. It requires independent actuation, containment and actual extinction, all currently unproved. Service and restart remain separate decisions.

## Challenge to the proposed wake path

**Reject a maintained bypass.** A2 considered a two-pole impulse across S0 with 33 Ω on each pole. A stuck impulse feeding a short across [C9678](../../../electronics/distribution/SharedStation/TapPins.csv) is upstream of R9670. At an illustrative stiff 29.2 V, ignoring wiring and tolerance, the fault draws 29.2/66 = 0.442 A and dissipates 6.46 W per resistor, 0.646 J each per 100 ms. One shorted resistor raises the other's dissipation to 25.84 W. No duration bound, fuse clearing or safe pulse rating is established. A command to open S0 cannot remove that path.

A2 now trials a two-pole momentary center-off transfer. One position charges a detached capacitor through the source protection and repurposed R9672. Return to neutral with both contacts open before a separate launch motion routes the stored energy only to raw U9672 and the proposed 24 V release driver. Keep the hold supply from recharging or bridging the start contacts. This is a functional proposal pending #100. A shorted capacitor, either welded pole, contact overlap, reverse connection, held key, repeated action and ineffective hold transfer all need independent tests. Include that takeoff separately from R9670.

The [E-T-A X3120-U sheet](https://www.e-t-a.com/fileadmin/user_upload/Ordnerstruktur/pdf-Data/Products/Schutzschalter_Sicherungsautomaten/Thermisch/2_en/D_3120-N...T1_en.pdf), issue 3326, module pp. 2–3 and 5, shows isolated A1/A2 on U02, 24 V DC with −15/+10% tolerance, latch-in at ≥85% and approximately 2.5 mA. Over a **hypothetical** 22.5 to 20.4 V discharge, a 250 ms constant 2.5 mA pulse takes at least 298 µF by IΔt/ΔV. Allowance for switches, driver loss, tolerance, cold pickup and operator delay is zero in that calculation. This direct-coil comparison fails for a 12 V source and at 29.2 V. It does not size the proposed regulated path. A wider range needs proof of the release driver and actual switch ratings or refusal of those profiles. No pack, duration, capacitance or release component is selected.

## Replay and limitations

~~~sh
python3 -B verification/distributed/systems/check.py
python3 -B verification/distributed/systems/check.py --trace > /tmp/ups-a1-crosswalk.csv
~~~

The checker reconciles **81 functions** with **1,458 unique source records**. Each code in [Allocation.csv](Allocation.csv) names the inclusive CSV record range at 26fc20b, header 1. `NEW` denotes additional functionality with no former allocation. Producer → consumer gives the direction unless the row names both directions. “Move” assigns responsibility, “retain” preserves the function and “remove” deletes a path in the proposal only. The default state is a demand on future hardware. None is a permission. The trace expands the references, old endpoints and electrical states without duplicating the source inventory in Git.

| Code | Inhibited source under `electronics/` |
|---|---|
| H | 917 head/results/HeadLines records, matched by category and quantity to all 11 HeadUses groups and 1,545 units. U2501 and U91001 denote one part. |
| A, S, T, X | distribution/Assembly handoffs, StartPair, Trunk and changes, including existing retirements. Superseded DNPs never gain a second removal credit. |
| C, P | All 85 Control and 16 Power endpoints, including 12 reciprocal board links |
| K, D, L | Carrier pads, ClockHead leads and Tail parts |
| M, N | Supervisor MCU and all J pins, plus distribution J9106, J93011 and J9601 pins. The assembly overlays supersede older names. |

The [checker](check.py) rejects altered source ranges, duplicate or omitted records and inconsistent endpoint links. When later commits change the circuits, use `--historical` to inspect only the frozen reference from Git. The graph checks 71 individual missing inputs and 11 bad dependencies. It is an ordering check with hypothetical proofs, independent of delay, state persistence, transients and device behavior. B4 owns timed abort and handover, B5 owns stale sessions and B6 owns stability. Keep the affected [interfaces](../../../docs/interfaces.csv) open. If a proposal fails, retain the inhibited reference and reopen both sides plus every affected test before changing circuits.
