# Second refinement · Control

Layout self-review for [#118](https://github.com/streydog-agent/modular-ups/issues/118) on 2026-12-29 UTC. Previous layout at `a7d9c1f9e7b4ddda355ada397e8c58b2b1a86f3f`. Board SHA-256 after two independent writes is `28d5fdadb6abdfed562efb0994883557c583d86ea819eea374b649278d76f50e`. This is a cold design review. Keep all inhibits and holds in force.

## Stricter test and adverse result

Both earlier writes passed `True` as the third argument of `SaveBoard`, preserving the project limits. A fresh read found 0.15 mm minimum track and clearance, 0.50 mm edge and via, 0.25 mm drill, 0.20 mm hole clearance, 0.125 mm annulus, 1.00 mm text and 0.15 mm silk clearance. The earlier projects inherited five KiCad factory ignores and zero minimum connection width and solder-mask-to-foreign-copper clearance.

* Recheck the original boards with all 57 severities explicit, replacing every factory ignore with a warning. Both [first](First-strict.drc.json) and [second](Second-strict.drc.json) checks were clear.
* Add 0.15 mm minimum connection width and 0.09 mm mask-to-foreign-copper. [First](First-width.drc.json) remained clear. [Second](Second-width.drc.json) exposed 0.1114 mm at TEST_FIRE beside R1961, 0.1215 mm on FPGA_SAFE_KICK and a 0.0969 mm PGND neck on each return layer. These were real failures under the revised limits.
* Give R1961 a dedicated straight feed and B.Cu transition. Change the logic escape, avoid the marginal same-net junction and enforce a 0.24 mm minimum pour width on the four main planes. The [new test](Third.drc.json) at 06:50:08 UTC returned zero violations, opens and schematic differences with all track errors and every severity enabled. The project has no exceptions. [Checks](../rules.py) inspect the file and KiCad's effective settings, including a separate saved-project readback. The six-layer [trial](../stack.py) includes solder masks within 1.60 mm. Verify against the actual fabricator offer before relying on its impedance.

## Visual inspection

[Front copper](Third-Front.png), [back copper](Third-Back.png) and [mixed 5 V layer](Third-Bias.png) share the same component-side view. The manual layout now includes SPI, comparator bypass, rail sensing, pulse-test taps, regulator approaches and labels. The remaining 112 groups converged in 63 negotiation rounds followed by four polish sweeps. Additional route edits straightened tee joins and cleared the short turns in the escape field. The positions of the 71 hand-wired endpoints did not change.

* [Watchdog detail](Watchdog-detail.png) shows the two earlier reversals in the U1802 approach at u = 107.8 and 108.9 mm. There is now one diagonal from (104.3, 52.8) to (109.2, 47.9), followed by the short vertical entry at the via. Total WD_KICK track length fell from 81.15 to 67.77 mm with one additional via elsewhere in the tree.
* [SPI detail](SPI-detail.png) shows SCLK_P in amber, STATUS_P in cyan, DIN_P in rose and CS_N_P in violet. All four now stay on B.Cu between their pin escapes with taps on the vertical runs. In particular DIN_P lost the reversal beside u = 78 mm and two separate B.Cu excursions became one. Combined via count fell from 14 to 12 and segment count from 85 to 47. Total tracks including taps rose from 165.64 to 173.53 mm. End-to-end length, skew and reference continuity need separate checks.
* [Clock detail](Clock-detail.png) covers the first revision of the CLK_FB tree. The present layout keeps the rear route.

| [Copper audit](../audit.py) | Initial | First refinement | This pass |
| --- | ---: | ---: | ---: |
| Track length in mm | 8407.29 | 8053.43 | 8173.31 |
| In3.Cu tracks in mm | 2261.23 | 1961.31 | 1801.78 |
| Vias outside principal rails | 374 | 358 | 329 |
| All vias | 694 | 684 | 654 |
| Exposed bends | 1412 | 1249 | 1236 |
| Square or acute elbows | 2 | 0 | 0 |
| Acute branch pairs | 21 | 30 | 0 |
| Short interior legs at 0.40 mm | 46 | 31 | 0 |
| Three alternating turns within 3 mm | 21 | 11 | 0 |

Minimum annulus to mask aperture gap is 0.175 mm. The elbow test excludes terminal metal and annuli. It cannot judge all detours. Continue checking transition sites and their return paths explicitly.

## Distribution

The [same sheet screen](../planes.py) with 17.5 µm inner foil at 85 °C and the same loads retained all 14 five-volt pickups at the 2.0 mm erosion-width bin. All 209 PGND sites on each return passed at 0.40 mm, and all 78 3V3 sites passed at 0.50 mm. At 0.20 and 0.125 mm meshes, peak 5 V drops were 3.57 and 3.57 mV. The 3V3 values were 3.21 and 3.28 mV and the 12 V belt values were 18.37 and 18.93 mV. See [first review](First.md) for model limitations.
