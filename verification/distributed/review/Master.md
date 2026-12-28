# Master-controlled inverter startup

**Offline C4 proposal for three stations.** [Schematic](../../../electronics/drawings/Inverter-Schematic.pdf#page=17) · [Change summary](../../../electronics/Inverter/Simplification.md) · [Master replay](master.py) · [Independent net check](inverter.py)

The upstream keyed station S03 decides when the bank is ready to supply the removable inverter. There is no readiness lamp. S03 controls permission for DC power. The appliance still has its own physical power switch. The native circuit has no remote control of the AC outlet.

1. S02 precharges the BUS48 bank. C4 starts its bias and sends voltage and signed current measurements. The existing powered S7 response and execution checks can run before any DC demand. Requiring the master's DC grant to boot these measurements would create a circular dependency.
2. A fresh local START arms the two DC paths while the appliance switch is OFF. R22030 holds PB10 low by default. U2670 requires both local arms and U2202.30 LOAD_REQ. Waiting for S03 leaves the dock coils off.
3. S03 checks fresh, calibrated inverter-end observations, the live source ramp, the enrolled roster and pack headroom. It withholds the permit on a low plateau, an unfinished rise, excess charging current or an existing load. Once the bank settles, a complete valid exchange allows U2202 to assert LOAD_REQ.
4. Only then can the dock check its poles, precharge the appliance input and test the bypass. The 60 mF nominal bank and the input capacitors inside the inverter are on opposite sides of the open DC switches. A stable bank alone cannot establish the state of the appliance or the health of each bank capacitor. The manual switch must remain OFF through local DC_READY.
5. Once admitted, demand may vary. The unloaded admission test ends. Renew permission each epoch while sources and local evidence remain valid. Withdraw on lost permission, reset, missing telemetry, missing RUN or loss of a required station. Require a fresh cold session after withdrawal. No surviving pack may exceed its own envelope. The switch follower cannot prove that AC is dead.

## What counts as settled in the trial

The [model](master.py) uses eight consecutive 1.5 ms observations, matching the existing B8 transfer history length as a trial. It follows the **current commanded reference**. In this replay the reference changes from 47.6 to 48.85 V. A 47.6 V plateau before the live ramp is insufficient even though its slope is small.

* The calibrated [bank error estimate](../../../electronics/Inverter/BankError.csv) uses 45.09 mV of a 75 mV trial budget, leaving 29.91 mV for indicated mismatch. The eight sample span is limited to two bank ADC steps, about 29.38 mV. The untrimmed 206.97 mV case cannot support this decision.
* The [current screen](../../../electronics/Inverter/Current.csv) allows one LOAD code about zero and one SUM code around expected idle bias plus leakage and bleeders. At 48.85 V that idle prediction is about 0.23 A. C4 observes AUX locally. The existing observation frame carries SUM and LOAD only. Untrimmed current errors exceed a code. Model accuracy, installed calibration, missing or leaky capacitors and sensor bias need independent checks. High current with a flat bus must not count as charged.
* These are sensitivity inputs for a startup test. They set no pack, thermal or power limit. The model assumes valid sensors and an independent source entitlement. It cannot qualify the hardware or infer pack headroom from bus voltage.

## Proposed message change

Use the existing 32-byte CAN FD OFFER at ID 0x040. In **zero-based byte 24** reserve bit 7 for one epoch of DC permission. The low seven bits retain station count. N3 waits with 0x03 and provisionally allows with 0x83. The marker is covered by the existing frame CRC and the offer token echoed by COMMIT. Unused station slots remain zero. No new message, pin, supply or clock wire is needed.

The [old B5 decoder](../network/round.c) checks the whole count byte and rejects 0x83. All participants must agree on the new protocol before use. C5 must validate sender, current session, roster, observation binding, sequence, CRC, complete votes and commit, both pulse shapes and expiry before applying the marker. A CRC cannot authenticate the master. A missed renewal must fail closed even if no further frame arrives. The host fixture uses fixed test identities and duties and supplies completion and health as test inputs. It exercises the proposed encoding, altered frames and the C4 pin model, not target code, bus scheduling or station actuation.

Raw RUN recency expires at 1,730.56 µs nominal, while execution must advance inside each nominal 256 µs timeout. A valid 1,500 µs pair cannot renew the execution watchdog on its own. A wider negative pulse ending at the correct time can renew a raw timer. The [64-corner comparison](inverter.py) exercises both facts. Do not apply these settings to the earlier four-station 2,000 µs frame schedule.

## What the delayed pickup changed

The [earlier schedule](../../../electronics/Inverter/Pickup.csv) connects a 450 W appliance load while the model is still using the small startup increments. In two cases the appliance input reaches the 45 V upper alarm boundary within 7.95 and 10.85 ms. This is a functional alarm screen, not a battery damage threshold.

The delayed replay shifts only the dock and appliance sequence. The station controller still runs the same B6 schedule. With the live ramp available at epoch 11499 the eighth accepted observation arrives at 11506. DC starts at 11507 and the load step at 14074. Those numbers describe one simulation, never a programmed wait. In the 70 mΩ, 91% efficiency, 10 mF assumed appliance input trial, the two 120 Hz phases give **45.29 and 45.63 V** minimum at the appliance, sampled every 50 µs over 270 ms. This is 450 W at the appliance. The [breaker and cord loss estimate](../../../electronics/Inverter/Outlet.csv) leaves 447.89 W at the outlet at 116.4 V and 30 mΩ wiring.

**The bypass remains conditional.** The shifted replay assumes K2403 makes. Its sampled match lasts about 311 ms nominally and 217 ms including the ±10 mV challenge, below the 420 ms slow dwell case. The local circuit must refuse an unproved bypass. Validate the actual timing, switch behavior, input capacitance and source transient before crediting startup or battery removal. Keep all commissioning holds open.

Run from the repository root with the KiCad 9 and B6 build dependencies.

~~~sh
python3 -B verification/distributed/review/master.py
python3 -B verification/distributed/review/inverter.py
python3 -B electronics/Inverter/check.py --check
python3 -B electronics/Interconnect/check.py --check
~~~
