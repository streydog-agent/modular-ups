# Combined coded end cap

[KiCad project](Tail.kicad_pro) · [Schematic](Tail.kicad_sch) · [PCB](Tail.kicad_pcb) · [FreeCAD](Tail.FCStd) · [STEP](Tail.step) · [Parts](parts.csv)

One passive 56 × 40 × 1.6 mm laminate replaces ClockTail and Service in the existing removable cap. Fit it only at the far end of the chain. There is no local supply or shared return. All eight signal nets are separate. The clock circuit is at the J1803 end. The other three circuits occupy the opposite edge, with the safety loop codes physically distinct from both bus terminations.

| Circuit | Board pads 1 / 2 | External pins in that order | Load |
| --- | --- | --- | --- |
| Phase clock | J1806 CLK_A / CLK_B | J1803.2 / .3 | R1803, 120 Ω |
| CAN | J1301 CANH / CANL | J107 S1 / S2 | R1301, 120 Ω |
| HEALTH | J1302 HEALTH_F_B / HEALTH_R | J107 S7 / S8 | R1302, 2.20 kΩ |
| DOCK | J1303 DOCK_F_B / DOCK_R | J107 S9 / S10 | R1303, 3.32 kΩ |

TP1301 is the CAN test pair. The clock power contacts are unused. The two 120 Ω terminations belong to separate buses. Do not bridge their returns. Compare [all pin mappings](../review/PinMigration.csv) to the original projects.

The front copper maps to local (10, 18 + u, 72 − v) mm in the cap. The [lead trial](Leads.csv) includes 0.4 mm diameter lead projections extending 1 mm behind the board and short 1.5 mm diameter front wire envelopes. Minimum rear lead separation to the housing or dock is 1.4 mm. The four provisional insulating retainers and nominal solids gave no positive-volume intersections. Full conductor routing, strain relief, insertion, tolerances, environmental sealing, dielectric requirements and code discrimination under faults remain open. **No fabrication or power release.**
