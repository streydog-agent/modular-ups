# Review gates • Rev D

**All 38 hardware qualifications remain open.** This package identifies tests and engineering estimates. No physical evidence, signatures or product claims have been supplied.

| Register | How to use it |
|---|---|
| [Verification matrix](traceability.csv) | Filter by sheet, issue ID, F1–F5 or §43 finding number. The stimulus and required evidence preserve §§29, 30, 43 and 55. A blank stimulus column means the source combines stimulus and evidence. |
| [Protection paths](protections.csv) | Follow each initiating condition through the listed pins or functional signals to the required independent action. Multiple rows represent different failure mechanisms within a finding. |
| [Open design issues](issues.csv) | Treat the review roles as proposed owners. A closed hardware gate requires associated evidence and independent sign-off. |
| [Analytical screening](../analysis/README.md) | Reproduce the design examples and identify numerical conflicts before committing to components. |

Connectors J105A and J105B use functional aliases P1–P4 and S1–S12. The electrical drawings may identify these plugs as J1051 and J1052. Functional signals on interface models describe requirements. Verify each physical package and each supplier cavity assignment independently before releasing pin maps.

## Review order

1. **Instrumentation** — Resolve issue 03 first. Keep the conversion stage absent and the enable lines inhibited. Define an isolated, energy-limited simulator and obtain review of worst-case energy, remote stop and abort thresholds before any powered check. Use no live battery for injected faults.
2. **Passive dock** — Review mating, strain, isolated returns, cold sequencing and cap discrimination on a disconnected assembly. Require contact continuity and manufacturer-controlled face views.
3. **Power stage** — Complete the switching fault studies, selection and SOA checks. Independently review F1–F5, §§43, 51 and 55, then prove the interlocks on low-energy equivalents before PWM.
4. **System** — Qualify one module before replication, then validate ordered configurations. Resolve each outlet variant, trip timing, service proof, thermal limits and ingress independently.

For each physical test record the test ID, fixture ID, serials, component and firmware revisions, source and load bounds, cable order, accumulated cycles, environmental state, instrument calibration, uncertainty, abort limits, waveforms, pass rule, observed result, reviewer and disposition. Preserve failures and repeat runs separately.

Run `python3 -B verification/registers.py` from the project root with Python 3.10 or later to rebuild the baseline registers from the Rev D source. Keep subsequent signed records separate from regenerated files.

## Inhibit dependency check

Run `python3 -B verification/inhibit.py` for the independent Boolean model of the M06 and FX01 boundary. It enumerates 262,144 upstream proof combinations at each of two Q_ISO_OK levels, holding the fixture block asserted. The [36 diagnostic vectors](inhibit_vectors.csv) show reset, empty, fixture, entry, ideal all-true conditions and withdrawal of each required input. A withdrawal changes one input while holding all others optimistically valid. Actual trip latching, contact response and timing require separate evidence.

- U614 accepts an initial front request only with valid windows, prior permission, isolation proof and output proof. U616 includes FRONT_DRV to prevent an internal PWM request outliving the front command. FRONT_OK belongs on the run path after entry.
- The model treats FX_CLEAR as the inverse of FX_BLOCK, and FAST_CLEAR as the absence of FAST_TRIP. A high PROOF_OK assumes all register, timing and thermal checks have been performed correctly.
- The two internal control requests FRONT_DRV and PWM_DRV end at JP601 and JP602. Both links are DNP. R405 and R607 default the load side low. In the instrument variant, R8926 and R8925 provide ground straps downstream of the open links. A false-high isolation indication can produce an internal front request in this model. The open link still separates that request from EN_FRONT.
- The equations assume ideal switches, correct population and healthy pulldowns. They do not measure leakage, verify metastability, simulate failure propagation or prove the implementation. Never fit a driver link against a hard ground strap.
