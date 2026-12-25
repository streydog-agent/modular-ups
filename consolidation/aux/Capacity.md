# Inverter capacity and resistor options

**Keep the 8.2 kΩ population for interchangeable 10.4–31.5 V sources.** Three modules cannot support 450 W AC under the existing [dispatch assumptions](../../l32/dispatch/rating.py). With the 103 W head allocation, 80% inverter efficiency and 10% reserve, 450 W needs a 739.4 W DC floor before reserve. Even three ideal 216 W branches would leave only 384.2 W AC. The 6 A RMS, 8 A crest, 240 W mean protection limits and 10 A total average battery ceiling remain in force.

### Options on the current copper

The [population sweep](Populations.csv) varies only R8223 on otherwise identical circuits. The installed circuit changes gain once, near 22 V. Each row is a separate assembly option and requires an independently enforced upper voltage profile. **Never fit a higher R8223 on an unrestricted module.** With the 180 kΩ option, connection to a 31.5 V source could command 277 W into the boost stage. The appropriate lockout, production identification and profile proof have not been qualified.

| Permitted upper voltage for study | R8223 | Nominal folded boost current | Modeled highest input power in folded range |
| ---: | ---: | ---: | ---: |
| 31.5 V | 8.2 kΩ installed | 6.018 A | 201.6 W |
| 29 V | 12 kΩ | 6.630 A | 203.9 W |
| 28 V | 15 kΩ | 6.934 A | 205.7 W |
| 26 V | 24 kΩ | 7.447 A | 204.8 W |
| 24.4 V | 180 kΩ | 8.339 A | 214.6 W |

The common lower range reaches 9.758 A including the assumed 0.8 A auxiliary draw, and 214.5 W in the modeled boost stage. All closed-form tests retain the current and power budgets in their designated voltage profiles. RMS, crest and thermal margins remain separate qualification gates.

### Projection at the inverter

[260 cases](Capacity.csv) use H = 24–24.4 V, M = 18–18.3 V, L = 12–12.2 V. The table lists full rosters at 88% net boost efficiency. The CSV also covers 80%, and one isolated source of each available class after a cold restart, preserving the unpowered through-path. These sensitivities deduct an additional 0.35 mΩ per segment and 0.4 mΩ head loss at the projected upper currents. The nominal column subtracts 0.1 A tracking allowance. The adverse column includes low analog gain, high shunt resistance and negative errors before subtracting 0.1 A. Cases use full demand to locate the capacity ceiling.

| Sources | R8223 | Nominal AC budget | Adverse AC budget |
| --- | ---: | ---: | ---: |
| HHH | 8.2 kΩ | 181 W | 168 W |
| HHHML | 8.2 kΩ | 347 W | 328 W |
| HHHHHH | 8.2 kΩ | 457 W | 432 W |
| HHHHHHH | 8.2 kΩ | 547 W | 518 W |
| HHH | 180 kΩ | 293 W | 277 W |
| HHHML | 180 kΩ | 453 W | 430 W |
| HHHHH | 180 kΩ | 544 W | 517 W |

The unchanged universal population clears the adverse 450 W arithmetic with seven H sources. For restricted sources, five H units clear it with the 180 kΩ option. HHHML at that value misses the target in the adverse case. The [existing dispatch steps](../../l32/dispatch/screening.py) omit 450 W and limit a 450 W installation to 300 W or less even when this projection is higher. Adding a 450 W step would require separate controller, protection and transient qualification. This study changes neither the machine design nor the dispatcher. **Authorized output remains zero.**
