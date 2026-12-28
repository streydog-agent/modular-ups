# Historical Control projections

These byte-identical inputs are projected from [69f3b0d](https://github.com/streydog-agent/modular-ups/commit/69f3b0ddb7f5568400ce386c3dcca020d89069a0) immediately before C1/C2 changed the station. Compare using `git show 69f3b0d:electronics/Control/Endpoints.csv | sha256sum` and the analogous three paths. The C2 checker verifies the digests offline. No archived schematic or alternate drawing is required.

| File | Historical use | SHA-256 |
|---|---|---|
| Endpoints.csv | Original A1 C2–C86 line numbers, former harness reconstruction and central mating checks | e4360174eb6239b602c0784207085e30212a3bafa49daf365d11c43fae19f6c2 |
| MCU.csv | Pin assumptions of earlier MCU and carrier fixtures, including the former VPOST and PB8 assumptions | 6d4268919c1e16ee23cb88d32fc7ac9d301691eacc1b3445b04ecdba3cada32b |
| Netlist.csv | Earlier cold-tap, signed measurement and shared timing paths | 43040cd2df89f098944a90207ce3d956159c70440459d3d3f0b15489ecb0c733 |
| BOM.csv | Central assembly and historical fitted comparison | 349c81cc0865885c292765d8d801662955e4b7fa4c50e1468b453c7572d627eb |

Use only for identified historical tests. All active checks require the live [Control hierarchy and outputs](../../../../electronics/Control/README.md). The old board, harness, analog claims and image remain ineligible.
