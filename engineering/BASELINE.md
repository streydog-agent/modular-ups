# Requirements and rating evidence

The current [Control C study](../consolidation/limits/) replaces the fixed input, output and wattage ceilings. Treat 240 W as a performance goal. The population examples below and their fixed values document the earlier comparison. None approves operation. See the [original brief](../references/Battery_Module_Design_RevD.md).

| Request | Working disposition | Condition for release |
|---|---|---|
| D01 | Preserve the 80 mm head, independent 86 mm stations and coded 26 mm end cap. Transport three stations joined. | Support the housings independently and test pitch, wear and terminal motion. |
| D02 | Preserve the four power and twelve signal roles plus separate clock sidecars. Treat the 90 × 64 insert and 30 mm back space as reservations. | Supplier mating and termination drawings and an inert wired seam must pass. Increase pitch if required. |
| D03 | Limit this study to the dry-site 120 V variant. Defer 240 V. | Separate inverter approvals including restart, isolation, bonding and derating. |
| D04 | Use the independently supported adjacent inverter dock. | Confirm guarding, ventilation, exit clearance, support and shutter operation before removing a remote-feed option. |
| D05 | Omit accessory delivery and the field starter. Require separate retained S05 safety power. | Revisit by scope change only. An approved external startup and monitored transfer path are still needed. |
| D06 | Reserve a guarded combined plug. Keep pole measurements independent. | Prove terminal, flex, strain, wrong-mate and isolation behavior. |
| D07 | Cold service only. No battery exchange or docking under power. | Fault injection must still include battery loss, loss of auxiliary supply, welded contacts and trapped charge. No ingress or transport claim. |
| D08 | Keep 0, 100, 200, 300, 600, 900, 1200, 1260, 1380 and 1500 W. | No 450 W setting. Require independent limiter readback and reserve at the actual load power factor. |
| D09 | Keep the system schematics excluded from automatic transfer. Use separately captured engineering cards. | Review every substitution, omitted circuit, connector, DNP and isolation domain before product layout. |
| D10 | Apply the case limit to the compact kit, including leads and clamps. | Transport the large inverter and added bank separately. |
| D11 | Use measured maximum loaded volume and all three gauge dimensions. | Demonstrate backpack fit separately. No mass acceptance criterion. |

## Populations

| Population | Hardware under study | Example at 88% net source delivery | Authorized |
|---|---|---|---|
| Battery | 6 cans, 40.8 mF nominal, NTS-450-148, 3 stations | 24/18/12 V → 200 W, 24/24/24 V → 300 W | 0 W |
| Upgrade | 20 cans total, 136 mF nominal, NTS-1700-148, 14-station example | Twelve 24 V and two 12 V sources → 1500 W in the original 0.35 mΩ study | 0 W |
| Instrument | No bank or inverter. Converter and enable links absent. | Readback only on isolated stimuli after review | 0 W |
| Engineering cards | Local wire lands or test pads at circuit boundaries | No complete converter, safety supply, firmware or system assembly | 0 W |

Ratings above identify the inverter models. Settings come from [cold dispatch](../l32/dispatch/Dispatch.csv). Reserve 103 W for the head and max(45 W, 10% of delivered DC). Convert the remainder at 80%. Three ideal 240 W branches would still yield 436 W. Require head ≤64 A and ≤2944 W, rise including error ≤200 mV, every tap 46–50 V and mean 47.90 ±0.12 V. No per-station limit overrides the trunk, breaker, fuse, thermal or inverter envelope.

## Battery admission

Propose a sliding **100 ms mean** measured on the battery side of all takeoffs, summed over both auxiliary and converter paths, plus independent 1 ms supervisory estimates and continuous hardware protection. This is a new test definition pending pack review. Include startup and shutdown. Never subtract backward current as credit. No commanded overload or new peak allowance. The prior 8 A crest assumption concerned the output only. Determine pulse limits from the actual parts and clearing time. Actual pack ripple, BMS peak tolerance and fault clearing require separate qualification.

Apply the [per-battery calculation](controls/README.md#battery-draw-per-module) to every command. The lower of characterized pack and system capability governs total post current. Subtract bounded auxiliary and tracking currents once to obtain a boost request. Require verified limits across the full voltage and temperature interval.

[Budget.csv](analysis/Budget.csv) preserves the earlier sensitivity study at 10.4, 12, 18, 24 and 31.5 V plus crossover points. It assumed a 9 A command cap, 0.8 A auxiliaries, ±0.1 A tracking and 216 W through 24.4 V or 208 W above. Its upper loaded voltage is 1/60 higher than the lower voltage, capped at 31.5 V. These values apply only to that study. Use unity as the upper conversion bound and the indicated net efficiency as a lower sensitivity, without deducting path loss a second time. Never combine the high efficiency and high temperature tests as a guaranteed profile.

The 25 mΩ and 85 mΩ paths illustrate sag and return to open circuit. The latter uses an illustrative 8 A hot cap. Measure actual pack DC resistance, polarization and cable loss across state of charge and temperature. Verify loaded minimum, cold-start window, no-load recovery and BMS reconnect voltage independently. In particular, 10.4 V is a running boundary and 31.5 V has no upward window left. A source recovered above the permitted window is ineligible. Low-voltage derating is automatic. At 88% the lower projections are only 81.45 W at 10.4 V and 93.98 W at 12 V.

No eligible pack IDs exist. Each proposed pack needs serial, chemistry, wiring topology, grounding and bond survey, isolation assumptions, BMS continuous, ripple, pulse and interruption limits, worst prospective fault including charger paths, permitted leads, fusing, contact heating, measured auxiliary demand and calibration version. Exclude unknown, shared-ground, series-linked, regenerative, charging or independently grounded sources until a separate analysis establishes all return paths. The main conversion path is nonisolated. Do not infer independence from isolated clamp sensing. A missing value denies admission.
