# R0 engineering review record

**Review state — HOLD.** This is the author's offline design check. Independent electrical, embedded, mechanical and safety reviewers have not signed. No powered trial, supplier release, assembly, fitted drive jumper or firmware image is permitted by this record. Preserve [the project gates](../../engineering/GATES.md) and [the signoff register](../../engineering/Signoff.csv).

## Reproduced observations

| Check | Observed result | Limit of evidence |
|---|---|---|
| [Supervisor native checks](Checks.csv) | KiCad 9.0.2 all-severity ERC, all-track DRC, unconnected and schematic parity counts all zero. 809 numbered pads agree with the exported pin table. Front placement export contains 191 fitted SMD locations. | No substitute for signed schematic review or procurement reconciliation. Local symbols and local STEP proxies remain candidate libraries. |
| [Field contact sheet](boundaries/Audit.csv) | 154 off-board symbols, 500 pins, no ERC findings. Pin numbers on ICs correspond to named package candidates. | Unselected switch, relay, module, connector and test block pins are functional positions. No wiring, drive current, clearing capability, simultaneous opening or line protection is qualified. |
| [Logic injections](Faults.csv) | All 262,143 unhealthy subsets of 18 observed signals during pickup dropped the ten pre-link requests. Recovery with reset and start held did not renew a request. | Assumes correct monitored inputs, ideal levels, simultaneous flips and eventual static settling. No timing, leakage, metastability or shared-supply coverage. |
| [Current and return paths](Returns.csv) | Each of the ten plane regions has one via per named supply or return pad. 745 total vias. Closest conservative barrel-land copper gap 0.13749 mm at U2103.10. No trunk force net enters the board. | The calculation assumes 35 µm outer copper, 20 µm barrel plating, 85 °C and full screened DC current through every segment and via in series. This overcounts parallel branches, omits plane spreading, joints and harnesses and does not establish usable voltage margin. |
| [Pair inventory](Lengths.csv) | Both 7.2213 mm CAN traces and each 6.7243 mm RUN leg stay on F.Cu without signal vias. | These are total routed lengths, including termination branches. No differential impedance or timing guarantee. R_SUM Kelvin lengths differ by 5.94 mm and R_LOAD positive sense has two vias. Rework noise coupling and Kelvin symmetry after analog review. |
| [Mechanical fit](Fit.csv) | 280 exported solids, 279 centers matched to the installed model, 207 non-supervisor housing entries retained. All 92 jacket, SWD and M2 access gauges cleared in their specified state. | Board placement envelopes and first wire departures only. The driver at X −67, Y 48 would hit both front actuator and isolation key witness if left in place. They leave with the lid. Full bends, strain relief and tool tolerances remain open. |

The check scripts read the regenerated KiCad XML, board, assembly and STEP independently of the placement generator. The schematic and PCB originate from one design description. Repetition of those results is not independent human approval.

## Stop and restart logic

The reserved external FIELD_A/B proofs must independently include supply windows, pole state, contact challenges, brake health, seat and latch proofs, capacity validity, transfer and inverter mismatch when applicable, clock and data loss and trip feedback. A low voltage, floating wire, lost local bias or broken return may never be interpreted as a valid positive proof. The board cannot establish these facts from the CAN roster.

1. U3101 and U3201 require refreshing edges from separate MCU tasks. Their 47 kΩ and 10 nF timing products are 470 µs before device coefficient and tolerances. Use the SN74LVC1G123 timing curves and qualify clear release, stuck-high trigger and shortest/longest pulse. Pushing a watchdog pulse through GPIO verifies no safety function by itself.
2. With all monitored conditions valid, a new RESET_REQ edge captures the open-pole EDM proof in U3106/U3206. A later START_REQ edge clocks U3107/U3207. No start or reset level is sufficient on its own. Stop and trip enter asynchronous clear. U3108 and U3208 require agreement of both active latches.
3. Precharge precedes load pickup. FEED_OK means independently proved transfer. INV_OK means the isolated inverter interface is already identified and safe for a controlled DC sequence with AC isolated. Neither may be synthesized from an enable request. U3118 and U3218 sample the two hard permits on a new LOAD_REQ edge. Both pickup latches must agree before either DC request can pass. Independent precharge/main exclusion, measured tail, precharge duration, actual AC proof and limiter echo remain mandatory external functions.
4. U3116 and U3216 select transfer/inverter readiness during a request and the inverse pickup state otherwise. A request dropped after pickup trips instead of automatically re-enabling on recovery. U3115/U3215 monitor the four local mechanical/thermal conditions even if FIELD feedback is stale. U3117/U3217 cross-check both supervisory paths. Either key, seat, heat or lock violation also interrupts permission locally.
5. R2627, R2628, R3120–R3123 and R3220–R3223 are open between each request and its terminated output. Both RUN transceivers stay disabled. Field.R5016 interrupts the separate brake gate path. This review population cannot regulate or brake a live bus.

### Negative controls and unresolved common points

The initial exploratory topology allowed application requests to reappear when FEED_OK or INV_OK returned while FIELD remained high. R0 adds the qualified pickup history and local static proof gates described above. The regression now injects each readiness loss independently with both FIELD channels still high. Bypassing the corresponding proof multiplexer, singly or together, deliberately recreates a false permit in the model. Dropping the independent FIELD inputs still removes all pre-link requests and requires fresh actions. **One stuck local monitor plus incorrect external proof remains unsafe.** External safety logic must derive its own measurements and interruption path.

The mux and asynchronous clear loop needs minimum pulse-width analysis and hardware proof across slew, brownout, reset bounce and both simultaneous and staggered loss. Switch debouncing and anti-tie-down of the physical reset and start controls have no qualification. A shared U2102, MCU output, rail, single return, shorted jumper, stuck contact or biased comparator can defeat the assumptions. The hardware must remain inhibited through isolation, EMC, slew-rate and fault testing. No safety integrity classification is claimed.

## Electrical corrections and open decisions

| Owner | Required next evidence |
|---|---|
| #7 #8 #16 | Demonstrate independent threshold references and load trip hardware. Test each Kelvin open, swapped tap, failed comparator, shorted clamp and disconnected BUS_RET. An open BUS_T can read falsely low. Do not allow the open-sense state to renew permission. A 0.2 mΩ shunt dissipates 0.98 W at 70 A and 4.5 W at 150 A. Check heat and overload ratings independently. |
| #9 #46 | Validate six branch fuses, 220 Ω main discharge and 1 kΩ local dumps under failed cells and lost power. Independent hot switches and mirror contacts remain candidates. Ensure the head trigger can absorb a load rejection even when the ADC rail or J2105 is lost. Measure clamp pickup, delay, main branch residual power, overshoot and repeat energy. |
| #10 #14 #16 | Six of 18 valid-code stress cases fall outside the preliminary windows. Qualify the loop references, compliance, isolated 6 V and 5 V supplies, failure detection and independent challenge switches. Verify partial seating and reliable positive opening before disconnect. |
| #13 #23 | The J404 interface study models the two permit optocouplers as isolated signal switches. The receiver must supervise current, wire shorts, stale proof, mirrors, independent trip and actual loaded output. No rating for those channels, the inverter, mains isolation or DC cutoffs is claimed. |
| #17 #50 #72 | Prove actual ADC coherence, bus feedback age and task timing. A multiplexed scan is a gap against a simultaneous acquisition requirement. Confirm alias rejection, CAN bus-off, stale status and deterministic startup with both watchdog channels. Keep SWD isolated and require cold enrollment. |
| #19 #20 #61 #69 | Verify manufacturer drawings, package suffixes, footprint polarity, creepage, full clearance class for high-side sensing, mounting, mask, tenting, paste, fab stack, trace returns and heat spreading. Audit the installed copper netlist independently against the XML. Recheck return discontinuities at all layer changes and register every component with an approved source. |
| #23 #24 #63 #67 | The external regulator and protected supply chain, cabling, sealed contact insert, capacitor carrier, isolation, thermal and breaker volumes still require actual parts and full routing. Retain the upper cleat intrusion and top-actuator access restrictions in mechanical review. |

## Future test record requirements

All entries below are prospective, with **0 J authorized**. The applicable stage needs an approved fixture, hardware energy limits, calibration and independent witnesses before any physical operation. Reject an unknown configuration, broken custody, missing approval, invalid probe, false proof, unexpected heat, conflicting readback or any uncontrolled current.

| Test | Observation points | Required evidence before progression |
|---|---|---|
| HD-01 population | Ten R0 links and Field.R5016, labeled panels, J2201 and J3804 | Inhibited records, revision identity, no substitute hardware, correct pin 1, no hidden solder bridge. |
| HD-02 return integrity | HEAD_RET, AUX_R, both RUN returns, BUS_RET, CLK_R_ISO, DOCK_R, HEALTH_R, MON_RET, shield and case | Separate isolation evidence and no current path on any open return, backfeed, neighbor, meter or debug cable. Fail closed on missing data. |
| HD-03 sensing | J2120–22, J2104, ADC DRDY-equivalent transaction timestamps, J2105 and isolated copies | Signed transfer coefficients and uncertainty through the operating corners. Compare both voltage taps with direct readings. Verify clipping, reversed sense and unpowered inputs cannot appear healthy. |
| HD-04 inhibit | U3106/3206, U3107/3207, U3118/3218, every pre-link and terminated output | Compare the saved fault vectors with independent hardware observations. Lost clock, data, watchdog or readiness must not automatically re-arm. Verify passive cutoff under loss of all bias. |
| HD-05 measured response | Hardware trigger, carriers at last source, source switch current, both cut currents, AC proof, contact mirrors | Prospective end-to-end budgets from GATES.md are 100 µs to suppress injection on load loss and 1 ms to physically remove the load on source loss. Relays and modeled GPIO transitions alone cannot demonstrate either. |
| HD-06 custody | Field.J5005 and J5007, J406 on both sides, source stores and each isolated bank | Require measured safe residual voltage and current, no replenishment and no rebound on every trapped island. A timer, switch position, firmware or dark display cannot authorize access. |

Archive the board and harness revisions, fixture IDs, approvals, tester, serials, environment, calibration, raw traces, discrepancy and retest for each observation. The only completed work here is offline.
