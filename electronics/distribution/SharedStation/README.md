# Shared station · Control consolidation

**Inhibited KiCad candidate, no hardware release.** Open [SharedStation.kicad_pro](SharedStation.kicad_pro) or the [drawing](../../drawings/archive/SharedStation-Schematic.pdf). The root shows the shared rails and force paths. Its three child sheets describe the raw battery tap. Use [Control](../../Control/Control.kicad_sch) and [Power](../../Power/Power.kicad_sch) for the two boards. Former B1, M1 and K1 schematic populations are superseded. Keep JP401, R97700 and R97701 open. An interlock or telemetry signal cannot establish conduction through an omitted link.

Each battery module has the same tap. The only local processor and FPGA belong to Control. The battery side can make a timed starter request with every shared rail down. There is no ATtiny firmware or host command in this path. [Parts](Parts.csv), [ordered pins](TapPins.csv), [key trials](Key.csv) and the [new replay](../../../verification/cold-tap/README.md) describe this population.

## Trace the paths

[StartTap](StartTap.kicad_sch) sits immediately inside the fused battery inlet.

```text
J101.1 → Q9673 → R9670 → PRE_P → Q9674 → POST_P
                                            ├→ X9630.1 → K8101 → K90008 → BAT_RAW
                                            └→ F9671 → Q9671 → Q9672 → J9671.1   gap   J91005.1 → START_P
J101.2 → PORT_N  ────────────────────────────┬→ X9630.2 → K8101 → K90008 → main return
                                            └→ R9672 → J9671.2   gap   J91005.2 → START_N
```

* Q9673 admits startup bias through its body diode with correct polarity. C9678, C9670, TVS, driver bias and other upstream loads must be counted separately from R9670. PRE_P feeds the protected U9672 linear bias. BREF, the two local references and all raw measurement returns stay on PORT_N.
* R9670 measures total downstream consumption including startup. R9672 measures the starter return only. Never add its current to R9670. Keep both sides of R9672 isolated from the permanent output return P2. After the main switches, BAT_RAW feeds the protected front path. The boost phases use R591 and R592. R502 measures export.
* Only S01 has the mating [J91005](../Assembly/StartPair.csv) and the head actuator. J9671.2 is connected to the raw negative through the shunt even while parked. Both fixed terminals require shutters, barriers and a positive opening mechanism. See [hardware](Hardware.csv). The moving contacts and [TapWitness](../SharedHead/TapWitness.kicad_sch) belong to the head.

## Key and independent trip

[TapSense](TapSense.kicad_sch) sets the raw current and voltage limits with a captive harness. H links pin 10 to BREF for the head. L omits that link. J9680.8–9 carries a resistive continuity check through R97206 and R97200. This replaces active pilot pulses. Losing the loop pulls PILOT low. A wrong harness or a short to BREF can still produce a plausible reading. Keep the physical pilot, keyed assignment and extraction block subject to separate review. The schematic's H and L values are examples. **No pack or current limit has been qualified.**

U97000 reads R9670. The outputs of U97002 combine signed overcurrent, reverse current, undervoltage and overvoltage on HEALTH. U97210 requires HEALTH, BGOOD, REF_OK and PILOT. Losing any clears U97211A, raises BLOCK into the U9670 OV input, removes the POST enable request and clears the timed starter. Both EN inputs have local pull-downs. Supply collapse, shorted switches, overdrive and actual interruption time remain open.

## Start and release

[TapPermit](TapPermit.kicad_sch) replaces the startup MCU with fixed logic. The manual switch and both home inputs have separate contacts. The old test load Q9675 and R97040–42 are DNP. TP97240–51 are battery-domain test pads. Use isolated sensing. Automated key identification and the in-service shunt challenge have been removed, so the existing fixture observations and a future pack admission test must cover their loss.

| Phase | Required observation | Effect |
|---|---|---|
| Arm | Valid raw inputs, both homes high, PRESS released, C_BLOCK high and the return in its quiet window | U97212B samples the manual press on S9672. U97211A samples that intent on release. A ready signal alone cannot start a session. |
| Cold request | S01 H key seated, first full pressure stroke after POST | U97204 releases the cold clear. R97204/C97206 delays the rising FIRE_CLK at the Schmitt input. U97211B samples TOKEN. STARTED consumes it via U97212A. |
| Deadline | Both independent U97201 and U97203 windows plus STARTED and POST_GATED | COLD_REQ can remain high only within both windows. Loss of pressure clears STARTED immediately through U97204. A second stroke requires the post latch to clear and a new arm. |
| Return | Pressure released, both followers parked, signed current within the trial window and raw guard ready | PARK_OK can return high. Check physical pole separation, residual voltage and a stable interval independently before enabling S01 boost. |

## Moving joint and four local pressure signals

U97320 isolates the raw controls from shared V5 and P2. U97327 qualifies the station side. Local Control receives POST_OK and COLD_CLEAR through 3.3 V translation as TAP_OK and TAP_PARK. Both are required for **local boost**. Neither is a prerequisite for the raw bootstrap. Confirm default-low operation at both inputs under a broken connection, with one supply absent and during rail transitions.

| Contact | Direction | Circuit |
|---|---|---|
| PX1 | Station to head | POST_OK via R97340 is the gated request. Measure actual conduction independently. |
| PX2 | Station to head | COLD_CLEAR via R97341 is a level indicating the local parked conditions. |
| PX3 | Head to station | LIVE_OUT via U97326 and U97320 reaches TP97249 for diagnosis. |
| PX4 | Head to station | ZERO_OUT through the same receivers reaches TP97250. |

**Interface change for #49, #78 and #83.** The old head receiver expects frames on PX2. It must continue rejecting a static level as transfer authority. PX3 and PX4 no longer feed a pack-side program. A head-side state machine must still establish a fresh start, independently detect both gaps and decay, enforce no restroke and reject stuck telemetry before the transfer can be qualified. The local park indication cannot prove any of those alone. X9620 remains a functional interface. The selector and transfer studies retain their previous populations and assumptions.
