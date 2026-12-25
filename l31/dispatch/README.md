# L3.1 offline dispatch and wear studies

**A13 and A14 remain open. The modeled kits authorize 0 W.** This §28 milestone 5 study compares steady capacity, loss transitions and fault inhibition. It sends no messages, has no hardware interface, and does not implement an energized service mode. A physical main-pole break and an isolated battery port are different states. Only the latter can appear in a resettled roster, with the source body and its through-conductors still present.

From this directory run both commands with Python 3.10 or newer. Keep the original [Rev D numerical model](../../analysis/model.py) and [frozen TDR order checks](../../tdr/decisions/Order_check.csv) in place. The first command runs 12 unit tests. The second replays the complete table, independently checks the 1,274 omissions against D.01 and replaces the six CSV reports.

```sh
python3 -B test_dispatch.py -v
python3 -B study.py
```

## What changes the decision

[Scenario results](Scenarios.csv) give the maximum discrete **steady** settings for the two inverter sizes and the weakest settled outcome after any one battery loss. [Omissions](Omissions.csv) gives the ordered currents and bounds. Position 1 is nearest the controller. A 450 W option cannot request 450 W because the Rev D limiter has no such setting. Positive entries still require voltage recovery, thermal, protection, VA, line current, verified independent setting echo and hardware evidence. The 300 W example fails the TDR's 46 V recovery screen. No settings are released.

| Installed sources | Initial steady step | Worst single omission after settling | Assumption |
|---|---:|---:|---|
| One H | 0 W | 0 W | 34.37 W useful falls below the first nonzero step |
| Three H | 300 W | 100 W | Three matched profiles |
| Three with sag | 200 W | 100 W | Lower H voltage reduced to 21.5 V |
| H, H, L | 100 W | 0 W | Limits of 10, 8 and 6 A respectively |
| Twelve H then two L | 1,500 W | 1,500 W | Large inverter with nominal ordered loops |
| Same with H rebound | 1,500 W | 1,380 W | Upper H voltage widened to 26 V |
| Same with aged first joint | 1,380 W | 1,260 W | First loop 0.75 mΩ, others 0.40 mΩ, 12 mV extra uncertainty |
| Sixteen H | 1,500 W | 1,380 W | Longest chain |

Use bounded loaded voltages through the command and decay horizon. H and L reproduce §40 examples at 24.0–24.4 V and 12.0–12.2 V. The current ceiling is the least of profile, hardware, thermal, sag, harness and 10 A. Each source deducts 0.8 A other draw and 0.10 A tracking error, and observes the 9 A command and 225 W upper branch ceilings. The solver raises a common integer mA ceiling while independently clipping each source. It applies the Rev D lower and upper equations with error, net lower efficiency 88%, upper efficiency unity, fixed overhead 100 W, reserve of at least 45 W and 10% of floor power, and useful output efficiency 80%. A tee-only efficiency option separately removes path loss once. The upper vector respects 64 A and 2,944 W at 46 V, plus 200 mV cumulative rise including explicit uncertainty. The table uses 0.35 mΩ per pair and 0.40 mΩ at the head unless otherwise stated. Zero uncertainty rows reproduce the ideal example only. Both accessories are locked out.

## Why reallocation waits for proof

[Order summary](OrderSummary.csv) and [transfer results](OrderTransfers.csv) enumerate every placement of twelve H and two L at **0.40 mΩ per paired segment and head**, before uncertainty.

- 87 of 91 orders reach 1,500 W initially.
- 20 retain 1,500 W after every omission once currents have been recalculated and fully settled.
- Only **6** retain this budget under every omission if survivors stay at their previous commands. Even these cases lack dynamic proof.
- All 1,274 combinations violate the 200 mV criterion in the adverse mixed vector where a departing branch remains active and survivors reach their new maximum commands. Rise spans 201.546–222.153 mV. Currents and total power remain within aggregate thresholds.

The staged calculation removes lower credit for the departing pack immediately, freezes increases, and bounds the diminishing command at four quarter-step upper endpoints. It gives no released headroom at a mere command of zero. After hypothetical independent proof of isolation and decay, it checks four increasing quarter steps on survivors. All checked mixed upper envelopes within this staged sequence fit the steady limit. Time, capacitor energy, protective opening and loss-of-service remain separate constraints. Any actual loss latches outputs off for a new cold evaluation and deliberate reset. No live transfer or uninterrupted service is inferred.

[Fault cases](Faults.csv) cover 272 independent P1–P4 break indications and 204 age expiries across the eight scenarios. The simulated guard denies stale input at 3, 60 and 300 ms respectively for command, status and diagnostic records. Local protection must remain independent of the network. Unit tests also cover roster mismatch, changed limits, repeated or skipped session data, restart lockout, missing proofs and conflicting settings. The session replay uses a one-step sequence window with wrap and a volatile demonstration history. It receives decoded values and assumes the upstream integrity checks. No CAN timing, analog fault detection, contact clearing, persistent history or integrity claim follows from these software checks.

## Serialized service record

[Wear replay](Wear.csv) tracks each completed pair cycle against both individual faces, including factory, repair, deployment and cover operations. Treat a cover as contacting unless its noncontact construction is confirmed. An unknown history or damage retires the part immediately. Flag inspection and spares at 80, require inspection before further use and retire at 100 under the Rev D rule. Battery harness life has its own required limit. Its absence blocks acceptance.

From new, one deployment cycle plus one contacting cover cycle flags the first head seam at trip 40 and retires it at 50. A verified noncontact cover changes these counts to 80 and 100. The joined travel case includes eight serialized operational faces, two covers, two factory trials and a repair event on internal seams. The first head seam reaches 100 at trip 49. All other operational faces have only three cycles. The examples assume inspections pass, and the simulated inspection record immediately follows a flagged row. A field record needs controlled serial identification, per-event timestamps, signed inspection and a traceable service history. V30 and V38 remain open.
