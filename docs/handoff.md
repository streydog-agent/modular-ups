# Modular UPS handoff

## Distributed schematic review

**Paused for owner review on `design/distributed-450`.** The single-watchdog consolidation and 10 V gate supply are part of this design. The [station guide](../electronics/drawings/Station-Blocks.pdf) and the [Control](../electronics/Control/Blocks.pdf) and [Power](../electronics/Power/Blocks.pdf) diagrams describe [2f58982](https://github.com/streydog-agent/modular-ups/tree/2f58982). See [8874ff5](https://github.com/streydog-agent/modular-ups/tree/8874ff5) for the superseded switcher. Preserve all open links and keep main and the physical design unchanged. No buying, layout, programming or energization.

A separate contributor selected U8201 and implemented Power. The coordinator updated Control, the board interface, review calculations and drawings. KiCad XML and the drawing indexes agree on 455 Control and 290 Power references covering 1,775 pins. The [31 terminal pairs](relay-pairs.csv) each appear once on the portrait connection pages. Reconcile both editable drawings and their PDF indexes with the [39 schematic sheets](../electronics/drawings/README.md) after any further change.

The owner accepts the residual risk of a bad decision with valid heartbeats. **One hardware watchdog** covers loss of progress in either processor. Do not add duplicate safety logic solely to detect live erroneous execution. Require current evidence before changing scope. U1802 owns the digital sequencing. The MCU reads the loop. U1859, U1880 and U711 physically withdraw the eight external commands on lost progress. Manual START or PB9 can keep auxiliary power up.

* Control has 267 fitted positions and Power has 232 including the chassis resistors. The new gate circuit uses eight fitted parts, down from 28. Check [J570/J670](relay-pairs.csv) before every interface comparison. Older versions used the new logic wire for gate voltage. Never mix them.
* [Gate bias](../electronics/Power/Limits.md#local-gate-supply) uses the 10 V TPS7A25. J570 returns its PG status. U8200 is removed. The internal LM5170 VCC cutoff handles a severe collapse. Verify shutdown, precharged restart, D8201 cold drop and hot leakage, FPGA pin pulls and the loss of the independent high-voltage indication. The [sequence model](../electronics/Control/Sequence.md) checks a sustained level and cannot prove a fresh PG edge. Keep R91701 open.
* The station uses one 5 V regulator, 3.3 V clock interface and common P2. C1 and C4 in the clock harness have no local connection. Verify broken P2, common-mode transients, contact operation at 3.3 V and loop measurement accuracy. Preserve all [physical holds](../electronics/Control/Sequence.md).
* [Host code](../firmware/controls/interlock.h) checks loop samples and consumes one progress event per acquisition, control and output epoch. No MCU peripheral driver is installed. Check real execution time and jitter relative to U1859 on [#115](https://github.com/streydog-agent/modular-ups/issues/115). The FPGA trial estimates 1,163 of 1,280 logic resources. Default logic forces all 16 outputs low. Placement, I/O constraints, timing and bench evidence remain open.
* Verify current, pickup, recovery, relay travel and the response to missing permission on [#143](https://github.com/streydog-agent/modular-ups/issues/143). Check battery limits, reverse-feed, cooling, inactive nodes and the 450 W operating case before system signoff. The [independent system review](https://github.com/streydog-agent/modular-ups/issues/116) remains open.

## Reproduction

Run from a full Git checkout with Python assertions, KiCad CLI 9 and footprint libraries, Icarus Verilog and Yosys with MachXO2 support. The [network tests](../firmware/controls/network/README.md) check 56 distributed terminals separately from the original TCAN fixture. The [central assembly](../electronics/distribution/Assembly/README.md) replays its historical schematic from Git.

```sh
python3 -B electronics/Power/check.py --check
python3 -B electronics/Control/check.py --check --full
python3 -B electronics/Interconnect/check.py --check
python3 -B electronics/Inverter/check.py --check
python3 -B verification/distributed/review/power.py
python3 -B verification/distributed/review/control.py
python3 -B verification/distributed/review/characterization.py
python3 -B verification/distributed/review/inverter.py
sh firmware/controls/test.sh
python3 -B tools/schematics.py --check
make layout
make check
```

KiCad 9.0.2 ERC and the drawing comparisons pass. Control rejected 221 wrong pins and seven forced closures. The harness rejected 91 miswirings. The watchdog cases include stopped CPU progress and stopped FPGA clock. The dry checks leave the physical and target timing holds in place.

The optional full Arm network run (`python3 -B firmware/controls/network/check.py --check`) differs at the historic Processor.csv fixture with Arm GNU 14.2.1. The same result occurs on clean 469d96c. Three-station prepare_trial executes 23,731 instructions versus 16,912 recorded and reaches 3,688 bytes of stack versus 2,968. This older fixture does not include the new progress path. The host run passes. Keep the discrepancy visible and measure actual application timing separately.
