# How one battery station starts and stops

**Review hardware only.** The [Control schematic](../drawings/Control-Schematic.pdf) uses one STM32 and one MachXO2. The MCU measures the pack and votes with other stations on CAN. The FPGA controls the order of events and the switching clock. Hardware can pull the outputs low without waiting for either processor. The [Power board](../Power/README.md) carries the energy. No assembly, programming or operation is authorized.

## Who does what

| Function | Owner | What must be established |
|---|---|---|
| Supply power | Manual START on Power, then U701 PB9 | The 12 V converter can start from the fused battery or shared bus. Holding START can sustain auxiliary power. It grants no contact or PWM permission. |
| Decide whether the pack can run | U701 | Characterize or validate an unchanged pack. Read signed currents, four voltages, temperature and the limit DAC. Respect the lower demonstrated pack and hardware capability. |
| Choose roles | Hardware cap and pilot contacts, checked by U1802 and the roster | Exactly one keyed clock source and one dead-bus pilot. These can be different modules. The source also controls the inverter. No live election. |
| Control timing | U1802 | Synchronize phases, validate grants, order relay commands and watch returned clock and PA8 pulses. |
| Stop immediately | U530 and the stop circuit, U1852, U1859, U1803 and output gates | Remove requests on a direct trip. The thermal string includes all nine body switches. Both insulated clamp temperature windows also inhibit arming. Fan speed and duct velocity have no vote. |

## Cold start

1. Firmware must establish PB9, calibrate readings, verify the DAC and configure PB8 COMP_OK to fall on a comparator fault. Keep PB8 low until ready. Verify the boot option independently of the pin. Check the direct stop, local supplies, mechanical locks, clip insulation, local P2 connection and continuity of the assembled chain. The deleted injection and resistance testers provide no runtime coverage.
2. A fresh manual BR_CLEAR edge with quiet outputs captures the role. U1802 issues an edge to U1859 on a new WD_KICK only while checks advance without faults. The MCU must emit edges from real completed work. A periodic interrupt alone cannot establish progress. U1859 nominally expires after 256 µs without another edge. Verify boot ordering, jitter and maximum withdrawal. Once the watchdog is active, a new AUX_ARM rising edge while BR_CLEAR is held sets U1852A. A stopped oscillator cannot maintain the retrigger signal.
3. LIVE starts the gate supply and MR_OK. U7803 on Power holds nFAULT low through its reset interval. With CT open the [TPS3808 data sheet](https://www.ti.com/lit/ds/symlink/tps3808.pdf) specifies 12–28 ms under the stated conditions. The model waits 1,024 coarse ticks of continuous LIVE, bias and rails before UVLO. At 100 MHz the first interval can be partial, giving 41.902–41.943 ms and about 13.9 ms beyond 28 ms. Verify actual Power-side rail arrival and clamp release. A late or interrupted remote rail may invalidate that margin.
4. The key enables the C1 reference and passive loop. Establish a fresh roster and prove the correct fixed terminations with the complete harness. PB13 and PB12 encode slot 1, 2 or 3 before ENROLLED. Verify uniqueness and correspondence to physical position. Require a quiet line before CLOCK_ARM. The [keyed source](../../verification/distributed/timing/reference.v) transmits a 100 kHz clock with 40% duty. The source and followers receive it through the same line. UVLO requires a qualified reference and the supervisor dwell. DRIVE_OK and actual converter feedback are required only afterward.
5. The FPGA delays each reference edge by 0, 333 or 667 nominal 10 ns ticks relative to the earliest slot. The shared [phase core](../../firmware/sync/station.v) generates 250 ns SYNCIN pulses, receives SYNCOUT and qualifies repeated returns. U1803 independently watches those returns. Synthetic feedback uses 2.5 µs transport and a 253-tick capture center. Verify those values, tolerances, the common pipeline delay, clock skew and the external watchdog window on the actual hardware. The dry three-slot profile only covers the intended three-station kit. Other populations need a validated slot schedule.
6. U1802 latches loss of a required role, slot, grant, power or clock state. Recovery alone does not authorize a retry. The 20.93 s startup and 49.48 ms acquisition deadlines in the model preserve earlier timing trials. Derive operating deadlines separately. Timer expiry denies operation.

## Connect a battery

| Stage | Dead-bus pilot S02 | Other stations S01 and S03 |
|---|---|---|
| Initial output | Prove the bus and local storage discharged. Assert OUT_MATCH and request K501 with all other requests low. | K501 remains open. |
| PRE_REQ | Hold K501 through the pickup dwell, then use R414 to charge both local storage and the bus. Require correlated voltage rise before OUT_VERIFIED. | Charge local storage through R414 alone. |
| MAIN_REQ | Require output pickup, progress and LV_MATCH. Hold PRE through K402 pickup. | Require progress and LV_MATCH. Hold PRE through K402 pickup. |
| Optional battery test | Keep both confirmed contacts closed with the other stations and load off. | Test with K402 held and K501 open. |
| JOIN_REQ | Prohibited. | Use R503 and R504 with PRE, PWM and load off. Demand new progress and OUT_MATCH before requesting K501. Maintain JOIN through verified pickup. |

U701 toggles PB10 ADC_PROGRESS only when a new calibrated window demonstrates progress in the active stage. It must check signed current, changing voltage, valid samples, energy, contact travel and bounce. Static voltage equality can hide an open contact. PC0 and PC3 maintain match. PB1 and PB2 assert actual pickup only after the request and measured response. The FPGA rejects simultaneous match and pickup with no prior request. These are MCU assertions, so a plausible false report or a continuously toggling bad sample source remains a risk.

The [charge cases](../Interconnect/Charge.csv) include a healthy ideal pilot that takes 2.17 s to reach a 250 mV example gap from 26.8 V with 21.059 mF through 22 Ω. The former 1 s example would abort it. The model instead exercises a 3 s outer timer per resistor stage, a 250 ms progress timeout and a 41.94 ms pilot pickup dwell. Each coarse interval can be shorter by up to 40.96 µs. All are test inputs. Establish real capacitance, off-state load, leakage, measurement uncertainty, resistor survival, relay timing and thermal interruption before assigning any operating limits. No timeout may authorize pickup.

## SPI1, battery test and inverter

SPI1 goes directly between U701 and U1802. PB0 selects the FPGA low. PA5 clocks mode 0, PA7 sends and PA6 reads STATUS_P. A rising PA10 CMD_FRESH with chip select high marks one grant. Keep PA10 high throughout that transaction and return it low afterward. With PA10 low a 16-bit read returns only status. A grant exchanges 80 bits, MSB first, consisting of a mode byte, a 32-bit ordinal starting at one, and the bitwise inverse of both. Each new ordinal must advance by one without wrap. The lease expires at 160,000 cycles, nominally 1.6 ms. Status reads cannot extend it.

The first 16 returned bits are a snapshot, MSB first. They report accepted start, leader, pilot, LIVE, received reference, phase agreement, grant eligibility, active grant, test mode, test wire seen, test wire finished, main pickup, output pickup, PA8 pulse seen, load request and latched halt. Time SPI setup and hold through synchronization, validate readback and discard ambiguous or stale data.

* **D0** prepares the [battery test](../../docs/characterization.md). Hold the input relay, shut off both precharge paths and keep the inverter, PWM and other sources off. Measure a quiet baseline and require a stable bus for a pilot test.
* **D1** fires once. U1852B consumes the attempt. U1961 independently limits the request to 100.925 ms nominal. U1962 clears on interruption and cannot resume the same pulse. The FPGA observes the request wire. It cannot prove that Q415 turned on or off. Require real current response and recovery. A failed-on switch still needs TS415, K402 interruption and thermal validation. Renewals maintain the lease without firing again.
* **D2** permits ordinary operation after a qualified test or for an independently validated unchanged pack. For a test, PB11 RECOVERED must rise after the completed request and remain asserted throughout a fresh D2 word. Keep the storage charged and complete any remaining JOIN. D2 keeps the inverter off.
* **D3** permits the keyed station alone to request the inverter after both pickups and verified PA8 activity. The MCU must first prove a steady bus under the actual load profile, aggregate capacity and fresh station agreement. The FPGA cannot infer that evidence from D3. A local relay request cannot establish AC state.

## Withdrawal and evidence

R8619 and JP602 independently block run. U617 checks permission, the physical return watchdog, DRIVE_OK and STOP_N before PA8 reaches Power. The FPGA rejects early PA8, checks stream timing and observes CMD_DIG after the gate. Normal stop should remove the inverter command first, lower current and verify extinction before opening the contacts. Fault withdrawal inhibits commands immediately. Measure the last pulse, actual current decay, relay interruption and any passive reverse path, including a failed auxiliary diode.

[Integrated dry logic](history.v) defaults to TRIAL=0. The [checker](logic_test.py) matches 64 user pins, directions and all 17 disabled outputs against KiCad. A trial XO2 map has 605 LUT4, 278 CCU2D and 494 flip-flops, approximately 1,161 LUT equivalents of 1,280 when counting two per carry block. This includes the reference, phase and sequence logic. Device placement, routing, IO constraints, clock-domain crossing, reset recovery and timing at 100 MHz remain open. There is no programming image.

The [bench](history_tb.sv) simulates received and returned edges, role combinations, all three slots, malformed grants, pickup order, expiry and test interruption. A dedicated test exercises the full supervisor count. The main bench shortens the dwell, transfer and pulse trials. The [native gate replay](behavior.py) separately exercises settled logic and timer expiry with imposed MCU and FPGA signals. Neither establishes physical delays or analog behavior. Leave R91501, R91601, R91701, R535, R546, R31319, R8619 and JP602 open.
