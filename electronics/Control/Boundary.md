# Station links and independent proof

[Terminal register](Endpoints.csv) · [Live Power mating register](../Power/Endpoints.csv) · [C1 field proof](../Power/Boundary.md) · [B7 contacts](../../verification/distributed/fit/Pins.csv) · [B8 return study](../../verification/distributed/review/Returns.csv)

C2 owns the Control wire lands and local electrical defaults. The register gives physical pin, native net, proposed remote mate, polarity, supply and owner. The 44 original and 11 additional C3 links are checked in both native exports. [C3](../Interconnect/Links.csv) identifies the local copper joins and field wires. A reserved mate cannot be used as evidence of a fitted, calibrated or independent sensor. Do not count another station board. Keep missing proofs open and prevent arming. Every station has the same hardware.

The [migration table](Migration.csv) expands the C01–C58 request through the last former endpoint. Under [A1 numbering](../../verification/distributed/systems/README.md), C01 is the header and C2…C86 are all 85 contacts in the [frozen register](../../verification/fixtures/central/Control/Endpoints.csv). Each remains traceable even when a pad is removed, made local, or assigned to a new mate. The separate historical C01 plant proposal in [Changes](../../verification/storage/Changes.csv) has no authority over the current digital J676 → J576 → R611 → U501.42 path.

## C1 and air path

* J6815/16 are the only brick feed and paired return. J6801/2 send protected V5 and return, J6809 sends protected V3V3. J670/1 send V10_AUX and its own return. J677 with J676 is the AGND signal departure. It reaches only TP8202 here. The sole R529 bond is on Power. Size wire pairs and leads independently. Never allow gate or signal wiring to replace a missing force return.
* [Pairs](../../verification/distributed/review/Pairs.csv) remain unchanged. EN_PWM maps to EN_REQ_IN, V5 to SYS5, and PERMIT to CONTACT_ARM. A TP prefix on TP8401/2 or TP1203/2 denotes a **dedicated Kelvin wire** to C1. No L_IN force lead remains. J7521 is PC0 K501 B, J7525 is PA1 HV_LOCAL and J7526 is PA2 P1. Local post permission and WAKE are received separately on J7620/1. J7622/3 send CPU progress and qualified local hold.
* J1401/2/3 go to the fan power, return and open-collector speed output. An unused fourth PWM lead must be isolated and independently shown to give full speed. No motor supply through the tach. U1401 has a separate current limit. U1403 expires at 12.616 ms nominal, about 2,378 rpm at two edges per revolution. Prove real pulse count, spin-up and loss. J1405/6 use an independent normally open flow switch. J7527/8 reserve an insulated air thermistor and its own return. Neither fan current nor RPM proves airflow.

## Jaw, key and panel

| Terminations | Required C3 behavior |
|---|---|
| J7501…8 and J7511…8 | Local copper to independent P and N jaw channels in SCLK, DOUT, DIN, CS_N, DRDY, DIAG, PULSE, PGND order. DIAG and PULSE are active-high challenges. Idle CS_N is high. Preserve isolation to both jaw conductors including instrument and shield returns. |
| J7541/2 and J7543/4 | Protected V3V3 and V5 pairs for each local logic side. See [Budget](Budget.md) for the 50/169 mA stress. J31000–4 and J31100–4 are the actual ten isolated wire ends. Actual channel, fault, inrush and primary/secondary creepage are open. Include the C1 loads on these same two protected feeds. |
| J1871/2/3 and J1874/5/6 | S9671 and S9673 COM, NC and NO. COM is individually limited by 220 Ω from local 5 V. Each return sees 3.9 kΩ down and a 5 V tolerant receiver. At the low rail and +1% arms nominal closure still gives 1.19 mA. Confirm the physical center terminal is logical NO. 0101 is key, 1010 follower. Test stuck, double, incomplete and changed codes. |
| J7642 and J7643 | WITNESS_V through 120 Ω from local 3V3 for passive proofs. All 19 × 10 kΩ returns at unfavorable 1% give about 2.68 V from 3.30 V. WITNESS_5 through 150 Ω from 5 V is limited panel excitation. Shorts screen at 28.5 and 34.1 mA respectively. Qualify wetting at actual current. Do not power jaw electronics here. |
| J7601/2/3/8, J7613/14/17 | Positive FAULT_N, PORT_LOCKED, SAFE_OFF, PROOF_OK, EXT_OK, RET_OK and a new manual BR_CLEAR. Each has its own 10 kΩ down. J7616 INPUT_LOSS is opposite. It needs a normally grounded contact to J7618 PGND. Opening asserts a trip. |
| J7640 and J7644 | Loaded transfer or cold voltage evidence across the pair only. A single welded pole can escape detection. Power's FRONT_OK is additionally required. |
| J7604/5/6, J7641 | K402/K501 retain loaded match and K401/K502 retain the positive precharge pulse. See the [C3 limitations](../Interconnect/README.md). The local BANK_FB at J7641 is physical K502 evidence. Do not connect it to Power's internal op-amp feedback of the same name. |
| J7645…48 | K402, K401, K501 and K502 sequence qualifications respectively. Cold and loaded tests differ. These are not continuous pole mirrors. Verify the low, opposite and invalid states. Dead voltage, rail equality and a coil echo all fail to establish a gap. |
| J7649 and J7650 | Positive D504 reverse blocking and assignment of the sole S02 pilot. Independent custody must reject an open pilot lead masquerading as an ordinary follower. |

The C3 checkpoint does not close the independent gap requirement below. There are no spare mirror poles on the selected G2R-1A-E or G9EJH parts. C3 needs isolated challenge with positive and negative controls and independent readout at each real pole, including a welded contact, a stuck probe, one dead supply and both directions of a floating cut. Mechanical handle position alone is insufficient. The open design remains **blocked** unless such evidence exists or C1/C2/C3 reopen the physical switch choice. Returns from probes, jaw wiring or programming equipment must never defeat S0, K8101/2 or P2.

**RET_OK and P2.** J7614 cannot be a passive strap. Require a valid low after post and local rails are present, an independent challenge of each conductor segment and W9601 with no net force current, then continuous supervision and independent exclusion of parallel paths. R770 drops the wire on an open. It directly reaches U617.5, U1881.12 and U1802.17. A stale high from reset fails the dry U1802 test. An externally forged low–high sequence can still defeat an open conductor test. At 100 mA, 2 mΩ gives 200 µV. Two grounds of the same resistance give the same voltage with P2 missing. A 120 mΩ substitute at 15 A dissipates 27 W. C3 must invalidate both PROOF_OK and RET_OK on a foreign path or missing challenge. No positive return permission is represented here.

## Clock, CAN and switched station taps

| Position | Control departure and field requirement |
|---|---|
| A and B clock cups | J1801 and J1802 pin 1 REF_TEST, pin 2 CLK_A, pin 3 CLK_B, pin 4 CLK_R_ISO. Keep the four continuous. The keyed station alone supplies the 330 Ω C1 challenge through K1812. C4 is a floating signal reference. The inverter returns C1 to C4 through 330 Ω. Require separate C4 challenge and exclude earth ties. |
| S1 and S2 | J7403 CANH and J7402 CANL. ISO1042DW. The cap and inverter each terminate 120 Ω. All station taps are un-terminated. |
| S3 and S4 | Straight B to A. J2611 S3_T taps LOAD_EN through K2601 and R2607. J2613 S4_T taps LOAD_RET through K2602. The remote Form B input has no connection to the remote contacts, P2 or C4. |
| S5 and S6 | Unpopulated. No station or end taps. |
| S7 and S8 | J90070 S7_T taps INTERLOCK_B before all latch contacts. J90071 S8_T taps INTERLOCK_R. The outgoing leg includes seat, lock and stop contacts, then R9115 at the inverter. K90070/71 select the sense terminals. |
| S9 and S10 | Unpopulated. No separate lock code or powered transition. |
| S11 and S12 | Only J7411 U1801.11 TX_Y and J7412 U1801.12 TX_Z to the B face. Leave A cavities empty. Only the actual key cap folds them to clock pins C2/C3. Cap and inverter each provide 120 Ω for the clock. |

Requalify every mechanical latch and conductor in the [B7 joints](../../verification/distributed/fit/Joints.md). The C3 fitting and C4 endpoint owners must reconcile actual native pin names and retain both 120 Ω terminations and separate C1 proof. C2 does not own a cap, end resistor or extra backplane supply. Before enrollment verify an initially low reading, then a stable code with every series contact made. Exercise open, short, stuck-contact and restoration cases on the actual chain under an independently approved test plan. The code alone cannot locate a fault or identify a substituted resistor. Require cold key, harness and termination verification.

## Return faults and load state

The two remote returns meet PGND only through the **selected master's** K2602 and K90071. No permanent bonds are allowed at the harness, followers, inverter, PE or clock reference. In a healthy follower, opening both contacts on each pair removes its four taps even if its local processor requests a load. During normal release either open pole interrupts the drive. A stuck master K2602 alone cannot sustain LED current with K2601 open. A stuck K90071 alone cannot complete the sense circuit if K90070 opens. Two stuck contacts, a foreign supply or a forced driver defeat that argument.

The [C3 topology replay](../Interconnect/topology.py) includes adverse return paths. A **stuck follower K2602 or K90071**, or a signal-return wire shorted to another P2 tap, can parallel the power return when the corresponding master switch closes. A broken P2 plus this bond can put branch current through signal contacts. R2607 limits the forward 5 V source only. Splitting 510 Ω into 255 Ω on each leg would still dissipate 2.26 W per return resistor for a 48 V differential through two such arms and 9.04 W if only one sees 48 V. Those values illustrate stress, not a predicted duration or fault voltage. Keep actual resistance, current diversion, shutdown time and P2 challenge coverage open. No rating credit for a wire short, a failed selector or the branch fuse.

Loss of S3 or S4 removes LED drive. The normally closed PhotoMOS then requests inverter OFF if the remote harness and OEM input are intact. An open remote wire can request ON. A low command or valid interlock cannot demonstrate lack of AC, precharge completion or physical isolation.
