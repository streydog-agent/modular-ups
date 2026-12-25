# Connectivity audit • L3.2

Reproduced with KiCad XML netlists from all three project roots. These checks cover schematic topology and population fields. They cannot verify analog behavior, contact opening or safe isolation.

## Battery_L32

- 821 design references, 133 omitted, 3584 checked pin identities, 73 explicit no-connects and 778 connected nets.
- ERC returned zero errors and zero warnings. Every symbol is excluded from board transfer. No ordering authorization.
- Net identities and DNP flags agree with the source declarations and exported BOM. All 141 field connector contacts agree with the schedule.
- Checked both ADC polarities, five distinct return nodes, U401 RTN and SW, breaker sense pads, missing links, hard inhibits, diode polarity, absence of direct capacitors on LEG_H, end-only CAN resistors and empty cap contacts.

## Instrument_L32

- 821 design references, 534 omitted, 3584 checked pin identities, 73 explicit no-connects and 778 connected nets.
- ERC returned zero errors and zero warnings. Every symbol is excluded from board transfer. No ordering authorization.
- Net identities and DNP flags agree with the source declarations and exported BOM. All 141 field connector contacts agree with the schedule.
- Checked both ADC polarities, five distinct return nodes, U401 RTN and SW, breaker sense pads, missing links, hard inhibits, diode polarity, absence of direct capacitors on LEG_H, end-only CAN resistors and empty cap contacts.

## Upgrade_L32

- 821 design references, 64 omitted, 3584 checked pin identities, 73 explicit no-connects and 778 connected nets.
- ERC returned zero errors and zero warnings. Every symbol is excluded from board transfer. No ordering authorization.
- Net identities and DNP flags agree with the source declarations and exported BOM. All 141 field connector contacts agree with the schedule.
- Checked both ADC polarities, five distinct return nodes, U401 RTN and SW, breaker sense pads, missing links, hard inhibits, diode polarity, absence of direct capacitors on LEG_H, end-only CAN resistors and empty cap contacts.

## Interpretation

The default project includes the design interfaces. The instrument project crosses out omitted symbols and keeps the two grounding straps. All three XML files retain DNP nodes because DNP is a population flag. They do not represent a conductive link. W1107 and the trunk links represent intended copper bonds, while NT301 represents the sole AGND star. Distinct node names on opposite sides of a link do not establish galvanic isolation.

Most functional ports are passive logical pins. ERC does not prove driver strengths, timing, internal paths, logic truth tables, sourcing, package numbering, creepage or safe interruption. This comparison also cannot catch errors shared by the specification and generated topology. Independent checks remain open under V01–V38.
