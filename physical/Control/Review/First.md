# First connected route · Control

Local self-review for [#118](https://github.com/streydog-agent/modular-ups/issues/118), 2026-12-29 UTC. Inhibits preserved. No build, programming or bench permission.

The generator at `6c635485cddcb2898b7490073f7a6e8823c5377f` positioned 455 schematic references and four board-only holes. An early capacity run exposed a detached U781.3 enable via when a signal cut through the supply pour. The fix runs that enable directly to the supply pin on F.Cu. Test all open items after refilling to catch such a failure even if geometric clearance passes.

The first fully connected copper passed KiCad 9.0.2 DRC at 05:47:50 UTC. The replay with all STEP attachments passed [again](First.drc.json) with `--all-track-errors --severity-all --schematic-parity` using all 17 fresh schematic sheets. The solver used 34 negotiation rounds and one polish sweep. The replay and the rebuilt project were byte-identical. The board SHA-256 was `82234cd995aa060561395d8adfde4c7e20e56e91f6f91c90d9b3d8e1e91c2dcd`.

* [Front](First-front.png) and [back](First-back.png) had 8,407.29 mm of tracks across all three signal layers. [Geometry review](../audit.py) found 1,412 exposed bends, two square bends at the shunt output taps, 21 acute branch angles, 46 interior legs shorter than 0.4 mm and 21 short sequences of alternating turns. Of 694 vias, 374 served signals outside the principal rails. The narrowest annulus-to-mask opening gap was 0.192748 mm.
* The [mixed supply layer](First-bias.png) retained 7,069 mm² of connected 5 V fill. The 5 V feed to U781 still had a clear path after 0.4 mm radial erosion plus the raster allowance. The small R2607 load was reached only in the 0.10 mm width bin. At the same time the trial [sheet model](../planes.py) gave small voltage changes at the 5 V loads. Geometry and distributed resistance answer different questions.
* With 17.5 µm inner foil at a uniform assumed 85 °C, 0.20 and 0.125 mm meshes gave maximum drops of 4.28 and 4.26 mV on 5 V, 3.18 and 3.22 mV on 3V3 and 18.37 and 18.93 mV on the 12 V belt. The [keyed stress case](../../../electronics/Control/Supply.csv) is a trial assignment. Connector, pin, via, regulator, track and ground drops, local heating, coupling and dynamic loads require separate checks.

Priority for refinement is a wider 5 V distribution path, fewer signal transitions, straighter clock returns and removal of the short reversals. This checkpoint precedes printed legends and assembly views.
