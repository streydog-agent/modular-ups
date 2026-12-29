# Station wiring and passive end

For formed lengths, gauges and terminations use the [installed station loom](../../physical/Harness/Handoff.md), [Mueller clip leads and inline F101](../../physical/Case/Clamps.md) and [dock wiring](../../physical/Load/Wiring.md). The [length reconciliation](../../physical/Harness/Allowances.csv) separates the schematic allowances from the formed wires.

**C3 draft, [engineering HOLD](../../docs/Signoff.csv).** [Interconnect.kicad_sch](Interconnect.kicad_sch) is the KiCad 9 wiring hierarchy. Three identical station harnesses, one passive cap. It creates no PCB. The only station laminates are [Power](../Power/Power.kicad_sch) and [Control](../Control/Control.kicad_sch). Their children contain all the active circuitry. The separate [inverter](../Inverter/Endpoints.csv) supplies the other end. R31319 remains open and holds CLIP_OK low pending clip and return qualification. Preserve every other physical omission and cold lockout. No procurement, construction, programming or operation is authorized.

| Trace | Authoritative files |
|---|---|
| Native pin, location, population | [Pins](Pins.csv), [BOM](BOM.csv), [kit totals](Kit.csv) |
| Actual board termination, copper and mate | [Links](Links.csv), [31 direct pairs](Pairs.csv), [wire allowances](Wires.csv) |
| Entire assembled chain including empty positions | [Seats](Seats.csv), [Mates](Mates.csv), [Continuity](Continuity.csv) |
| Battery connection, pilot and follower | [Architecture](../../docs/relay-450.md), [charge trials](Charge.csv), [contact sensitivity](Pickup.csv), [Control sequence](../Control/Sequence.md) |
| Unqualified limits | [Screens](Screens.csv), [Temperature](Temperature.csv), [Clearing](Clearing.csv), [Copper](Copper.csv) |

## How to follow the station

Each X board symbol represents a wire landing on Power or Control. A signal name on a field drawing can differ from the board name. [Links](Links.csv) maps every landing to its board pad. [Pairs](Pairs.csv) reconciles the [board contract](../../docs/relay-pairs.csv) with the live KiCad exports. Each station carries 31 inter-board conductors and 48 other field connections. S01 is the inverter end, S02 the first power source and S03 the key holder.

| Page | Wiring |
|---|---|
| 2–3 | Thirty-one dedicated inter-board runs, including the Kelvin sensors, JOIN_REQ, TEST_REQ and AUX_HOLD. Do not carry power on sense wires. |
| 4–5 | Stock clamps, in-line F101 in the positive lead and separate insulated temperature sensors. The negative lead connects permanently to P2 through J7841 and J554 while seated. Removing the battery still leaves the bus feed. |
| 6 | S9672 requests control power only. The pilot selector and the resistor temperature chain are independent. The raw current-code key is retired. Require positive pack qualification and a fresh profile before any use. |
| 7–8 | Panel, local stop and two-wire fan. F501 and F1101 sit in series between output shunt and bus. J7843 and J7844 join at P1. The P1 feed for control power has its own fuse on Power. |
| 9–10 | Permanent trunk, S3/S4 load command, S7/S8 passive loop, clock and keyed role. |
| 11 | Passive cap with fixed CAN and clock termination. |

## Detachable leads

The 29 December 2026 owner change replaces the proposed fused clamp with two stock Mueller clips and one in-line holder per station. The electrical nodes from `7abdb79` remain unchanged. The two jaws of each clip are isolated from each other at rest. Cable only one arm and insulate the spare terminal, which also becomes live on a post. Keep both temperature leads, both 4.99 kΩ series resistors and the insulated NTC on each cable arm. See [fit and fault checks](../../physical/Case/Clamps.md) and [supplier evidence](../../physical/Case/LeadSources.csv).

| Path per station | Component | Nominal external length |
|---|---|---:|
| JAW1.2 to F101.1 on TOOTH_P | Red BU-111-2 to the 14 AWG input of Littelfuse FH101, 01500603Z | 40.264 mm **unfused** |
| F101.2 to SP101.A on FUSED_P | 0314020.MXP in FH101, 14 AWG tail to the striped side of Molex 19164-0077 | 71.840 mm |
| SP101.B to JBAT1.1 via W101 | 10 AWG on FUSED_P, CABLE_P at the plug | 364.317 mm |
| JAW2.2 to JBAT1.2 via W102 | Black BU-111-0, 10 AWG on TOOTH_N, CABLE_N at the plug | 542.541 mm |

SP101 is one permanent copper joint. [Wires](Wires.csv) therefore has **two FUSED_P rows**, distinguished by Group. Both `FH101 tail` rows are included in the one factory loop. Do not add them to bulk 14 AWG stock. [Tail cuts](../../physical/Case/TailCuts.csv) start at the moulded faces. The six 650 mm allocations for force and sensor leads are preliminary stock allowances. [Case cuts](../../physical/Case/Cuts.csv) give the fitted and rough lengths including ends. Packed and deployed rows describe the same six pieces per station. Count each once. [Station stock](../../physical/Harness/Stock.csv) covers the fixed loom and cap separately.

**Why retain F101.** A pinched positive cable or a bridged plug can short the battery through W102 before any station relay, shunt or fuse. A loose lead attached only to the battery has the same exposure. A station trip or unplugging the station cannot interrupt that loop. A pack alone would suffice only with documented, coordinated source protection for the actual external wiring and connectors. No such coverage has been established. F101 is the candidate interruption point for a downstream short. It leaves the positive clip and short input tail exposed even when the link is open. Guard that leg against chafing and crushing. Require independent pack protection or exclusion of faults there. Never use the holder as a switch.

**No continuous or fault rating is released.** The 20 A cartridge and holder markings give different 25 °C guidance of 15 A and 12 A respectively. The 16 A sensitivity case exceeds both, and a 240 W trial can exceed the holder guidance. The [wire screen](Copper.csv) uses Alpha 6719 typical resistance at 20 °C and ideal 2.08 mm² copper for the two exposed tails. At 16 A these contribute 0.876 W and 0.238 W. Add about 0.909 W for the nominal cold link and 0.256 W for every extra milliohm at a contact. The 85 °C wire trial uses 0.00393/K, with no claim about hot joints or vinyl temperature. Qualify the single power jaw, 14 AWG solder joint, splice, crimp, covered holder and actual RMS current together. A 26.8 V source through 2 mΩ gives 13.4 kA, above the cartridge's 10 kA at 125 VDC comparison. A weaker source can persist below fast clearing. Require total clearing energy and arc, holder withstand, BMS behavior and measured thermal margins for each pack.

## Cooling and clamp temperature

The fan receives 12 V through F1401 whenever the local supply is up. Insulate the tach and PWM ends separately. Confirm the selected fan runs at its intended speed with PWM open. RT1401 measures local ambient temperature. Operation depends on the measured thermal conditions. Loss of a speed pulse or air movement alone cannot withdraw permission. The panel lamp and its feed are gone. PANEL_N still connects the second stop contact to local ground.

All nine normally closed temperature switches remain in one loop. A cold, closed stop supplies the loop. Opening any one contact removes FAULT_N at J7601 and the hardware permission at U1881. The second stop contact separately drives INPUT_LOSS. Verify the last current pulse, release of both relays and the need for a fresh start after the hardware cools.

| Location | Switches |
|---|---|
| Two fuse sockets | TS9410, TS9411 |
| Input precharge, characterization and bus precharge resistors | TS414, TS415, TS503, TS504 |
| Spreader, C502 capacitor and P2 socket | TS9413, TS9414, TS9415 |

The [kit](Kit.csv) allocates one dielectric mount per switch, nine per station including TS415. Switch part numbers and trip temperatures are provisional. With a stalled fan or blocked duct, compare the hottest winding, MOSFET junction, connector, capacitor, resistor and fan motor to the closest sensor through shutdown and heat soak. Bound delay and tolerance against the actual device limits. The spreader can lag silicon, and neither inductor has its own contact. A shutdown request cannot interrupt a failed-on path by itself.

Only four of ten small boot cavities carry contacts. J110 positions 4 and 5 go to J102.4/.5 and the positive clamp RT101. Positions 9 and 10 go to J103.9/.10 and RT102. J102 and J103 share one shell. Insulate both 10 kΩ beads and all four wires from the posts, power leads and conductive clamp hardware. Prevent earlier boots from mating. The separate control returns P_COM and N_COM each reach PGND through 100 Ω. The former three tooth leads on each jaw are gone. A battery step can show aggregate path loss but cannot locate one resistive tooth.

The [sensor calculation](Temperature.csv) reads the actual resistor values. Each 20 kΩ pull-up sees the bead, two 4.99 kΩ lead resistors and the 100 Ω return. The example 40–75% window admits about 3.253–49.920 kΩ at the bead. A nominal 10 kΩ bead gives 50.10% of the rail. Either open lead or a short across the bead falls outside the window. A detached cool bead or one bypassed lead resistor can still look valid. Verify sensor retention, temperature curve, lead damage, tolerance and delay with the installed clip. A conductor touching a power post outside the bead resistors can expose the board directly to pack voltage. Check dielectric separation and abrasion along the whole cable.

## What the numerical checks cover

* [Charge](Charge.csv) uses nominal capacitor values and resistor values read from the Power XML. The pilot models a 26.8 V source charging a discharged local and illustrative remote capacitance through 22 Ω. A follower first precharges locally, then a separate 164 Ω branch across K501 charges its local 945.21 µF nominal storage from the live bus. Nominal differential is 24 V. Negative export during this transfer must not be confused with current entering the battery. The capacitor bank, initial conditions, pilot current, auxiliary draw and leakage need measurement. Body diode drops, inductance, contact motion and converter control are excluded from the ideal RC trials.
* [Empty-bus trials](EmptyBus.csv) compare a sustained local source charging P1 through R503/R504 and the voltage from charge sharing alone. The final column before HOLD assumes isolated high-side storage, zero load and no help from the low side. A sink above initial available current prevents the assumed ramp. See [the conditions](../../docs/characterization.md#can-the-same-resistor-charge-an-empty-bus).
* [Screens](Screens.csv) includes the one-count resolution, opposite divider errors, a stalled pilot, a stuck-on join switch and an auxiliary reverse-feed counterexample. At 1 mA load, the 164 Ω path leaves a 164 mV difference indefinitely. At 5 mA that rises to 820 mV. The branch shunt resolves approximately 8.06 mA per ADC count at nominal gain. Its near-zero reading cannot prove match. Both voltage and signed current need calibrated bounds.
* [Pickup](Pickup.csv) tests indicated error plus sensing and motion allowances divided by minimum loop resistance. All rows are sensitivity cases. Actual qualification must include held match through pickup, contact bounce and failed switching. No arbitrary voltage threshold is imposed.
* [Clearing](Clearing.csv) treats constant prospective current and nominal melting I²t as a comparison only. It excludes arc interruption, pack foldback, temperature, selectivity and BMS shutdown. Fuse coordination and installation remain open, including both small auxiliary fuses. [Copper](Copper.csv) retains the earlier 2 × 650 mm allowance and B7 sensitivities separately from the fitted lead estimates.
* [The prior adapter study](https://github.com/streydog-agent/modular-ups/tree/b539b03/electronics/Interconnect) preserves the old K502 rise, two-stage starter and diagnostic load tests. Their assumptions cannot carry over. The [current inverter](../Inverter/README.md#schematic-freeze) retains the C3 interface and ends at the unmodified GFCI face.

## Battery characterization wiring

J7636.1 on Control reaches J7836.1 on Power over BR_TEST_REQ. It requests only the [local pulse load](../../docs/characterization.md). Its return uses the station ground. Keep the paired R415 force leads away from R9670 Kelvin wiring. The [kit list](Kit.csv) counts one lead pair and one normally closed TS415 contact per station. Power owns R415. Fit TS415 against the load body and interrupt the existing thermal chain between TS414 and TS503. Check the temperature, insulation, clearance, DC current, lead inductance and the response time of the mounted assembly. An open loop withdraws permission. Only verified interruption can clear a stuck power switch.

## Chain, cap and return faults

Preserve [B7 guards and key exclusions](../../verification/distributed/fit/Joints.md). Inverter → A of S01, through B→A at S02 and S03, B of S03 → cap only. P1 and P2 use separate guarded PP inserts, red 1327FP and black 1327G6FP with 261G3-LPBK. A and cap are 43025-1200 with 43030-0002. B and inverter are 43020-1200 with 43031-0002. The cap has only S1/S2 and S11/S12 populated and two dielectric power wells. Neither A nor inverter may have S11/12 metal. C1…C4 are REF_TEST, CLK_A, CLK_B and CLK_R_ISO, through Control copper. Only cap S11→C2 and S12→C3 turn local TX onto the line. One 120 Ω per differential pair at each end. No extra drain, shield or shared power pin. Only the passive cap cams change both role witnesses. Confirm the D2F terminal identities by function, COM=1, NC=2, NO=3 on this drawing. The physical middle contact is NO. JA9105 and JB9105 replace B7 aliases J9105A and J9105B for numeric KiCad annotation. Both faces leave S5/6 and S9/10 empty. S3/4 are through connections to the isolated load LED. S7 goes through both latches on each station and then seat, lock, stop and the passive 2.20 kΩ code at the load. S8 returns through all stations. The master alone selects both pairs. A seated dark station maintains copper continuity but cannot return a valid station grant. The [new chain contract](../../verification/distributed/review/LoadEnable.md) supersedes the B7 population. Prevent mating mixed revisions.

[Continuity](Continuity.csv) checks the three-station chain and all nine thermal switch openings at every station. There is no extra P2 path from a single broken connection with the follower taps open. With a second ground on S4 or S8, a broken P2 can divert load current into a signal wire. Check a welded return contact, insulation faults, the low-current switch rating and shutdown before release. The interlock reports aggregate continuity only. Local battery trips and stale command expiry must work without an electronic series switch on S7.

The station has no active return probes or pickup windings. Its two extra springs and targets at Y172 are retired. The [frozen inverter interface](../Inverter/Endpoints.csv) retains flush lands J9191/2 on P2 and the former clock return. The recorded J9193/4 mates and Z24/36 fixture are superseded by **dielectric blanks** on S01 face A in [Mates](Mates.csv). Confirm spacing and insulation on the [installed board](../../physical/Inverter/README.md#installation-handoff) at Y172, Z66/78. AP2_METAL and ARF_METAL remain the inverter-facing pin labels. W9602 carries the A-side power return to the hard P2 tee. W9603 carries J104.2 to the same tee. C4 reaches Control directly and stays separate from P2.

### Which faults remain invisible

There is no automatic continuity measurement of W9602, W9603 or the former C1/C4 pair. [Reference](Reference.csv) verifies no local source or return reaches the two spare conductors. R2207 on the frozen inverter still bridges them. The [old divider experiment](https://github.com/streydog-agent/modular-ups/blob/469d96c/electronics/Interconnect/Reference.csv) used circuitry removed in this study.

The clock and CAN now use P2 as their common reference. A high resistance or open P2 can exceed the interface common-mode limits or divert current through protection paths. A successful handshake does not establish continuity of the power return. [Continuity](Continuity.csv) includes the effect of unintended bonds on both sides of an open. At 10 A, a 120 mΩ alternate path would dissipate 12 W.

**Acceptance boundary for C38 and C88–C93.** Preserve R31319 open. On the eventual assembly, verify P2 and its local tap individually, including insulation to C4 and other signal contacts, conductor retention, four-wire resistance, and heating under the supported electrical envelope. Challenge missing C4, a broken seam, a broken tap and unintended bonds separately. Require inhibition on loss of reference or timing. If a credible alternate path can carry harmful current while permissions persist, the design remains blocked pending a change that excludes the path or detects and interrupts it in time. Keep charger grounds and test equipment returns isolated from these paths.

Each differential pair has fixed 120 Ω terminations at the cap and inverter only. An ideal isolated DC check would read 60 Ω with both, 120 Ω with one or 40 Ω with a third. Check actual bias, installed cable and line behavior, communication errors, clock skew, message expiry and shutdown after a lost signal. A healthy resistance reading alone cannot establish any of those.

## Reproduction

Run `python3 -B electronics/Interconnect/check.py --check` at the repository root. `--write` is for intentional regeneration after both board endpoint tables are current. It runs KiCad ERC, extracts all four native netlists, verifies mates and missing-conductor cases, exercises [continuity](topology.py), [direct supply, ADC and coil pins](handshake.py), [RC sensitivities](physics.py) and [clip window faults](thermal.py). The digital sequence is checked by Control. Preserve the open inhibits. The copper model tests specified shorts and openings. It cannot prove the absence of leakage, a diode failure, thermal damage or a second return through the outside world.
