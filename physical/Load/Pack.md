# Load · packing and deployment

**HOLD · dry design review only.** Follow the [user manual](../../docs/User-Manual.md). Both ends must be isolated and discharged by an approved procedure before handling. The [case](../Case/Travel.md) with all three stations, lead sets and tools is the volume boundary. Batteries are excluded.

## Travel contract

Keep S01 at X0. Along +X the sequence is inverter, dock, S01, S02, S03, end key. +Y runs toward the back. +Z is up. The [reserved box](Reservations.csv) is **343.70 × 141.50 × 86.70**. Put its lower corner at (a,b,c) by adding (a + 332, b − 59, c) once, without a second centring step.

| mm | X | Y | Z |
|---|---|---|---|
| Reserved in S01 | −332.00 to +11.70 | 59.00 to 200.50 | 0 to 86.70 |
| Nominal, all 422 solids | −331.4296 to +11.70 | 59.30 to 200.26 | 0.50 to 86.50 |
| Remaining at low / high faces | 0.5704 / 0 | 0.30 / 0.24 | 0.50 / 0.20 |

The assigned volume includes the board, the parked interface guard, the four DC and remote rolling spans, the permanent protective bond and all four Station parts named below. These numbers describe the nominal fitted volume before manufacturing error. **Do not fit a hard wall at +11.70.** Use the case assembly checks for actual clearances. Confirm the inspected stack fits without applying force. The suffix, posts, formed wire, alignment and packed deflections remain open.

Seat the two frames separately. Four arms over the OEM use the case's round pilot at (−261.75,112), two flat seats and the angled slot at (−114,193.7). Two bottom skids carry the weight. Dock1 and Dock2 take the round and slotted pilots at X−79.5 and Y125 / 171. Dock3 is (−21.90,65.2) and Dock4 is (−19,190). Base1–4 are directly below. Use **only** the [registered contact patches](../Case/Lands.csv) at Z86.50 and Z0.50. Keep all pressure off exposed faces, keys, stop mushroom, fuse, strap, controls, terminals and sleeves. The [centre calculation](Centres.csv) splits the four shared spans at X−96.75. Nominal totals are 1.337 kg dock and 2.344 kg appliance. Use 1.60 kg and 2.65 kg respectively for trial support calculations. Measure the assembled unit and centres before accepting restraint.

## Combining the STEP files

One component occupies each row, quantity one. All paths are relative to the CSV containing them. Read the axis triad by columns. A point (u,v,w) maps to the position **X,Y,Z** plus u times **Ux,Uy,Uz**, v times **Vx,Vy,Vz** and w times **Wx,Wy,Wz**. Axes are orthonormal. Dimensions are millimetres. Unpack gzip files as ISO STEP. The three coordinate groups below must remain distinct.

| Condition | Combine these rows | Registration |
|---|---|---|
| Travel | Packed / Load from this table | Includes all four Station references INV, INVguard, INVlock and INVrear. No copies on the station row. |
| Active | Deployed / Row from both tables | Station provides INV, INVlock and Aguardrear in its own table. Load supplies both key carriers. S01 at X0, no additional offset. |
| Detached guards | Deployed / UnusedCovers from both tables | The load parking plate and its two bolts remain on INVguard. Keep the paired guards together away from the working interfaces. |

[Load poses](Exchange/Poses.csv) and [Station poses](../Station/Exchange/Poses.csv) use separate local frames for anything detached. Never place UnusedCovers in Row. Each [part](Exchange/LoadParts.csv) corresponds in file order to one STEP child of its own assembly. A child may have several solids. The bare board transform already appears in Poses. For a quick import, use `from load_exchange import placed` and call `placed()` for Packed / Load or `placed('Deployed','Row')` for the **Load contribution** to the active row. Add the remaining Station rows once.

## Setting out on a bench

[Extended position](Views/Extended.jpg) · [Assembly and handling sheets](Assembly.pdf) · The artwork shows the two load frames and omits S01 for visibility.

Keep the dock, bed and row resting on one flat surface. Leave the loaded dock and station row separated along X enough to take the guards straight off and work from outside their ends. Keep both battery and AC ports empty. Close the factory rocker flap over OFF and latch the front stop. Free the wires from the case. With one hand on the dock frame, slide the bed **196 mm straight left** without turning or lifting. Measure between the initial and final positions of the same edge on the bench. Keep the four wire bends in their existing lanes. Stop at any snag, bending out of plane, jacket scuff or terminal movement. No lead or bond is disconnected.

With the joint seated, the main DC end plane of the appliance is X−292.75 and the AC plane X−502.75. The furthest rolling wire reaches X−527.4296. Reserve additional working room for handling, the [ventilation projections and service approaches](Reservations.csv), and the actual manufacturer's clearance. No floor standoff, dangling part or separate cord support is required by this layout. One operator can set the pieces down before using both hands for each transfer. Validate actual mass, grip, slide force, stability, pinch avoidance and repeatability before relying on single-person handling. Use assistance for lifting whenever needed.

## Guard transfer

See the [exploded guard view](Views/Latch.jpg) and sheet LA-03. The upper plates lift separately before the guard moves out. The picture shows all three displacements together for identification.

Use the common 2 mm AF short hex key for the transfer bracket and captive bridge screws. The dielectric wedge from [Station](../Station/Tools.csv) operates the indicated latch release. Use the release only where a latch is fitted. Do not pry the connector bodies, defeat shutters or turn the permanent security fasteners.

1. Back off both captive M3 screws on each bridge. Lift each bridge straight up. Keep the front **INVlock** and its downward key as a unit. The second front piece is **Aguardlock**. Identify **Aguardrear** by its longer reach toward the rear switch. Keep the two rear bridges distinct.
2. With the dock supported, remove **INVguard** and its seat-key arm together toward +X. Allow at least 35 mm of straight travel before turning the guard, to clear the 28 mm blade. Remove **Aguard** from S01 toward −X. Keep hands away from the shutter and guide paths.
3. Work on the exposed −X side of INVguard. Through the two Ø3.80 keeper openings release the two captive M3 at Y145, Z11 and Z27. Move the complete offset arm LD-02 and its attached key to the corresponding threaded pair on S01 A. Keep LD-03 on INVguard. Confirm both heads seated on LD-02 and full key alignment before presenting the dock.
4. Hold the frames by their structural edges. Align the pilots and seat the straight joint by hand along X. Check shutter action, latch seating and parallel faces. Never use the bridge screws to draw in a contact. Lower **INVlock** vertically, aligning its attached key. Fit **Aguardrear**. Secure the captive screw pairs under the approved seating procedure. Check every joint independently. A closed switch cannot certify mechanical restraint.
5. Pair **Aguard** and **INVguard** separately. Fit **Aguardlock** and **INVrear**. Put that closed pair safely aside. Reverse the sequence to pack. Restore LD-02 to its parking plate before bringing INVguard to the dock. Verify the rocker is OFF under its flap and all spans remain free as the bed slides right. A missing screw, retainer, guard, guide, key or clear seating indication stops the sequence.

## Evidence and limits

[Motion](Motion.csv) records 197 wire poses with constant path lengths. Nominal jacket separation bounds at the sampled poses are 1.5191 on the DC pair and 1.2222 on the remote pair. Curves are sampled to 0.50 arc pitch with chord and sag corrections. Nine [exact common-volume checks](release_fit.py) at 24.50 increments, including 122.50, test these wires against the surrounding bodies. This is sampled evidence. It does not bound the actual motion of an unsupported wire, insulation migration, repetitive flex life or strain at the retention points. Inspect and cycle-test the landed harness under load, shock and temperature before any use.

The same [checker](motion.py) also finds every rigid pair entering a 0.50 expanded swept box. It subtracts half each translation interval from the distance at its centre, subdividing as needed. The weakest interval estimate is 0.0313 between SideBand and RockerPlinth. Their finished Y limits give an independent nominal gap of 0.40 throughout the stroke. The next weakest bound is 0.0759 between Slip2 and a handle end. This is a conservative lower bound on nominal separation over an interval, **not** the physical gap at its midpoint. A far larger production error is possible. Validate the exact model, local dimensions and tolerance envelope in a physical fixture. Any contact with a hard edge, pinch, transfer of force to a conductor, loss of retention or loss of protective continuity is a rejection.
