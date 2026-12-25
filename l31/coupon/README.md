# L3.1 · Inert two-module coupon

**Milestone 5 digital study.** This fixture isolates the repeated source joint from the rest of the system. The only parts in scope are shape proxies. No hardware has been built or qualified. Do not connect cells, power, the controller, the auxiliary starter, test signals or an inverter.

[Dimensioned plan](Plan.svg) · [Inspection record](Inspection.csv) · [Interface studies](../mechanical/interfaces/README.md)

![Top view showing the fixture datums and an independently capped source in the return case](Plan.svg)

| FreeCAD 1.0 | STEP | Inspection control |
|---|---|---|
| [DockCoupon](DockCoupon.FCStd) | [Neutral exchange](DockCoupon.step) | In the Controls spreadsheet change B2 to 24 mm to separate the plain A cover and source seam. B3 adds a separate gap to J107. Both inputs are intended for 0–25 mm. |
| [Recovery](Recovery.FCStd) | [Neutral exchange](Recovery.step) | Change B2 to 70 mm to lift the lid and inspect both guards. |

Return the cells to zero for the saved state. The FCStd files allow individual part inspection and placement changes. Edit the Python sources for shape dimensions. The [coupon inventory](DockCoupon_inventory.csv) and [recovery inventory](Recovery_inventory.csv) contain exact nominal bounding coordinates in millimetres.

## Coupon datums

The unpowered fixture is 332 × 218 × 120 mm including an 8 mm base. Sources sit on their own four feet. Electronics are omitted. Rear insert sections, tees, crimp sensors and conductor envelopes remain as nonfunctional gauges. The plain A cover closes the first open face at X0. The inter-module joint is at X86. The coded end cap meets the second source at X172. The spare B cover sits on its own support at X254. Surface marks are a location aid only.

At nominal approach the parked bars must clear first. Guide tips enter at 3.25 mm before seating. The straight lands constrain lateral motion by 1.75 mm. The insulating nose arrives at 1.50 mm. The modeled stops meet at zero opening, with a 2 mm compressed seal allocation. Verify real contact order, travel, lock independence, release sequence and all uncontrolled motion before accepting the concept. An off-axis rigid approach can bind the pilots. See the [capture study](../mechanical/interfaces/Capture.csv).

J107 reserves nominal 120 Ω across CAN, 2.20 kΩ across HEALTH and 3.32 kΩ across DOCK. Its four power and four RUN positions and S11/S12 are empty. The two plain covers have no codes. The expected 60 Ω DC CAN measurement applies only with two 120 Ω terminators present. This coupon omits the electrical head. Its dummy features provide no resistance measurement. Confirm the physical contact layout independently against controlled drawings before any test. [Logical cavity map](../mechanical/interfaces/Logical_docks.csv) describes the complete three-source chain and is not a production face drawing.

## Separate return carrier

A detached, isolated source needs two additional plain guards. This contingency accessory is **outside the under-20 L standard travel kit** and adds a separate nominal 126 × 198 × 130 mm box, or 3.243 L. The mock-up retains the source internals as space reservations. It has four 18 × 24 mm foot pads, 1 mm nominal fence play in each axis at each foot and two lid pads bearing on the spreader shoulders. The two cover faces have 4 mm nominal clearance to their adjacent walls. The battery port has 8 mm. The tallest fins have 4 mm to the underside of the closure plate. Vertical and lateral motion, flex, latch hardware and shock deflections remain open.

Before accepting field recovery, demonstrate safe isolation, a protected carrier for the extra covers, supported transport of the shortened remaining row, no dock or grip loading at worst travel, and the §54/55 return inspection. This enclosure study provides no containment or approval for damaged batteries, hot components or stored energy. Carrying the accessory changes the volume comparison and requires its own approval.

## Evidence and regeneration

The [coupon audit](DockCoupon_audit.csv) and [carrier audit](Recovery_audit.csv) compare native and STEP reopens against the generated solids. The CAD generator checks nominal positive-volume interference between distinct objects and separately exercises the editable inspection poses. It does not validate deformable parts or the entire motion swept between poses. All [physical inspection rows](Inspection.csv) remain open.

From this directory run the following with FreeCAD 1.0, its Python modules and Matplotlib available.

```bash
bash build.sh
python3 plan.py
```

The plan uses CAD inventory envelopes with simplified geometry for legibility. The cover blocks and pads in the right-hand drawing are projected through the top to expose the retention scheme.
