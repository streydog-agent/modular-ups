# Shared auxiliary rails · packed geometry

**Current cold start.** See the [module 1 interface and Cincon carrier](Startup.md), [native assembly](Startup.FCStd) and [STEP](Startup.step). The startup model replaces the former carrier, bridge and leads and changes S01, S03 and H03. The geometry below supplies the remaining context and keepouts.

**Engineering HOLD · 0 units · 0 J.** The three new head stages have room for a first package study. The permanent return still lacks a demonstrated route. No procurement, fabrication, modification, assembly, wiring, connection or power. Keep all inhibits open.

## Inspect the model

Open `Shared.FCStd` in the generated review bundle. The default view isolates the head insert. In FreeCAD, toggle groups with Space and use Fit All after changing visibility.

* **Head / vertical package study** shows SYS5 in teal, SYS3V3 in blue and SYS10V5 in rose. Each box has a reference and its own placement. Select a part to inspect its position.
* **Head / SYS12** contains the single U91001 carrier, formerly U2501, with its existing bridge, film and lead allowances. It supplies the three lower stages. The geometry gives no rating or transfer proof.
* **P3 to P6** shows four straight gauges inside each station. **Packed context** restores the surrounding kit. The old power connectors, P1 and P2 space reservations, lead ends and logic pockets represent obstructions only. Hidden items participate in the checks.

The generator reads the original `Packed.FCStd`, its inventory and the project-specific changes in `electronics/distribution/Assembly/Population.csv`. The [225 omitted members](reports/SharedOmissions.csv) include 17 Control bodies per station, U2110 and U2203, both old head converters with their pins, superseded tee and fan parts, P3/P4 trunk allocations and M07. K90011 had no discrete solid. Its old termination space remains reserved jointly with M06. The tee web and two remaining resistors have no redesigned support or drive. The fan switch and remaining components still need feed and attachment review. Each station keeps its Power and Control boards. Lands, resistor outlines and board thicknesses use inherited geometry. Consult the electrical variant for changed copper, pin functions and values.

## Head package allowances

The study replaces the old drilled spine with an unperforated **22 × 74 × 4.3 mm** host envelope on the original seat. No extra station PCB is assumed. The face runs along X and Z at packed Y = 202.45 mm. Packages project towards −Y. All 74 package gauges come from the three lower-rail sheets in `electronics/distribution/SharedHead/Parts.csv`, excluding three open enable links and the three unspecified protected output blocks.

| Positions | Gauge X × Z × projection in mm | Basis |
|---|---|---|
| U91002, U91003 | 6.6 × 7.6 × 4.3 | TI SLUSF63B, RDG0025A outline maxima plus 0.2 height allowance |
| U91004 | 3.1 × 5.1 × 1.2 | TI SLVSH28A, RYQ0021A outline maxima plus 0.2 height allowance |
| L91701 | 8 × 7.7 × 7.5 | SLVSH28A Table 8-2, XAL7070-472ME at 7.5 × 7.2 × 7 plus 0.5 per dimension |
| 18 resistors and 16 small capacitors | 2 × 1 × 1 | Trial space for 0603-class parts |
| Four 1 µF capacitors | 2.3 × 1.5 × 1.5 | Trial 0805-class space |
| 32 bulk capacitors | 3.5 × 2.8 × 2.8 | Trial 1210-class space |

See `electronics/distribution/SharedHead/Sources.csv` for TI document links and hashes. Capacitor codes, effective capacitance, terminations and mounted tolerances remain open. The arrangement checks volume only. Required current paths, local loops, heat spreading, Kelvin routing, dielectric clearances, fixation and manufacturing access may change it. Protection, transfer, startup, sensing, isolation and branch electronics require additional space.

The [distance report](reports/SharedFit.csv) gives nearest non-seating gaps to retained geometry and to another gauge. The web has **1.00 mm** to the monitor reservation. The closest package pair has **0.60 mm** between C91512 and C91516. The closest package to retained geometry is **2.00 mm** above the seat. An illustrative 0.45 mm relative approach leaves only 0.15 mm between the closest boxes. No tolerance stack or electrical spacing has been established.

## Six-way interface and return

The four Ø4 × 30 mm straight gauges use two pairs spaced 5 mm vertically across the former auxiliary corridors. P3 is SYS12, P4 is positive SYS5, P5 is SYS3V3 and P6 is SYS10V5. Each pair has **1.00 mm** nominal separation. P6 has **1.50 mm** to the K501 flag allowance. The ends stop at the old termination keepouts. Jacket diameters are assumptions. This leaves cable sections, bends, taps, current rating, protection and the new six-way key unresolved. Exclude old plugs and tails mechanically. Their P4 return could short SYS5. Require insulated tail wells without power contacts.

P2 is the permanent high-current return. T19 runs electrically from J554.1 to J104.2 without K90011. J90006.6 and W9601 still need a rated path to P2. The [return trials](reports/SharedReturn.csv) examine only the first leg on station 1, from the J554 departure to a provisional point on top of the J104 reserve. The terminal itself is unresolved. The test excludes the two endpoint envelopes and J554 insulation. Neither test shape is installed.

* A straight Ø4 mm probe crosses Power, K501 and the B-side termination allowance.
* Following the J554 departure with a 3.6 × 0.6 mm swept strip and 3 mm bend radii clears both. The 130.29 mm trial still intersects the old B-side termination and shared logic reservations.
* On temporary copies only, a 6.5 × 12 × 39 mm relief at source X57 Y74 Z58 clears those two reservations. The trial removes 1,848 mm³ of termination space and 148.5 mm³ of logic space. The nearest remaining surface is the cooler at 1.20 mm. Displaced functions need space elsewhere. The saved model preserves the original reservations.

The formed strip uses the previous M07 envelope as a geometric trial. Its copper area, current capacity, bend process, retention and insulation are unqualified. The entire P2 force path, independent continuity witness and absence of parallel returns still need proof. Keep raw battery negatives, shield and signal circuits separate.

## Replay

From the repository root with Debian FreeCAD 1.0 and its system Python, choose an unused ZIP destination.

~~~sh
work=$(mktemp -d)
export HOME="$work" XDG_CONFIG_HOME="$work" XDG_RUNTIME_DIR="$work" XDG_CACHE_HOME="$work" XDG_DATA_HOME="$work" TMPDIR="$work"
export QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1
export PYTHONPATH=/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part
/usr/bin/python3 -B mechanical/tools/shared.py Shared-Rails-FreeCAD.zip
~~~

The default run derives a temporary model, reopens it separately and compares all four CSVs before writing the bundle. Use `--record` only to refresh the reports after reviewing a change. The [readback](reports/SharedReopen.csv) covers 3,639 members. Each of the 87 new gauges is screened against every other member, including other gauges, giving 316,506 directed comparisons. Tight bounding boxes prune pairs before Open CASCADE distance and common-volume tests. The intended seats are the web on the foot, packages on the web and lead ends on the old termination boundaries. No gauge overlap reached 0.00001 mm³. The separate failed return probes are outside that count. Unchanged pairs retain the original packed screen. No deployed or service motion, inrush, thermal, assembly or harness qualification follows.
