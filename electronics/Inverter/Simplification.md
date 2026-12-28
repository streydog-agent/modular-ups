# Manual inverter and master-controlled DC entry

**KiCad study · HOLD.** The revised endpoint has **30 pages and 910 fitted positions**. The extra outlet controls, AC measurement and timing decoders are gone. The master now has a proposed one-epoch permission to begin the appliance DC sequence only after the bank settles. The grant is an executable host contract. No target firmware has been bound, and all nine physical holds remain open.

## What changed

| Quantity, one endpoint | Original 4054632 | Prior study 5838a03 | Current |
|---|---:|---:|---:|
| PDF pages including index | 44 | 44 | 30 |
| Fitted positions | 1,496 | 1,480 | 910 |
| SN74 logic packages | 141 | 133 | 78 |
| LTC6993 timers | 23 | 23 | 9 |
| Installed units before unselected hardware | 1,536 | 1,520 | 946 |
| Summed library rectangles, mm² | 43,820.5 | 43,714.2 | 33,464.2 |

Against the prior study, 577 fitted references disappeared and seven appeared, a net reduction of **570**. The additions are the two cord ends J9301/J9302 and U3257/U3258 with their two bypass capacitors and one pull-up. The earlier gross candidate of 556 comprised 507 AC controls, seven appliance attachments and 42 pulse decoder positions. Of the 507, ten reference and buffer parts still serve U2776/U2777 and eight parts still serve the mechanical switch. Those 18 moved to Pickups and Appointment. Another 39 positions disappeared from the panel, drivers, NTC networks, status and retention paths. The [BOM](BOM.csv) counts symbols. [Installation](Installation.csv) expands field assembly items. Do not add the two counts or infer routing, enclosure size, readiness or a price.

### DC first, with a real wait state

* S02 still launches the bank. S03 is the keyed upstream master. S01 remains the nearest station. DC power uses protected P1 and P2. Preserve S1/S2 isolated CAN, S3–6 RUN, S7–10 health and stop, empty S11/S12 and the existing floating clock termination. Battery-side current authorization, trip and reverse-current containment stay with each station.
* The host [master study](../../verification/distributed/review/Master.md) evaluates a charged, unloaded bank against the commanded reference and sample history, plus measured charging current and readiness for the live source ramp. A flat low voltage is insufficient. S03 issues a one-epoch permit in proposed OFFER byte 24 bit 7. Without a grant U2202 keeps PB10 low. A valid local START can leave both arms waiting with no coil energized.
* U2670 requires both local DC arms and PB10 LOAD_REQ. A qualified 0x83 in N3 allows the first negative-pole test. The appliance capacitor is still on the far side of the DC breaks. It requires separate controlled inrush, both match chains, dwell and loaded bypass proof. Renewal checks continue under load without reapplying the unloaded test. The simulated receiver drops PB10 and withholds execution on failed renewal. Lost permission after pickup latches the session out. [Safety](Safety.md) describes tests and blind faults.
* No indicator or extra enable pin. One STM32G474 U2202, no inverter FPGA. Removing this node would also remove local U2103 SPI sampling and S03's endpoint observations unless the regulator or interface changed. Even the current [pilot correction](Agreement.csv) has a case 3.307 mV outside its trial window. Keep local readings and hardware vetoes while testing that assumption.
* Raw PA0/PA1 edges go to the MCU. U2601/U2611 still require recent RUN on both channels and U2600/U2610 still require execution progress. Removing the width and order hardware costs independence. Repeated malformed pulses can renew raw recency. Correct software must stop execution renewal on a bad pair. Existing B5 readers reject the revised byte. Verify every participant against the new protocol.

### AC equipment and operating limit

The appliance is one intact MEAN WELL NTS-450-148GFCI, INV90001. No remote plug or AC wiring on the board. The manual switch remains physically under operator control. S90010 follows position and cannot prove the AC state. Require monitored OFF during DC connection and precharge, an unloaded manual start only after DC qualification, and separate authorization of a compatible standalone load. S03 can deny DC power. It cannot mechanically prevent switch motion, detect an attached load on a dark outlet or prove loss of AC.

The factory GFCI feeds a captive plug, common-trip two-pole QF90001 and a single cord connector. Protective earth is continuous. The [manufacturer review](../../verification/distributed/startup/Outlet.md) identifies a branch protection requirement. Verify the complete cord and enclosure, source acceptance, fault clearing, grounding, GFCI behavior, automatic recovery, thermal limits and exact suffix. No claims of a remote AC cut, field or PE pilot verification, metered power, backfeed detection, timed extinction, live servicing or uninterrupted battery removal remain.

At 116.4 V and unity power factor the [30 mΩ cord trial](Outlet.csv) gives **447.891 W** downstream from 450 W OEM. A continuous 450 W useful output would require 452.129 W from this appliance. Keep that goal open. [Main-state DC overhead](Supply.csv) drops from 30.297 to **22.779 W**. Modeled [DC room](Delivery.csv) at 450 W OEM, 70 mΩ is +12.628 W at 91% typical, +6.807 W at 90% and −5.246 W at 88%. None is a measured guarantee.

### Counterexamples and next checks

1. [Pickup](Pickup.csv) deliberately reproduces an early full step on the **old schedule** with 10 mF assumed inside the appliance. At two load phases, voltage crosses the 45 V upper alarm value in 7.95 and 10.85 ms. This is evidence against premature load admission. It does not show battery damage. The delayed nominal test at one phase gives a 45.665 V minimum. Verify the new grant timing with the actual OEM startup current and storage.
2. The existing [dock test](Dock.csv) still misses an early timeout by 164 ms at 52.5 V, 42 Ω, 10 mF and 1.5 mA. [Loaded dwell](Dwell.csv) also fails corner cases. Keep DC interruption, both opposed barriers, precharge and contact challenges until simpler inrush control has bounded shorted-switch, hot-plug, return, weld, residual-energy and second-start cases. F2101 has a 13.5 A hot trial versus a 15.003 A independent bound. Confirm chain, DC breaking duty and fuse selectivity.
3. Keep all six individually protected stores. [Bank options](BankOptions.csv) repeats one to six cans with 35 or 70 mΩ and 90 or 91% efficiency. One can falls below 45 V even with 35 mΩ. At 70 mΩ and 91%, three matched aged cans reach 45.460 V minimum and a low-impedance outlier can carry 4.166 A RMS. Recheck three and four with measured ESR, precharge, one lost can, control stability, load rejection, withdrawal of one battery and surge. A periodic solution cannot approve a smaller bank.
4. No proof of local interruption after a welded contact, hidden parallel return, common supply loss or semiconductors shorted through to a battery follows from zero-delay logic replay. Test the asynchronous CLEAR → Q_ARM → SENSE → MATCHED → IN_TIME → DC_SAFE → DOCK_OK → CLEAR feedback and switch follower mismatch. Local pack protection remains independent of the master.

## Test accounting

KiCad 9.0.2 checks the native sheet hierarchy, XML nets, pin functions, pad sets, branch wiring, all nine DNP locations and [33 injected wiring errors](Mutation.csv). Separate static checks exhaust 24 combinations of switch, loaded bypass and U2670 inputs. [Capture](Capture.csv) has ten synthetic receiver examples. No target timing credit follows.

[Adverse](Adverse.csv) records **111 outcomes**, including limitations. It does not report 111 safe hardware tests. Of the earlier 84 cases, 25 applied only to removed functions and were retired. They cover four AC startup interlocks, four remote and AC staging cases, two source and outlet expiries, eleven AC-only signal losses and four relay mirror faults. The 59 retained or reframed cases include four malformed-pair challenges now showing the raw detector limitation, one switch-loss case expanded into actual manual transitions, the revised execution holds, and independent withdrawal tests. The 52 additional cases cover 25 grant and revoke conditions, eight stuck timing inputs, three early commands, eight additional switch transitions, three additional lost proofs, one bias restoration and four additional undetected hazards. The old Cuts and Burden schedules and the 44 static combinations specific to retired gates are retired. Probe, alarm and startup assumptions remain [explicit](Power.md).

## Page crosswalk

Former pages reference 5838a03. The new columns count fitted symbols, with logic and timers as subsets. The manual switch and shared DC references are included only at their new destinations.

| Former | Now | Sheet | Former fitted | Fitted | SN74 | LTC6993 | Disposition |
|---:|---:|---|---:|---:|---:|---:|---|
| 1 | 1 | Inverter | 0 | 0 | 0 | 0 | Manual appliance and master wait sequence |
| 2 | 2 | Front | 33 | 33 | 1 | 0 | Retained |
| 3 | 3 | Storage | 24 | 24 | 0 | 0 | Retained |
| 4 | 4 | Stores | 38 | 38 | 1 | 0 | Retained |
| 5 | 5 | Input | 23 | 23 | 0 | 0 | Retained |
| 6 | 6 | Rails | 33 | 33 | 0 | 0 | Retained |
| 7 | 7 | Processor | 28 | 24 | 0 | 0 | PB10 from grant. PA0/1 capture. PA8 unused |
| 8 | 8 | Telemetry | 28 | 28 | 0 | 0 | Retained |
| 9 | 9 | Kelvin | 9 | 9 | 0 | 0 | Retained |
| 10 | 10 | Acquisition | 38 | 38 | 0 | 0 | Retained |
| 11 | 11 | Filters | 44 | 44 | 0 | 0 | Retained |
| 12 | 12 | Supervision | 48 | 48 | 4 | 0 | Retained |
| 13 | 13 | Cooling | 34 | 34 | 2 | 1 | Retained |
| 14 | 14 | Temperature | 42 | 29 | 0 | 0 | Six DC sensors |
| 15 | 15 | Watch | 44 | 20 | 0 | 4 | Four hard expiries only |
| 16 | 16 | Appointment | 50 | 39 | 6 | 0 | Manual yoke replaces outlet controls |
| 17 | 17 | Consent | 20 | 16 | 6 | 0 | Separate execution inhibits and DC request |
| 18 | 18 | Receipts | 28 | 28 | 14 | 0 | Arms can wait with no DC demand |
| 19 | 19 | Dock | 21 | 21 | 2 | 0 | Retained |
| 20 | 20 | Opposed | 44 | 44 | 0 | 0 | Retained |
| 21 | 21 | Actuators | 51 | 43 | 1 | 0 | Unused AC winding channels grounded at inputs |
| 22 | 22 | MatchA | 48 | 48 | 2 | 1 | Retained |
| 23 | 23 | MatchB | 47 | 47 | 2 | 1 | Retained |
| 24 | 24 | ContactTests | 57 | 57 | 10 | 1 | Retained |
| 25 | 25 | Pickups | 56 | 66 | 2 | 0 | Retained the shared DC references |
| 26 | 26 | Bypass | 34 | 34 | 7 | 1 | Require actual OFF throughout proof |
| 27 | 27 | Transfer | 24 | 24 | 12 | 0 | Cold entry from DC evidence only |
| 28 | 28 | Retention | 16 | 12 | 6 | 0 | Consume ON and DC states |
| 29 | 29 | Appliance | 11 | 6 | 0 | 0 | Intact appliance and protected cord |
| 30 | — | Mirrors | 29 | 0 | 0 | 0 | Removed |
| 31 | — | GuardA | 14 | 0 | 0 | 0 | Removed |
| 32 | — | GuardB | 14 | 0 | 0 | 0 | Removed |
| 33 | — | Source | 54 | 0 | 0 | 0 | Removed |
| 34 | — | Output | 54 | 0 | 0 | 0 | Removed |
| 35 | — | Earth | 46 | 0 | 0 | 0 | Removed |
| 36 | — | Witness | 39 | 0 | 0 | 0 | DC references moved to Pickups |
| 37 | — | Hall | 47 | 0 | 0 | 0 | Removed |
| 38 | — | PowerRead | 24 | 0 | 0 | 0 | Removed |
| 39 | — | BurdenA | 43 | 0 | 0 | 0 | Removed |
| 40 | — | BurdenB | 43 | 0 | 0 | 0 | Removed |
| 41 | — | Field | 34 | 0 | 0 | 0 | Manual follower moved to Appointment |
| 42 | — | Outlet | 39 | 0 | 0 | 0 | Removed |
| 43 | — | Bond | 27 | 0 | 0 | 0 | Removed |
| 44 | 30 | WireEnds | 0 | 0 | 0 | 0 | 49 DC and signal landings |
| | | **Total** | **1,480** | **910** | **78** | **9** | |
