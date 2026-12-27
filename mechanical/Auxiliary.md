# Auxiliary power in the occupied kit

**Current cold start.** See the [module 1 interface and Cincon carrier](Startup.md), [native assembly](Startup.FCStd) and [STEP](Startup.step). The startup model replaces the former carrier, bridge and leads and changes S01, S03 and H03. The geometry below supplies the remaining context and keepouts.

**HOLD · zero units, zero energy.** The checks below establish room for selected packages, inserts and lead gauges. No auxiliary insert has approved conductors, tooling, insulation, mounting or thermal performance. The original battery, brake, disconnect, field-service and stored-energy restrictions all remain in force.

![The tee drive and fan supply above two independent head converters, shown loose at a common scale](views/Auxiliary.png)

Open [Auxiliary.FCStd](Auxiliary.FCStd) or [STEP](Auxiliary.step) to isolate any of the [84 features](reports/Auxiliary.csv). The illustration shows the [same 90 solids](reports/AuxiliaryReopen.csv) turned over or translated for inspection. Use [Source](Source.FCStd) and the head in [Deployed](Deployed.FCStd) for installed measurements. In the model tree, select the groups listed below and toggle them with Space. Dimensions are in mm. X points toward the tail, Y toward the rear, Z toward the roof.

| Group | Installed limits X / Y / Z | Components | Closest cases | Remaining at 0.20 approach |
|---|---|---:|---|---:|
| Tee drive | 37.5…55.5 / 46.5…78.5 / 19.5…33 | 12 per station | U90137 to U90138 leads, 0.35 | 0.15 |
| Fan supply | 29…57 / 16…64 / 74.1…81 | 37 per station | U90145 to C90196, 0.40 | 0.20 |
| Head bias | −71.75…−55.25 / 112…134 / 9…85 | 8 per head | C90021 and C90030 to adjacent converters, 0.30 | 0.10 |

[Package locations](reports/AuxFit.csv) include the formed DWZ rows and the projecting DIP pins. [Clearances](reports/AuxLimits.csv) include intentional seats, wires, metal and rejected trials. Each insert clears other hardware outside its mounting support by **at least 1.00**. The 0.45 relative approach used for surrounding hardware leaves at least 0.55. The tighter **local** target is 0.10 per adjacent package projected onto the closing direction, including placement, any outline excess, rotation, movement and joint overrun. The table subtracts both allowances together. Fixture and inspect these gaps after bonding and at temperature. These targets require supplier and process proof. An uncontrolled 0.45 movement can close each of the local minima.

## Station

**Tee drive.** The shaped 1.15 insulating web hangs below the provisional P1 switch shoe. Two Ø1.4 insulated ways at X41 and X43 reach the shoe through a 12.35 rise. The web between them is 0.60. TAPG and TAPSS must remain separate from the T17 drain termination. The model has no actual Q90009 terminal joins. Check the gate loop, pull-down at the gate, transient immunity and mechanical support of the suspended assembly.

The [TI DWZ0008A drawing](https://www.ti.com/lit/ds/symlink/tpsi3052-q1.pdf) sets the U90138 gauge. Allow 6.25 along the rows including flash, 2.8 height and 12.7 across the land pattern. The 0.60 × 1.80 land witnesses at 1.27 pitch leave 9.10 between the two rows. Formed lead shoulders reduce this to 8.10, or 7.80 at 0.30 relative closure. Pin 1 faces +X on the +Y row. Keep the U90137 driver and primary passives at Y ≥ 65.55 and C90193, C90194, R90199 and R90202 at Y ≤ 56.45. R90198 remains open. Keep opposing copper, shield edges and mounting metal out of the isolation corridor. Neither the gap nor the solid web establishes creepage, withstand, pollution rating or fault containment. The fast ISO branch retains its own supply and driver.

The first C90192 position left just 0.05 to U90137. The [rejected offset](reports/AuxLimits.csv) fails by 0.15 under the local allowance. Shifting C90192 and C90191 by −0.40 and −0.20 in X respectively clears the new spacing trial. The web leaves 1.845 to T15, 1.209 to T16 and 1.00 each to the T15 guide and FH501 boot. A −1.25 side shift hits the last two. Distance to X1801 is 2.60 and to U1802 is 3.10. Check coupling and timing on real routed hardware. Both existing synchronization links and the two station circuit boards keep their positions.

**Fan supply.** A 28 × 22 web with a 10 × 26 extension faces downward under the S05 cooler. The 1.15 web plus 0.25 dielectric bond separates the U90145 and U90170 mounting surfaces from metal by 1.40. A 0.05 translated contact trial gives 713.25 mm² bearing on the existing roof. C90196 reserves 6.1 × 5.4 × 4, combining the larger outline and height allowances. C90221 reserves 6.5 × 5.5 × 5.5. D90011 clears the M02 wire by 1.10. C90221 and L90011 clear the M06/M07 pocket by 1.672 and 4.092 respectively.

The web requires a formed leadframe or equivalent insulated interconnect. Allow for thermal pads, high-current returns, short switching loops, conductor crossings and strain relief. The 1.15 thickness is an allocation for the whole stack. The gauge gives no cooling credit through the adhesive. Resolve hot roof soak, die and winding temperatures, loss of airflow and fan stall before accepting the location. Existing thermal limits and the inverted C502 mounting issue remain open.

## Head

U90007 retains its own SCWN03A-05 for BUS_5V. U90010 uses an independent SCWN03A-12 for BR12. The inputs face each other on HOLD12 and AUX_R. Pin 14 faces the corresponding end of the upright insert and pin 16 returns to BUS_RET on each branch. Keep the two positive output feeds independent. This arrangement leaves the brake supply and its downstream regulator separate from the meter.

The [SCWN03 drawing](https://media.masterelectronics.com/productfiles/mf-mw/scwn03dcwn03-spec.pdfpdfjs.pdf) gives 31.8 × 20.3 × 10.2. The gauge grows each dimension by 0.50 and adds 1.50 standoff plus 4.30 lead projection. All eight straight Ø0.55 pin witnesses per module, including both NC stations, pass through the 4.30 spine at nominal pitch. The 16.50 total spans the gap with 1.25 left to the frame and 1.25 from the pin tips to the adjacent reserve. Test hole allowance, pin skew, solder projection and retention against real parts. The nearest modeled input to output pins on each module are 19.77 apart. This measurement omits the internal conductor design.

The 2.10 between the bodies also houses two input bypass capacitors. The BR12 412 Ω 1 W R90034 window is 9 × 4.1 × 3 including a terminal allowance. This leaves 0.45 to U90010 and 0.40 to the foot, or 0.15 and 0.10 under a separate 0.30 approach trial. Check hot resistor dissipation at maximum rail voltage, adhesive temperature, board flex and shock load on the two stacked modules. The BUS_5V bleed remains 4.7 kΩ.

Both the head foot and the fan web have a 0.25 bond. **A loose 0.45 stack fails by 0.20** at each joint. Specify a gauged bond line of 0.25 ± 0.05 including flatness and compression, retaining at least 0.20. Prove dielectric coverage, creep, heat transfer, peel and retention. No mechanical fail-safe is implicit in a coincident face.

## Connections and access

[Wire centerlines](reports/AuxRoutes.csv) and [sweep results](reports/AuxRuns.csv) are separate fit trials. The installed model has no cable or opening added by these trials. The [obstruction report](reports/AuxTrials.csv) removes each proposed insert in turn, so the direct paths and closed-top access failures identify **existing hardware**.

* **J2101** sits on top of Supervisor. A direct Ø2 vertical approach intersects the board, local terminals and a reserve. Two preterminated Ø0.8 jacket gauges bend around its left edge at X−71.5 with R2.4 centerline bends. BUS_5V and BUS_RET reach the existing endpoints in 41.75 and 34.79 respectively. The closest jacket spacing is 1.00. The upper run leaves 0.80 at the lid, or 0.35 under 0.45 approach. Verify premating order, joint allowances, termination location, bend life, guided retention and insulation. Other head feeds remain open.
* **B1401** has a solid 2 mm cooler floor in the way. A straight Ø2 drop at X44 Y37 intersects 6.283 mm³ of metal. On copies of the cooler and the bond only, a Ø4.5 passage at X46.8 Y47.8 admits a Ø4 molded seal. Four Ø1 lead gauges on 1.50 spacing span 9.45 from the web to the fan frame for COIL12, PGND, FAN_RPM and FAN_PWM. The seal has 0.439 radial material at the closest jacket and 0.50 between neighbors. Control relative lead positions to 0.20 or better. The 0.25 radial fitting allowance leaves 0.15 under 0.10 relative eccentricity. This requires a new drawing. Resolve the actual fan cable exit, strain relief, feedthrough attachment, potting, water and air seals, thermal spreading and remaining bearing area before changing S05. The frame face is a test boundary only.
* **Service** remains restricted to [cold-service review](README.md#front-access-to-f501-and-f1101). None of these inserts can exit straight up through the closed housing. They require factory assembly before closure. Disconnect auxiliary connections before a roof lift. The [eight sampled lifts](reports/Lift.csv) include the fan insert and the [72 access checks](reports/FuseAccess.csv) include neighboring stations. No modeled contact appeared in either screen. No live access or proof-point access follows from these checks.

## Scope and reproduction

The former I1 converter boxes were unplaced. At fixed trial centers (46.5, 60, 22) and (43, 53, 77), the previous U90135 and U90145 envelopes hit occupied solids in all six axis permutations. At (−63.5, 123, 66.5), one orientation of the former U90007 fits. These local comparisons establish neither a global packing optimum nor a measured reduction from an installed predecessor.

[Geometry](tools/auxiliary.py) reserves parts already counted in the [I1 register](../electronics/interfaces/Envelopes.csv). The inserts are proposed stamped and molded supports. They add no PCB. Include their tooling, joining, support materials and harnesses in supplier quotes. Avoid counting the same electronics twice or deducting generic reserves before detailed placement. The ISO converter, CUT and OVP branches, remaining head loads including the BR5 regulator, and other unplaced I1 circuits still need physical closure. The lid, 86 pitch, two boards per source, ten boards per kit and 19.834752 L nominal packed envelope remain unchanged. The high-side [case stack](reports/Case.csv) still exceeds 20 L.

Run `bash rebuild.sh audit` here for the [ledger check](tools/audit.py) against I1 quantities, package bounds, references and critical [pin assignments](../electronics/interfaces/Pins.csv). Run `bash rebuild.sh verify` for native and STEP readbacks, [occupied geometry comparisons](tools/auxcheck.py), [route studies](tools/auxroutes.py) and service checks. Run `bash rebuild.sh all` in a separate worktree to recreate the solids, reports and illustration. The [loose pose](tools/auxview.py) uses rigid transformations only.
