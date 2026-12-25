# L3 | Source docking and end pieces

**Cold-service fit study.** Every 86 mm source position uses the same body on four insulating feet. The head stands on its own feet and the cap has two skids. Fit the entire row on a continuous supporting surface. Never use a connector to carry case weight. Keep all sources, the starter, auxiliary feeds and AC loads isolated and prove discharge before changing the row.

## From head to tail

The head's J106 faces right. Each J105A plug faces left toward the head. Its J105B receptacle faces right toward the next source or the **J107 operating cap**. H02 reserves continuous through paths and a local protected branch in every module. Removing a battery leaves that position in the chain. Removing a converter opens the chain. Change the count only at the tail and recommission the physical order.

J107 has an insulated power-well envelope and reserves space for 120 Ω CAN termination, the 2.20 kΩ HEALTH code and the 3.32 kΩ DOCK code. It has no power takeoff or RUN bridge. The two detached **plain transport covers** omit all three codes. Cover A protects the first converter's upstream face while the connected source group travels with J107 fitted. Cover B protects J106 on the separate head. Each adds 12 mm at its free end. Both covers are absent from the deployed chain.

## What fits in the model

| Feature | Provisional geometry and unresolved work |
|---|---|
| Mating envelopes | A 78 mm shell and 8 mm between body shoulders give the 86 mm pitch. The 90 × 64 mm insert reserve is centered 87 mm behind the front datum and 54 mm above the floor. It replaces the larger D.01 study envelope. |
| Guidance and sealing | Two unequal B tapers enter A sleeves at 3.25 mm remaining travel. The nested shroud begins to enter at 1.5 mm. The 104 × 78 mm seat leaves 2 mm for the gasket at the four stops. Establish actual contact travel, unloaded seal thickness, force, drainage, rear boots and dry bulkhead isolation. |
| Retention | One draw latch at the front and one at the rear reserve independent lock and feedback space. Both are static representations. Provide positive pre-release detection on both isolated channels of each latch, separate seating proof and a mechanical lock until cold service is verified. |
| Wiring | Two provisional 22 mm internal entry volumes leave **30 mm** between them. A 12 mm tee leaves just 9 mm of straight lead reserve per side. The four 10 mm jacket envelopes and 11 mm signal bundle have no assigned cavity coordinates. Confirm both rear views, approved 25 mm² crimps, bending and floating travel, insulation, strain relief, tap protection and thermal limits. Increase pitch if necessary. |

The [Amphenol Floating Mate catalog](https://amphenol-industrial.com/wp-content/uploads/amphenol/floating-mate-connector-series-ic-27.pdf), pp. 6–8, leaves mounting dimensions open. Its 2.4 mm floating-space entry supplies no signed travel or tolerance. Obtain controlled drawings for C10-781650-1000 and C10-781651-1000 before deriving any cutout. Confirm contact mapping on real parts. Keep both spare signal cavities empty. The model makes no sealing, load-breaking, current or handling claim.

## Geometry check

[Approach results](dock_approach.csv) cover five interface pairs at ten axial openings from 16 mm to seated. Open CASCADE evaluated 185 candidate feature pairs after bounding-box screening. All 50 nominal poses had zero common solid volume to the reported precision. A separate 1 mm lateral shift of a single guide triggered the expected overlap. This control only checks sensitivity of the geometric test.

From the chain directory, run `PYTHONPATH=/usr/lib/freecad/lib /usr/bin/python3 -B source/approach.py`. The test flags intersections above 0.00001 mm³ per pair. Sampling assumes aligned, rigid faces, a compressed seal and parked drawbars. Actual insertion, latch articulation, wear, electrical continuity and V27–V38 qualification remain open.
