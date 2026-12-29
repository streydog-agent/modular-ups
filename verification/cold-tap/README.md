# Processor-free starter check

**Historical central station.** The raw module tap was identical for each station. See [power paths](../../electronics/distribution/SharedStation/README.md) and [pin register](../../electronics/distribution/SharedStation/TapPins.csv). The earlier [S4 paper trials](../tap/README.md) describe the former ATtiny, active key test, sampled current challenge and framed diagnostics. Their timings, element counts, thresholds, bias and clearance findings cannot be transferred to this candidate.

Run from a full Git checkout with KiCad 9 and Python 3.

```sh
python3 -B verification/cold-tap/check.py
python3 -B electronics/distribution/check.py --cad
```

The first exports 550 native tap pins and uses the [central Control replay](../../electronics/distribution/Assembly/native.py) at `69f3b0d` for the old U97320, J7620/21 and U1808 path to FPGA pins 45 and 47. It checks parts, inhibits, physical net assignments and the pre-link request logic. The second checks both distribution projects by ERC and XML, including deliberate pin, population and return-path mutations. R97700/01 and JP401 stay open. No output in the Boolean replay authorizes closing a link.

On the current station, FPGA pins 45 and 47 carry AUX_HOLD and LIVE. The first command also independently exports the distributed Control and Interconnect sheets and matches both throws of S9685, S9671 and S9673 to the [installed loom](../../physical/Harness/Cuts.csv) and U1802. The central tap trials below give no evidence of distributed startup timing.

## What changed

On the three raw sheets the proposed fitted positions fell from 167 to 163 per module, compared with `d6ce2fb`. The candidate also has 12 copper test pads and six DNP positions. J9671 contributes two physical terminals at one reference. The count excludes the root interfaces and any head hardware. Removing U97200 and its active watchdog support displaced some functions, so no area, cost or energy saving is inferred from the MCU count.

The nominal 5 V key loop presents 4.55 V at PILOT with the jumper fitted and zero if open. A seated H key supplies PRESS directly. An L key omits the cold link. Including its 2 kΩ ID leg, the 680 Ω divider, 680 Ω path through DOG and 4.32 kΩ pressure pull-down produces approximately 0.995 V at PRESS when held, below the 1.5 V trial comparator threshold. Confirm the Schmitt and gate input thresholds over supply and temperature. A shorted key or a mismatched pack defeats this check. The removed active pilot no longer detects a static high. The mechanical key and the station's pack admission logic must be evaluated together.

U97001 reads R9672 at a nominal 0.25 V/A about 1.5 V. U97214 inputs A and B check both signs against a 20 kΩ, 590 Ω, 20 kΩ divider across REF3 and PORT_N. R97039 and R97209 scale the observation by 1000/1001 and pull an open receiver low. The nominal window is −81 to +93 mA, with −87 to +99 mA outer extremes from resistor tolerances alone. Treat this as a **proposed parked indication**. Additional evidence is needed to determine current limits or prove zero. The current sign convention follows [TapSense](../../electronics/distribution/SharedStation/TapSense.kicad_sch). Verify shunt drift, comparator offset, common mode, amplifier saturation, leakage, connector faults and response time before interpreting the result. A bypassed shunt or a sensor stuck at midpoint produces a plausible false park. A quiet indication must never replace a physical gap check.

## Replayed cases and exclusions

* All 256 settled combinations of the four ready inputs, two independent home contacts, pressure and current window were tested for a manual press followed by release. Only the healthy, parked, quiet and released case can arm.
* Raw requests can establish the startup path before V5 is present. Releasing pressure clears the cold state while keeping the normal post latched. A second stroke cannot reacquire the consumed token. Loss of HEALTH, BGOOD, REF_OK or key continuity clears both requests. Restoring any alone, including with a held manual request, leaves them off.
* Either low timer output suppresses the cold request. The two LTC6993-1 outputs are modeled as inputs. R97204/C97206 gives 1 ms nominal RC. The old timer values remain illustrative. Measure switch bounce, Schmitt thresholds, overdrive, minimum asynchronous pulse width, reset recovery, timer re-arm, skew at press and release, and power-down ordering. Unknown simultaneous events and a failed-high comparator remain unqualified.
* V5 absence forces the modeled local status invalid. Debounce and validate the indications independently after power returns. No consumed token is reissued merely because a shared rail cycles. A manual re-arm after an actual post loss needs lockout until both old timers have expired.
* The head still expects framed PX2. A failed-high or stale level cannot establish a valid transfer. Verify the new head protocol and slot assignment, source interruption during transfer, the loss of active profile checks, and lower programmed pack ceilings before any enabling change. The static hardware checks cannot identify a wrong pack or prove comparator operation.

Component pin references and device documentation are listed in [manufacturer sources](../tap/Data.csv). Existing raw limits require a fresh current-versus-time study with the actual bias and R401 main path.
