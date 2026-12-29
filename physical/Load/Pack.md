# Load exchange · case integration

[Placement table](Exchange/Poses.csv) · [Envelope and SHA256](Exchange/Envelopes.csv) · [Material and part index](Exchange/LoadParts.csv) · [Maximum reservations](Reservations.csv) · [Station table](../Station/Exchange/Poses.csv) · [System geometry](../Interface.md)

**Preliminary geometry, offline only.** Hold all orders, manufacture, use and energization. A kit has **one** load module, in one posture at a time. Never add the two snapshots together. All items in the occupied geometry are carried. Only batteries are outside the stowage requirement. Separate tray space for all leads and clamps remains the kit integrator's responsibility. No external load or user-provided output cord is included in the kit.

## What to pack

| Condition | X | Y | Z |
|---|---:|---:|---:|
| Reserved cold prism in S01, mm | −403.50…11.70 | 59.00…200.50 | 0.00…86.70 |
| Nominal current contents, mm | −403.45…11.70 | 59.55…200.30 | 0.50…86.50 |
| Reserved maximum spans, mm | 415.20 | 141.50 | 86.70 |
| Current spans, mm | 415.15 | 140.75 | 86.00 |
| Deployed contents with the joint, mm | −878.6884…22.00 | −13.30…670.4052 | 0.50…86.50 |

Keep the entire cold prism free for this module. Its size is an interface reservation. The +X side is occupied all the way to the boundary. The 0.05 remaining at −X, 0.20 at +Y and 0.20 above the highest shoe do **not** pay for manufacturing, foam, deformation, vibration or insertion tolerances. The case needs its own clearance around this prism. An +X-shifted stop, a bulging cord or an oversize appliance can require a new allocation. Do not route shelf hardware or another assembly through an unfilled region of this study. The [reservations](Reservations.csv) are overlapping design limits. They are excluded from the solid count, material estimate and pairwise common-volume results.

**Placement rule.** Apply one rigid transform to all rows with Posture **Packed** and Frame **Load**. To place the reserved left/front/bottom corner at (a, b, c) without rotation, translate by (a + 403.50, b − 59.00, c). No re-registration to the station row during storage. Use the native **Row** frame for operation. If rotation is needed in the case, rotate the entire transform about Z. Keep the appliance horizontal. Stabilize and validate the proposed arrangement against transport loads.

**Support.** The cold load bed and QF box share a Z0.50 bearing elevation. The two underside skids and the QF base landing are in [Reservations](Reservations.csv). Reserve the same level under the adapter. The collar hinge reaches Z0.713 and the transfer lock reaches Z0.886. Keep cushioning off both and off the protected outlet. Use narrow frame supports at the landings. The appliance bed is a 3.0 flat 5052 plate with four 0.8 deep foot pockets, four bottom-tightened M5 clamps and two skids. Three-dimensional tolerance, surface load, anti-slide features, shock limits, bonding and final case restraint are unproved. No tie directed through a control, key, holder, fan, strap, cable, case socket, outlet or pressure release. Keep the overhead shelf continuous. Neither AC bend crosses the shelf.

## Combining the STEP files

One component occupies each row, quantity one. All paths are relative to the CSV containing them. Read the axis triad by columns. A point (u,v,w) maps to the position **X,Y,Z** plus u times **Ux,Uy,Uz**, v times **Vx,Vy,Vz** and w times **Wx,Wy,Wz**. Axes are orthonormal. Dimensions are millimetres. Unpack gzip files as ISO STEP. The three coordinate groups below must remain distinct.

| Condition | Combine these rows | Registration |
|---|---|---|
| Travel | Packed / Load from this table | Includes all four Station references INV, INVguard, INVlock and INVrear. No copies on the station row. |
| Active | Deployed / Row from both tables | Station provides INV, INVlock and Aguardrear in its own table. Load supplies both key carriers. S01 at X0, no additional offset. |
| Detached guards | Deployed / UnusedCovers from both tables | The load parking plate and its two bolts remain on INVguard. Keep the paired guards together away from the working interfaces. |

The real [Inverter.step](../Inverter/Inverter.step) board is transformed by (−z−0.04, 169−y, 84−x) directly from the printed-board coordinates. The untransformed native board would miss the intended interface. Assembly **LoadAdapter** omits that duplicate. **LoadParking** covers only the transferred guard bracket. **LoadOEM** carries the intact inverter, its bed and the fixed cover. **LoadBranch** carries the two-pole unit, internal conductor set, pressure feedthrough, PE shelf and both parking mechanisms. Select exactly one of **LoadStored** or **LoadExpanded** for the mobile parts. The latter already contains the occupied GFCI mating cap. The unselected file adds no hardware quantity.

The six compressed exports have one STEP child per index entry in [LoadParts](Exchange/LoadParts.csv). A child may comprise several solids. The parts register includes one row for each position in **both** posture-specific files. Material listed as OEM or supplier is an envelope. Its geometric volume is unsuitable for mass prediction. The early exchange excludes the following physical geometry, which remains within the assigned reservation.

* The completed sheet-metal adapter shell, underside bearing pads, metal stiffeners, shielded local switch, insulating barrier seats, inter-body retainers and cable saddles.
* Both 10 AWG DC leads, F2101 terminations, P2 spur, pole hardware and shrouds, plus the retained switch, signal, target and RC tails. The frozen [wire map](../Inverter/Harness.csv) remains authoritative for connectivity. Its lengths are preliminary and must be remeasured. No cable here replaces any Station contact or JA/JB cable.
* Final tolerance allowances, overbraid, P-clips, flex life, cabinet earthing and case clamps. Do not infer handling by the factory top strap or by the electrical interface.

## Cold transition fixtures

These are coordinates for assembly and interference review. There is no operating authorization. Production would need a qualified isolation procedure, a verified absence of hazardous energy, controlled discharge and custody of every loose external source. The pole breaker, interlocks, contact state, RC pins and unplugging do not establish isolation. A broken RC wire can allow AC. Never energize the packed configuration.

1. Model the joint inhibited and the case shelf removed. Maintain complete support under the three load sections. Leave J9301 in the insulated blind sleeve. Both appliance sockets are behind the guard. The spare stays permanently closed. J9302 travels behind its own lined disc. Remove the cold branch from the case before opening any retainer. The [eight lift gauges](transport_fit.py) use the complete stationary cord shapes at offsets from zero through +85 Z. This tests local intrusion. It does not solve the changing PE line or prove a load-bearing lifting fixture.
2. Support the branch clear of the bench. Allow **at least 55 below** its base and **80 on the open side** plus handling access. Withdraw the M2.5 captive collar screw along the local opening axis U. Swing the moving half and its attached disc **120°** about W. The first disc design remained on the fixed half and obstructed J9301 removal. Maintain the positive swing stop. Use U = (0.997604, 0.067987, −0.012797) and W = (−0.069181, 0.980388, −0.184533). Bring J9302 64 along +U. Keep the collar open.
3. With J9302 out, release the two long M3 captive screws from the blind seat. Keep the pressure plate with the plug. Guide J9301 **24** along (0, −0.707107, −0.707107) then **68** toward +X in the still-local branch frame. An axial pull to 40 instead of the sideways turn strikes the open cradle. Reclose the empty cradle. Keep both mains grips and the permanent PE path intact throughout. Model the reverse order for storage.
4. With the factory side still inhibited and the inlet plug away, back off the retained side dog 1.70 toward +Z. Pull the captive closure 8.50 toward −X, then rotate 180° about the negative X axis through Y130 Z31.80, toward +Z. Reseat the dog. This parks the stepped closure over the already covered spare mouth. No panel removal. The seated blank rejects a mating attempt by more than 100 mm³. Use the same screw columns and insulating lock in both seats. Confirm captive features, dead-front protection, accidental touch, identification, anti-backout and handle forces on the exact suffix.
5. Register the OEM body by **−196 X**. Register the breaker cabinet by **−475.2383903529 X**. Use the two shape presets from [cord.py](cord.py) and the corresponding [bond path](earth.py). Equal path length in these end fixtures does not establish clearance or permissible bending through the transition. Confirm every intermediate pose with actual cord, continuous strain support, ground continuity and a qualified handler. Never pull against contacts or release a PE screw for deployment. For the output keep the unmated face at about X−718.49 and a free −X approach for a user plug. Neither the shutter nor a detached cord permits powering the module.
6. For the deployed joint transfer the seat carrier and lock-key arm per the [load interface](README.md) and [Station contact table](../Station/README.md#contact-joint). Both tongues must align and the joint needs load-bearing locks independent of the switch bodies. Establish the permanent protective path first and release it last. Any sequence that puts load on an electrical contact instead of a secured frame fails review.

The common rear lock carries two independently sprung insulating push pins. The proposed geometry leaves 0.5684 of initial air and 1.6316 of factory actuator travel under the 2.20 stop. The [reach check](mouth_fit.py) uses an 8.35 diameter fingertip gauge at each pocket. Confirm real control order, travel, force, wear, return and protection against either pin remaining held. A pressure fault can defeat serviceability. The pilot study accepts the conditional 151 deep US slot projection only by 0.02 per side. A 0.03 offset fails. Confirm the entire exact-suffix ventilation path with the manufacturer.

## Readback

Use stock Debian FreeCAD 1.0 with the project checkout at the active distributed revision. The case specialist can use `from load_exchange import placed` with `physical/Load` first on the Python module path. `placed()` reads the Packed / Load shape from this exchange, including its board and all four interface files. `placed('Deployed','Row')` returns only the Load contribution to the combined row. The files are integration geometry pending the full wiring and native mechanical build.

~~~sh
/usr/bin/python3 -B physical/Load/load_exchange.py --check
/usr/bin/python3 -B physical/Load/load_exchange.py --posed
/usr/bin/python3 -B physical/Load/load_exchange.py --geometry
/usr/bin/python3 -B physical/Load/mouth_fit.py
/usr/bin/python3 -B physical/Load/transport_fit.py
~~~

Run with no arguments to compare the parametric source inventory and metrics with the registered exchange. Use `--write` only for an intentional regeneration. A new STEP serializer can change file hashes. Each write reopens all children and verifies their counts, individual bounds and volume against the design. No release, procurement or regulatory claim follows.
