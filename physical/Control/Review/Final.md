# Third refinement · Control

Layout self-review for [#118](https://github.com/streydog-agent/modular-ups/issues/118), 2026-12-29 UTC. Compared `3726cac92416d5f18e95f31f60bec9dd0dac4800` with the complete board in `768bd607fdfbc2eebdf5532cd60b939c63bab56b`. **HOLD** pending independent review. No hardware or powered work. The next owners are the station housing and harness designers for fit, the fabrication reviewer for stack and paste, and the electrical and firmware reviewers for [fault, timing and noise evidence](Engineering.md).

| Copper audit | First connected | First refinement | Second refinement | Final |
|---|---:|---:|---:|---:|
| Track length in mm | 8407.29 | 8053.43 | 8173.31 | 8169.11 |
| In3 tracks in mm | 2261.23 | 1961.31 | 1801.78 | 1789.51 |
| Vias outside principal rails | 374 | 358 | 329 | 328 |
| All vias | 694 | 684 | 654 | 675 |
| Exposed bends | 1412 | 1249 | 1236 | 1226 |
| Square or acute elbows | 2 | 0 | 0 | 0 |
| Acute branch pairs | 21 | 30 | 0 | 0 |
| Interior legs under 0.40 mm | 46 | 31 | 0 | 0 |
| Three alternating turns within 3 mm | 21 | 11 | 0 | 0 |

The [audit](../audit.py) excludes bends hidden by annuli and terminal metal. It measures specific patterns. Inspect congested junctions and branches separately. The selected route removes one more signal transition on NRST and adds 22 PGND stitches. A higher via penalty gave 304 signal transitions at 8216.42 mm but left two DRC errors. Keep the tested return paths. CK_TMS still has several changes of direction through the crowded U1802 via field around u91…97, v44…49.

## Matched details and inspection

* [Grant and watchdog](Grant-detail.png) shows CMD_FRESH in amber and WD_KICK in cyan on B.Cu. Six segments became three from (86.8, 49.8) to (108.6, 46.0), cutting 2.81 mm and removing two small offsets.
* [Enable escape](Enable-detail.png) shows EN_PWM in amber under J674. A dogleg above the vertical entry is gone. An initial trial at u45.55 left just 0.085 mm toward one via. Recentring at u45.65 gives 0.185 mm to both neighbouring via lands. Five marginal same-net contacts elsewhere were redrawn to meet at endpoints. The [clock](Clock-detail.png), [watchdog](Watchdog-detail.png) and [SPI](SPI-detail.png) details cover the previous passes.
* To repeat these last two comparisons, extract the previous board with `git show 3726cac92416d5f18e95f31f60bec9dd0dac4800:physical/Control/Control.kicad_pcb >/tmp/Control-before.kicad_pcb` then, in this board directory, use `/usr/bin/python3 -B comparison.py --final /tmp/Control-before.kicad_pcb Control.kicad_pcb /tmp/Control-views`.
* An early 3D view showed ink crossing tented drills, including 20−. Move the labels and the K_OUT_CMD via, then recheck physical stroke polygons. The final [front](../Views/Top.png) has active package IDs and 33 pin-one dots, service keys, numbered Power lands, polarity, seven DNP crosses and a no-power label. The [rear](../Views/Rear.png) carries the mirrored reference map, including the dense field under U1802. Label centres and corresponding footprint centres must be mutual nearest neighbours. The minimum ink-to-bore distances are 0.106 mm on front and 0.104 on rear. The [assembly map](../Views/Assembly.svg) keeps every reference accessible from the front. The [contact map](../Views/Contacts.svg) gives the actual land numbers and nets. Review the contacts before placing wires.

## Native evidence

PCB SHA-256 `a68f5e04aee508fb736d07f96f6ceb258413d1bbb24fc5ad2f163b90fbbe195b`. Occupied STEP SHA-256 `9c8bca52687623f91f5bdce5f48100a490d1785039db176f61c62daf3d00cf8d`. Byte-identical native rebuild, full [mechanical substitution reversal](../freeze.py), 455 schematic paths and 1,069 pin identities including 32 intentionally unconnected pins. [KiCad 9.0.2 report](Final.drc.json) at 07:35:08 UTC with `--all-track-errors --severity-all --schematic-parity` returned zero violations, unconnected items or differences. All 57 severity entries enabled, with effective settings [read back](../rules.py) and no rule exclusions. A [disposable adverse copy](../check.py) with the longest CLK_A track removed and TP7301 value altered yielded both expected failures. [STEP reimport](../Libraries.md#occupied-assembly) checked 267 fitted bodies, 1,069 lands and 2,397 solids.

## Fabrication considerations

[JLCPCB capabilities](https://jlcpcb.com/capabilities/pcb-capabilities), [six-layer offering](https://jlcpcb.com/6-layer-pcb) and [impedance guide](https://jlcpcb.com/help/article/User-Guide-to-the-JLCPCB-Impedance-Calculator) reviewed for this design. Request 1.60 mm FR-4, 1 oz outside, 0.5 oz inside, ENIG, green mask, white legend, routed edges. The symmetric [trial stack](../stack.py) uses 35 and 17.5 µm copper with 0.150/0.460/0.210/0.460/0.150 mm dielectric and 15 µm mask each side. The vendor calculation guide models about 1.6/0.6 mil copper and 0.6 mil over-copper mask. Get actual dielectric thickness and loss, plating and finish in the quote. Budget 1.44…1.76 mm total thickness, ±0.2 mm regular outline, ±0.075 mm hole position and stated hole size limits in the mechanical review.

* [Native checks](../dfm.py) give 0.16 mm minimum trace, 0.15 mm project separation, 0.50 mm copper to routed edges, 0.15 mm minimum SMD different-net pad spacing and 0.15 mm minimum mask web. Enforce 0.09 mm mask to foreign copper, 0.15 mm legend lines and clearance and 1.00 mm type. The same-net track-spacing screen found 0.26 mm minimum over 45,435 pairs after excluding common endpoints, segments joined by one intermediate leg and intersecting centrelines. Confirm the fabricator's interpretation of the 0.25 mm rule on connected shapes.
* All 675 plated vias are ordinary through holes, tented both faces with no via in a pad. Land/drill diameters in mm are 627 × 0.55/0.25, seven × 0.50/0.25, 39 × 0.65/0.30 and two × 0.70/0.30. Minimum annular copper to mask opening is 0.20 mm and hole-to-hole gap 0.512 mm. Do not select solder-mask plugging with its 0.35 mm requirement. Confirm the offered via treatment and six-layer default epoxy process at quote.
* Temporary Gerber X2 export verified **880 front paste flashes on 267 fitted sites** and zero on rear, lands and DNP. Preserve the [TI mask-defined bars](../../../electronics/Control/Packages.md) at U740 and U750, each with nine central 0.66 × 0.25 mm paste windows plus eight peripheral windows. At 100 µm foil the rectangular central aperture area ratio is 0.907, or 0.725 at TI's 125 µm example. Qualify actual foil, release, mask registration, reflow and joints. Keep CAM, panel handling rails and fiducials under separate review.
