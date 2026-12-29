# Distributed 450 · user manual

**Design review edition · no electrical operation.** This guide identifies the parts and shows how the proposed kit fits together. The product has no approved battery, output rating, commissioning procedure or authorization for physical trials. [Release decisions](Signoff.csv) currently limit manufacture to zero units and electrical work to zero joules. Keep batteries, other sources and AC loads disconnected. The setup below describes future **cold** handling after approval, with isolation and discharge independently verified.

## What the kit does

Three discharge-only stations supply one MEAN WELL NTS-450-148GFCI inverter through a common regulated DC bus. The goal is stand-alone 120 V, 60 Hz power for a qualified load. The 450 W marking belongs to the inverter as a whole. Its two factory sockets share that output. Available power, surge, runtime, transfer performance and supported loads remain unverified. Never connect the kit to utility power, premises wiring, a generator, another inverter or a charger. Never use it for medical, life-safety or other critical loads.

## Before installation

**The inverter's AC output needs an installation decision.** [MEAN WELL NTS/NTU instruction manual, version 12, §1, page 1](https://www.meanwell.com/Upload/PDF/NTS,NTU-E.pdf#page=4) states the following.

> Branch rated over current protection for the AC output circuit is to be provided at the time of installation.

The kit ends at the factory GFCI receptacles. It contains no separate AC branch overcurrent device. The installer must establish and provide the required protection for the actual installation, including the location, ratings, fault clearing, conductor protection and treatment of both receptacles. The warning alone cannot fulfill this requirement. Portable use has no confirmed exemption. The GFCI, inverter shutdown and DC fuse serve different purposes. Keep the output unused until the manufacturer, qualified installer and applicable safety authority have resolved the installation and the complete product has passed its release review.

**Protective earth.** The short green/yellow bond joins the inverter frame-ground clamp to the metal bed. Inspect it for looseness, damage or corrosion. It does not establish a connection to the site's earth. A qualified installer must verify continuity of both factory earth contacts, frame and bed, confirm neutral behavior in every relevant state and determine any required site connection. Never improvise a ground, use the return clamp as earth, share the frame screw with another wire or connect neutral to earth or DC return. Stop if the grounding instructions for the application are unavailable or conflicting.

**Battery and environment.** Only a future approved configuration may use identified, isolated packs with verified chemistry, voltage, protection, condition, fault current and a suitable common return. No taps in series strings, connected vehicles, attached chargers, external returns or directly paralleled packs. Never infer eligibility from clamp fit or measured voltage alone. Keep away from water, hot surfaces, sparks, flammable vapors, battery gases and conductive debris. Protect against tipping and keep the site out of reach of children. Do not stack anything on the inverter or operate the kit inside its case.

## Identify the parts

Face the station fronts so that the battery ports are toward you. From left to right the deployed order is **inverter → dock → S01 → S02 → S03 → end key**. Numbers name positions. Leave the pilot at S02, the end key at the outer end of S03 and both inter-station bridges in place. A keyed part that will not seat is a stop condition.

| Part | What to check |
|---|---|
| Three stations | Battery inlets guarded for transport. All covers, front fuse holders, rear heat-transfer surfaces and station locks intact. |
| Three paired lead sets | Each has a keyed plug, a red Mueller BU-111-2 positive clip and a black BU-111-0 return clip. Match by station and polarity markings. Keep individual jaw covers in place. Inspect the jackets, strain reliefs and covered inline fuse holder beside the red grip. |
| Inverter on its bed | Factory GFCI face, TEST and RESET, LEDs and remote connector at the left end. Power rocker, DC terminals under a cover, fan and frame bond at the other end. |
| Dock | Red stop on its front, DC fuse behind the service cover and a keyed interface for S01. Four permanently connected wires roll between the dock and inverter. Never use these as a handle. |
| Case and accessories | Retained tray, protective covers, bridge fasteners and service keys. Retain every transport cover. [Case handling](../physical/Case/Travel.md) identifies the tool positions. |

**The short red lead between the clip and the inline holder is unfused.** A short there bypasses F101. Keep the sleeve intact and away from the spring, other clips and metal edges. A loose holder, damaged sleeve or exposed strand takes the lead set out of service. The 20 A marking on the cartridge does not state a safe continuous load. See the [lead drawing and protection limits](../physical/Case/Clamps.md).

## Cold setup after approval

1. **Confirm isolation.** The kit must be disconnected from every source and load. A qualified person must verify safe discharge and absence of hazardous voltage by the approved procedure. The factory rocker must be OFF, its flap closed and the stop latched. No light, switch, fuse, time delay or software indication proves isolation.
2. **Clear the bench.** Use a dry, stable, level surface large enough for the complete row and all cables. Keep more than 150 mm of unobstructed air at **both** inverter ventilation ends. Keep the underside, side vents and station cooling surfaces clear. The built-in guards and wire paths still require MEAN WELL installation approval. Do not operate if free air or cooling is uncertain.
3. **Open the case flat.** Support the lower shell. Release the lid and tray restraints in the sequence on the [case sheet](../physical/Case/Travel.md). Lift vertically at the designated supports. Set the removed tray on supported edges. Keep jaw, plug and station inlet covers fitted. Never lift by contacts, leads, controls, a single station or the inverter strap. Use help if the packed assemblies cannot be kept level.
4. **Position the inverter.** Support the station row, dock and bed at equal height outside the case. Hold the dock in line with S01. Slide the bed straight left by 196 mm, measured between its starting and final positions. Leave the stop accessible. The broad red and black bends roll back on themselves and the thin remote pair stays inside the rear guide. Keep wires free of twists, pinches and tension. Stop if a wire drags or a terminal moves.
5. **Join the guarded ends only while cold.** Follow [the illustrated joint schedule](../physical/Load/Pack.md#guard-transfer). Support both faces. Release both captive bridge screws on each bridge with the 2 mm hex key. Lift bridges straight up. Draw the travel guards straight off, using the dielectric release tool only where specified. Move the captive seat-key bracket from the inverter guard to the exposed S01 A face. Keep its parking plate on the guard. Align the joint guides and seat the dock by hand. Fit the inverter front bridge and the long rear bridge from S01. Place the short rear bridge and remaining front bridge on the paired guards. Never draw contacts together with the screws or use loose keys to simulate a closed joint.
6. **Inspect and stop.** Check full seating, retained hardware, unobstructed stop, closed power terminal covers and intact grounding and remote leads. Keep both factory AC openings and all battery ports empty. Leave the protected leads clear of the air paths. This edition ends before any battery connection, load connection, switch-on or test under power.

## Controls and faults

The stop interrupts the permission chain. The factory rocker and ground-fault controls belong to the inverter. A remote short requests OFF. An open remote circuit, including a broken wire, can permit the inverter to start when its rocker is on. Assume automatic or unexpected re-energization is possible after a reset, recovery or fault. Never reset or release a control to see what happens.

| If you observe | Required response |
|---|---|
| Missing cover, damaged insulation, loose earth, crossed lead, jammed bridge or exposed conductor | Do not connect anything. Keep the kit segregated. Have qualified service inspect the complete affected assembly. |
| Unexpected output, failed stop, open remote lead, ground-fault trip or suspect polarity | Treat all conductors as live. Keep people clear and arrange safe isolation by qualified personnel. No reset, reconnection or bypass. |
| No output, fault indication, blown fuse, repeated shutdown, abnormal fan operation or heat | Leave the kit out of service. Record the markings, LED state, conditions and connected equipment from a safe distance. No larger fuse, repeated restart or opening of sealed equipment. |
| Smoke, arcing, venting, swelling, leakage or severe overheating | Move away and warn others. Do not touch, lift or move the equipment. Call emergency services and identify any batteries involved. |

Battery removal, fuse replacement, grounding work, GFCI verification and internal repairs require an approved isolation and service procedure. Never remove the inverter covers. Preserve the model suffix, serial number, station order, lead identities and incident details for service.

## Cold plug removal

**Only after separate approval.** This motion applies to the [battery lead plug](../physical/Station/Views/Boot.jpg) on each station. A qualified technician must first isolate and remove all external sources and loads, secure the covered clips separately, prevent restart and verify discharge of every isolated section. If any proof is missing, leave the plug in place.

1. Support both cables with enough slack for them to rise. Grip the plug housing. Retract both captive locks with the slotted driver.
2. Use the insulating nib on the supplied release wedge to hold the latch pawl down. Keep it released while drawing the plug gently along the rising guides with a light upward bias.
3. **As soon as the guides clear, lift the plug straight up.** Stop pulling toward the side rail. Stop if the plug binds. Never rock it, lever against the rail or pull by the wires.
4. Protect the disconnected inlet and plug with their matching guards. The inlet guard has its own shorter screws and a different removal motion.

A straight 13 mm pull hits the two rail screws in the model. The [11.45 ± 0.15 mm inspection gauge](../physical/Station/README.md#battery-plug-clearance) is for a bench fixture only. Use guide release as the cue to lift. For the separate dock joint at S01, follow [guard transfer](../physical/Load/Pack.md#guard-transfer) in reverse. The dock separates horizontally after its bridges are removed.

## Repacking

After verified isolation, discharge and cooling, account for all tools and covers. Never pack damaged, wet, hot or suspect equipment. Batteries travel separately. An authorized technician must first remove every external connection by the approved procedure.

1. Refit the station inlet and cable plug guards and cover every jaw separately. Leave the end key and station-to-station bridges in their assigned positions.
2. Reverse the [guard transfer](../physical/Load/Pack.md#guard-transfer). Return the seat-key bracket to its parking plate. Check that both exposed ends have their own guards and all four bridge pieces are secured.
3. With both pieces supported, slide the bed back toward the dock along the same straight path. Guide the rolling wires into their travel lanes. Keep the rocker OFF under its flap. Check for trapped insulation or a wire bearing against either factory opening.
4. Lower the two supported assemblies onto the designated case seats. Confirm every foot is down and each upper locator aligns. Seat the protected lead sets and tools in their own tray positions. Follow the [case sheet](../physical/Case/Travel.md) for tray restraint and closure. A raised corner, unseated lock or unexpected resistance means reopen and inspect. Never compress a cable or use the lid to force a fit.

Keep the case dry and secure against movement. Review the [factory obligations and qualification record](../physical/Load/Inspection.md) and [system requirements](requirements.md) before any change in status.
