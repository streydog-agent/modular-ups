# First refinement · Control

Control implementation self-review for [#118](https://github.com/streydog-agent/modular-ups/issues/118), 2026-12-29 UTC. Compare to first connected board at `6e7ae9ae576d96c0f67f86b9d12d4882dd74a8e9`. Both boards retain the 17 production schematic sheets.

## Routing decisions

Move the U1880 group, programming pulls and matching test points closer to their loads. Move TP1941 below U1807 and route the clock feedback on B.Cu beside its own ground layer. Route the three turnaround signals explicitly between U1801 and U1802. Exchange the physical sites of K90070 and K90071 and run the four sense pairs in terminal order. Keep all 71 wire endpoints fixed. Chamfer both current-sense output turns. Reserve the 5 V feeds and add dedicated drops at R2607 and TP7643.

The same frame at 14 pixels/mm shows CLK_FB (amber), CLK_D (cyan), CLK_DE (rose) and CLK_RX (violet). Both layers use the front-side frame.

| Route | Front | Back |
| --- | --- | --- |
| First connected | [Front](First-clock-Front.png) | [Back](First-clock-Back.png) |
| First refinement | [Front](Second-clock-Front.png) | [Back](Second-clock-Back.png) |

The [detail](Clock-detail.png) shows the old route above the revised one, F.Cu left and B.Cu right. The repeated reversals at u ≈ 61 mm, v = 18–22 mm disappeared. CLK_FB now runs under TP1941 on a vertical line at u = 47.05 mm, then parallel to the MCU escapes before crossing below them. Total CLK_FB copper shrank from 100.04 to 82.27 mm and from 31 segments and four holes to seven segments and three holes, including the tap and both launches. CLK_D, CLK_DE and CLK_RX shrank by 0.47, 0.66 and 2.09 mm respectively. CLK_A/B, TX_Y/Z and CANH/L keep their dedicated routes.

## Recheck

The negotiated 119 groups converged in 50 rounds followed by three polish sweeps. [KiCad 9.0.2 DRC](Second.drc.json) at 06:10:10 UTC found zero violations, opens or parity differences with all track errors and all severities enabled. Replay and rebuild both produced PCB SHA-256 `721e374d4eb0e577aa9abddabbbe6e4dcf8bba9e3c7b2a0086a754af2f1af42c`. Minimum measured annulus-to-aperture gap was 0.175 mm.

| [Audit](../audit.py) | Initial | Revised |
| --- | ---: | ---: |
| Tracks, mm | 8407.29 | 8053.43 |
| In3.Cu tracks, mm | 2261.23 | 1961.31 |
| Vias outside principal rails | 374 | 358 |
| All vias | 694 | 684 |
| Exposed bends | 1412 | 1249 |
| Square or acute elbows | 2 | 0 |
| Acute branch pairs | 21 | 30 |
| Short interior legs at 0.40 mm threshold | 46 | 31 |
| Three alternating turns over ≤3 mm | 21 | 11 |

[5 V copper](Second-bias.png) rose from 7069 to 7220 mm². All 14 portals now connect through the 1.5 mm erosion-width test, up from 0.10 mm worst case. Both 207-site ground layers passed at 0.30 mm and the 79-site 3V3 layer passed at 0.50 mm. The [screen](../planes.py) uses a 0.05 mm pixel, two extra pixels radial erosion and same-net via centres. This geometric clearance test omits same-net bores. At the same keyed test load and inner foil as [before](First.md), peak 5 V drops were 3.76 and 3.79 mV for the 0.20 and 0.125 mm meshes. The corresponding 3V3 values rose slightly to 3.21 and 3.27 mV. The 12 V belt results stayed at 18.37 and 18.93 mV. These DC projections carry the earlier limitations.

The acute branch count increased, several MCU and FPGA approaches still have short reversals and the long status trees deserve individual inspection. Address those before closing artwork and final review. All hardware and release holds remain.
