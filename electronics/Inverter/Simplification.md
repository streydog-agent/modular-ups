# Why the load end fits on one sheet

The former C4 project had 910 fitted references, nine omitted parts and 177 lands. The current [schematic](Inverter.kicad_sch) has 14 fitted references, including the appliance, harness groups and field protection, plus two retained return lands. A reference can represent several physical crimp contacts. Only U9122, R2205, R2206, R2207 and R9115 require electronic assembly. Earlier revisions live in Git.

| Function | Implementation | Consequence |
|---|---|---|
| 48 V input | F2101 inline in P1. P2 runs straight through. | The appliance input charges with the chain. Its actual charge and inrush now determine the precharge test. |
| Storage | No added bulk or its sensors, discharge, cooling and monitoring hardware | No hold-up guarantee. Test ripple, source loss and load rejection against actual station limits. |
| Start and stop | Maintained S3/S4 command to U9122 across J402 | The master owns the decision. C4 has no processor, local supply, CAN node, heartbeat receiver, lamp or voltage measurement. |
| Seat, lock and stop | One passive S7/S8 series loop with one 2.20 kΩ end resistor | An open inhibits the request. A shunted contact can mask a single fault. No indication of which contact opened. |
| Network end | R2205 terminates CAN, R2206 terminates the phase clock, R2207 returns the reference test. J9191 and J9192 remain independent. | CAN authorization stays at battery stations. The inverter does not transmit measurements or acknowledge a grant. |
| AC output | Both factory sockets and GFCI controls remain accessible. One fixed FG-to-bed bond. | The installer must provide branch protection. Verify the earth path, shared output and absence of voltage independently. |

The [29 December change](README.md#schematic-freeze) removes four external references and all downstream kit wiring. This eliminates the cord loss and extra terminations. It leaves a real installation hazard if a load overloads the output without earth leakage. The inverter short test gives no clearing waveform, a DC fuse cannot establish AC branch protection and an uncoordinated breaker cannot guarantee fault clearing. Preserve the [installation hold](../../docs/User-Manual.md#before-installation) until protection, manufacturer acceptance and the actual fault response are documented for both sockets.

Changing the pin functions makes this harness incompatible with the previous dual-command and dual-loop assembly. Preserve the cavity geometry from B7, use [C3 assignments](../Interconnect/Seats.csv) for the new contacts, and prevent mixing versions. A station belongs between the keyed cap and this endpoint. Keep one termination at each end of each line when adding stations. Recheck cable drop, termination, contact reliability and startup for each chain length.
