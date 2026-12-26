# Shared power distribution

**Engineering HOLD · 0 units · 0 J.** This is a circuit and interface study. Keep all inhibits open. No procurement, fabrication, assembly, programming, wiring, battery connection or powered tests. [Current requirements](../../docs/requirements.md) · [Review](../../docs/design.md#auxiliary-power) · [Power diagram](../../docs/PowerDomains.svg)

## Follow the four converters

Open [SharedHead in KiCad 9](SharedHead/SharedHead.kicad_pro) or the [five-page plot](../drawings/SharedHead-Schematic.pdf). One set supplies all three [SharedStation](SharedStation/SharedStation.kicad_pro) taps. The stages are inhibited in the proposed population. The [new six-way power interface](Assembly/Trunk.csv) runs from J9106 through J9105A/B at each station. J9601 is the tap. The coded tail leaves all power ways individually insulated. P4 is positive 5 V where the old cable had AUX_R. Require mechanical exclusion of old plugs at every joint including the tail. No adapter.

| Way | Through net | Source and proposed setpoint | Station use |
| --- | --- | --- | --- |
| P1 | BUS48 | Individual battery boost stages export to the head | Q90009/Q90010 and both field fuses |
| P2 | SYS_RET | NT91001 at the head, W9601 at each tap | Permanent high-current bus negative and auxiliary return |
| P3 | SYS12 | [U91001](SharedHead/CarrierFeed.kicad_sch), carrier U2501, 12 V before transfer | F90009 to RET10 and F1401 to fan and coils |
| P4 | SYS5 | [U91002](SharedHead/Rail5.kicad_sch), 5.00 V | F90010 and F90011 to separate OVP A/B branches, F9601 to V5 |
| P5 | SYS3V3 | [U91003](SharedHead/Rail3V3.kicad_sch), 3.345 V | F9602 to V3V3 |
| P6 | SYS10V5 | [U91004](SharedHead/Rail10V5.kicad_sch), 10.62 V | F9603 to V10_AUX and U501 |

U91001 and U2501 are the same unit. Only the auxiliary rail sources count here. The main conversion stages remain pack-specific. The isolated cold supply is external. Gate pumps drive their own source-referenced pairs. The proposed branch switches and reverse blockers create no further regulated rails. See the [stage choices](SharedHead/README.md), [components](SharedHead/Parts.csv), [supply migration](../../verification/shared/Migration.csv) and [review variant](Assembly/).

The new 3.345 V control feed also shifts the Supervisor comparator and measurement references. The [Supervisor variant](Assembly/Population.csv) uses 33.2 kΩ at R2160 and 50.5 kΩ at R2162. The [calculated nominal crossings](Assembly/Limits.csv) are 50.376 V and 55.009 A. With 100 K drift the voltage trip can fall to 49.677 V for the selected source and 49.635 V in the aging trial. Requalify limits and ADC calibration before relying on a head measurement.

The [selected window calculation](SharedHead/Windows.csv) includes revised Control R8203–R8205 values of 16.2 kΩ, 33.2 Ω and 619 Ω. R8204 has a 0.1% initial tolerance and a 0.40% total allowance including drift. The 10.62 V trial leaves just 17.51 mV of undervoltage margin and 14.26 mV of overvoltage margin before additional errors. Both margins fail with 2 mΩ per pole. Earlier [nominal and trim trials](../../verification/shared/Margins.csv) use the old monitor ladder. Verify real connector and branch drops, load steps, ripple, component drift and the hot pickup window before relying on any setting.

## What changes at a station

The [station drawing](../drawings/SharedStation-Schematic.pdf) shows the functional pin assignments. X blocks require implementation. Each station keeps its two PCBs, Power and Control. The [population changes](Assembly/Population.csv) and [wiring changes](Assembly/Handoff.csv) apply to the earlier board and interface inputs. Old cable maps, auxiliary package gauges and M07 to K90011 no longer define the installation. The [derived FreeCAD review](../../mechanical/Shared.md) checks package envelopes and short P3–P6 conductor sections. Both [T19 return trials](../../mechanical/reports/SharedReturn.csv) hit obstructions in the retained geometry. The formed strip clears only after reducing two reserved volumes on a trial copy. The P2 bond, keyed connectors, wiring and distribution host still require design and qualification.

* **Permanent negative.** J104.2 stays on STN_RET_HIGH_CURRENT. K90011, its command and its contact indication are removed. X9661.3 is a high-impedance P2 sense input. An independent end-to-end continuity witness remains unresolved. P2 current can reverse or cancel even with all three stations connected. Keep sensing, communication, shields, test equipment and mounting metal out of that return path.
* **Battery boundary.** J101 still feeds both poles of K8101 and K90008 in series through X9630. Keep raw negatives separate. X9633 must prove all four contacts independently. K401 precharges and K402 bypasses. K501 and the local and tee switches still require independent proof and interruption. Keep [F501 and F1101](../interfaces/README.md#station-fuses) on either side of J104.1. A stopped station may still see bus energy.
* **Floating nodes.** Keep ISO_SRC, LOCSS and TAPSS local to their respective gate pairs. Require DC-capable drive with passive bleed and independent veto. X9621 needs a redesigned jaw sensing interface and preserved sense isolation. T94010 needs qualified AC sensing barriers. Connecting former isolated returns together would defeat those boundaries.
* **Standby and pickup.** The unheld F1401 branch passes through K90015 and X9640. The fan and U404 cannot consume brake or monitoring reserve. Require state-specific proof of open contacts before commands, bounded acquisition of airflow and contact feedback, and both RUN channels before conversion. X9620 omits signal implementation. Avoid circular permission in which the fan cannot start before AIR_OK. Any timeout, invalid proof or power loss must clear both arms and latch shutdown.

## Cold start and common faults

The external two-pole feed at J91005 is the proposed cold input to U91000. It must support startup and diagnostics before BUS48_HEAD becomes stable. Carrier feed guard U91011 needs independent authority and valid bus-side power before closing K2501. Require physical mirror, current and voltage proof, reverse blocking and bounded transfer before opening and proving both cold poles. U95004 must withhold AC enable until transfer, both arms and state-dependent coil and line proofs are valid. No automatic return to either input. These sequence requirements still need circuitry, timing and validation. R2504, R91501, R91601 and R91701 remain absent.

[Loss cases](Failure.csv) trace steady feed dependencies after transfer. A failed head SYS12 disables all three lower supplies. A broken P3 wire leaves those supplies at the head intact. Losing SYS5 affects both station overvoltage channels and both head cuts. Losing SYS3V3 removes power from both monitor logic and commands. Neither separate fuses nor duplicated sensors establish independence. Require default-off contacts and passive gate discharge even when the logic cannot signal a fault. Test failed-high sources and shorts separately. A shared supply can overdrive multiple branches before any fuse clears.

## Offline replay

Run from the repository root with Python 3.11+ and assertions enabled.

~~~sh
python3 -B electronics/distribution/check.py
python3 -B electronics/distribution/SharedHead/windows.py --check
python3 -B electronics/distribution/Assembly/build.py --check
make electronics
~~~

The first command checks the [source hashes](Sources.csv), [exported pins](Pins.csv), child part values, open links and [terminal assignments](check_faults.py). It challenges missing pins, crossed supplies at both ends, alternate returns, fuse bypasses and proof substitutions. All 16 combinations of the four battery contact poles are checked as ideal contacts. The KiCad 9 target also runs ERC and compares fresh XML on disposable copies. After reviewing deliberate circuit changes, use `python3 -B electronics/distribution/check.py --write` in a separate worktree to refresh pins, loss cases and hashes. Inspect the diff before accepting it.

The loss table assumes conducting branches at the onset of a fault and no indefinite storage or automatic transfer. Its device column lists directly affected KiCad power inputs. It omits unmodeled signal paths, backfeed and the response of control logic. An open P2 invalidates downstream references even with zero prior return current. The required response is a design obligation. No trip time, physical isolation, standby safety or fault containment follows from an offline pass.
