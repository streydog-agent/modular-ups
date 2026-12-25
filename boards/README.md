# Routed cards for engineering review

[27-page copper and fit atlas](review/Copper.pdf) · [Offline interactive explorer](review/Explore.html) · [Reference and pin index](review/Index.csv) · [Native checks](review/Native.csv) · [FreeCAD](review/Installation.FCStd) · [STEP](review/Installation.step)

Download the HTML and open it locally. Pick a card, then a label or pin. Select one copper layer or all layers. Hide references and fills to inspect the routes. All layers use a top projection so the same coordinate stays under the pointer. The PDF includes every layer. Use the native KiCad 9 projects for exact pad and drill geometry.

**Scope** — Nine standalone circuit designs, 172 footprints, 457 numbered pin positions, 668 trace segments and 233 vias. The matching card schematics and boards pass KiCad ERC, DRC, schematic parity and connectivity under their local settings. The checks end at the pads. These cards cannot operate as a complete UPS. No board-to-board wiring, power permission, procurement, fabrication or assembly release is implied.

| Follow the path | Native KiCad project | What to look for |
|---|---|---|
| 1 · Battery after M04 | [InputCutoff](power/InputCutoff.kicad_pro) | J560 and J561, opposed Q561/Q562, D501, R501 force and Kelvin contacts, J562 out to external L501 |
| 2 · Switching | [BoostLeg](power/BoostLeg.kicad_pro) | From L501 to J551 SW1. Q502 and Q503 switch the leg. D503 guards the reservoir, D504 feeds OUT_AN. C504–509 bypass HV_LOCAL. |
| 3 · Reservoir | [BulkBank](power/BulkBank.kicad_pro) | J555 on BoostLeg to **rear** J558/J559. C502 and C503 share ripple. |
| 4 · Protection | [guard](guard/guard.kicad_pro) | External R502 pickup to U505. U530 peak, U539 reverse, U535/U536 RMS and U531 power feed the trip logic and U534. |
| 5 · Inhibit | [Interlock](guard/Interlock.kicad_pro) | U631–634 use clock proof, fast trip and branch trip. FAST_PLUS goes to external, mandatory U612/U617. |
| 6 · Phase master | [ClockHead](clock/ClockHead.kicad_pro) | X3801 at 10 MHz, two decades in U3805, isolated U3801 and near termination |
| 7 · Each station | [ClockTap](clock/ClockTap.kicad_pro) | Through pair J1801–J1802 and receive-only U1801. Phase engine and gate watchdog external. |
| 8 · Last clock contact | [ClockTail](clock/ClockTail.kicad_pro) | Floating far-end R1803. Do not join clock return to chassis or other returns. |
| 9 · Safety end cap | [Service](clock/Service.kicad_pro) | H04 CAN termination, HEALTH and DOCK codes. No power takeoff. |

See [power](power/), [guard and interlock](guard/) and [clock and end cap](clock/) for pin mappings, local generators, exclusions and cross-checks. The original 821-reference schematics stay excluded from direct transfer. A local circuit can replace a logical symbol with several actual devices and change physical pin numbers. Index entries match references only within their parent sheet. Always identify a test point by card, reference and pin.

![T-shaped switching board with annotations and layer colors](review/BoostLeg.png)

## Installation check

[fit.py](review/fit.py) extrudes the KiCad outline, drills component holes, maps placement anchors and represents components with simplified envelopes. It reuses L3.2 capacitor sleeves, magnetic and tab geometry. The model removes superseded reservations and dedicates the left 19 × 40 mm strip of the M06/M07 volume to Interlock. It shows one of the three sources, the head and the end cap at deployed positions. [Poses.csv](review/Poses.csv) gives installed laminate bounds for every copy in four configurations. The model does not establish remaining controller space, pad finish, actual package heights, bend limits, thermal coupling or tolerance.

| Source | Head | Tail |
|---|---|---|
| ![Power and guard cards](review/Source1.png) | ![Phase master](review/Head.png) | ![End cards](review/Tail.png) |

**Two different fit results matter.** The nominal [solid check](review/Interference.csv) has no intersections among the included card solids or with retained local obstacles. The T-shaped bridge clears the side terminations by 1 mm and 0.9 mm vertically. Its roof gap is just 0.1 mm. [Eleven added termination trials](review/FailedExits.csv) all fail. Straight 3 mm bulk wires cross C502. The nine head wire holes have only 0.1 mm behind the laminate. Even 0.2 mm of protrusion hits the floor. Revise the terminations, insulation, wire route and mechanical stack before any build. See the [additional peer checks](../engineering/Review.md).

The unchanged case envelope is 19.835 L nominal, 19.968 L at the proposed loaded gauge. This is conditional on resolving the internal fit and qualifying the complete harness. No increase in case size is assumed.
