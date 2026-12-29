# M1 · Signed current at the installed pads

> Historical 5 mΩ review. The [distributed Power board](../../physical/Power/README.md) uses 1 mΩ R591 and R592. The check also follows those eight pads independently to U501. There is no distributed R501 pickup.

**Preserve Q01 on Power. Reject the old Control force pickup.** The station uses one physical Kelvin convention throughout. Positive boost current flows from pad 1 to 4. Its voltage is V(2) − V(3). The M1 review changes only the R501 pickup wiring, preserving all three shunt footprints and both LM5170 channels. HOLD, 0 units, 0 J. No assembly, measurement, wiring, test or service authority.

![Comparison of rejected swap and required Q01 pad assignments](Polarity.svg)

## Check the sign at the receiver

TI [LM5170-Q1 SNVSAQ6D](https://www.ti.com/lit/ds/symlink/lm5170-q1.pdf) pp. 3, 5 and §8.3.5.2 put CSA on the **inductor** side and CSB on the **LV port**. See [reviewed digest](../outer-loop/Sources.csv). U501.44 is low on AGND, commanding boost from LV to HV. Therefore the voltage is positive from CSB to CSA for a positive boost current. Reading A minus B or swapping sense pads to give A positive in boost would reverse the feedback. An experimental swapped layout passed DRC and schematic parity while misreporting this sign. That change is rejected. Keep the inductor-side A path to CSA even though the independent peak detector uses B as its positive input.

| Shunt and force path | High sense at LV | Low sense toward inductor | Actual signed pickup in boost |
|---|---|---|---|
| R591 L_IN → L1_IN | .2 B1_K → R572 → CSB_PROT → U501.35 | .3 A1_K → R571 → CSA_PROT → U501.36 | X99210.2 minus .1, before C521 filter |
| R592 L_IN → L2_IN | .2 B2_K → R672 → CSB2_PROT → U501.2 | .3 A2_K → R671 → CSA2_PROT → U501.1 | X99220.2 minus .1, before C621 filter |
| R501 LV_FAST → L_IN | .2 CSB1 → R8210 → TRIP_P → U8210.8 | .3 CSA1 → R8211 → TRIP_N → U8210.1 | J566.1 minus J567.1 |

## Evidence and numbering

Bourns [CSS4J-4026, revision 01/26](https://www.bourns.com/docs/product-datasheets/css4j-4026.pdf) page 2 shows the copper and sense exits on each side, a nominal 10.60 mm land span, 5.50 mm force gap, 7.30 mm total height, 5.60 mm high force pads and 0.80 mm gap to 0.90 mm high sense pads. The folded strip separates the two copper sides. The sense extensions and the probe drawing identify which pair belongs together. The I2 and I1 current labels do not define PCB pin numbers. Use the [reviewed digest, row R](../magnetics/Sources.csv). Require supplier confirmation of the 5 mΩ variant, actual copper exits, recommended probe and paste details, including the 0.90 mm sense trace exits and their geometry at the solder lands.

[Pads](Pads.csv) reads actual copper coordinates in both source and generated PCBs. Coordinates u,v follow the board report origin in [Pins](../../electronics/Pins.csv). On the top face, rotate the footprint only after assigning these local coordinates.

| Function for 1 → 4 | Q01 pad | Local x,y in mm | Size in mm |
|---|---|---|---|
| High force | 1 | −4.025, +0.85 | 2.55 × 5.6 |
| High sense | 2 | −4.025, −3.2 | 2.55 × 0.9 |
| Low force | 4 | +4.025, +0.85 | 2.55 × 5.6 |
| Low sense | 3 | +4.025, −3.2 | 2.55 × 0.9 |

The 4.05 mm separation from pin 1 identifies the high-side sense pad. The opposite corner is 9.01 mm away. For positive current, the station requires V(2) − V(3) positive. [Sign](Sign.csv) includes both signs at nominal ±1 A as arithmetic tests. A release gate must check both physical sides and both signs end to end against an independent reference with uncertainty. Confirm phase polarity before and after filtering, aggregate at both board ends, and signed trip action. An inverting amplifier, shorted sense pair, wrong rotation, alternate land or swapped witness harness must fail. The trial does not authorize injecting a current. The existing unipolar U8210 only checks the positive crossing. Its own saturated output cannot establish negative polarity.

## Library authority and position changes

For #20 the 5 mΩ station source of truth is [Power WireHands](../../electronics/Power/WireHands.pretty/CSS4J_4026_K_Q01.kicad_mod). The [Control copy](../../electronics/Control/WireHands.pretty/CSS4J_4026_K_Q01.kicad_mod) must match byte for byte. The generator checks the two digests. Reject a reversed mirror in either project. Keep the same Q01 numbering in purchasing, field orientation, inspection and service records.

* **R591 and R592** keep their 180° and 0° orientations and all original sense copper. Keep R671 at 52.58, 8.05 and R672 at 49.70, 8.05 mm. The two 0603 seats must retain their identities. There is no change to the #55 or #65 rectangles.
* **R501** keeps its −90° seat. [M1](../../electronics/distribution/Assembly/shunts.py) moves R8210.1 and R8211.1 from force copper to CSB1 and CSA1 respectively. The uncorrected amplifier was positive in boost but admitted force-land and copper errors. The rear approaches and their two 0.6 mm vias become sense routes. Leave the twenty 0.8 mm force vias intact. R8210 and R8211, C8211, U8210, J566 positive and J567 negative retain their positions. Verify the unbalanced routes, split to J580/J579, return fields, force heating, mutual inductance and installed phase compensation separately.
* **R2501** is the unrouted CarrierFeed 2 mΩ head part. Use only [CSS4J_4026_2m_Head_M1](../../electronics/distribution/SharedStation/Metrology.pretty/CSS4J_4026_2m_Head_M1.kicad_mod). It pairs **1/2** RUN_SW and AUX_KP with **3/4** RUN_DS and AUX_KN. Positive flow is 1 → 3 and sensed voltage V(2) − V(4). This is a different pin convention, resistance, body height and rating. The station file would put force current on a 0.90 mm sense pad at 3. This land has no layout credit.

## Replay and open

Run `python3 -B verification/metrology/lands.py --check` from a full checkout. It compares the retired board files to `d6ce2fb`, replays the M1 R501 Kelvin changes in a temporary directory, and checks the present Power board separately. The two old boards in `electronics/` are fixtures. For the original complete M1 review project, run the following only at [d6ce2fb](https://github.com/streydog-agent/modular-ups/tree/d6ce2fb3622350455bbe7709ee9eb83b5bb525a4) with KiCad 9.

```sh
python3 -B verification/metrology/lands.py --check
review="$(mktemp -d)/M1"
python3 -B electronics/distribution/Assembly/build.py --check --cad "$review"
printf '%s\n' "$review/Control/Control.kicad_pro" "$review/Power/Power.kicad_pro"
```

Open each printed project in KiCad 9. Inspect its local schematic and PCB, exported nets.xml, erc.txt and drc.txt. [lands.py](lands.py) checks the original and generated land, rotations, force and Kelvin numbering and independent head assignment. The CAD replay checks the actual amplifier chains, board parity and all-severity ERC and DRC. After intentional changes, regenerate the two tables and drawing with `python3 -B verification/metrology/lands.py --write` and the [Assembly hashes](../../electronics/distribution/Assembly/Sources.csv) with `python3 -B electronics/distribution/Assembly/build.py --write`. A clean comparison covers the review copies only. The independent peak circuit and all other new station functions still require layout and physical qualification.
