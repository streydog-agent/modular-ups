# Auxiliary power review

**Study scope.** Apply the [current evidence rule](../../docs/requirements.md#evidence-for-decisions). Historical thresholds, recommendations and pass/fail columns below reproduce the stated trials only. Re-establish limits for the actual parts and operating conditions before making a design decision.

**Earlier circuit study at `b4948e2`.** The [shared-rail handoff](../../electronics/distribution/README.md) supersedes these supply, return and harness assignments. The original files support regression checks and the review variant.

**Engineering HOLD · 0 units · 0 J.** This revision reduces the number of packaged converters. The registers preserve separate feeds, returns, open permits and signal paths. They cannot establish safe shutdown time, fault containment, insulation, thermal performance or safe access. The [three-station boundary](../../docs/requirements.md), [stage decisions](../../docs/Signoff.csv) and all existing inhibits apply. Leave JP602, R535, R546, R8405, R8408 and the new K90015 command link R90346 open.

[Independent fault challenges](Review.md) cover the revised veto, split fault signal, bias latch, retained through paths, vacant positions and expansion limits.

## What changed

Count installed isolated SCW-family and UWS supply modules once per compact assembly. The comparison uses the field-fuse design at f4137c8. Carrier U2501, post-regulators, converters inside control boards and integrated isolation power such as U201/U901 stay outside this count.

| Location | Before | Proposed | Functions retained |
|---|---:|---:|---|
| Head | 11 SCW | 11 SCWN | Logic, metering, timing, two run lanes, brake, monitoring, dock, health, two cuts |
| Each source | 4 SCW + 2 UWS | 3 SCWN + 1 UWS | A and B overvoltage protection, floating input cutoff, retained local control |
| Compact total | 29 | 23 | 11 SCWN03A-05, 9 SCWN03A-12, 3 UWS-12/4.5-Q12N-C |

Three U90138 powered isolated drivers replace three complete tee chains, including U90135, the three TEE5 U90136 post-regulators and their separate signal isolators. Three U90145 synchronous buck-boost ICs replace three battery-side UWS modules. Counting the six new conversion functions alongside the remaining 23 gives 29 before counting post-regulators. The principal gains are package space and reduced idle burdens. No component-count, procurement or qualification savings follow from the module count alone.

[Islands.csv](Islands.csv) gives the actual source, return, destination and load for every small isolated supply. [Parts](../../electronics/interfaces/Parts.csv) distinguishes catalog candidates from OPEN, RFQ and DNP lines. [Sources.csv](Sources.csv) records the reviewed public files, dates and hashes. The SCWN03A prices at the five-piece tier imply $195.33 for 11 × $9.60 plus 9 × $9.97. TI lists reference unit prices for U90138 and U90170. These are snapshots only. Confirm stock, approvals, exact suffixes, rating curves and current drawings before any purchase decision. No prices are inferred for missing lines.

## Selection and voltage limits

SCWN03A uses 9–18 V input, pins 22/23 positive and 2/3 return. Single-output pins 14/16 are positive and negative, with 9/11 unused. The manufacturer explicitly allows no load. The ±0.5% load regulation test covers **10–100%**. The 5 and 12 V ratings are 600 and 250 mA with 2,200 µF maximum output capacitance. Verify all connected loads including remote cable capacitance. A 3 kV DC withstand and 250 pF typical coupling provide no installed working-voltage, surge or fault certification. Common-mode displacement current, leakage and clearances through wiring, case, switch tabs and thermal pads need independent review.

[Bleeds.csv](Bleeds.csv) uses 1% initial tolerance plus 0.6% illustrative drift. Six 75 Ω, 1 W OVP loads draw at least 60.65 mA at 4.622 V without any active load. Six 412 Ω, 1 W loads on CUT12_A/B, BR12 and ISO12 draw at least 25.80 mA at 10.8 V. Peak trial dissipations are 0.382 and 0.430 W. Check pad temperature and hot derating. Retain these loads because actuator and trip channels can be idle. On the other eight supplies 4.7 kΩ is only a bleed. Their allocated active loads exceed 10% but unloaded operation, disable, cable disconnect and startup need regulation and inhibit tests. Across the retained 20 modules nominal resistor power falls from 6.681 to 4.216 W. The three removed TEE12 preloads previously added 1.005 W. The new tee shunt draws 0.144 W per enabled station at 12 V.

[Windows.csv](Windows.csv) combines reference, divider and input-current corners. OVP5_A/B low rising thresholds span 4.622–4.738 V and high rising thresholds 5.176–5.304 V. On a falling rail the low threshold can reach **4.517 V**, below the 4.572 V needed for 60 mA at maximum trial resistance. Credit the 10% burden only above 4.572 V. Qualify drop-out through that final interval and reject any re-assertion. Even inside the tested load range, adding 1.5% set accuracy, 0.5% each line and load, 0.03%/K over 60 K and 50 mV ripple gives an illustrative 4.735–5.265 V span. It crosses possible trip thresholds. Ripple was specified with 0.1 + 47 µF at the test point. Require measured installed windows, filtering and trip latency at all loads. A nuisance stop is preferable to relaxing a protection threshold.

Use free-air 3 W at 85 °C and 1.8 W at 90 °C as screens, with 100 °C maximum case. MON_RAW leaves only 0.209 W at 90 °C. At the pessimistic 70% efficiency, CLK_RAW, MON_RAW and BR12 lose more than the listed 500 mW internal dissipation. Resolve that specification and verify efficiency and case temperature. Typical full-load 82/84% and 5/10 mA no-load figures are insufficient. Each 12 V input has a recommended 0.8 A fast fuse. The existing group protection and eFuses do not provide that individual protection downstream of stored charge. Resolve branch fusing, selective clearing and continuous-short auto-recovery before release.

## Accounting and loss of bias

[Chain.csv](Chain.csv) applies [prior functional loads](../thermal/Loads.csv) once per reservoir. It uses 70% per SCWN, 80% for the retained control and local trials and 0.5 V at D3801. The station includes 6.25 W control, 2.70 W safety and measurement, 0.75 W CAN, 1.185 W ISO, two 0.762 W OVP feeds and 0.312 W extra input for the tee driver. U8107 provides **12 V** on RET10. Its allocated output is 5 + 2.16 + 0.2496 = 7.410 W vs 54 W nominal. Verify 9–36 V input, remote enable strapped to AUX_R, hot derating, startup, actual control/coil partition, output capacitance and transient response. A fault in this oversized common supply remains consequential.

| Trial input | Earlier W | Proposed W |
|---|---:|---:|
| HOLD12 head | 17.40319 | 13.89698 |
| One station, retained | 13.63775 | 12.72083 |
| Head plus all three taps | 58.31644 | 52.05947 |
| Separate local branch, 10.4 / 24 V post | 6.45 | 7.30888 / 6.90721 |

These are active allocations, excluding the 75 mA other post draw. No thermal credit is taken. Add 0.3024 W reservoir bleeds for the compact set. With trial eFuse and divider losses at 10.8 V, the trunk supplies 4.876 A, rising to 6.550 A at 20 V/s simultaneous capacitor charge. At 80% upstream efficiency even steady 52.66 W requires 65.8 W before wiring. Check the actual shared converter and cold-start load sequence against this trial. One vacant pack still leaves three installed taps and four occupied phase slots. Missing devices never free power for reassignment.

The earlier U2501 iQE48017A120V-001-R took 36–75 V and supplied 12 V at up to 17 A nominal. These historical budgets do not apply to the [new carrier](../../docs/startup.md). Its 11.58 V output tolerance floor leaves only 0.78 V to reach 10.8 V after OR devices, contacts and wiring. The 83.7 mF downstream bulk is separated by TPS259470L reverse-blocking stages. Verify direct load against 3 mF, input transients, reverse leakage, stability and each stage's safe operating area, including a shorted eFuse. [Ramp.csv](Ramp.csv) uses the nominal 100 nF setting from TI Eq. 4 and half/double slew sensitivities. At 40 V/s and 1.2× C a station TAP12 can exceed 1.80 A and total draw reaches 9.25 A at 10 V. Nominal limit bands are 3.96–4.84 A on HOLD12 (750 Ω still OPEN), 1.80–2.20 A on TAP12 and 0.85–1.15 A on each OVP store. Validate tolerance, startup under load, timeouts and interruption separately. FL_N pull-downs and test points provide no active fault reporting.

[Stores.csv](Stores.csv) uses t = C × (Vstart² − Vfloor²) / (2P), including 12 V bleeder draw, at identical capacitance and floors in both revisions. The 20 ms comparison comes from a 2 W worked example in §35. Actual required time follows measured trip, interruption and proof delays. Retain monitors while removing permits immediately.

| Store | 12 → 10.8 V, ms old → new | 10.8 V with 0.2 V step, 80% C → 10 V | Same → 9.5 V |
|---|---:|---:|---:|
| HOLD12 | 22.06 → 27.59 | 7.97 → 9.97 | 14.26 → 17.84 |
| TAP12 | 15.87 → 17.16 | 5.73 → 6.20 | 10.26 → 11.09 |
| OVA12 and OVB12 each | 38.77 → 38.77 | 14.01 → 14.01 | 25.06 → 25.06 |

Credit **no guaranteed ride-through**. A 9.5 V floor leaves little margin to SCWN input limits after D3801. Include ESR, aged C, temperature, U8107 current steps and actual loss of power-good. A 4,700 µF can with its own 10 kΩ bleed takes 149 s ideally from 12 to 0.5 V. A 2,200 µF can takes 70 s. The 13.2 V head bank alone stores 2.46 J. An open bleed, failed reverse block, external charger or broken return invalidates simple decay. Require direct dead-state checks with no rebound at every store.

## Single faults and modularity

[Cutoff and cooling review](Risks.md) details power sequencing, failed-high stresses and why the proposed shared metering supply was rejected. All proof below remains open. A monitor powered by the failed rail cannot be the sole protection.

| Challenge | Required safe response and unresolved proof |
|---|---|
| Missing pack, either battery pole open or a cold vacant dock | Keep both K8101 and K90008 poles isolated. No local BAT_RAW conversion or unintended draw through sense leads. Keep the three through taps installed. Prove CAN, clock, stop and contact-state returns with both phase slots vacant. Live interruption or missing through-path latches the chain off. |
| A or B OVP feed shorted or open | F90010/U90082/OVA12 and F90011/U90083/OVB12 remain separate. The corresponding U90089/92 window must clear RET_OK through U90094, both arm paths and local cutoff. Prove the other trip still works. Both monitors share SAFE3 and PGND. Loss of either requires passive inhibition and head stop. |
| TAP12 short or U8107, SAFE5 or SAFE3 missing | Preserve independent stores, drop all enables and coil power, retain discharge and dead-state checks. Verify no backfeed through J7801/J7811, signal clamps, CAN, ADC, gate supplies or RFQ boundaries. Verify reverse blocking with a single failed stage. |
| Tee driver stuck high, source shorted or K90011 welded | Demand local cutoff, open both independent contacts where possible and block restart. Prove both current directions and actual isolation of every segment. A passive gate bleed, return contact or logic proof alone is insufficient. |
| Local converter feedback open, upper switch short, motor locked or D90011 failed | U90170 must limit and isolate before unsafe voltage or heat. U90147 must latch INPUT_LOSS_LOCAL, drop BIAS_KEEP and inhibit start and run. Require contact opening even with RUN stuck, loss of airflow or a stalled controller. Test an eFuse stuck on separately. |
| Meter fault, brake loss or either cut unavailable | Remove both run lanes, loads and AC permission. Verify current interruption, dump and resistor continuity independently of the affected rail. Check shared HOLD12 collapse and welded discharge paths. |
| Return break, insulation failure or service | Check actual voltages and currents on both sides of every open pole, chassis, ancillary wiring and test connections. TEE_N can separate from PGND. ZERO_A/B miss OUT_F and TEE_F. No dead-state or removal credit until [all service gaps](../fuses/README.md) close. |

No additional pack, new cross-station feed or raw battery paralleling is assumed. Prove absence of sneak current with isolated sources, tied running returns and all combinations of open poles. At loss of either arm, watchdog, source, return or through continuity, require a latched stop without software and no spontaneous restart on rail recovery. Confirm common-cause failure behavior before crediting independent cutoffs.

## Reproduce

Run `sh verification/verify.sh quick` to include the [independent structural tests](challenges.py) and their in-memory faults.

Run `python3 -B verification/domains/check.py --check` from the repository root. The script verifies interface pin maps, catalog selections, DNP inhibits and board-side consumers against the saved registers, recomputes 13 tables and requires specified adverse cases to remain visible. Run with `--write` only to deliberately regenerate tables after review. Inputs are recorded part data and trial assumptions. [Sources.csv](Sources.csv) is the manually curated evidence index. The [full project checks](../README.md) separately cover native file readback. No register comparison proves actual conduction, signal polarity inside an RFQ device or insulation integrity.
