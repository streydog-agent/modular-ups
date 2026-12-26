"""BT01 design review. The operation sheets are not release instructions."""
steps = []


def sheet(title, scope, drawing, view, items, labels, tools, prepare, position, inspect, stop):
    steps.append(dict(id='A%02d' % (1+len(steps)), title=title, scope=scope,
                      drawing=drawing, view=view, allocation_ids=items, span_examples=labels,
                      bench=tools, prepare=prepare, position=position, inspect=inspect, stop=stop))


sheet("Freeze the build record", "Lot", "K01 p1 / ECN 01-16", "Row",
      "Fab.Power Fab.Control Fab.Supervisor Fab.ClockHead I.PCB2501 Fab.Tail", "B0121",
      "TOOL-INS",
      "Verify the #74 archive and each payload hash against the signed scope. Split instrument, single and compact populations. Start a receipt, slot map and exception log now. Require #30 before a replicated lot.",
      "Read purchasing/Allocation.csv by owner and ID. Use its line to find Order.csv. Match suffix, package, lot, drawing, certificates, quantity and substitutions. Count consigned children once. Keep unmatched bags segregated.",
      "Compact planning has 3 Power R1 + 3 Control R1, one each Supervisor R0, ClockHead S18-front, Carrier I1 and combined Tail. Include I1 hosts separately. Mark all articles, leads, covers and faces. Record the independent builder.",
      "G03 and G04 are unsigned. Zero units. An inhibited R0 alone is the only instrument list. No acquisition coupon, real source or powered article is authorized.")

sheet("Check copper and paste", "Board", "PCBA Drawing pp1-3 / Stencil", "DNP",
      "Fab.Control P.Control.R501 P.Power.U501 I.U2501", "S01-B0004",
      "FAB-CAM ASSY-SET ASSY-PROC TOOL-INS",
      "Use HOLD/<board>/Drawing.pdf, Assembly.csv, Pads.csv and Process.md. Read the profile at its centreline. Compare net, pad 1, bottom orientation, panel coupon, drill spans, plating, barrel, fill and dielectric records for every lot.",
      "Overlay the stencil on both faces before placement. Use signed KiCad angles in front projection. Rear paper view mirrors horizontally. Check Power four heavy foils and Control six layers with 195 L1-L3 and 157 L4-L6 blind holes plus through holes.",
      "Witness all 26 compact open sites against OpenLinks.csv. Cover both pads in the image. Check no paste, solder, part, alternate drive or hidden bridge. Keep external JP401 open, starter and accessories absent. Photograph R501 pins 1/4 force, 2/3 sense.",
      "R501 1 W fails the 2 W requirement. U501 paste and filled thermal vias need review. No CAM or stencil release. Stop before placing or probing.")

sheet("Witness both board faces", "Board", "PCBA Process / #72 Access", "JIG",
      "P.Control.U701 P.Control.U1802 P.Supervisor.U2202", "S01-B0006 S01-B0012",
      "ASSY-SMT ASSY-THT FX-PROG SWD SWD-ISO PHASE",
      "Review matched coupon thermal profiles, second-pass support, feeder offset and moisture logs. Keep hand operations separate. Inspect paste, orientation, fine pitch bridges, barrel fill, exposed pads, solder balls and voids by the approved optical and X-ray plan.",
      "Map bare, unobstructed pads now. Reserve asymmetric probe stops. Use firmware/kit/Access.csv and Programming.md for full orientation and passive target sense. Record serial, die identity evidence and image restrictions. Leave tools disconnected.",
      "Record G04 dry checks first. A later authorized readback uses a distinct fixture decision, calibrated barriers and T05. Repeat affected inspections after any rework. Check clock, CAN, jaw, HEAD_RET, PGND, BUS_RET and AUX_R isolation boundaries.",
      "No signed process, isolation or programming method. The two diagnostic binaries hold outputs off. U1802 has no device file. No rework, flash, probe contact or link restoration.")

sheet("Identify each loose loom", "Kit", "Harness pp2-4,10-33", "LOOM",
      "W.H01-P W.H01-N W.H02-104 W.H03-C W.H04-TS W.H06-401", "S01-CLP0 S01-CLN0 B0035",
      "TOOL-CR WIRE-PROC H08-T",
      "Sort source, head, tail and appliance families. Repeat local lines at S01, S02 and S03. Translate mating to rear view with a witnessed asymmetric key and cavity map. Check wire grade, reels, jacket, bend, insulation and strain-transfer limits.",
      "Use Connections.csv to identify both ends. Match Cuts.csv basis and allowances once. Mark Span/A at From, Span/B at To with polarity and net before either capture. Approve a first-off strip, crimp section, pull and lock per tool, contact and lot.",
      "Record exposed strands, seal position, push-back, strain relief, witness and end photos. Reserve isolated T01 before ties, shared nodes or components. Recheck protected subassemblies separately at T02. No G04 continuity.",
      "Logical, partial, blind and series annotations cannot authorize cuts or jumpers. Tooling.csv and Changes.csv are open. No production cut, crimp or probe limits.")

sheet("Separate force and sense", "Station", "Harness p2 / PodTests", "JAW",
      "W.H01-P W.H01-N W.H01-RT W.H01-KJ W.H01-V W.H01-F", "S01-CLP1 S01-CLP2 S01-CLN3 S01-JSP5",
      "TOOL-CR WIRE-PROC FX-GAUGE",
      "Pair one red P and one black N by source. Inspect unloaded force teeth, insulated opposite jaw, pivot and captive keeper. Keep J on force metal upstream of the red fuse. Route K and V independently to the other jaw.",
      "Check two series protectors per K, J and V path. Retain a separate 4.99 kΩ 0.1% element on each TH and TL lead. Inspect the insulated bead behind the teeth and strain relief through the full approved opening. No conductive adhesive bridge.",
      "Trace CLP and CLN 0 through 5 to force, K, J, V, TH, TL. Check JF and JS breakouts before boot closure. Photograph fuse guard, keyed J101 and insulation. Keep force poles capped. Track jaw history separately from seam life.",
      "No pack, terminal fit, fuse interrupt rating or proof load is qualified. Stop on a bridged pivot, crossed signs, smudged marking or damaged boot.")

sheet("Register the source shell", "Station", "SM pp1-2 / K01-02", "FRAME",
      "M.S01 M.S02 M.S03 M.S07 M.S08 M.S09 M.M01V M.D10 M.D21", "S01-T01 S01-T04 S01-T05 S01-T08",
      "TOOL-MECH FX-GAUGE K-AD1 K-AD3",
      "Use Z0 at the supports. X increases down the row, Y rearward. Gauge 86 mm pitch and both 92 × 66 side openings. Check S01 panel keys X14/72 Z46, J101 window, lamp order, S02 vent and clean M01V patch behind S09.",
      "Keep S03 sides loose. Match A-side D13/14 and D18 to B-side D11/12, D15/17, D19/20 and two D21 units per B. Inspect eight D10 stops per source, D16 sealing land, four crimp sensors, tee insulation and isolated sidecar passages.",
      "Check both independent contacts per latch and captive release. Confirm pilot alignment and supports before the nose reaches a contact. Read HEALTH through S7, DOCK through S9. Preserve the two return legs. Reject a jumper across either break.",
      "S18/S19 are blank geometry. No terminated cartridge, lock travel, seal or adhesive process is approved. Stop before locking a wall or loading contacts.")

sheet("Inspect the lower deck", "Station", "SM p3 / K01 pp5-6", "Station",
      "M.S04 M.S06 M.S21 M.S27 CP-L501 P.Control.R501", "S01-L2 S01-L3 S01-L4 S01-L5",
      "TOOL-MECH CP-FIX K-AD1",
      "Inspect pilot holes first. Locate the four feet and gauge all edge blocks. Override only MECH_Boards003 S21 to X6 Y114.2 Z9 minima. Retain the other positions from source/Instances.csv. Control front faces downward at Z14.",
      "Inspect the J7403 and J7404 paths before M06. Capture J8401 before A01. Reserve all seven pickup views before floor or dock capture. Inspect the board underside, protective cuts, fuse clips, strain anchors and SWD/JTAG clearance.",
      "Gauge L501 on its own S27 restraint. Record CP-L501 traveler, matched core and terminal orientation. T1 meets F562A at M08. T2 meets M05. Use the 2.75 mm collar allowance for review. Inspect restraint load paths independently of solder.",
      "M08-to-Control gap is 0.18982 mm before a failing 0.45 mm trial. T1 motion also fails. G02-04 restraint bonds trap S04. Keep the base open for redesign.")

sheet("Trace both shunt frames", "Station", "Harness p5 / SM p3", "SHUNT",
      "M.SH-LF-02 M.S28 M.S29 M.S30 W.H05-M01 W.H05-M04", "S01-B0023 S01-B0024 S01-B0025 S01-B0026",
      "TOOL-INS TOOL-MECH",
      "Inspect both loose frames from +X. Each includes its resistor. Locate R8400 at the front S29 and R502 at the rear S30. Require shell loading only. Trial two bands per frame at centre Z ±10 mm and 4-8 N each subject to approved force limits.",
      "Force .1 leaves -Z and .3 leaves +Z. Both Kelvin exits face +Y. Keep ≥6 mm bend radius and separate restraints. Inspect W01/W02 at TP8401/2 and W03/W04 at TP1203/2. Never stack the protected monitor tees on these lands.",
      "Confirm 0.20 mm nominal pickup edge inset and inspect A01-03 at TP8403-05. Keep every exposed path available for calibrated inspection. Record the two frame serials and tab condition. Any pull trial requires separate sacrificial and load approval.",
      "R501 numbers differ. Do not mix shunt alternatives or fit loose duplicate resistors. R8400 view is hidden by M04/M08 and R502 by S03, M03 and G05 after seating.")

sheet("Preserve the reservoir vent", "Station", "SM p4 / CP pp5-6 / K01-03", "APL",
      "P.Power.C502 P.Power.R580 M.S22 M.S23 M.S24 M.S25", "S01-B0021",
      "CP-FIX ASSY-THT TOOL-INS",
      "Check a single KEMET APL90A821LH080, termination A. Trial sort free pitch 9.92-10.08 mm, lead diameter ≤1.05 mm. Keep the winding seals unloaded. Use a split support gauge and supplier-approved forming path only.",
      "Match + to CAP_P at X73 Y152.5 and - to PGND at X73 Y142.5. Review R1.50 centre bend, 7.5 setback, 9.4 rise and 10 pitch. Orient the vent toward -X. Inspect sleeve, bands and selected seats at X24 and X57 before concealing fill.",
      "Keep ≥2 mm provisional open vent after tolerances and motion. Check Q502/503 and D503/504 free insertion with pin 1 at +X, live tab on pin 2 node. Require ≥0.03 mm residual including uncertainty. Inspect Power shelves and underside Z88.9.",
      "No C503. No fitted C501. R580 can strand CAP_P and remove protection from HV_LOCAL. No approved form, seat, vent allowance or proof of local containment.")

sheet("Map the two boards", "Station", "Harness pp6-7 / W01", "LINK",
      "W.H05-30 W.H05-L551 W.H05-L552 W.H05-L553 W.H05-L554 W.H05-F", "S01-B0010 S01-B0011 S01-T12 S01-T19",
      "TOOL-MECH WIRE-PROC TOOL-INS",
      "Audit B0001-13 on both ends, 26 land joints and SR1-7 restraints. J567 goes to J579 for CSA1 and J566 to J580 for CSB1. Verify J675/J575 forward and J581/J681 return. Inspect against actual copper with the walls clear.",
      "Trace M01 from K90008.2 to R8400.1, then .3 through M02 to Q401.2 and protected loads. Check J553 to R502.1 and .3 through Q90007/8 before K501 and F501. Keep F1101 and Q90009/10 ahead of TEE_P on the tap side.",
      "Verify T19-21 from J554 through K90011 to J104.2 and TEE_N. T19 owns the B0022 joint. Confirm no bypass via shield, logic or PGND. Check F560-563 allowances, M05/06/08 support, independent pickups, cutoffs and isolation barriers.",
      "No direct shunt bypass, Q401.1 gate tie, JP401 closure or improvised splice. W01 ends at unbuilt terminals. Require witnessed joints, motion and proof access before closure.")

sheet("Check heat paths and closure", "Station", "SM pp4-5 / CP p6", "COOL",
      "M.S05 M.S20 M.S26 M.B1401 I.RT1401 M.F08", "S01-T11 S01-B0001 S01-B0002",
      "TOOL-MECH K-AD2 K-AD3 K-AD4",
      "Inspect the four isolated S26 tab seats at X10/26/42/58, Y135. Review installed 1.00 ±0.05 mm, complete imprint, preload and dielectric evidence. Check S10-12 channels, short S15 at X11 Y51, three S14 and S13 rotor clearance.",
      "Verify B1401 coil, return, RPM and PWM order. Review top intake, +Y exhaust, fourteen passages, two independent flow zones and sensor routes. Reserve RT1401-05 and four crimp channels. No obstruction by glue or service loops.",
      "Require signed hidden checks and all approved loose-part tests. Capture S20 without twist. Review four F08 per face at X7/79 and Y11/163. Hand start diagonally only against signed limits. Log top and bottom engagement separately on the joint record.",
      "The inlet probe conflicts with the grille. Airflow, fastener torque, locking, bonds, compression, direct probes and hidden interconnects are unqualified. Stop before sealing.")

sheet("Orient the head and clock", "Head", "HD pp1-3 / Harness p4", "Control",
      "M.H01 M.H03 M.H04 M.H05 M.H16 Fab.ClockHead W.H03-C", "B0014 B0015 B0016 HC01",
      "TOOL-MECH K-AD1 K-AD3",
      "Set X0 at J106, Z0 feet and Y0 front. Gauge the stop at X-40 Z70 and two guarded service openings X-56/-24 Z28. Keep both reset and stop clear. Inspect H02 relief and H08 fins. Gauge H04 locks at Y42/118 and vent seat.",
      "Check H03 B hardware and sidecar before installing bank restraints. Review the 42 × 79 pocket at X-52 Y45 with 1.60 recess and 2.40 web. Support H16 and front-only S18. No loading through the pocket or clock cassette.",
      "Photograph all nine front exits with first bends, reliefs and four passages. Keep J3804.1-3 in the head domain, J3805 floating and J3801.1-4 in line order. Check J106 code, latch proofs, rear seal and independent release access before concealment.",
      "H18/H19 and H11/H12 are blanks. None proves a terminated interface or M3501 at J406. Blank witnesses and cable stack need redesign.")

sheet("Trace the bank and bias rail", "Head", "HD p3 / Harness p8 / K01-06,14", "BANK",
      "I.F2101 I.R2101 I.C2101 I.C2106 M.H23 I.PCB2501 I.U2501", "HC01 HC02 BK1-1 BK6-8 B0017 B0020",
      "ASSY-THT TOOL-MECH H08-S",
      "Trace J106.P1 through F2101 and R2101 before every takeoff. Review six LLS1K682MELB branches individually. Pin 1 positive via its own fuse. Pin 2 returns to BUS_RET. Match BK1-6, eight spans per can, plus each KS and KF proof.",
      "Check individual passive and switched bleeds, guarded measurement, terminal insulation, H17 saddles, H21/H22 webs and H10 gas relief. Isolate snap terminals from load. Inspect breaker, R_LOAD, dual cut, brake and protected taps before the Supervisor.",
      "Review Carrier U2501 front, pins 4/8 larger, 4-5 and 7-8 sense ties, trim 6 isolated. Rear J9001-4 follow RUN_IN, BUS_RET, AUX_R, RUN12. Check barrier film and supports. R2504 stays open. Keep H08 fixtures out of product.",
      "H23 is an unrouted blank. S05 load exceeds its allocation. There is no protected bank, approved discharge or custody hardware. Stop before any store is connected.")

sheet("Preserve Supervisor access", "Head", "HD pp3-4 / PCBA Cut.csv", "HEAD",
      "Fab.Supervisor M.H14 M.H15 M.H06 M.H20 M.F06 M.F08", "B0014 HC03 HC22",
      "TOOL-MECH K-AD2 K-AD4 FX-PROG",
      "Review H14/15 blocks X-67/-13 Y48/154. Keep 2.6 mm clear radius around each hole. Gauge J106 to the front cleat. Check F06 from above while the lid and upper actuator are off. Inspect the first J2201 pogo at installed X-35.5 Y75.",
      "Trace J2120-22 negative then positive. Verify J3111 and J3112 lanes independently. Check S06 stop, reset and mirrored feedback, load and AC inhibits, default-low drivers and separate return paths. Confirm H06 window and three full key strokes.",
      "Record loom slack, tabs, insulation and hidden witness. Check actuator and key witness captured by cover, H09 fins, H20 rebates and service disconnects. Review four F08 per face at X-69/-11 and Y11/261. Keep upper assembly supported.",
      "F06 and F08 have no torque authority. A 5.2 mm service tool interferes with the retained actuator. Do not close over an unverified link, J2201 obstruction or service loop.")

sheet("Distinguish tail and covers", "Tail", "HW pp1-17 / Harness p4", "Tail",
      "Fab.Tail M.T01 M.T08 M.T09 W.H04-TS W.H04-C M.G02 M.G05", "B0223 B0236 B0240 B0246",
      "TOOL-MECH TOOL-INS K-AD3",
      "Locate T01 open toward +X. Check T03 coplanar feet, four T05 seats and T06 fences. Inspect the four isolated codes at T03 test before T07 captures the board. Leave nominal 0.15 mm edge gaps. Anchor leads to the body.",
      "Match T08 only at J1803.2 and .3. Confirm T09 closed force wells, six J107 signals and the isolated clock pair. Inspect all ten blind ends, A-side keepers and code returns before T02. T04 identifies CODED J107.",
      "Plain caps use G01, G03 and G04. CoverA protects A with B hardware and G02. CoverB protects B with A hardware and G05. Verify no electrical code. Log each contact, cover and guard ID, proof and cycle count.",
      "Require witnessed HEALTH and DOCK direction at the F_A / F_B label change. Reject any tail carrying force current, plain mask granting a permit or damaged shutter.")

sheet("Keep the appliance removable", "Dock", "HW pp58-71 / Harness p9", "INV",
      "I.INV90001 M.A01 M.A02 M.A03 M.A04 M.A08 W.H06-401 W.H06-404", "B0035 B0062 AC01 AC03",
      "TOOL-MECH TOOL-INS",
      "Identify NTS-450-148US separately. Support the A04 spine on four A01 feet. Gauge Ø4.70 holes at X109/229 and Y7/126 in the spine frame. A02 sits above the OEM flange. Review only the A03 approach from below.",
      "Keep A05/A11 air channels clear, A06 DC shell separate, A07/A08 protected and keyed. Check A09/A10 captive outlet guard. Preserve the A12 blank pending A13 and A14 integration. No changes to the appliance enclosure.",
      "Trace J401 DC, 12 isolated J404 pairs and J405 monitor. Confirm all 28 positions and two seats. Keep J402 remote local. An open may request run. Keep line, neutral and PE confined to the approved appliance boundary. No AC in the seam.",
      "A03 nominal engagement 3.5 mm fails M4 review. No torque, drilling, PE, outlet or installed wiring release. All AC settings are inhibited including 450 W.")

sheet("Support the cold row", "Kit", "K01 p7 / Harness pp3-4", "Deployed",
      "W.H02-AP W.H02-BP W.H02-CK M.D17 M.D21 M.T09", "B0121 S01-T01 S02-T02 S03-T04 B0223",
      "FX-GAUGE TOOL-INS",
      "Use the cold pose only. Support the head, appliance spine, each source and tail independently on indexed bases. Reserve a case bay for guards. Keep jaws in insulating keepers. Require safe-state proof on both sides of each interface before any release.",
      "From low Y confirm appliance, head, S01, S02, S03 and J107. Source origins X0/86/172. Check alignment at the stop planes before the noses. Verify each sidecar and both latches independently. Never pull a joint into line with a lock.",
      "Check location-specific labels on all three clamp pairs, boots and clear lead paths to simulated post extremes. Record fixed positions 1/2/3 and proposed slots 0/1/2. Verify P1-P4, S7/S8 and S9/S10 separately against the serial map.",
      "No pack attachment, live mating or probing. Latches, full travel, withdrawal, cable reach and force insulation remain unresolved. Reject any contact carrying chassis load.")

sheet("Gauge the transport hardware", "Case", "HW pp18-57 / K01 pp3-4", "Layers",
      "M.C01 M.C04 M.C07 M.C14 M.P03 M.P09 M.P10 M.P11 M.L01", "S01-CLP0",
      "TOOL-MECH FX-GAUGE K-AD3 K-RET",
      "Gauge C01-03 bedding and C04-07 sockets and bumpers after finish. Apply K01-01 at X38 Y187/235 Z6. Check C08, C11, C12/13. C14 ledges start Z114 at X3 Y42/195 and X304 Y176/229. Reject the old right seats.",
      "Review P03-05 tray, supports P01/02, P06/07 cushions, P08 feet and four paired P09/10 keepers. Gauge both P11 sheets. Check five columns and six guides per set P12/15, P13/16 and lid P14/17. Ensure labels cannot snag.",
      "Check L01 seated loop, L02/03 roof, L04 ribs, L05/06 marks, flat L07/08 strap and L09 pads. Verify all four C09/10 clip releases. Qualify loaded travel and ledge deflection, including released catches and elastic recovery.",
      "No carrying credit for the strap. Catch mechanism, bond and support limits are missing. Independent high build exceeds 20 L. Do not force fit or flatten projections.")

sheet("Register the lower tier", "Case", "K01 pp3-4 / ECN 08-13", "Lower",
      "M.G06 M.G07 M.G08 M.G02 M.G05 M.C04 M.C07", "S01-CLN0 S02-CLN0 S03-CLN0",
      "FX-GAUGE TOOL-INS K-AD4",
      "Reprove isolation and custody. Check cold release, both shutters and every masked face. Renew disturbed films. Require the coded tail at the far end, three G06 on J101, CoverA at the exposed source end and CoverB on the separate head.",
      "Review the supported row and tail as one group. Source origins X24, 110, 196 at Y6 Z6. Tail X282. Check all foot pockets. Rotate head and CoverB +90° about Z then translate by (299, 262, 6). Protect the head shutter with G07.",
      "Photograph all seats, guards, labels and load paths before the tray. Confirm no soft component carries a hard edge and no pressure on the stop. Verify the separate inverter shutter has G08. Log the detached lead sets by station.",
      "Foot registration at +0.35 mm and guard offsets can cause interference. No cold release procedure is approved. Retain custody on any doubt about trapped energy.")

sheet("Close and recheck all spans", "Case", "K01 pp2-4,8 / Lift.csv", "Open",
      "M.P09 M.P10 M.P11 M.C09 M.C10 M.L03 W.H01-P W.H01-N", "S01-CLP0 S02-CLP0 S03-CLP0",
      "FX-GAUGE TOOL-INS",
      "Review the empty tray on all four supports. Check the guarded inverter on its sockets and four keepers. Seat Harness1, Leaf1, Harness2, Leaf2, Harness3. Inspect each closed keeper, coiled pair, jaw, guide and boot before adding the next layer.",
      "Check lid alignment without pressure on terminals. Inspect all four clips. Gauge the restrained, conditioned full load including bow, labels, locks and strap. Use the three largest orthogonal spans plus uncertainty. Keep batteries and optional expansion out.",
      "For unpacking, free four clips before lid. Reverse the five loom and leaf steps. Clear all four keeper pairs before the carrier. Then lift tray, masked head and supported row. Inspect each group for pinch marks, abrasion and shifted restraints.",
      "The 25.6787 mm coil radius misses a 4D trial by 0.3213 mm. The loaded case must meet each axis and strict volume at T44. No transport permission.")
