# Control terminals and measurements

[Endpoints.csv](Endpoints.csv) lists the [31 direct pairs](../../docs/relay-pairs.csv), including four Kelvin wire lands with TP references, and 40 field terminals. The clock key and pilot switch are independent. P2 carries the high-current return. The two insulated jaw thermistors return to the station through separate sense conductors. They must have no electrical contact with either post. C1 and C4 are spares connected only to the floating resistor at the inverter. CAN and the differential clock use the station common negative. Verify common-mode motion and fault currents after P2 loss.

| Departure | Action or reading |
|---|---|
| J670 | BIAS_OK returns from Power J570 at logic level. Do not mate older gate supply wiring. |
| J7635 | PB9 AUX_HOLD sustains Power's 12 V converter after manual START. It cannot authorize contacts or switching. |
| J7632 and J7633 | PRE_REQ enables the input resistor path and MAIN_REQ drives K402. |
| J7636 | TEST_REQ to Power J7836. One FPGA-timed enrollment pulse via R1962, with local pull-down R1963. Keep Power R97702 open. |
| J7612 and J7634 | JOIN_REQ enables the follower resistor across K501 and K_OUT_REQ drives K501. |
| J683 and J684 | U1850.4 supplies 5 V MR_OK. U1857 accepts LEG_OK through a 5 V tolerant LVC input with a 22 kΩ local pull-down. Verify actual high level and loss of either supply. |
| J675 and J681 | 100 kHz SYNCIN and returned SYNCOUT. The phase watchdog needs real edges. |
| J672, J673 and J676 | UVLO_D, actual EN_PWM after JP602 and gated 20 kHz CMD_DIG. |
| J682 | FAST_TRIP comes directly from the unaveraged battery signal against PACK_SET. |
| J7522, J7524, J7525 and J7526 | PC1, PA0, PA1 and PA2 read BAT_F, L_IN, HV_LOCAL and P1 through independent Power buffers. PA1 also feeds COMP1. |
| TP8401/2 and TP1203/2 | Kelvin pairs for R9670 and R502. Route as matched pairs away from clocks, gates, coils and switching nodes. |

## Evidence instead of inferred contacts

PC0 LV_MATCH and PB14 OUT_MATCH are positive MCU decisions. PB1 MAIN_VERIFIED and PB2 OUT_VERIFIED are separately maintained decisions. All four default low. A request, elapsed delay or two equal voltages cannot prove a contact closed. On a dead pilot, observe the correlated rise under input precharge. On a follower, distinguish current through the resistor from actual transfer through K501. Check the voltage error budget, direction, bounce, current decay, open sense leads and stale telemetry. The design cannot identify every welded or unmade contact from these signals alone. Any unresolved state inhibits operation. The final decision algorithm and its operating envelope remain open.

The keyed station drives the load optocouplers and reads the passive end loop on PC3. PB15 reports its verdict to the FPGA. [Interlock.csv](Interlock.csv) contains conditional DC windows. Validate minimum wetting, end-of-line resistance, voltage drop, delayed feedback and floating returns with the actual connector and harness. The two precharge switches do not use any chain conductor.


## Battery characterization

The MCU uses its existing framed SPI grant. PF1 remains disconnected. U1802.83 commands TEST_FIRE through the shared U711 buffer. U1802.88 reads the outgoing TEST_REQ wire after the series resistor. A high wire does not prove a load current. Require actual PC2 response, stable PC4 export current and fresh voltage and thermal evidence before issuing recovery. Test the positive and negative current bounds with U530 unchanged and U531 set to a characterized safe instantaneous battery limit. A pack with unknown pulse acceptance cannot be qualified by attempting the pulse.
