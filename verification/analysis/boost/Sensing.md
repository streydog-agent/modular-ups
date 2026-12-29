# Which current checks survive the Power draft? · #44

**HOLD.** Compared the local `design/power-simplification` Power drawing with Control and the [B1/M1 station](../../../electronics/distribution/Assembly/README.md) at `537e14d`. Direct LO drive loses both the external veto and its independent restart controls. No equivalent arrest or reverse-current proof follows from dropping the three wires.

## Endpoint check for #92, #96 and #98

| [Old link](../../../electronics/interfaces/Bindings.csv) | B1/M1 intent | Simplified Power and outstanding Control work |
|---|---|---|
| B0011 J566 → J580 | R501.2 positive, R98050 on Control → SUM_PF → R98051 on Power | No J580. Leave J566 unwired. Keep **R501.2 → R8210.1 → TRIP_P → U8210.8** locally. |
| B0010 J567 → J579 | R501.3 negative, R98054 on Control → SUM_NF → R98055 on Power | No J579. Leave J567 unwired. Keep **R501.3 → R8211.1 → TRIP_N → U8210.1** locally. |
| B0009 J678 ↔ J578 | U501.37 IOUT1 to Control R8224 and TP8201 only | No J578. U501.37 retains R527/C515 and now feeds TP8201 through 100 kΩ R8224 locally. U501.38 retains R627/C615 and TP638. Check loading. Leave J678 unwired and retire the old Control probe pair to avoid duplication. |

**Control discrepancy.** The original schematic takes R8210.1 from LV_FAST at R501.1 and R8211.1 from L_IN at R501.4. This includes force-path error. The generated [Q01 correction](../../../electronics/distribution/Assembly/shunts.py) takes .2 and .3 respectively. Both versions still hard-wire J566/J567 to those sense pads without the proposed source guards. Retire these departures, J678 and all three harness entries together under #96. Unwired pads remain connected locally. Do not swap the sense pair. [Pad geometry](../../metrology/Polarity.md) places .2 beside .1 and .3 beside .4 for positive 1→4 flow. Reversing gives −5 mV at +1 A.

## Restart inputs after the OVPA change

[Updated pin checks](sensing.py) cover both versions of Control and the current Power sheet. Only U501 and C514 touch SS_D. A low at J574 can clear U612B through J674, U1807 and U617. Native overvoltage does not guarantee that low. The [restart cases](https://github.com/streydog-agent/modular-ups/blob/b539b03/electronics/Power/README.md#restart-behavior) reproduce an unobserved retry and a stale PWM request after re-arming. R502 measures export after D504. Loss of measured current can be useful under established load, but it does not identify OVPA uniquely.

## Observations and omissions

| Positive direction and receiver | Retain without M1 | What M1 adds |
|---|---|---|
| R9670 DIR_P → PRE_P, U97000.8−1 | Post including starter. Count upstream bias and leakage separately. | None |
| R9672 PRESS_N → PORT_N, U97001.8−1 | Starter return only. Never add it to R9670. Missing return invalidates the balance. | None |
| R8400 RAW_IN → BAT_RAW, U8401.8−1, then R401 SH_C → PROT, U307.8−1 | Main only. Retain U531 and [K1](../../pack-limit/Connections.csv) with its proposed .2−.3 R401 pins. Neither sees the starter or an input capacitor feeding a phase locally. | None |
| R501 LV_FAST → L_IN after C551–3 | U8210.5 → U8211.3 positive comparator, nominal 15.714 A, and R8407 → U8403.3 average. Grounded reference clips reverse. Timing unqualified. | U98005.A sum via protected pair. Include its floating supply draw once. |
| R591/R592 L_IN → L501/L502 | .2−.3 through R572/571 to U501.35−36 and R672/671 to U501.2−1. Separate phase control, IPK and zero detection share each pickup. | R98010/14 and R98030/34 → U98004.A/B before the RC filters. |
| R502 OUT_AN → OUT_K, U505.8−1 | Export after D504. Keep U530 crest, U536 RMS and U539 reverse. No observation of local-bank discharge into the bridge. | None |

[SensePins](../../../electronics/distribution/SharedStation/SensePins.csv) and [BridgePins](../../../electronics/distribution/SharedStation/BridgePins.csv) give the complete reference path. Q98000 and U98000–003 provide bias, supervision and reference. U98005.B buffers midpoint. U98010/11, U98030/31 and U98050/51 compare upper and reverse levels. U98080/81 combine by sign. U98082 gates on rail health. U98083 transfers M_UP and M_DN to both U98110/20 clears, U98111/21 latches and U98112/22 final gates. Both outputs share the analog channels, reference, supply and isolator.

* U98112.4 and U98122.4 drive BR_PK1/2. Each reaches X99300.1/.2, R99301/02 pull-downs and U99009 plus U99109 inputs 1/2. Missing M1 leaves B1 inhibited. Never strap the permits.
* Each NAND pair's .7 feeds D99310/20 via BR_BREAK_A/B and then BR_STOP_1/2 to U99210/20.5. Its .3 feeds U99005/99105.9 for FRESH → SAFE → U7804/7814 GO. Losing GO releases Q99310/11 and Q99320/21 and Q99330/31, enabling Q99340–44 to discharge EN, ISETA, SS and COMP1/2 with gate bias present.
* The simplified drawing connects U501.20/17 directly through R512/R612. BLOCK drives Q7804 to request nFAULT on U501.27 and Q7805 to pull U501.39/43 low. These act upstream of a stuck LO. [TI §8.3.16](../../outer-loop/Sources.csv) describes external nFAULT latching with a 2 µs typical filter. UVLO below 1.25 V or VCC below 8 V clears the latch. Require proof in the selected configuration. #14 and #49 must demonstrate default-off with 5 V absent and gate bias live, including stale COMP/SS and recovery. #5 and #7 must demonstrate independent current interruption even if LO sticks.

## Adverse vectors and cost

Excluding the separate bias current, +12/−12 A cancels at R501. M1 could detect both signs at the phase taps, while U501 zero detection lacks an independent signed veto. Two +9 A phases present 18 A total. M1 sum and U8211.A can see this in principle, but IPK alone misses the sum and neither comparator has a guaranteed physical stop. A blinded R501 can hide 29.66 A at two 14.83 A crests from **both** aggregate receivers. Continuous 29.66 A at 5.1375 mΩ would exceed 4 W. A short crest requires its own pulse data. The [17 A RMS example](../../metrology/Rating.csv) at 130 °C uses 5.08977 mΩ before aging and reaches 1.471 W against 1.600 W.

[Raw M1](../../metrology/README.md) reaches ±4.56 A phase and ±17.83 A sum error at 85 °C. A simpler signed receiver must prove both polarities, common mode, hot accuracy, dead rails, pickup and physical cessation against the [leg limits](README.md). No demonstrated substitute. Keep all inhibits open.

Only [SensePeak and SenseHalt](../../../electronics/distribution/Assembly/SenseDelta.csv) belong to this cut. Their 100 Power and two Control additions per station exclude six aliases, all shunts, SensePack and SenseProof. [Three-station orders](../../metrology/Price.csv) total $133.719 partial including both Control parts per station. [Load trials](../../metrology/Loads.csv) allocate 33 mA from L_IN and 5.75 mA from V5 per active station. #49 and #88 must account for any replacement before claiming net benefit.

Run `python3 -B verification/analysis/boost/sensing.py` and `python3 -B verification/metrology/lands.py --check` from checkout root. Python 3.12.14 and KiCad 9.0.2 exported both Control variants and the current Power draft. Both checks exited 0 in 2.01 and 0.31 s respectively. Self-review only. The Control changes remain pending.
