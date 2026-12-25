# L3 | Packing limits and source expansion

**The inverter can change without adding sources. The available source power still limits the AC setting.** Under the Rev D examples, two 24 V sources and one 12 V source screen at 200 W AC. Three 24 V sources screen at 300 W AC. Fitting the larger inverter leaves both numbers unchanged. All output settings remain disabled pending qualification.

## Storage and deployed footprint

The **314 × 282 × 224 mm** small kit encloses **19.835 L**, including its case, three complete clamp harnesses, transport covers and one 450 W module. Batteries stay outside. This is 1.125 L larger than C3 and 23.19% smaller by volume than a [Jackery Explorer 2000 v2](https://www.jackery.com/products/jackery-explorer-2000-v2-portable-power-station). Its sorted edges are 21, 10 and 40 mm shorter. It exceeds the original 270 mm stretch depth by 12 mm. Just 2 mm extra height takes this case over 20 L.

- The three latched sources, operating cap and plain A cover occupy **296 × 174 × 112 mm**. The rotated head with its B cover occupies **284 × 92 × 112 mm**. These two boxes plus the 300 × 115 × 93 mm harness allocation total **11.903 L** before case and padding. Removing the inverter leaves the same exterior case.
- The **300 × 133 × 91 mm** small module docks directly to the head. The **520 × 200 × 109 mm** upgrade needs a separate protective case. Carry one selected inverter only. No 450 W unit accompanies the upgrade, and no compact carry volume is claimed for that combination.
- The nominal DC span is **106 + 86N mm**, including the head and coded cap. Add 300 or 520 mm at the left. With three sources the installed spans are 664 or 884 mm. With sixteen they are 1,782 or 2,002 mm. Allow additional room for ventilation, battery leads and service. Expand only at the tail with the entire system isolated and discharged.

## Which settings fit the budget?

The table uses the §40 example loaded intervals and **both 12 V sockets locked out**. H means 24.0–24.4 V and L means 12.0–12.2 V. Stations are listed from the head. Each example uses 0.35 mΩ per paired segment and 0.40 mΩ for the head. Values represent calculated steady endpoints.

| Sources | Useful ceiling | Small AC profile | Upgrade AC profile | Upgrade after worst single omission |
|---|---:|---:|---:|---:|
| 2 H + 1 L | 258 W | 200 W | 200 W | 100 W |
| 3 H | 326 W | 300 W | 300 W | 100 W |
| 4 H | 461 W | 300 W | 300 W | 300 W |
| 6 H | 732 W | 300 W | 600 W | 300 W |
| 12 H | 1,500 W | 300 W | 1,500 W | 1,380 W |
| 13 H | 1,500 W | 300 W | 1,500 W | 1,500 W |
| 12 H + 2 L | 1,500 W | 300 W | 1,500 W | 1,500 W |
| 16 H | 1,500 W | 300 W | 1,500 W | 1,380 W |

**450 W requires a new limiter setting.** Rev D §42 steps from 300 to 600 W. The existing list therefore caps a 450 W module at 300 W. A separately qualified 450 W step would first fit four H sources, or five with any one omitted. Even three ideal sources at 5 A each and 46 V give only 416.8 W useful after §23 allowances.

**1,500 W requires at least 2,194.45 W of bounded bus capacity.** The fourteen-source example occupies 1,830 mm with the upgrade. It starts with 2,443.58 W and retains 2,255.62 W after losing one H source. At 0.50 mΩ per segment its initial rise increases from 180 to 246 mV. Limiting rise to 200 mV reduces the uniform command to 7.300 A and useful ceiling to 1,343 W, yielding a 1,260 W profile. Longer paths can lower the available setting. With sixteen H stations, losing the first source leaves only 1,489 W useful under this allocation method. A physical segment still conducts when its battery is absent.

## Hardware constraints

1. **The Rev D accessory converter cannot fit.** The [Victron Orion-Tr 48/12-30 datasheet](https://www.victronenergy.com/upload/documents/Datasheet-Orion-Tr-DC-DC-converters-isolated-100-250-400W-EN-.pdf) lists 131 × 187 × 86 mm for the 12 V output model. Its shortest edge exceeds the head width of 80 mm. The whole head encloses 2.545 L and the S03 bay only 0.165 L. Require a qualified compact isolated replacement or an external accessory unit with a revised storage budget.
2. **Head storage and wiring are unverified.** Just 0.292 L is reserved for the 120–180 mF bank and metering. Check real capacitor size, ripple heating, fuses, dump, brake, discharge, isolated auxiliary supply and interruption paths. Each 86 mm source pitch leaves about 30 mm between provisional rear connector allocations. Confirm actual crimp, bend, seal and floating travel with supplier drawings.
3. **Measure the harnesses and the inverter interface.** The roughly 495 mm leads use an assumed 6.5 mm jacket with a local bend radius near 26 mm. Verify the complete fuse, taps, insulation and reach. The dedicated left dock carries protected DC and isolated controls. Verify inrush, restart, dual AC interruption, independent W and VA limits and airflow for each inverter. No mains enters the source chain. See [inverter integration](AC.md) for the NTS-450-148 and NTS-1700-148 reference designs.

## Reproduce the screen

Run `python3 source/budget.py` from the L3 directory. The [geometry](budget_fit.csv), [1–16 spans](budget_span.csv) and [123 power scenarios](budget_power.csv) use Python's standard library. The order column lists units from the head, with a dash for an empty station. The worst omission assumes an isolated battery port after full decay. The proposed 450 W columns are hypothetical.

The model caps uniform commands at 9 A in 1 mA steps, allows ±0.10 A error and 0.8 A other draws, and checks the 225 W branch, 64 A aggregate, 2,944 W and 200 mV constraints. Lower efficiency is 88% including path loss, upper efficiency 100%. Reserve is the greater of 45 W and 10% of lower capacity. Subtract 100 W fixed overhead, apply 80% output efficiency and cap at 1,500 W before selecting a supported profile. The solver uses equal commands throughout the active roster. Other distributions could yield different results. Operating temperature, dynamic steps, source transfer and uninterrupted service all require evidence.
