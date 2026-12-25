# L3.1 KiCad space study • A10 / L06

**Hold all board transfer and fabrication.** Open the [single-page plot](L31_space_study.pdf) or [editable drawing in KiCad 9 PCB Editor](L31_space_study.kicad_pcb). This standalone document contains 411 user-layer graphic primitives across eight named groups. All marks are on User.Drawings, User.Comments, User.Eco1 and User.Eco2. It contains no board outline, footprints, pads, tracks, vias, copper artwork or fill zones. The three [schematic variants](../electrical/README.md) remain excluded from board transfer.

## Quantitative screen

The [allocation table](allocation.csv) enumerates 203 logical references in the metrology, power and independent continuity studies. The 152 proposed rectangles clear each other and their corresponding 3D FreeCAD reservations at nominal geometry. Six use supplier dimensions. The remaining 146 are trial envelopes, including compound functions. Another 51 references remain unallocated. These counts describe the selected sheets for one source.

| Region | Trial allocations | Area occupied | Minimum planar gap | Remaining decision |
|---|---:|---:|---:|---|
| M02P and M02N | 43 of 43 each | 29.2% each | 0.55 mm | Select the isolated timer barrier, off-state clamps, optical proof and bypass parts. Protect the 4 mm study corridor on all layers. |
| M03 | 54 of 54 | 45.6% | 0.70 mm | Map the shunt return, instrument contacts, matched networks, single NT301 star, protected rail inputs and low-leakage parts. |
| M05 + M11 | 12 of 53 | 74.5% | 0.60 mm | Only 468.6 mm² remains in this 68 × 27 mm projection, averaging 11.43 mm² per missing reference before routing or fastening. Check a second level in the 81.4 mm bay, thermal isolation and gate loop inductance. |
| M10 | 0 of 10 | — | — | Independent proof and key circuitry require a separate reserved region or revised card layout. |

[Spacing sensitivity](sensitivity.csv) counts pairs where neither axis supplies the indicated separation. Rectangles can grow 0.25 mm at each edge without intersecting another placed rectangle. At 0.30 mm, 39 pairs on each island conflict. This sweep covers package-to-package gaps only. It cannot establish creepage, clearance to the carrier, a routing channel or an assembly tolerance.

## Physical evidence

The [FreeCAD stack extraction](stack.csv) confirms three 32 × 62 mm cards, each 1.20 mm thick and 7.50 mm apart. All reserve 1.50 mm on the low-Y side. M02P and M02N reserve 3.80 mm on the high-Y side. M03 retains 3.50 mm. Projected package rectangles are on the high-Y side. Across each repeated pair, 7.50 − 1.20 − 3.80 − 1.50 leaves **1.00 mm nominal air**.

The original 3.50 mm high-Y proposal failed the 3.55 mm maximum DFM height by 0.05 mm. The revised 3.80 mm FreeCAD allocation leaves 0.25 mm above that maximum. Solder, bow, tilt, coating, vibration and assembly clearance still need signed allowances. The study uses the larger of maximum package span and the example pad extent on each relevant axis. Dimensions below are in mm.

| Refs | Manufacturer drawing | Width × length × maximum height | Span derivation |
|---|---|---|---|
| U201, U901 | [TI SLLSFK1C](https://www.ti.com/lit/ds/symlink/isow7741.pdf) DFM0020A | 11.80 × 12.93 × 3.55 | 9.70 pad center span + 2.10 pad length |
| U203, U903 | [TI SBAS501D](https://www.ti.com/lit/ds/symlink/ads1220.pdf) PW0016A | 7.30 × 5.10 × 1.20 | 5.80 + 1.50 |
| U307 | [TI SBOSA30D](https://www.ti.com/lit/ds/symlink/ina241a.pdf) D0008A | 6.95 × 5.00 × 1.75 | 5.40 + 1.55 |
| U501 | [TI SNVSAQ6D](https://www.ti.com/lit/ds/symlink/lm5170-q1.pdf) PHP0048C | 10.10 × 10.10 × 1.20 | 8.50 + 1.60 |

The isolator study leaves 0.60 mm between the package rectangle and adjacent C203 / C206 envelopes, repeated on the negative card. Verify lead orientation and actual pad-to-pad paths against the 1 mm bypass requirement. The 4 mm corridor remains an assumption until the insulation classification, slot, thermal and layer stack reviews. The 25 mV command budget at 4 A/V must cover every contributor to the ±0.10 A error. It cannot be assigned wholly to return-path drop.

## Reproduce

Run from this directory on Linux with the KiCad 9 Python bindings and FreeCAD 1.0 libraries. The first command reconstructs the drawing, reloads the native file, checks drawing-only content and exports the PDF. The second reads the generated rectangle schedule and creates virtual solids against the actual [FreeCAD source module](../mechanical/source/dock.py), including both filleted and flat boundaries. No CAD files are modified by the second command.

```bash
/usr/bin/python3 -B build.py
PYTHONPATH=/usr/lib/freecad/lib /usr/bin/python3 -B check_stack.py
```

A passing result certifies only the numerical checks above. A complete layout still requires confirmed purchased parts, actual interconnects and an independent PCB release.
