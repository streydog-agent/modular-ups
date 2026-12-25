# Interchangeable inverter assemblies

Both alternatives have independent feet, one guarded outlet and the same **cold-service DC and control interface**. Install one to the left of the supervisor. Neither assembly supports the supervisor or carries current from one source to another. The chain carries no AC or protective earth. A separate local protective earth and bonding arrangement needs qualified review.

| Study | Compact | Future |
|---|---:|---:|
| Reference, US output option | [NTS-450-148](https://www.meanwell.com/Upload/PDF/NTS-450/NTS-450-SPEC.PDF) | [NTS-1700-148](https://www.meanwell.com/Upload/PDF/NTS-1700/NTS-1700-SPEC.PDF) |
| Supplier specification and case | 2024-11-25 • 282A | 2024-10-30 • 286B |
| Standalone catalog continuous AC power | 450 W | 1,500 W |
| Nominal body L × W × H, mm | 210 × 130 × 55 | 400 × 184 × 70 |
| DC end allowance, mm | 26 | 40 |
| AC end allowance including coupling, mm | 64 | 80 |
| Complete nominal model W × D × H, mm | **300 × 133 × 91** | **520 × 200 × 109** |
| Typical 48 V DC input current | 14 A | 37.5 A |
| AC current at catalog power, 120 V, unity PF | 3.75 A | 12.50 A |

Use the 48 V, 100–120 V column on page 2 of each linked specification. The NTS-1700-148 has **zero continuous catalog margin** at 1,500 W. Its 1,700 W family name reflects the 200–240 V variants. The two typical 91% efficiency entries use different linear test loads at 50 V DC, 450 W and 1,350 W respectively. Neither figure establishes full system efficiency or a dispatch limit. The factory defaults to 110 V. Independently verify 120 V, 60 Hz and power-saving mode disabled before evaluating either assembly.

## Mechanical contract

The local mating plane is X = 0. The housing extends toward negative X. The operator faces the low-Y edge. Datum Z = 0 is the support plane. In the common head assembly, translate the module by −80 mm in X. The casing, two monitored latch targets and protected connector remain within the allocated width. The shutter is shown closed, with no pin projection or inferred cavity numbers.

| Feature | Both modules |
|---|---|
| 48 mm square port | Center Y = 80, Z = 48 mm |
| Latch lands | Centers Y = 42 and 118, Z = 48 mm, each 18 × 38 mm |
| Independent feet | Four compact or six future supports |
| Electrical boundary | Shrouded 48 V pair, isolated control and proof circuits, supervised identity and presence |

A nominal FreeCAD solid check against the head found zero positive-volume overlaps in both combinations. The intended three face contacts occur at the two monitored seats and the shroud. This check excludes contact insertion, tolerances, cable termination, touch safety and operating motion. The unit width is driven by **body + input bay + protected output bay**. Reserve hand clearance and axial withdrawal space outside the installed envelope.

The supplier case views show projecting DC terminals. The future case drawing gives 20.9 mm projection. The compact guard uses an estimated 15 mm allowance pending a controlled dimension. Both model bodies sit at Z = 8 mm. The fan points toward the head, with an open upward escape path. The modeled minimum gap from fan relief to interface support is 15.2 mm compact and 29.2 mm future. The outer AC end also needs an open intake around the protected coupling. Airflow, pressure drop, fan access, mating movement and temperature remain unverified. Increase the bay if the supplier clearance or heat tests require it.

## Qualification holds

- **Mechanical.** The external protection, shutter and coupling shapes reserve space only. The compact protection volume is particularly constrained. Confirm actual fit of independent DC interruption, dry AC connection, limiter, dual contactors, shock protection, reset, insulation and strain relief. A larger package may be necessary.
- **Cold service.** Remove all permits, isolate all feeds and prove discharge before any movement. A changed or unknown ID invalidates authorization. Require a fresh arm after the assembly is locked, identified and proved safe. Do not substitute a source dock or connect an external inverter with an unguarded lead.
- **Electrical.** The 40–66 V typical input range does not establish compatibility with a converter-fed bus. Both low-voltage restart figures are 50 ±1 V, potentially above the regulated bus. Both specifications list 8 s internal setup. Validate startup, residual precharge, abort timing, ripple, surge, restart, sustained loading and derating. Never raise the bus to force recovery.
- **Independent shutdown.** The remote contact opens to run. A broken lead can start the inverter. Keep the factory AC output inaccessible and provide independent AC proof, contact feedback and anti-restart. The larger candidate supports RS-232. The compact reference requires an independently qualified status substitute before use.
- **Output admission.** A common mechanical interface grants no current or power allowance. Enforce the lower of the qualified source, connector, supervisor, converter, thermal, outlet, W and VA limits after reserve. Prove continuous outlet duty separately at the actual voltage and power factor. An unsupported profile remains disabled.

## Relationship to the Rev D.01 electrical project

The dedicated supervisor interface must retain the functions in [the S04 schedule](S04_scope.csv). The [mating check](AC_mating.csv) verifies geometric alignment only. The face measures 48 × 48 mm before accounting for the shroud, keying and shutters. Actual connectors, cavities, temperatures, current ratings and low-voltage isolation distances remain open. Increase the port size if needed.

| Reference | Function retained in L3 |
|---|---|
| J401 | Dedicated protected DC feed and return with measurement, precharge, monitored main switch and independent cutout. The source dock cannot substitute for it. |
| J402 | Keep the operational remote inhibit at the inverter. An open remote can start the unit. Require the independent interruptions even on lost communication. |
| J403 | Isolated status and identity where supported. An alternative for the small module requires validation. No protective function depends on serial telemetry. |
| J404 | All twelve independent low-voltage pairs, including redundant permits, mirror feedback, AC proof, limiter readiness, variant and assembly ID, limit command and echo, downstream dead-output proof and manual reset. |
| Additional dock proof | Detect lock and full seating independently. Any opening, identity change or loss of proof revokes permission. Prove the isolated and discharged condition before release. |

The 31 baseline logical assignments include local functions. They do not prescribe the physical contact count. No shared return, mains, grounding path or safety bypass can be inferred from the mating proxy. L3 still requires independently monitored interruption, protective earth and shock protection in the AC module, including a safe response to an inverter starting unexpectedly. The compact upgrade candidate replaces Rev D's NTS-2200 packaging example and loses its original rating headroom.
