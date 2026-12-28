# Power interfaces and physical proof

[Endpoints](Endpoints.csv) is the machine handoff. Each row represents one direct wire land with physical mate, direction as seen by Power, domain, default and owner. Local and remote net names are deliberately separate. Use the [C3 field map](../Interconnect/Links.csv) for actual land and field aliases. J31700–10 carry eight measured signs and three requested tests on the additional [C3 pairs](../Interconnect/Pairs.csv). J31800–13 terminate at the shuttered test positions. Every station uses only Power and Control as the station boards. The raw sensing, boost, post logic, eFuse, isolated 12 V module, receiver networks, voltage dividers, timers and coil sinks all land on Power.

## C2 board pairs

| Power termination | Destination or role | Loss behavior and remaining test |
|---|---|---|
| J570/571, J577 | V10_AUX with PGND, separate AGND via J677 | Kelvin reference only on AGND. R529 bonds to PGND once. Prove no redirected force current when P2 or a bias return opens. |
| J572–576, J581/582 | UVLO_D, EN_REQ_IN, NFAULT_D, SYNCIN, CMD_DIG, SYNCOUT and FAST_TRIP | UVLO, EN and ISETD default low. Test remote opens, stuck highs and clamps with rails in either order. Port 573's remote label is EN_PWM. |
| J583/584, J585/586 | MR_OK, LEG_OK and isolated raw I²C | Control supplies early qualified MR_OK. Power supplies LEG_OK in the 5 V domain and both pairs of 3.9 kΩ bus pull-ups. No isolated telemetry path grants hard permission. |
| J587/588 | K502 request down at Power. A window indication down at Control on open | BANK_PRE_OK measures the voltage across K501, including when K502 is off. |
| J7801/02, J7809, J7815/16 | Protected V5 (Power SYS5) and return, protected V3V3, isolated 12 V output and return | No old X9604 feed or shared primary. U97320, U97331 and U9652 are crossings. Primary references never borrow PGND. |
| J7807/08/10, J7817/18, J7839 | U311 L_IN → PA0, U312 HV_LOCAL → PA1/COMP1, U313 P1 → PA2, U303 BAT_RAW → PC1, U310 PROT → PC3, U5923 K501 B → PC0 | The 1/32.6 pickups use 158 kΩ + 158 kΩ over 10 kΩ. PC1 is V3V3/2 + BAT_RAW/20. PC0 transfer and its limits are in [Limits](Limits.md). U303 is downstream of both K8101 and K8102. |
| J7811–14 | U97320.14 ISO_POST_OK and .13 WAKE_PROVED to Control. .12 EDGE_KEEP and .11 LOCAL_PERMIT return to raw | Valid post and primary precede a fresh wake. Hardware must observe low before the first rising edge. Held kick expires and valid rail recovery alone must never rearm. |
| J7819–22 | R401 Kelvin .2/.3 to TP8401/2, R502 Kelvin .2/.4 to TP1203/2 | Positive main current toward PROT. Positive export away from D504. PC2 reads main. The raw sum arrives via U97330. Use separate departures from U401. |
| J7830–36, J7837/38 | PERMIT as CONTACT_ARM, FRONT_REQ, PRE_REQ, MAIN_REQ, K_OUT_REQ, ALLOW_A/B, then FRONT_OK and LOCAL_PRE_OK back | All command wires default low. FRONT_OK combines PROT, U401 fault and timer status. Local precharge requires live L_IN and a valid K402 gap at the latched make. |

U97330 ADS1015 address 0x48 has AIN0 raw current, AIN1 PRE_P, AIN2 RAW_POST_PWR and AIN3 REF3. R9670 precedes the bias tap, eFuse and main poles. At 2 mΩ and 50 V/V the nominal current output is REF3/2 + 0.1 V/A. PRE_P and RAW_POST_PWR sense dividers are 136.2 kΩ over 1 kΩ. Require correct MUX age, scaling, reference, zero and sign. The separate analog V_CELL uses 49.9 kΩ over 4.99 kΩ. Challenge opposed losses, raw ADC stale state and [the deliberately independent fast path](../../verification/distributed/protection/Circuit.md).

## C3 field mating

| Power lands | Field implementation | Verify before relying on it |
|---|---|---|
| J7840/41 | After the actual fused jaw and S0.12/.22 via J101.1/.2. PORT_P and PORT_N only. | Correct polarity and both physical gaps. PORT_N is live raw negative on this side regardless of the PGND state. Only K8102 joins it to PGND. |
| J7842/43/44, J554 | From OUT_F to F501.1, then J104.1 and F1101, back via F1101.2 TEE_F, through pair B to P1 on W9601. Permanent P2 via J104.2 to J554. | The two 0314010.MXP links and SCHURTER holders are C3 field items. Both remain in series during K502 charging. Retain separation and protection from either end. Never substitute a measurement return. |
| J7861/62 | F_START.2 → D9667 on Power → R_START_P.1. Two separate 68 Ω charge arms to SW.3 and SW.6. | Floating charge island. No common negative or return path to PORT_N in CHARGE. |
| J7845/46 | SW.1 and SW.4 FIRE to R9668 and PORT_N. SW.2 and .5 are the isolated capacitor bank commons and must float at center. | Use the two actual switched poles. No spare DPDT conductors exist for logic. Prove center-off, break-before-make, gap timing, hold-up and discharge. |
| J7847/48 | Release positive to X3120.A1, independent Q9660 sink on A2 | X3120 is the release accessory. No auxiliary state contact is implied. Check 24 V regulation at the actual coil, pickup, hold and release time. |
| J7849–54 | Shared low-current ARM_FEED and five returns. One separate key cam NO to KEYED, one S0 lever SPDT NC/NO to LEVER_OFF/ON, one center cam NO to CENTER, one late FIRE cam NO to STROKE. No J7855. | Four [Omron D2F-01L-D3](https://omronfs.omron.com/en_US/ecb/products/pdf/en-d2f.pdf) solder-lug microload switch candidates. COM on each to J7849. Secure insulated lugs and separate passive actuators. No field PCB. Verify motion order under slow, fast and interrupted operation. |
| J7856–60 | REF3, PORT_N, OC_K through captive series current code, RAW_UV through 21.5 kΩ to PORT_N and RAW_OV through 2 kΩ to REF3 in the high trial | Key zero must block FIRE and S0 mechanically. Test all key codes, partial insertion, common return loss, shorts and both substitution signs against the actual source policy. |
| J7863/64 | 3.3 V limited feed and PRE_COOL through series normally closed thermal cutouts at R414, R503 and R504 | C3 must set the case limits from the actual interfaces and match dry contact current, lag and trip reset. A normally closed bimetal such as Cantherm F20A08005ACFA06E is only a packaging lead. An 80 °C switch cannot enforce the silicon pulse limit. Opening removes CONTACT_OK. Prevent reset from rearming. |

The S0 witness and selector cams are **position** sensors. At 5 V, 220 Ω R97200 feeding three simultaneous 3.3 kΩ returns gives 1.26 mA per contact. Omron gives 1 mA at 5 V as a microload reference. Check the lower rail, first closure, bounce, cable, transient and fault currents. A welded or displaced linkage can lie. STROKE must follow a genuine PG_RAW high with a sampled low STROKE. The 10 nF PG delay gives about 11.93 ms typical after the regulator threshold. A simultaneous second pole cannot promise this. Early or missing STROKE rejects the launch. S0 must then make and transfer onto PRE_P before the FIRE window closes. Require CENTER after release. No electronic retry.

R9668, R9683 and R414 are chassis RH025s. Power owns the resistor part and both numbered wire lands. C3 owns secure cooled mounting and insulated pairs. R503/R504 are board-connected TO-247 bodies requiring thermal coupling and field cutouts. Do not duplicate these five parts in the field inventory.

## What the logical proofs cannot establish

The [C3 trial](../Interconnect/README.md) uses a pair check at PC1 and PC3. It cannot individually certify K8101 and K8102. Separate service proof remains mandatory. A floating differential can look dead with the other pole welded. K401/402 require a cold blocked state, measured charge trajectory, live L_IN, residual and branch interruption. K501/502 require the two independent residuals, known direction, measured slope, current and verified transfer. The follower must prove D504 reverse and K502 open. The tests must demonstrate distinguishability for single faults and stored prebias. An equalized gap or commanded coil is insufficient.

G2R-1A-E and G9EJH-1-P-E have no mirror contacts. The current candidate does **not** return independent mechanical state for the six poles. If cold voltage and current challenges cannot distinguish a weld, add a qualified test stimulus with isolated observation of that pole, or select a contactor with verified auxiliary feedback and reopen C1/C2/C3. An external lever cam alone cannot resolve internal welding. No unassigned proof signal, undocumented board or inferred actuator closes this gap.

## C5 and C6 replay boundary

The [three historical CSVs](../../verification/fixtures/central/Power/README.md) are digest-pinned projections of 69f3b0d. Keep the old A1/B1/B2/B6 and central assembly adverse replays, and make the current assertions separately. In particular, review the following callers.

* `verification/distributed/systems/check.py` reads the former endpoint set. `electronics/distribution/Assembly/build.py` and `native.py` traverse the former population, inter-board links and field functions. Deduplicate current C1/C2/C3 against those retired branches.
* `verification/distributed/limits/check.py`, `protection/check.py` and `stability/bounds.py` need explicit decisions on historical 5 mΩ and COMP, IPK, U7803 MR and command settings. Keep the current native Guard comparison where it still applies.
* `firmware/sync/boards.py`, `verification/overvoltage/native.py` and `verification/control-removals/check.py` must preserve live timing, clamp and removal assertions. KiCad XML qualifies child-local nets by sheet. Compare pin identities and sheet routes before using the final basename. Retain independent comparisons of old behavior.
* C5 must update period, counts and the trip sequence against the two **live** native projects. For C6 use the current Netlist, Pins, Population, Endpoints and BOM together. Reconcile any consumers reading removed J552/553/589, old VTEE, unprotected supply or historical peer labels. No prior image or historical copper is compatible by implication.
