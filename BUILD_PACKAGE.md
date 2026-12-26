# Compact kit · builder's review package

**PK01 · HOLD · desk review only.** [Start here](START-HERE.pdf) or open [index.html](index.html) from a local copy. No order, request for quotation, fabrication, assembly, physical programming, connection or energization is approved. The design cannot yet be built and tested as a complete kit. [Current decisions](engineering/Signoff.csv) · [Applicability](manufacturing/package/Applicability.csv) · [Checklist](verification/kit-deliverables.csv)

**Read [the review corrections](manufacturing/package/Review-notes.pdf) before using P01 or BT01.** [The #25 notes](reviews/prototype/Corrections.md) take precedence as additional stops. The frozen P01 and BT01 originals keep their own page numbers and scopes. Receipt kit_plan records allocated demand. Order kit_plan includes stock rounding. H05-30 needs 4,240.509 mm against 5,000 mm of modeled stock.

## First establish identity

The full review ZIP preserves repository-relative references. Extract the entire directory into a fresh location. Compare the ZIP digest to the independently supplied value before running code. Check the full Git revision and edition in the archive's `CANDIDATE.txt`. The archive also contains `manifest.csv` and `SHA256SUMS`. Run this from the extraction root with Python 3.11 or later.

~~~sh
python3 -B manufacturing/package/verify.py --desk
~~~

A mismatch stops review of that copy. Preserve the discrepancy. A pass establishes document consistency only. The [first archive assessment](reviews/prototype/README.md) records the earlier 580ca4e edition. Use the new archive’s own external digest and CANDIDATE.txt for every later issue. The [packaging instructions](manufacturing/package/README.md) cover fresh checkouts, the smaller highlights edition, tool versions, portable firmware dependencies and deliberate rejection tests. Never merge extraction directories, recalculate hashes to hide changes or record evidence inside the original.

## Read the set in this order

| Review | Files and identity checks |
| --- | --- |
| 01 · Scope | Read the [requirements](studies/requirements/), [18 design findings](reviews/architecture/Concerns.csv), [release gates](studies/stage-permissions/Evidence.csv) and [independent decision form](studies/stage-permissions/Decision.csv). No current signature, waiver, lot, serial range, active setting or authorized quantity. |
| 02 · Order model | Choose **Order lines** in the [offline reader](manufacturing/purchasing/index.html), then select **one** scenario. Join [Allocation](manufacturing/purchasing/Allocation.csv) by line to [Order](manufacturing/purchasing/Order.csv). [14 draft packets](manufacturing/purchasing/Packets.md) partition those same lines. [Exclusions](manufacturing/purchasing/Exclusions.csv), [gaps](manufacturing/purchasing/Gaps.csv) and [support](manufacturing/purchasing/Bench.csv) are distinct. No supplier contact or substitution. |
| 03 · Boards | [PCBA-01](manufacturing/pcba/) binds six KiCad 9 projects to prints, BOM, position, stack, net, stencil, X2 and NC files. The [atlas](compact-atlas/index.html) locates references and copper. Cross-check against [R1](consolidation/source-integration/), [I1](consolidation/interfaces/), [open links](manufacturing/pcba/OpenLinks.csv) and [process gaps](manufacturing/pcba/Process.md). The [L01 transfer study](studies/library-transfer/README.md) adds J7822 mask and Supervisor refill stops. Keep its scratch trials outside CAM. |
| 04 · Mechanics | Open the [K01 assemblies](compact-kit/), [M01 source](manufacturing/source/Assembly.pdf), [M01 head](manufacturing/controller/Assembly.pdf) and [common parts](manufacturing/kit-hardware/Drawings.pdf). Apply [K01 overrides](compact-kit/ECN.csv), especially S21. Review [ownership](manufacturing/mechanical/Ownership.csv), [joint schedule](manufacturing/mechanical/Fasteners.csv) and [C01 magnetics, forming and cooling](manufacturing/custom-parts/). |
| 05 · Wiring | Compare the [W01 overlay](studies/source-wiring/), [34-sheet harness drawing](manufacturing/harnesses/Harness.pdf), [connections](manufacturing/harnesses/Connections.csv), [physical endpoints](manufacturing/harnesses/Ends.csv), [I1 port map](manufacturing/harnesses/PortMap.csv) and [tool gaps](manufacturing/harnesses/Tooling.csv). Six series-only rows prohibit jumpers. Never convert a logical obligation to a cut length. |
| 06 · Firmware | Match [devices](firmware/kit/Devices.csv) and [artifacts](firmware/kit/Artifacts.csv) to the [programming exclusions](firmware/kit/Programming.md) and [calibration record](firmware/kit/Calibration.csv). Only inhibited U701 and U2202 diagnostics and fixed-low U1802 RTL exist. No configuration bitstream, approved image, calibration or flash operation. |
| 07 · Assembly and test | Follow [BT01, 53 pages](manufacturing/build-test/Bench.pdf) against [Route](manufacturing/build-test/Route.csv), [operations](manufacturing/build-test/Steps.csv), [acceptance cards](manufacturing/build-test/Tests.csv), [fixtures](manufacturing/build-test/Fixtures.csv), [blank forms](manufacturing/build-test/forms/) and [IE01 inert studies](studies/inert-evidence/). Read every stop before the dependent step. Exact limits and physical fixture designs are incomplete. |
| 08 · Review record | Keep [exceptions](reviews/architecture/Concerns.csv), [commercial actions](manufacturing/purchasing/Actions.csv) and [test deviations](manufacturing/build-test/forms/Deviation.csv) open until independently resolved. [Traceability](TRACEABILITY.md) and the [roadmap](ROADMAP.md) identify owners and required evidence. |

## Reconstruct one planning case

P01 estimates the compact product at **$32,365.03** before support or gaps. Its 808 lines represent three Power R1 and three Control R1 boards plus one each of Supervisor R0, front-entry S18, I1 Carrier and combined Tail. Include the common six-can bank, removable NTS-450-148US, dock, case, covers, clamps and leads. Batteries travel separately. The 1,500 W class NTS-1700-148US and additional fourteen cans are a different, unpriced study.

Reconcile the 1,249 fitted board placements to 1,248 PCBA-owned fits plus I1's U2501. Leave JP602, R535, R546, R8405 and R8408 open on every Control. Keep all ten Supervisor omissions and Carrier R2504 open. Add three Front JP401 barriers and one Brake R5016 to the 26 routed omissions. Review those [30 controls](manufacturing/package/Omissions.csv) plus [31 other I1 exclusions](manufacturing/package/AdditionalDNP.csv), including absent U90067. Keep all J403 leads absent from compact. Count R2504 only once. Exclude C503. Do not duplicate supplier-furnished parts or add original subsystem schedules to P01. Three CP-L501 reactors include the matched adhesive kits. Use [bundle credits](manufacturing/purchasing/Partitions.csv) before comparing inclusive offers.

**Example trace.** BT01 sequence 100 gives S02, A09, manual page 16. Look up `P.Power.C502` in Allocation, then `Cat.APL90A821LH080` in Order. One hand placement on each Power × three means three fitted, zero authorized. Compare the [Power underside drawing](manufacturing/pcba/HOLD/Power/Drawing.pdf), [forming criteria](manufacturing/custom-parts/Inspection.csv), polarity, vent, restraint, solder and both sides of R580 before accepting even a proposed inspection sequence. Supplier installation would require prior forming evidence. There is no second fitting operation.

**Correct the A09 drawing lookup.** Use [AP90](studies/apl90-mount/AP90.svg) for C502 forming. K01-03 concerns R501. See [assembly stops](reviews/prototype/Stops.csv), [gate stops](reviews/prototype/GateStops.csv) and [the 138 corrected lookups](reviews/prototype/Visits.csv) before following any manual reference.

The [scenario totals](manufacturing/purchasing/Totals.csv) keep a single source ($7,753.09), isolated R0 ($260.15) and service stock ($123.56) separate. None is an authorized first lot. For compact, preliminary setup, conversion and consumables add $6,508.55 before equipment. [Support totals](manufacturing/purchasing/SupportTotals.csv) omit 18 unknown costs. The [planning bridge](manufacturing/purchasing/Bridge.csv) excludes freight, taxes, qualification and the unresolved full installation. No delivered price is known.

**Avoid two ID traps.** On BT01 sheet A07, “Capture J8401 before A01” refers to the [W01 PACK_PWM wire A01](studies/source-wiring/Features.csv). It can [block J8401](studies/source-wiring/Access.csv). Keep the BT01 sheet A01 and M.A01 mechanical item distinct. In Devices.csv, `count=3` is the roster size. Seven rows represent one U2202 in the head and three U701/U1802 pairs, each assigned once.

## Rehearse the evidence sequence on paper

| BT01 sequence | Boundary and evidence |
| --- | --- |
| 001–002 | G01–02, #58. Separate inert replica and loaded-gauge decisions. No witness results. The K01 upper size exceeds 20 L even with incomplete contents. |
| 003–019 | G03 requires #19, #20, #24, #58 and #74 before #25 can name one lot. Repeat G03 and G04 for each changed article. G04 is dry inspection only. G05 covers separately bounded loose coupons and metrology at #26. Only a Supervisor mask is proposed. |
| 020–060 | G06–08, #27–29. Distinct non-switching, revised single-source and fault articles. G09, T24 at #30 is an independent replication decision. No conversion of the instrument population. |
| 061–117 | Start #77 records for a separately approved compact lot. G03 and G04 repeat. Follow A01–20 and repeat applicable earlier proofs on the actual configuration. No automatic permission to assemble or use a meter. |
| 118–138 | G10–11 emulator and loss evidence, G12 site, G13 each battery, G14 compact AC, G16 endurance and G17 as-built handoff. G15 and T40–41 belong only to expansion. #36–39 address transport, compliance, pilot manufacture and final release. |

For each test join the gate in Tests to Fixtures. Require separate signed limits, calibration, source and return inventories, shutdown and trapped-energy custody before considering any physical action. Record the approved identity, trial and raw files outside the archive using [Runs](manufacturing/build-test/forms/Runs.csv) and [TraceIndex](manufacturing/build-test/forms/TraceIndex.csv). Missing evidence, uncertainty, damage or disagreement requires a stop and independent disposition. An emergency stop, dark lamp or open latch proves no isolation.

The [L01 library](studies/library-transfer/), [R2 storage](studies/power-remedy/), [Q01 shunt](studies/shunt-selection/), harness sheet 34 CAN option and [FM01 packaging](studies/fit-remedy/) are separate design comparisons. None supersedes the purchasing list, drawings or hold. Later corrections require a new hash set, repeated dependent checks and witnessed [as-built reconciliation](manufacturing/build-test/forms/AsBuilt.csv).
