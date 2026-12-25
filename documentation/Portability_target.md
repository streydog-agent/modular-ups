# Three-source carry target • Rev D design input

The battery-free kit should occupy less storage space than a Jackery 2000. Minimize packed volume. There is no weight limit. One or several people may carry the kit. The following comparison uses the compact [Explorer 2000 v2](https://www.jackery.com/products/jackery-explorer-2000-v2-portable-power-station) as the working reference. Its published 335 × 264 × 292 mm dimensions enclose 25.82 L. Use these dimensions for storage comparison only.

## Acceptance proposal

- Pack one head, three identical converter modules, the operating cap, protective covers, all three complete clamped harnesses, required DC cables, one selected AC assembly with protection and any required carry hardware. Only batteries are excluded. Report the DC-only subtotal separately.
- For a conservative storage comparison, require the longest, middle and shortest packed dimensions below 335, 292 and 264 mm respectively after rotation, with nothing protruding. Measure the smallest enclosing rectangular box of the complete stowed kit. Include padding and cases. Record actual deployed clearances separately.
- Aim for **320 × 270 × 230 mm or less (19.87 L)** for the complete battery-free kit. This is a stretch target. Prefer smaller designs when safety and functionality are equal.
- For split carry, record the external dimensions of each protected bundle and check backpack fit individually. Keep the complete-kit storage comparison unchanged. A single backpack is optional.
- Use only cold, isolated, discharged units for repacking. Include the dock cycle and cover wear in the service record under §54. Never run inside the bag or move an energized chain.

## Baseline and design implications

The D.01 three-station deployed span is 216 + 3 × 156 + 36 + 12 = 732 mm. With modeled protrusions, 732 × 317 × 306.7 mm encloses 71.17 L, excluding AC assembly and harnesses. This is an extrapolation from the two-station geometry. Even one master converter occupies 171 × 315 × 306.7 mm including hardware before covers. The 306.7 mm middle dimension already exceeds 292 mm. Reducing handle height helps, but three modules and the head require a new packing arrangement.

| Manufacturer reference | Envelope | Box volume |
|---|---|---:|
| [NTS-2200](https://www.meanwell.com/Upload/PDF/NTS-2200/NTS-2200-SPEC.PDF) | 420 × 270 × 98 mm | 11.11 L |
| [NTS-450](https://www.meanwell.com/Upload/PDF/NTS-450/NTS-450-SPEC.PDF) | 210 × 130 × 55 mm | 1.50 L |

These inverter figures exclude external AC safety hardware and cables. Under §§23, 40 and 42, at 9 A commands with sockets off, 24/24/12 V yields 258.34 W useful and a 200 W AC profile. Three 24 V sources yield 326.01 W useful and a 300 W profile under the same bounds. The fixed 100 W allowance remains in these screens. No measured output capability is asserted.

A smaller 48 V inverter such as NTS-450-148 or -248 is a packaging reference only. An alternate assembly needs its own interface review, identity and setting proof, independent limits, output isolation, restart protection, compatibility and qualification. Retain the full-size option for the larger installation. A compact variant must never inherit its limits automatically.

Next design review should compare a shared three-bay controller with removable converters against a compact three-unit dock. Allocate actual component and cable volumes, crimp access, cooling and isolation before freezing dimensions. A common chassis would be an explicit change to Rev D modularity. Keep D.01 CAD and validation records unchanged until a new variant is justified.
