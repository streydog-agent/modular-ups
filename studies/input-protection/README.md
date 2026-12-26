# #5 · Post protection, precharge and independent cutoff

**HOLD · offline proposal** · [Reproduction, inputs and test gates](../coupled-validation/README.md) · [Model](front.py)

**Reject an installation with unknown fault duty.** The [proposed pin table](Proposed.csv) applies the R8400 split to the M04, H01 and K8101 logical intent. Use [shunt connections](../shunt-interfaces/Terminals.csv) and [routed pin identities](../../consolidation/review/Index.csv) for Control C. The design is incomplete. These functional pins are not a supplier footprint map.

```text
X101 force → F101 → J101.1 → port mate → K8101.1/2 → RAW_IN → R8400 → BAT_RAW
X121 force ←        J101.2 ← port mate ← K8101.3/4 ← PGND
BAT_RAW → Q401 D-S → MID ← Q402 S-D → SH_C → R401 → PROT
PROT ─┬─ K401 NO ─ 22 Ω R414 ─┬─ LV_IN → JP401 → BOOST_IN
      └─ K402 NO ─────────────┘                   ├─ C501,C551 → PGND
                                                 └─ J560 → Q561/Q562 → LV_FAST
PGND → D501 anode to cathode → LV_FAST → R501 → J562 → L501 → J551
```

| Position | Candidate and boundary |
|---|---|
| Force and sense | [BU-111](https://www.muellerelectric.com/product_files/1046/DS-BU-111-%40.pdf) isolated jaw. Red protected stub as short as physically practical. J senses force metal ahead of F101, K and V on insulated sense jaw. Budget their current and leakage separately. Both polarities independently proven. No starter. |
| F101, J101, K8101 | 15 A DC fuse class is a comparison only. No qualified holder, pack fault envelope or specific DC breaker. J101 needs keyed two-pole insulated feed, retained sense and independent latch detection. K8101 two NO poles and independent feedback .6/.7. Require isolated source of safety power and command, deenergize to open, contact proof at each pole. Supplier gaps block layout. |
| BAT_RAW | Every load after R8400 including bias conversion and raw monitoring. Old M08 U8103 pin 1 was a feed. **Current U8103.1 is AUX_SW.** Do not join them. Independently interrupt auxiliary input with port cutoff. A welded K8101 requires a second series disconnect covering raw takeoffs. |
| Q401/Q402 and U401 | [LM74930-Q1](https://www.ti.com/lit/ds/symlink/lm74930-q1.pdf) Fig. 8-1 common-source cutoff. Screen [CSD19536KCS](../../l32/thermal/Sources.csv) pair at 2 × 6.4 mΩ hot. Pin 14 HGATE → R403 100 Ω seed → upstream gate, .1 DGATE downstream, .2/.15 MID, .18/.24 SH_C. Protect .22 VS, .23 CAP-to-VS effective ≥0.1 µF and ≥10× combined Ciss. GND .13 returned, RTN .25 floating, pins .3 and identified NC unconnected. OVCLAMP grounded, independent UV/OV and enable with MODE high only under proof. Gate slew C401 and decoupling per [Rev D §10](../../references/Battery_Module_Design_RevD.md). Hot SOA, reverse-safe supply and actual pump margin unproved. |
| R401 | 1 mΩ, 4-terminal ≥1 W, ≤50 ppm/K required. .2 Kelvin via 50 Ω to CS+, .4 to CS−. 43.0 kΩ ILIM and 68 nF TMR with 100 kΩ latch. A WSK2512 at 1 mΩ misses TCR. Require manufacturer and independent signed monitor. |
| K401, R414, K402 | Individually driven NO, independent signed residual and open proof. 22 Ω ±1%, ≥60 W installed continuous, ≥200 J pulse objective. Require DC ratings and hot stalled test. [G9EJ](../../l32/thermal/Parts.csv) has no mirror contact. Additional contact proof and exact relay, resistor and coil parts remain open. |
| Q_ISO | J560 → Q561.5, opposed SQJQ112E with common sources pins 2–4. Q562.5 to LV_FAST. Proposed retained [ISO7721FDR](https://www.ti.com/lit/ds/symlink/iso7721.pdf) fail-low command and [UCC27511DBVR](https://www.ti.com/lit/ds/symlink/ucc27511.pdf) driver referenced to ISO_SRC, floating 10.5 V isolated rail. Gate pull-down 10 kΩ each, individual 2.2 Ω resistors, direct local transistor gate short independent of driver enable. Requires splitting the current common gate, open/short diagnostics, proof of discharge and independent bias supervision. Driver, isolator and supply remain unverified selections. |

## Boundaries and failures

[Port drops](Port.csv) use a 0.9892 m paired cable proxy, 5.2 mΩ/m at 20 °C and 1.3144 thermal multiplier, split hot R assumptions in [front.py](front.py), 8.732 W constant bias after R8400 and current in the main path alone past that tap. At 24 V and 11.364 A boost the clean/worn feed loss is 5.19/10.63 W. Worn LV_IN falls to 23.09 V. Every relay coil, watchdog, clamp and supply watt must be accounted for once in the final power tree. These assumed auxiliaries do not validate the extra disconnects.

[Timer reference](../../engineering/analysis/Protection.json) gives 13.953 A nominal overload, 0.736–1.922 ms and 16.29–24.32 A short-pickup sensitivity. The shunt excludes other loads. No BMS or fuse clearing follows. [RL short study](Short.csv) integrates i = V/R (1−exp(−Rt/L)) and ∫i²dt to physical opening, then assumes a 55 V switch clamp while the source replenishes during decay. At 32 V, 5 mΩ and 0.1 µH, 5 µs already gives 1,416 A and 77.9 kW initial clamp power. A 5 µH delayed fault can demand 97.8 J. These hypothetical paths cannot be cleared by assuming a generic TVS. Require bidirectional protected raw input, separate protected-side suppression and gate clamps with measured overshoot below the weakest device. Validate VDS versus current and time against hot SOA and cable/BMS duty. No TVS code or pack breaking current can be selected safely from the evidence.

[Precharge](Precharge.csv) uses [the 78.01 mV true-drop proxy](../../engineering/DC.md) for 100 ms dwell. A 32 s stall at 21.78 Ω deposits 1.50 kJ, exhausting a 200 J element in 4.25 s. Require independent early slope, polarity, thermal and energy abort before that point. Never bypass on elapsed time. A welded K402 or open measurement must veto the attempt before K8101 closure. Verify K402 closure before K401 opens. Include every forward charging path with PWM off and [reachable bank](../bank-states/).

For #21/#22 preserve isolation between MOSFET tabs, both contacts, jaw pairs, shrouded Kelvin points and control domains. Require measured minimum clearance through full motion, tolerance, contamination and insulation standard review. No numerical dielectric clearance is established. For #27/#29 independently challenge reverse insertion, unpowered driver, missing PGND, stuck gate, welded port and bypass, lost front bias, cut return and false stimulus. Reject any inadvertent connection, alternate CAN or shield return, exceeded SOA, unknown pole state or restart on recovery. Hard trip drives enable and bias low, discharges Q_ISO, interrupts front and port, and retains proof. The [boost decay](../boost-stage/) needs D501 even when the battery feed opens. Neither U401 nor a relay can be assigned the 2 µs [local cutoff](../local-ovp/) without direct proof.
