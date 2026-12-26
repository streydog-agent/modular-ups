# C502 in compact and expanded chains

[Power PCB](power/README.md) · [Variant quantities](review/Reservoir.csv) · [Reachable bank calculations](review/Banks.csv) · [Ripple, load rejection and stability](limits/reservoir/README.md) · [Release checklist](Release.md)

## Population and cost

Use **one KEMET APL90A821LH080** at C502 in every populated source. C503 is retired. Keep C504–C509 at 2.2 µF each and C524 at 10 nF. The [part list](review/Reservoir.csv) comes from the routed Power design and includes only the capacitors across HV_LOCAL and PGND. A three-source kit needs three APL90s. An expanded example with 14 sources needs 14. The instrument-only configuration has none. The independent head bank, optional expansion bank and battery-side input capacitors retain their separate functions.

At the comparison prices, [C502](https://www.mouser.com/en/ProductDetail/KEMET/APL90A821LH080?qs=bDnubaabCY8jnjsp51zCOw%3D%3D) costs $12.09 per source versus $6.68 for two UHW2A471MHD parts at $3.34 each. The three-source difference is **+$16.23** for capacitors alone. Requote before purchase and include forming, insulation, restraints, assembly, shipping and taxes.

The polymer trades 120 µF of nominal capacitance and 20 V of nameplate voltage for a higher ripple rating and a single current path through the bulk component. Measure current division with the ceramic network. The [manufacturer data](https://content.kemet.com/datasheets/KEM_A4121_APL90.pdf) apply to the component. The 52.5 V system limit, protection thresholds and converter limits need their own evidence.

## Precharge and service

[system.py](system.py) repeats the [earlier precharge study](../engineering/DC.md) for zero through sixteen connected reservoirs per bank, including isolated sources. At +20%, C502 contributes 984 µF. With a further +15% sensitivity it reaches 1,131.6 µF. The bypass allowance rounds 15.852 µF up to 16 µF, giving 1.0000 mF and 1.1476 mF per source. The latter exceeds the old 1.144 mF allowance. Use the low capacitance corner separately for load rejection.

| Reachable bank and sources | Initial upper bound | With positive drift | Precharge at 1 mA, initial / drift |
| --- | ---: | ---: | ---: |
| Compact 50 mF + 3 | 53.0000 mF | 53.4428 mF | 7.580 / 7.642 s |
| Expanded 160 mF + 14 | 174.0000 mF | 176.0664 mF | 24.656 / 24.947 s |
| Expanded 160 mF + 16 | 176.0000 mF | 178.3616 mF | 24.938 / 25.271 s |
| Unscreened 163.2 mF + 16 | 179.2000 mF | **181.5616 mF** | 25.389 / 25.723 s |

The last row assumes 20 × 6,800 µF at +20%. With positive drift on the local parts it exceeds the 180 mF study range. Revisit the actual reachable capacitance including auxiliary loads, cabling and inverter input. Verify the head and expansion bank upper bounds before applying the timing results.

For the 32 V cold precharge proxy, use R = 22.22 Ω and constant total leakage I in amperes. Time in seconds is `RC ln[(32 − IR)/(0.07801 − IR)] + 0.100` with C in farads. A nonpositive denominator means the target cannot be reached. The last 100 ms is dwell. The CSV compares total time with 32 s. Energy uses a separate 50 V condition. This upper-bound capacitance study and the 32 mF minimum head used for source loss address different risks.

**Leakage is unresolved.** The 1 mA allocation covers all loads combined. KEMET specifies less than 656 µA per C502 at 80 V after five minutes at 20 °C. That cannot establish leakage during the first seconds at 32 V. Account for sensing dividers, the head, all connected sources, charge history and temperature. Measure before authorizing precharge. Check each possible isolation state for discharge to 0.5 V and rebound, including a stuck switch or loss of bias. For example, 10.1 kΩ and 1.1476 mF give about 54 s from 52.5 V without replenishment.

Run `python3 -B consolidation/system.py --check` after refreshing the routed [component index](review/Index.csv). Omit `--check` to regenerate both system tables. The original L3.2 functional hierarchies and earlier design studies preserve their historical component populations.
