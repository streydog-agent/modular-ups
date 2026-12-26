# Modular 48 V battery power system

**Schematic design specification • Revision D • 24 December 2026**

**Historical baseline.** [Current requirements](requirements.md#auxiliary-power) and the [shared-rail handoff](../electronics/distribution/README.md) supersede the auxiliary distribution, isolation, power connector and return assignments below on this branch.

Revision D superseded A through C. Each numbered section matches one PDF page. For the revised interfaces read §§03, 05, 34–38 and 46–56. Use §§28–31, 43 and 55 for design reviews. All hardware validation remains open.

## 01. Design brief

Build a discharge-only system with one current-controlled boost module per independent battery. A single supervisor regulates 48 V. Target **1,500 W continuous combined useful output** through one interchangeable AC assembly and two 12 V sockets. Admit only the load the installed sources can sustain. A 3,000 W derivative requires new power hardware.

```mermaid
flowchart TD
  B["Independent battery"] --> H["Fused Kelvin harness"]
  H --> P["Port disconnect and precharge"]
  P --> C["Protected boost module"]
  C --> T["Fused branch to through pair"]
  T --> V["Distribution and outputs"]
  H --> S["Isolated start supply"]
  V --> A["12 V auxiliary trunk"]
  S --> A
  A --> M["Module safety and control"]
  A --> R["Head supervisor"]
  R -.-> M
  M -.-> C
```

### What the schematic must deliver

- **Modularity** • One head, 1–16 identical self-supporting converters and a coded end cap. Amphenol Floating Mate 4+12 carries the through bus, isolated auxiliary supply and signals. No rack or external backplane.
- **Availability** • Exchange one battery only after transfer and positive isolation proof. Its converter stays docked. Lock out and discharge the entire chain before any dock, cap or converter change.
- **Source limits** • Preserve floating contact monitors and both raw jaw temperatures. Require a verified battery profile. A pulse test cannot certify a counterfeit pack.

### How to use this specification

| Design question | Required sections | Tests |
|---|---|---|
| Can it safely draw current? | 04–22 and 39 cover metrology, startup and both switch faults | V01–V14, V18 |
| Can it run a load? | 23–27 and 40–42 cover budgets, dynamics and hardware output limits | V15–V17, V19–V21 |
| Can a pack be exchanged? | 34–38, 45 cover power, wiring, permissions, sequence and messaging | V22–V26 |
| Can it dock outdoors? | 46–54 define mounting, ingress, electrical checks and service | V27–V38 |

> **Release status** • Schematic capture and analysis only. All component selections and limits need verification. No prototype, safety certification or measured continuous rating is represented here.

## 02. Operating envelope and power targets

| Parameter | Revision D design point | Treatment |
|---|---|---|
| Internal bus | 48 V ±1% settled, 46–50 V operating window | S01 source boundary 70 A and 3,220 W. Schedule at most 64 A and 2,944 W, including tracking error. See §§17, 40–41 |
| Source count | 1–16 installed modules | 14 in the worked example. Qualify length and ordering independently. No 32-module chain in this release |
| Module input | 10–32 V engineering envelope | Qualify cold start at 11–31.5 V and continued operation at 10.4–31.5 V. Apply §21 and tighter battery limits |
| Outlet capacity | Two 12 V sockets and one AC variant | 1,500 W continuous maximum shared across outlets. Respect VA, per-branch, source and thermal limits |
| Module ceiling | 10 A average input, 240 W delivered, 5 A bus contribution | Enforce all three limits independently, with tolerance margin |
| Battery types | Qualified flooded or AGM lead-acid, protected LFP | Exact cell count, cutoff and ratings from verified pack profile |
| Environment | Dry 20–30 °C bench for first tests | Sealed module and head targets in §52. No outdoor, mains or vibration qualification yet. Keep batteries and inverter within their separate limits |
| Direction | Source only into nonregenerative load | Halt if external equipment drives bus high. No charging or regen sink |
| Housekeeping | Shared isolated 12 V for safety. Local 10.5 V ±5% for power stage | S05 keeps controls live after a pack leaves. Local drive turns off. Count all losses once |

### What 1,500 W requires

At the candidate 80% outlet efficiency and 100 W total fixed allowance the head supplies 1,975 W, or 41.15 A at 48 V. After 10% recovery reserve, require at least 2,194.45 W of bounded continuous source capacity. This is 47.71 A at 46 V. RMS and instantaneous branch ratings are higher. See §§23, 40–41.

Use **twelve sources holding 24 V and two holding 12 V**, each eligible for a 9 A command, for the reference calculation. With the conservative example bounds in §40, even losing one 24 V pack leaves 2,255.62 W. This is conditional on net delivery after joint losses and on §§41, 49–50. A changed source order can revoke the exchange.

### The original three-source example

24 V × 10 A + 24 V × 8 A + 12 V × 6 A gives 504 W at the posts. At 90% conversion the gross bus contribution is 453.6 W. Even the original 480 W DC request would require 95.24% before reserve. The simplified Rev D budget permits about 247 W useful before additional tolerance reductions. Recalculate with actual approved commands and overhead.

> **Scope** • Never directly parallel packs. Require standalone sources and the common-negative checks in §03. Reject 36 V packs, series taps, vehicle-connected batteries, regenerative loads and unrestricted hot removal.

## 03. Schematic project and ownership

Use hierarchical KiCad by default. Draw one reusable source, one head, one cap and the battery harness. Instantiate H02 inside every M01. A and B refer to sides of the same product. Sheet IDs and pin aliases below are logical. See §47 before footprint release.

| Drawing / sheet | Capture scope | Required boundary nets |
|---|---|---|
| H01 • terminal assembly | Both jaws, taps, NTCs, source limiters, fuse and strain relief | J101, J102, J103 per §05 |
| M01 • module root | Connectors, test points, net classes, domain map | BAT_RAW, PGND, BUS_TAP, RUN_OK |
| M02P / M02N • clamp ADC | Two instances of one floating front end | K, J, TH, TL, isolated SPI, DRDY |
| M03 • metrology | Post voltage, raw voltage, current, LV and HV dividers | VPOST_A, VRAW_A, IBAT_A, VLV_A, VHV_A |
| M04 • disconnect | Input breaker, precharge, bypass, inrush verification | BAT_RAW, PROT, LV_IN, FRONT_OK |
| M05 • power stage | Boost, passive guard, local storage, disconnect | LV_IN, LEG_H, HV_LOCAL, K_OUT, BUS_TAP |
| M06 • interlocks | Comparators, watchdogs, proof timers, latch | HARD_OK, FAULT_N, PROOF_OK, PATH_OK |
| M07 • control and power | MCU, analog supplies, DAC, CAN FD and service pads | V10_AUX, V5, V3V3, CMD_A, CANH/L |
| S01 • distribution | Fused branches, source shunt, bulk, brake and load switch | BUS48, BUS_RET, LOAD_P/N |
| S02 • supervisor | Voltage loop, power admission, trip, CAN | RUN_A/B, HEALTH, DOCK_OK, CANH/L, STOP_N |
| S03 • accessories | DC/DC and two protected sockets | ACC48_P/N, ACC_A_*, ACC_B_* per §25 |
| S04 • inverter | DC branch and external safety assembly | INV48_P/N, INV_TRIP, AC_PROOF per §§26–27 |
| H02 • internal trunk | J105A/B, power tees, fuse, latch and temperature proof | SRC_SUM, BUS_RET, AUX12/R, DOCK_F/R |
| M08 • battery port | Force and sense isolation, isolated starter, release interlock | K_PORT, K_SEN, K_START, SAFE_OFF, RELEASE_OK |
| S05 • auxiliary | Start OR, normal feed, hold-up, protected tees | AUX12, AUX_R, AUX_OK, RUN_FEED_OK |
| S06 • safety | Two RUN transmitters, health and dock loops, stop | STOP_N, RUN_A/B, HEALTH, DOCK_OK, RACK_TRIP |
| H03 / H04 • ends | Head outlet J106 and passive coded terminator J107 | §§47–48, no bypass plug |

### Electrical domains

K_PORT connects the black force lead to PGND only at a locked battery port. PGND joins BUS_RET through a rated power return. Admitted battery negatives become common. Only use standalone batteries whose external connections can tolerate that bond. Reject series taps, connected vehicles, grounded chargers, shared BMS paths and source combinations with another return circuit.

Keep SENS_P_GND and SENS_N_GND independent of each other and PGND. Isolation on these two ADCs addresses measurement common mode. The main power path remains nonisolated. Keep the accessory secondary, inverter telemetry and service paths isolated. Avoid unintended return currents. Use isolated debugging and differential probes.

**Naming** • Prefix ports by sheet instance. Only the supervisor has system-wide control. Define FRONT_OK as the qualified U401 status used in §15. STOP_N is the normally closed emergency loop input at S02. S06 removes both RUN channels and load permits on stop. Instance-qualified nets must never join unrelated battery positives. The power isolation boundaries are defined in §§34–37.

## 04. Clamp assembly and electrical taps

### H01 • make two mirrored assemblies

| Part per module | Qty | Requirement |
|---|---|---|
| Mueller BU-111-2 and BU-111-0 | 1 each | Red positive, black negative. Brass jaws, electrically separate, 25 mm opening, catalog rating 50 A [1] |
| Vishay NTCLE413E2103F106A | 2 | 10 kΩ at 25 °C, ±1%, B25/85 = 3435 K, 3 mm maximum body, insulated leads [2, 3] |
| Source resistor pairs | 6 pairs | One pair per K, J and V tap on each clip. Place at the jaw end inside a protected pod |
| Terminal protection | 1 set | Positive DC fuse holder adjacent to red jaw, strain relief, shrouds, retained sensor and cable sleeve |

```mermaid
flowchart LR
  POST["Battery post"] --> F["Force jaw"]
  POST --> S["Sense jaw"]
  F --> POWER["Power wire"]
  F --> J["J tap via resistors"]
  S --> K["K tap via resistors"]
  S --> V["V tap via resistors"]
  S -.-> T["Insulated NTC"]
```

Connect the high-current wire to one jaw only. Take J directly from that same metal near the post contact, upstream of the fuse, crimp and cable. Land K and V separately on the other jaw. Both jaws must contact the same post. Never bridge them with solder, a braid, a mounting screw or conductive adhesive. Verify terminal fit on real post geometries. The post connection follows four-terminal measurement practice [17].

**Why six wires** • With only five wires the divider would have to share a low-level lead in this circuit. A divider drawing 60 µA through 10 kΩ of wire protection would create a false 600 mV drop. A sixth wire gives the divider its own resistor chain. K and V still share the sense-jaw-to-post interface, so a dirty sense jaw can bias both. Reject unstable readings.

Bond the bead to the back of the sensing jaw close to its teeth with a thin, electrically insulating, thermally conductive adhesive. Leave the bite area clear. Insulate both leads against abrasion and acid, provide a flex loop at the hinge, strain-relieve the harness and check full opening. The NTC has no intentional metal-to-lead connection.

**Build a coupon first.** Record jaw contact points, thermistor location, adhesive thickness, polarity and wire exit in the drawing. Verify grip after the harness is flexed. Check repeatability across at least ten removals and reattachments before releasing a batch.

## 05. Battery harness and dock wiring

Use locking, keyed, shrouded battery connectors. Freeze battery connector families separately. J104 is an internal branch boundary. J105A and J105B carry the through conductors. Labels P1–P4 and S1–S12 are circuit aliases until the drawing checks in §47.

| Terminal | Net | Landing and direction |
|---|---|---|
| J101.1 | PORT_P | Fused red force. Route through port isolation to BAT_RAW. Separate selectable black-start tap before K_PORT |
| J101.2 | PORT_N | Black force through second pole of K_PORT to PGND. No auxiliary return through PORT_N |
| J102.1 / J103.1 | K_P / K_N | Dedicated sense jaw through two 4.99 kΩ resistors to contact ADC |
| J102.2 / J103.2 | J_P / J_N | Force jaw local tap through two 4.99 kΩ resistors to contact ADC |
| J102.3 / J103.3 | V_P / V_N | Sense jaw second tap through two 10.0 kΩ resistors to post amplifier |
| J102.4 / J103.4 | TH_P / TH_N | Thermistor high lead to corresponding floating divider |
| J102.5 / J103.5 | TL_P / TL_N | Thermistor return to the same island only |
| J104.1 / .2 | BUS_TAP / PGND | Internal short branch. K_OUT to F_TAP and dedicated return to the tee. See §34 |
| J105A/B P1 / P2 | SRC_SUM / BUS_RET | Continuous paired high-current trunk. Head shunt and bank stay in S01 |
| P3 / P4 | AUX12 / AUX_R | Separate, isolated 12 V safety trunk and return. Bidirectional feed location per §35 |
| S1 / S2 | CANH / CANL | Continuous twisted pair, short isolated taps. Only H03 and H04 terminate |
| S3 / S4 | RUN_A+ / RUN_A− | First differential permission pair to isolated receivers |
| S5 / S6 | RUN_B+ / RUN_B− | Second differential permission pair. Independent returns |
| S7 / S8 | HEALTH_F / HEALTH_R | Forward via dual healthy contacts and latch proof. Unbroken return from H04 |
| S9 / S10 | DOCK_F / DOCK_R | Independent hardware closure loop through mechanical interlocks. H04 code differs from HEALTH |
| S11 / S12 | NC / NC | Leave both cavities empty and insulated. No shield, ID strap or power |

Pass all J102/J103 circuits through K_SEN before the electronics. See §§34–37 and 45. J105A faces the head. J105B faces the cap. No AC, PE, battery positive or accessory outlet power enters the dock.

### Harness construction

- Use twisted K/J pairs and twisted TH/TL pairs. Route V_P and V_N together from the harness split. Mark red and black signal plugs with incompatible keys. Avoid connector pins that could mate with force contacts.
- Use ≤1 m per force lead, starting at 12 AWG flexible copper if the termination accommodates it. Verify with manufacturer and sample. For a 2 m loop at 5.2 mΩ/m, estimate 104 mV and 1.04 W at 10 A before joints. Specify an approved pigtail transition if needed.
- Size each tap resistor for voltage, pulse and single-short dissipation. At 32 V on a remaining 4.99 kΩ resistor, loss is 0.205 W. Start with flame-resistant 0.5 W parts, verify enclosure temperature and faults. Protect both NTC wires against accidental live contact per §07. No long unprotected thin conductor may leave a jaw.
- Attach or remove only with §37 release proved and current verified zero. Keep clamps mechanically secured and segregated. Require a bolted connection redesign for unattended or moving installations.

## 06. Floating contact measurements

### M02P and M02N • repeat once per clamp

Use an ADS1220 and ISOW7741 with isolated power per clamp [4, 5]. It lets each pair float at the actual post potential, including a negative post sitting below PGND due to cable loss. Do not tie the two floating returns together.

| Circuit | Schematic instruction |
|---|---|
| Power and data | ISOW7741 VDD = 5 V, VIO = 3.3 V. VSEL to GND2 for 3.3 V. Link VISOOUT to VISOIN per TI. Join local ground pins on their own sides. Place 10 µF, 1 µF and 10 nF at each VDD and VISOOUT. Place 100 nF each at VIO and VISOIN [5, pp. 47–52]. Put 10 nF parts within 1 mm. Verify effective values, ripple, startup and clearance |
| SPI | Separate ports per island. Forward CS_N, SCLK, DIN. Return DOUT through ISOW7741 with a local pull-up and CS_N high by default. Return dedicated DRDY via a separate fast isolated channel. Keep MCU returns separate. Verify default states and timing under rail loss |
| Contact polarity | Positive AIN0 = K_P, AIN1 = J_P. Negative AIN0 = J_N, AIN1 = K_N. Both read positive during discharge |
| Bias | Local AVDD/2 from equal 10 kΩ resistors bypassed with 1 µF. Bias AIN0 and AIN1 to this midpoint through separate 1.00 MΩ resistors. No other DC reference to the post |
| Filtering and protection | Place 10 nF C0G differential across AIN0/1 and matched 100 pF to local return. Fit opposite low-leakage silicon clamp diodes across the pair. Add rail clamps and a defined sink for unpowered fault current. Verify leakage, headroom and fault energy |
| ADC | AVDD and DVDD = local 3.3 V, AVSS and DGND = island return. Bypass each pin locally. Use internal oscillator. Use AIN2 for NTC. Reserve AIN3 for diagnostics. Follow [4] for unused references and clock |

### Signal budget

The two 9.98 kΩ source paths and two 1 MΩ bias resistors give nominal differential gain **0.990119**. The differential pole is about 805 Hz. With internal 2.048 V reference and gain 32, full scale is ±64 mV at ADC pins. A 100 µΩ joint at 10 A produces 1 mV before attenuation. Calibrate the complete harness at zero and multiple drop levels.

At a 32 V differential fault the two resistor chains limit current to roughly 1.6 mA if both are intact. Prove every single-ended, reversed, powered-off and disconnected case separately. The ±10 mA absolute pin-current specification is a damage boundary.

**Error allocation** • Even 1 nA of unbalanced leakage through 9.98 kΩ creates ~10 µV, 1% of a 1 mV signal. Account for clamp diode leakage, bias mismatch, PCB contamination, thermal EMFs, ADC noise and converter common-mode current. Test hot and cold. Guard and clean both input pairs. Add a pin-to-pin shorting fixture at the jaw end for measuring system offset.

## 07. Thermistor measurement and diagnostics

### M02 • repeat on each isolated supply

Use a continuous ratiometric divider. Connect local AVDD through a 20.0 kΩ, 0.1%, low-drift pull-up to node T_DIV. Connect T_DIV to TH, the NTC chain to TL, then TL to the corresponding local return. Insert **one 4.99 kΩ, 0.1% protection resistor in each bead lead** in the harness pod. Add a 100 nF capacitor at T_DIV and a low-bias rail-to-rail buffer before AIN2, with 100 Ω and 1 nF at the ADC. Verify open/short readings including buffer saturation.

Insulate the bead and both thermistor wires from both jaws. The two resistors limit current from a bead-to-metal failure. Verify voltage and 0.5 W component ratings against the installed harness fault model. A cut cable can bypass them. Use separated shrouded contacts, input current limiting and clamps at the board, including the TL return where exposed. Include any added series resistance in R_SER. Do not use the isolation barrier as the sole wire protection.

```text
q = V(T_DIV) / AVDD = positive_ADC_code / 8388608
R_SER = 9980 ohms + measured extra series resistance
R_NTC = 20000 * q / (1 - q) - R_SER
```

| Simulator condition | Nominal R_NTC | Nominal q | T_DIV at 3.3 V |
|---|---|---|---|
| Bead short | 0 Ω | 0.33289 | 1.099 V |
| 0 °C | 27,348 Ω | 0.65113 | 2.149 V |
| 25 °C | 10,000 Ω | 0.49975 | 1.649 V |
| 50 °C | 4,158.3 Ω | 0.41415 | 1.367 V |
| 60 °C | 3,019.7 Ω | 0.39393 | 1.300 V |
| Open lead | Infinite | Near 1 | Near 3.3 V |

Use Vishay Table 3 [2] and interpolate log resistance versus reciprocal absolute temperature. Use B25/85 only as an approximation. At 25 °C the bead dissipates about 68 µW. Characterize bias on the bonded assembly. Flag rail codes, q outside the calibrated range, stale samples or implausible jumps before converting. A short across the harness downstream of the pod may read near zero.

### Independent protection

Use a comparator window on buffered T_DIV to catch open, short and uncorrected overtemperature even if acquisition stalls. Convert the selected raw limit through the divider equation and include worst-case tolerances. Route a continuously asserted TEMP_OK across a separate optocoupler per island. Loss of island power or a broken signal must remove permission. Set thresholds by validated profile and monitor a separate ambient probe outside the power-stage airflow. Table rows are test points only.

## 08. Sampling and proof of fresh data

### M02 and M07 • one independent stream per jaw pair

Use normal-mode single shots at 330 SPS, SPI mode 1 at 500 kHz. Bring back the dedicated DRDY signal through a separate isolator for each ADC. Use a fail-high input and capture both edges. DOUT carries data only. Keep DRDYM = 0 and use the same MUX and signed scaling on both clamps after the physical polarity swap in §06 [4].

| Mode | Registers 00h to 03h in hex | Function |
|---|---|---|
| C • contact | 0A 80 00 00 | AIN0 minus AIN1, gain 32, PGA on, 2.048 V |
| B • challenge | 01 81 00 00 | Same pair, gain 1 bypass, 10 µA burnout on |
| T • thermistor | A1 80 C0 00 | AIN2 against AVSS, gain 1 bypass, AVDD reference |
| Z • self-test | EA 80 00 00 | Internal midpoint short, gain 32. Startup and service |

### Acquisition contract

1. With power paths off, reset, verify register access and run Z. Prove an external zero separately. Power-up conversions and every WREG restart are untrusted [4, §8.4]. Write and read back all four configuration bytes on each change. Flush any ready result, discard prior edges and clear pending capture. No writes within a token. A failure invalidates the stream. Keep both islands synchronized using separate SPI controllers or equivalent verified timing.
2. Only the final explicit START/SYNC after readback starts the timed token. Require DRDY seen high and then a new falling edge in its conversion window. Read 24 bits with DIN low while selected. Confirm the return high, retire the token and check register integrity. Reject missing, early or duplicate edges, overruns, saturation and readback errors. Never refresh timestamps from a loop iteration or a cached sample.
3. Use eight 5 ms slots per 40 ms frame on each island. Run **C C B B C C T T**. Discard the first shot of each pair for settling. Keep the second. Use §22 to qualify both retained C results with B. Never include B or discarded data in resistance or temperature calculations.
4. At 4.096 MHz, 12,562 clocks take 3.067 ms, plus up to 50 µs oscillator wake time [4, Table 8-4]. Budget SPI, clock tolerance, multiplexer recovery and isolation delay within the slot. At 500 kHz allow 0.32 ms for 160 serial bits. Permit no implicit conversion to retire a token. Scope the valid window and prove operation at both temperature corners. Do not silently drop challenges to recover time.

One frame yields one qualified contact pair and one temperature per clamp, nominally 25 frames/s. Characterize noise at this rate. Average only valid observations and retain raw peaks. Require temperature age below 100 ms and the independent proof deadlines in §22.

> **Failure response** • Both data paths must be valid for a slot to run. A stuck DOUT can pass a zero measurement. Nonzero register readback, live challenge amplitude and the separate DRDY handshake must all pass before renewing permission.

## 09. Post voltage and current acquisition

### M03 • signals referred to module AGND

Use a precision differential amplifier for post voltage. Build each input leg from 20.0 kΩ at the harness plus 460 kΩ on the board, for 480 kΩ nominal. Connect V_P to the noninverting input through its leg and V_N to the inverting input through its leg. Add 20.0 kΩ from a buffered 1.650 V midpoint to the noninverting pin and 20.0 kΩ feedback from output to the inverting pin.

```text
VPOST_A = 1.650 V + (Vpost_positive - Vpost_negative) / 24
VRAW_A  = 1.650 V + BAT_RAW / 24
IBAT_A  = 0.250 V + (100 V/V * 0.001 ohm * I_bat)
```

Duplicate the difference stage with full local 480 kΩ legs for BAT_RAW against PGND. Use matched ratios ≤0.05%, bias current ≤1 nA over test temperature, low-offset RRIO amplifiers, equal compensation capacitors and protected 3.3 V ADC drivers. With correct polarity, 10–32 V maps to 2.067–2.983 V. A reversed 32 V maps to 0.317 V. Check amplifier common mode, saturation recovery, injection and unpowered rails independently.

| Monitor | Implementation target |
|---|---|
| IBAT_A | INA241A4 at 3.3 V across breaker shunt R_SNS, IN+ upstream, IN− downstream. Both REF pins to buffered 0.250 V. Use separate Kelvin routes from the breaker. Confirm [6] input limits during reversal |
| VPROT_A, VLV_A, VHV_A, VBUS_A | 2 × 95.0 kΩ high, 10.0 kΩ low, ratio 1/20. Buffer, low-pass and protect. Split upper resistors for voltage rating. 48 V gives 2.400 V, 60 V gives 3.000 V |
| IOUT_MON | Secondary inductor monitor from M05. Compare with IBAT_A only after capacitor currents settle |
| Filtering | Branch the raw current amplifier to a fast comparator before filtering. Use 1 kΩ and 10 nF as telemetry starting values, synchronize sampling and verify aliasing. Use separate fast path for peak capture |
| Calibration | Check Vpost at ±12 V, 0, 24 and 32 V. Check shunt at 0, 1, 5 and 10 A. Record offset, slope, temperature and serial number |

The shunt excludes the starter and monitors. Add their separately measured currents to the source limit and joint-heating calculation. Never use it alone to prove release or precharge completion. A nominal 12-bit 3.3 V ADC gives about 19.3 mV per post code and 8.1 mA per current code. Reserve a high-resolution differential ADC for VPOST_A versus midpoint. A 2 A step across 5 mΩ is only 10 mV.

**Precision option** • For battery estimation populate a third, locally referenced ADS1220. Drive AIN0 = VPOST_A, AIN1 = buffered midpoint. Use gain 1 with PGA bypass, internal 2.048 V reference. Calibrate offset and gain end to end and set a ≤1 mV repeatability goal at the posts for a stable plateau.

**Open V wire** • With power disabled, switch a weak diagnostic pull onto each V tap individually at the harness connector. For example, a properly rated reed contact and 1 MΩ to 3.3 V produce distinct loaded and open responses. Test at both polarities. Release pulls before measurements. Under load verify VPOST versus VRAW with the cable and joint loss envelope. A mismatch or indeterminate result inhibits the slot.

## 10. Input disconnect and fault interruption

### M04 • terminal-to-capacitor path

Order the elements as red force jaw, F_SRC, PORT_P, K_PORT positive pole, BAT_RAW, QH, QD, R_SNS, PROT, precharge or bypass, LV_IN. Return via the paired negative port pole. M08 independently isolates the starter and all instrumentation. Do not merge PROT with LV_IN in the netlist. Fit a test-only, touch-safe, fused electronic-load port at LV_IN for the converter-unpopulated prototype.

| Element | Capture instruction |
|---|---|
| F_SRC | Locate at battery positive with shortest possible protected stub. Evaluate 15 A class as a candidate only. Select DC voltage and breaking rating above worst pack fault and coordinate time-current and I²t with every wire, terminal and switch [10] |
| U401 | LM74930-Q1 in common-source cutoff configuration [7, Fig. 8-1]. QH drain to BAT_RAW, QH source and QD source to node MID. OUT and A at MID. QD drain to C at upstream shunt pad. HGATE to QH, DGATE to QD |
| R_SNS | 1.00 mΩ 4-terminal, ≥1 W, ≤1%, ≤50 ppm/K. C side through 50 Ω to CS+, downstream pad to CS−. ISCP to C for nominal 20 mV short detection. Independent INA sense pair. Confirm transient filter against [7, Fig. 7-7] |
| Circuit breaker | R_ILIM = 43.0 kΩ seed gives ~14 A by [7, Eq. 3]. TMR 68 nF with 100 kΩ parallel latch option. Strap MODE high when enabled. OVCLAMP grounded for cutoff. FLT open drain with 3.3 V pull-up into latch. No automatic restart |
| Supply and gates | Implement VS reverse and transient protection, CAP-to-VS pump, gate slew, MID bypass and A-to-VS protection per [7]. Size effective pump capacitance ≥0.1 µF and ≥10 × combined Ciss. Use suitably rated FETs with measured safe operating area |
| Window and pad | Use separate VS-fed UV and OV ladders in §21. Leave SW pin 3 open for this connection. Keep U401 RTN electrically floating, including all PCB layers. GND stays connected [7] |

**Check before release** • Verify VS drop and startup at the lowest voltage, all input limits under reversed clamp attachment, induced cable transients and interrupted current. Do not copy a 200 V automotive example's TVS values. Model the actual loop inductance and clamp below the weakest downstream limit. Add reverse-safe BAT_RAW suppression, protected-side transient containment and snubber footprints.

The breaker covers equipment faults. It can trip far above an individual battery limit. Fit a separate profile-dependent current trip and a source fuse. Require independent VRAW_A and VPOST_A start windows before enabling. Add VLV_A supervision after precharge. With Q_ISO conducting, a disconnected boost gate alone leaves a forward path through the inductor, body diode and D_GUARD.

**Sizing cross-check** • The 20 mV nominal fast threshold corresponds to 20 A on 1 mΩ. The 68 nF timer alone at 85 µA and 1.2 V gives ~0.96 ms for timed overcurrent. Recalculate with the latch resistor, tolerance and fault history. Verify the minimum actual trip above normal peaks and maximum clearing energy below device limits. Resolve TI’s CS+ connection using Fig. 8-1 and layout guidance.

## 11. Precharge and first connection

### M04 • controlled connection to an empty bus

Between PROT and LV_IN fit normally open K_PRE in series with 22 Ω R_PRE. K_MAIN bypasses this pair. Give both DC interrupt ratings, independent drivers, feedback, coil suppression and default-off pulls. Use U401 for fast interruption. K_PORT, K_SEN and K_START follow §§35–37.

With Q_ISO enabled and PWM off, a battery can charge LV_IN and feed R_CS, L501, the high-side body diode, D_GUARD, D_OR and K_OUT to the head bank through H02. Model every reachable capacitor. Keep S03, S04, the run auxiliary input and normal dump off during this step. Keep independent overvoltage protection armed. Supply safety independently.

| Illustrative worst cold bus | Preliminary sizing point |
|---|---|
| Reachable C ≤200 mF, 32 V | Nominal 22 Ω gives 1.455 A initially, 46.55 W, 4.40 s time constant and 22 s for five time constants |
| Energy and timeout | 102.4 J ideal RC loss. Start with ≥200 J pulse and ≥60 W continuous installed rating, independent resistor temperature trip and 32 s maximum. Check the hot repeated-stall curve and minimum R |
| Proof across K_MAIN | Use independent signed Kelvin residual monitor spanning full common mode with protected precision range, own comparator and open-lead detection. Bound all offset, gain, CMR, noise and leakage error |

### Connection sequence

1. With outputs isolated and PWM inhibited verify feedback, local discharge, §20 proof, §22 clamp checks, profile, dock and chain proof (§§48–51), then system permission. Select one verified source, preferably the highest loaded voltage. Confirm its current allowance includes precharge and startup contribution.
2. Prove K_OUT at matched zero or with D_OR reverse biased. Enable and check Q_ISO under §39 protection. Close K_PRE then enable U401. Monitor slope, voltage, energy and direction at every stage. Abort on stall, mismatch, unexpected load, timeout or reverse current.
3. With K_PRE proved closed require **abs(Vmeas) + error ≤ min(100 mV, 4.5 mA × Rmin)** for 100 ms. For Rmin = 21.78 Ω and 10 mV total uncertainty, accept at most 88.0 mV measured. Require stable rails, bounded parallel currents and a separate HV/bus convergence test. A 1 mΩ shunt at 4.5 mA yields 4.5 µV versus ±10 µV initial offset [6] and 8.1 mA ADC steps.
4. Close and prove K_MAIN, then open and prove K_PRE. Verify closure surge, contact bounce and measured bypass drop. Verify that every tap followed the head. Ramp the first boost under current limit into the unloaded bank. Bring up the normal auxiliary supply only after regulation. Add later modules individually with D_OR reverse biased. Recalculate all deadlines from measured C, R, diode drops and bleeds.

> **Never waive the tail test** • Bound precharge-path residual separately from every alternate path. If leakage or a starter prevents convergence, isolate the interfering load or redesign the sequence. A stalled resistor can evade the source breaker.

## 12. Boost power stage

### M05 • one LM5170-Q1 channel per battery

Follow [8, Figs. 8-18 and 9-8] for pin orientation and controller support. Recalculate the magnetics, compensation and stress for this application. Hold DIR low. No buck or reverse-charge command exists in this revision.

| Net | Connection |
|---|---|
| LV_IN / LV_FAST | Reservoir before Q_ISO. Its protected output LV_FAST feeds CSB1 side of R_CS. D_FREE and cutoff follow §39 |
| L_IN | CSA1 side of R_CS, then L501 to SW1 |
| SW1 | L501 end, QL drain, QH_BOOST source, SW1 pin and bootstrap return. Add the §19 transient clamp |
| LEG_H | QH_BOOST drain to D_GUARD anode only, apart from bounded diagnostic and parasitic loads |
| PGND | QL source, local capacitor returns and driver return |
| HV_LOCAL | D_GUARD cathode, all HV bypass and bulk, VIN, D_OR anode and local overvoltage sense |
| BUS_TAP | D_OR cathode through branch shunt and K_OUT to BUS_TAP. Sense after K_OUT. Protect both ends of the branch per §16 |

### First calculation at 100 kHz

Estimate HV_LOCAL = 49 V, plus 0.75 V across D_GUARD. Use 49.75 V at the switching leg for the first estimate. In continuous conduction D ≈ 1 − V_LV / 49.75 and ΔI_pp ≈ V_LV × D / (L × f). The endpoints below are analytical stress cases. Use §21 for operating limits.

| LV_IN | Ideal duty | ΔI_pp at 68 µH | Estimated bus current at 90% and 10 A input, capped |
|---|---|---|---|
| 10 V | 79.9% | 1.17 A | 1.875 A |
| 12 V | 75.9% | 1.34 A | 2.250 A |
| 24 V | 51.8% | 1.83 A | 4.500 A |
| 32 V | 35.7% | 1.68 A | 5.000 A, reduce input to ≤8.33 A |

- Start with 68 µH, verified ≥54.4 µH under bias and hot, ≥12 A thermal current, target hot saturation ≥27 A pending §13. At 90 kHz and 49.75 V, peak ripple is ~2.54 A p-p at minimum L. Include tolerance, synchronization loss, delay and startup.
- Model 100 V N-channel switches at actual gate voltage. Compare hot on-resistance, gate charge, reverse recovery, switching energy and avalanche stress. Use separate ≥100 V guard and OR diodes. Check pulse and leakage ratings per §19.
- Keep all substantial low-side capacitance upstream of Q_ISO. Start with 470 µF at LV_IN and 470 µF at HV_LOCAL, ≥80 V bulk for fault headroom plus low-ESL 100 V ceramics. Check effective capacitance, ripple and temperature. At D = 0.5 and 10 A, local output capacitors can see about 5 A RMS. Parallel parts as needed.

## 13. Controller connection schedule

### LM5170-Q1 • PHP package, verify against [8]

| Pin group | Wiring and first-pass values |
|---|---|
| 6 VIN, 4 VINX | VIN to HV_LOCAL after D_GUARD. VINX is the switched feed for ramps and internal HV divider. Never connect VIN to the low-voltage battery |
| 19 VCC, 18 PGND, 31 VCCA, 46 AGND | 10.5 V ±5% with local 2.2 µF. Feed VCCA through 27 Ω and bypass 1 µF. Single controlled AGND–PGND connection. Solder exposed pad to ground copper |
| 35 CSB1, 36 CSA1 | Protect both pins per §39. Four-terminal noninductive 5.00 mΩ, ≥2 W shunt R_CS. 50 mV and 0.50 W at 10 A. Route symmetrically and provide parasitic-inductance compensation per §9.1.3 of [8] |
| 20 LO1, 22 HO1, 23 HB1, 24 SW1 | Separate 2.2 Ω gate seeds, 10 kΩ gate-to-source defaults. HB1 to SW1 220 nF. VCC through 3.3 Ω and fast ≥100 V diode to HB1. Confirm droop, recovery and ringing |
| 47 OSC, 28 RAMP1, 48 DT | 40.2 kΩ OSC to AGND. VINX through 95.3 kΩ to RAMP1 with 1 nF C0G to AGND. DT via 7.50 kΩ to AGND, nominal 40 ns by [8, §7.5]. Verify actual dead time |
| 42 ISETD, 45 ISETA, 44 DIR | ISETD and DIR to AGND. Buffered command to ISETA. At 20 mV/V and 5 mΩ, nominal current = 4 × V_ISETA A. 2.50 V commands 10 A |
| 10 UVLO, 39 EN1, 43 EN2 | Independent startup and switching permissions with default lows. 3.3 V high. Hold EN2 low. EN1 low resets soft start. Count re-enable delay per §23 |
| 12 SS, 26 COMP1, 30 IPK | Start SS at 22 nF, ~0.88 ms to 1 V. Provide series RC plus parallel high-frequency C at COMP1. IPK 68.1 kΩ seed |
| 9 OVPA, 25 OVPB, 37 IOUT1 | 68.1 kΩ to AGND gives ~53.39 V local trip. OVPB 34.8 kΩ is inactive in boost. IOUT1 to 9.09 kΩ parallel 10 nF, nominal 2.50 V at 10 A |
| 41 SYNCOUT, 33 BRKS, 34 BRKG | External breaker selected. Fit 10 kΩ SYNCOUT to AGND, 20 kΩ BRKG to BRKS and 20 kΩ BRKS to AGND per Fig. 8-18. This disables internal FET self-check |
| 27 nFAULT, 40 SYNCIN, 29 OPT | Level-shift the 5 V fault domain. Use open drain to force shutdown. Ground SYNCIN through removable link in free-run. Strap OPT low |

Before energizing the controller, explicitly resolve unused CH2 pins 1, 2, 8, 11, 13–15, 17 and 38 against the single-channel guidance and record the disposition for each pin. Mark actual NC pins 3, 5, 7, 16, 21, 32. Never tie an unused gate output to ground.

**Pin-level review** • Verify the gate-drive package drawing against the library symbol, including exposed pad and NC pins. Check LO1 with respect to PGND and HO1 with respect to SW1. Use VCC to drive gates, never the MCU rail. Prevent live HV_LOCAL from injecting current into the MCU through IOUT1 or nFAULT when housekeeping is off.

## 14. Protection and loop calculations

### Independent layers

| Layer | Proposed implementation | Verification |
|---|---|---|
| Source profile | Physical threshold card or resistor plug sets current comparator ceiling, UV floor and thermal limits. Unplugged means inhibit | Compare profile ID with voltage and pack record. Verify worst-case levels below pack limits |
| Controller current | Local command clamp, measured shunt feedback and comparator. 0.250 V + 0.100 V/A comparator scale | For a 6 A continuous limit, 0.850 V is the ideal crossing. Subtract sensor, reference, timing and overshoot margin before choosing resistor ratio |
| Inductor peak | 68.1 kΩ IPK, 5 mΩ R_CS, ~15.0 A nominal by Eq. 13 [8] | A first-order extrapolation of the boost limits at the specified test point spans ~12.8–21.7 A. Confirm over R_IPK, temperature, delay and magnetic tolerances |
| Local high side | Independent precision comparator and hardware latch on HV_LOCAL, target 52.5 V. OVPA is backup | Check open D_OR, blown fuse, sudden load removal and local capacitor energy. D_GUARD open needs the SW1 clamp |
| Common bus | Independent BUS_TAP and tee protection, nominal 51 V. Supervisor senses separately. Add §51 fast island protection | Require worst-case cutoff below minimum load and component withstand. Tighten for the chosen load |
| Local input bank | Q_ISO trips independently at R_CS. D_FREE provides the decay path | See §39. Verify latch, signed pin stress and single failures with no bias |
| Other faults | Output branch shunt, board thermistors, gate faults, watchdog and precharge timeout | Fault even when MCU is stopped or ADC reading is stale |

### Inner-loop seed for simulation

Use [8, Eqs. 25–37]. With 68 µH, total series resistance 25 mΩ including R_CS, K_FF ≈ 1/9.6, gm = 1 mS and candidate crossover 5 kHz, the plant pole is 58.5 Hz. Eq. 36 gives R_COMP ≈ 890 Ω and C_COMP ≈ 3.06 µF. Fit tuning footprints and start with those effective values. Recalculate with guard drop, dynamic resistance, K_OUT and capacitor bias.

Eq. 36 suggests C_HF = C_COMP/100. In this example that places the HF pole near 5.85 kHz, close to the target crossover. Compare with 3.3 nF and a lower crossover using Eq. 26 and the full sampled power stage. **Do not freeze compensation from these estimates.** Require measured phase margin ≥50° and gain margin ≥8 dB over intended operating corners.

### Fast shutdown margin

A 470 µF capacitor rising from 49 to 52.5 V absorbs ~83 mJ, only ~0.35 ms at 240 W. The post-trip margin is smaller at a lower effective capacitance. Budget divider settling, comparator, latch, disable delay and remaining inductor energy. Target ≤10 µs from local threshold crossing to gate inhibition. Reject a design relying on the network.

## 15. Interlocks, bias and command path

### M06 and M07 • defaults with no firmware

M08 takes a protected tap from AUX12 via an isolated DC/DC. Keep safety alive locally. Derive 10.5 V ±5% driver and power relay bias by protected battery-side buck-boost after K_PORT (§35). Power K_PORT actuation, sensing and health from the safety domain to avoid a startup dependency. Provide input fusing, polarity protection, filtering, undervoltage supervision, 5 V buck, 3.3 V rail and filtered analog supply. Budget isolator startup, relays, logic, ADC references and driver load. For two 70 nC FETs at 100 kHz the gate term alone is 14 mA. Verify with the final Qg and bias load.

Use STM32G474RE as a candidate controller [9]. Pin-mux two ADC SPI ports and DRDY inputs, DAC output, FDCAN, ADC inputs, watchdog service, relay readback, SWD, clock, fault capture and spare diagnostic pins before committing the package. Isolate the CAN path per §38. TCAN1042HGV [11] is a candidate on the bus side only. Do not allow service tools to power a disabled module through signal pins.

| Signal | Required behavior |
|---|---|
| RUN_OK | Hardware AND of both independently decoded permissions plus a fresh enrolled command and local arm. Open, missing or stuck signals inhibit. See §36 |
| PERMIT | RUN_OK AND supplies good AND both TEMP_OK AND port locked AND profile valid AND watchdog healthy AND PROOF_OK AND PATH_OK AND DOCK_LOCAL_OK AND TAP_OK AND latch clear. Default low |
| EN_FRONT | PERMIT AND Q_ISO_OK AND request AND valid early window per §21 AND K_OUT proven in the power variant. Latch START_OK on entry, then enforce RUN limits. Verify EN threshold |
| HARD_OK | PERMIT AND Q_ISO_OK AND front healthy AND precharge proven AND K_MAIN proven AND K_OUT proven AND run window valid AND no fast trip |
| EN_PWM | HARD_OK AND MCU run request. Require valid driver bias. Gate at driver EN1 with local pulldown. Hold UVLO low for fault/reset. Also force nFAULT low on hard trip |
| CMD_A | DAC through low-offset buffer, hardware maximum clamp and default-off analog gate to ISETA. Add 100 Ω/10 nF starting filter and active discharge when disabled |
| FAULT_N | Latched local fault, active low. Feed §36 series contacts via independent safety logic. Report cause, identity and timestamp on CAN |

**Sequencing matters.** Front status may be invalid until U401 is enabled. Do not make its own enable depend on its power-good output. Monitor hard trips throughout connection. Mask only proven startup status flags for a bounded time, never current, thermal or overvoltage protection. Command K_OUT closed only with PERMIT, all test switches open and the initial §11 conditions met. Q_ISO may follow K_OUT before U401. Use the interlocked test state of §39 only with all power feeds to LV_IN open. Require contact proof before connecting the source. Hardware watchdog timeout target ≤5 ms. Require a fresh arm event after reset.

Hard trips remove PWM and front permission, force the DAC low and command all power relays open per §20. Confirm freewheel, clamping and gate discharge paths during each rail collapse. Loss of valid local safety power must also remove the hardware gate enable and the source connection. A shorted transistor may defeat its own controller. Verify that a second interruption method clears the path without a conductor exceeding its fault rating.

## 16. Power collection and distribution

### S01 • one source boundary and one protected load boundary

Collect via J106 P1 and P2. Order the positive path SRC_SUM, F_HEAD, R_SUM, BUS48. Place F_HEAD at the bank boundary to protect the chain from bank discharge. Monitor fuse continuity. No load or storage taps before R_SUM. Take S05 from BUS48 through its own fuse, switched run-feed protection and input sensor. Take the appliance branch through R_LOAD and the normally open load switch. S03 and S04 have additional independent branch interruption. §34 defines routing.

| Function | Preliminary schematic targets |
|---|---|
| Per source | 2 mΩ four-wire shunt between D_OR and K_OUT. INA241A4 at 0.25 V reference gives 0.20 V/A. Check negative detection range and loss. Limit delivered current to 5 A and power to 240 W, independently of M04 |
| Source total | R_SUM = 0.20 mΩ, ≥5 W four-terminal seed. INA241A3 [6] gain 50 at 3.3 V, Vref = 0.50 V. 10 mV/A, 1.20 V at 70 A. Shunt loss 0.98 W there. Independent analog trip plus averaged telemetry |
| Downstream current | R_LOAD and INV_I use the same initial 0.20 mΩ scale, separate paths. 2.00 V at 150 A. Check amplifier recovery, negative saturation, short range, Kelvin heat and independent comparator response |
| Storage | 120–180 mF effective common bank, ≥80 V seed. Measure total reachable precharge capacitance ≤200 mF with S03/S04 and RUN feed off. Segregate and fuse sub-banks. Verify fault energy, end-of-life ESR and RMS ripple |
| Sensing | Independent dividers on both sides of R_SUM. Dedicated Kelvin sense at BUS48, 1/20 buffer and comparator, nominal 51.0 V hard trip to S06. Each module senses its own tap independently |
| Load and protection | Start thermal design at 100 A continuous for through path, shunts, switch and inverter branch. Check ≥125 A pulse cases per §§41 and 51 without exceeding connector limits. Select trip curves by measured I²t, minimum clearing and breaking capacity. These are component sizing targets |
| Discharge | Normally engaged 330 Ω, ≥25 W installed dump, backed by permanent high-value bleed and voltage indication. Add monitored local reservoir bleeds. Budget all steady leakage into §11 |

At 51 V and 180 mF the bank stores 234 J. With 330 Ω nominal, 51 V to 5 V takes about 138 s. At 200 mF it takes 153 s. A timing estimate never authorizes handling. Qualify switched brake, unloaded startup, fault clearing and off-state drain paths independently.

> **Access** • Follow §54 for any dock or cap. REMOVE unlocks only the named battery port. Prove stored energy separately on both sides of every possible open, even with a dark display.

## 17. Regulation and communication

### S02 • one voltage loop, many current loops

Use one supervisor with synchronized BUS48 voltage, R_SUM, R_LOAD and S05 sensing. Dispatch battery-current commands every 1 ms. Use the §14 current regulator per source. Imax = min(64 A, 2944 W / Vbus, approved delivered current). Use only the §11 ramp in cold start. No converter owns the bus voltage independently. Model 10–15 Hz outer crossover initially. Verify phase margin, gain margin, saturation, delays, every H02 leg, cable and filter impedance, active loads and 120 Hz rejection with 1, 3, 14 and 16 modules.

### Bounded dispatch

```text
Ineed = clamp(Iload_filtered + Iaux + Iloss + PI(48 - Vbus), 0, Imax)
Pneed = Vbus * Ineed
u     = clamp(Pneed / sum(Pnom), 0, 1)
Icmd  = quantize_down(u * Icap)
```

1. Update the source set and run the two-sided allocation in §40. Exclude inhibited, stale, unproven and zero-capacity sources before division. If none remain, shed all loads and enter shutdown. Count each drain once. Evaluate the ordered path constraints of §§49–50 at each dispatch.
2. Pnom for each source is nominal battery voltage × Icap × nominal efficiency, using a filtered loaded reading. Sum these terms only for feedforward. Apply slew limits, clamp again against every upper bound and the aggregate limits, and feed achieved saturation back to the integrator.
3. Use measured reserve headroom to restore charge after a step. Reject upward commands during brake action. The controller may request less than its budget at any time. Downward hardware cuts override slew. Initialize the integrator at zero and provide bumpless entry to voltage control.
4. On loss of capacity recalculate immediately and drop demands outside the qualified envelope. Avoid cascading undervoltage. The step bandwidth and 120 Hz filtering must be measured in the actual installation. A local hard trip never waits for a command.

### Communication contract

- §38 replaces a fixed slot map with hardware identity, session assignment, a 16-entry command frame and bounded status traffic. Assign no current until identity, timing, profile and voltage checks pass.
- Use default free-running converter clocks. Sharing is by current control. Assume simultaneous ripple peaks until measured. No phase or synchronization power is carried on the safety pairs.
- Use hardwired S06 shutdown for bus faults, stop and watchdog failures. Only equipment with proved isolation can stay enrolled through a planned exchange.

> **Control invariant** • Low estimates determine what power can be guaranteed. High estimates determine what current a command might deliver. A nominal estimate starts the regulator at the predicted operating point.

## 18. Battery estimation and clamp heating

### Admission and discharge limits

Require a verified profile with chemistry, series count, minimum loaded voltage versus time and temperature, continuous and pulse limits, protection behavior, known wiring limits, and evidence of inspection or qualification. Default current is zero. Require functioning independent cell protection on LFP. A suspicious or reworked battery needs separate evaluation. Never ramp until a BMS trips to learn a rating [13–15].

For an admitted source, reduce its current when other modules have reserve. Use time-aligned Vpost and total post current including all auxiliary draws before and after the change. For positive discharge current, compute R_eff(t) = −ΔVpost(t) / ΔI. Log estimates at defined delays such as 100 ms, 1 s and 10 s. Reject small steps, converter transitions, excessive ripple, switch bounce and moving baselines. Use §09 precision acquisition for the small steps. Do not credit voltage-change readings within calibration uncertainty.

Use a positive and conservative R_eff to estimate additional current before hitting the profile floor. For a stable point, I_sag ≈ I_now + (V_now − V_floor − V_margin) / R_eff. Clip to zero and to the independently established ceiling. Limit extrapolation to the characterized region and matching time horizon. If uncertainty is high, reduce allocation. Pulse resistance cannot establish continuous capability or capacity [12].

### Thermal correction on each side

```text
Pj       = validated_mean_of_i_times_drop
a        = 1 - exp(-sample_seconds / tau)
rise     = rise + a * (Kth * Pj - rise)
Tproxy   = Traw - rise
```

Use the connector heat paths in [18]. Kth is the incremental sensor rise in K/W from that joint, with the actual lead and post attached. Tau is its time constant in seconds. Estimate both on a regulated-temperature dummy post with independent reference sensors. Vary contact loss, ambient, airflow and cable routing independently. With an unknown battery, internal and contact heating can both track I² and cannot be separated from clamp data alone.

Corrections start disabled. Reject a model that fails held-out validation or produces implausible readings. Do not subtract cable or crimp heat outside the voltage taps. Preserve both raw temperatures, ambient, raw drops and the model residual. A corrected value estimates local post conditions only. It cannot certify a cell core temperature [16].

> **Protection priority** • Set contact warning and shutdown bands using temperature, measured joint loss, resistance drift and fixture limits. For example, a validated 0.25 W contact budget at 10 A implies 2.5 mΩ. Establish the actual threshold by test. Hard faults and raw temperature always override compensation.

### Joint loss from qualified frames

Correct vP = K_P − J_P and vN = J_N − K_N for offset and attenuation. Fit v = b + R × I on stable plateaus. A 50 µV uncertainty over a 2 A change contributes 25 µΩ. Report unknown when excitation is inadequate. Reject implausible polarity, saturation and lost proof. Use aligned mean(i × v) or R × I_rms² with fast ripple data. A 0.5 mΩ joint at 10 A drops 5 mV and dissipates 50 mW.

## 19. Upper-switch fault containment

### F1 • M05 power path, boost direction only

A drain-to-source short of QH_BOOST used to place the two 470 µF reservoirs across L501. With both gate commands low, neither the upstream disconnect nor D_OR interrupts that local loop. Insert **D_GUARD between the upper drain and every HV reservoir**. The passive junction blocks reverse transfer even if QH_BOOST is a wire and all auxiliary rails have failed.

```mermaid
flowchart TD
  L["LV_IN through Q_ISO"] --> I["R_CS and L501"]
  I --> S["SW1"]
  S --> Q["QH_BOOST to LEG_H"]
  S --> N["QL to PGND"]
  Q --> G["D_GUARD"]
  G --> H["HV_LOCAL and HV bank"]
  H --> O["D_OR, output shunt and K_OUT"]
  O --> B["BUS_TAP"]
```

### Mandatory net and layout constraints

- D_GUARD anode to LEG_H, cathode to HV_LOCAL. Fit all HV ceramics, bulk, VIN and D_OR anode on HV_LOCAL. Use separate packages for D_GUARD and D_OR. Provide no bypass link, uncontrolled snubber or active switch across D_GUARD. Require a netlist check for forward direction, tab connections and hidden return paths.
- Route the guarded commutation loop tightly through the HV ceramics, D_GUARD, QH_BOOST and QL. No intentional reservoir on LEG_H. Limit residual energy coupled into the inductor to the §20 budget. Include diode capacitance, transistor charge, test injection, ringing and probe loading. Revalidate bootstrap operation, reverse blocking and gate dead time with the extra junction.
- Start with a 100 V, 30 A STPS30100ST-class Schottky [19] as a simulation candidate. Qualify each diode separately for repetitive peak, RMS, reverse stress, hot leakage and thermal runaway. At 5 A average and 0.75 V each, the pair costs about 7.5 W. Charge that loss to the module efficiency map. Sense guard and heat-sink temperatures for local shutdown.
- If D_GUARD opens under load, L501 still needs a path. Place a unidirectional pulse clamp from SW1 to PGND, cathode at SW1. Select standoff above normal peaks and worst clamped voltage below every SW, HB, FET and driver limit including overshoot. Verify the first inductor pulse and all energy until input cutoff. If no window exists, redesign before switching.

> **Single-fault boundary** • A QH_BOOST short may leave a functioning asynchronous boost path. Passive containment acts without detecting the short. Verify both barriers and the §39 input disconnect before each connection. Latch abnormal current, voltage or heating. A short detected only at the next proof must remain thermally safe until then. A simultaneous failed-short guard and upper FET defeats this barrier.

## 20. Barrier proof and energy checks

### F1 • M05 and M06, enforced before connection

Use a normally open DC-rated K_OUT after the output shunt with independent state feedback. Keep EN_FRONT, K_PRE, K_MAIN, K_OUT and PWM off during proof. Verify isolation from the trunk, including a welded K_OUT check by contact feedback and voltage comparison. Start with LV_IN, LV_FAST, LEG_H and HV_LOCAL below 0.5 V. If any proof is ambiguous, remain off.

| Test stimulus | Required observation |
|---|---|
| Apply current-limited 5 V to HV_LOCAL. Pull LEG_H to PGND through 1 kΩ | HV_LOCAL >4 V and LEG_H <0.5 V. A shorted guard raises LEG_H. Check leakage at the hottest restart |
| Reset to discharged. Drive LEG_H, moving the 1 kΩ load to LV_FAST with Q_ISO open | LEG_H >4 V, HV_LOCAL >3 V and LV_FAST <0.5 V. This checks forward transfer and detects an upper short |
| Discharge. Feed LV_IN. Test Q_ISO both ways | Keep both boost gates low. Prove Q_ISO off and on as specified in §39. With it on, require LV_IN >4 V and SW1 within 0.25 V after settling. Check the complete forward chain. Reject QL short or open L501 |
| Remove all stimuli and test loads | Verify open-state feedback, decay below 0.5 V and no injection before setting PATH_OK. Clear it on any module stop, reset, fault or loss of bias |

Use independent normally open HV-rated test switches, reverse blocking and 220 Ω series limits per feed. Bound the test to 25 mA per path. Measure loaded feed and node voltages. Confirm recovery from the test voltage at VIN with UVLO held low. Use a dedicated LEG_H monitor rated for switching edges. Keep live test-switch leakage and capacitance in the fault model. Allow up to 2 s per stimulus, then latch the module off. Size switched discharge paths for stored energy and an erroneously live node. Prove no test path can bridge rails in service. Never let firmware alone authorize overlapping power and test modes.

### Numerical screening, zero initial inductor current

Without D_GUARD the fault loop has Ceq = 235 µF. At 49 V and 10 V, peak reverse current is 39 × √(235/68) = **72.5 A** for 68 µH. For reproducibility integrate du/dt = −i/Ceq and di/dt = (u − Ri)/Ldiff to first peak, starting at u = 39 V. With 25 mΩ the result is 69.9 A. An illustrative step to 13.6 µH above 27 A gives 141.1 A. The latter tests sensitivity to a hypothetical saturation curve.

With a healthy blocking guard, target ≤100 nF effective residual capacitance at 53 V. That stores 140.5 µJ and yields a 2.27 A zero-current LC estimate at 54.4 µH. Separately model worst initial current, non-linear inductance, parasitics and the local QL-on discharge loop that bypasses L501. The 2.27 A estimate does not bound that loop.

**Trip path** • Use a separate fast bidirectional comparator path across R_CS. CSA1 above CSB1 by 10 mV indicates 2 A reverse. Start there, verify switching immunity and short propagation time. OR reverse, SW clamp activity, LV/HV excess and driver faults into M06. Inhibit both gates, cut Q_ISO, remove source permission and release all power relays. Confirm decay through D_FREE. Verify safe decay for any opening order. Require a new proof before rearming.

## 21. Input thresholds and exposed pad

### F4 • U401 LM74930-Q1, RGE-24 package

**RTN is the electrically floating exposed pad.** Give it an isolated solder land with no ground connection, plane, grounded heatsink or thermal vias into other nets. Set an explicit no-connect on the symbol and flag any routed copper in layout review. Ground the functional GND pin normally. The LM5170-Q1 ground pad in §13 has a different requirement. TI warns that grounding U401 RTN defeats reverse protection [7, Table 5-1 and §8.3].

### Independent backup dividers

Use two ladders from protected U401 **VS** to local PGND following the cutoff arrangement in [7, Fig. 8-1]. This node must be alive before HGATE. Never source the ladders from a downstream rail awaiting enable. Leave SW open. Split top resistors for voltage stress. Use 0.1% parts and budget ±0.2% per effective leg including drift. Include monitor leakage in the bounds below.

| U401 pin | Top / bottom | Rising interval at VS | Falling interval at VS |
|---|---|---|---|
| 4 UVLO | 140 kΩ / 10.0 kΩ | 8.707–9.521 V | 7.930–8.663 V |
| 5 OV | 604 kΩ / 10.0 kΩ | 35.627–38.986 V | 32.446–35.473 V |

Calculate Vtrip = Vpin × (1 + Rtop/Rbottom) + Ipin × Rtop. Enumerate rising 0.585–0.630 V and falling 0.533–0.573 V with ±250 nA total signed leakage per pin [7, §6.5]. The former 16:1 ratio could require 10.08 V before errors. Qualify BAT_RAW minus VS between 0 and 0.60 V near the lower boundary including pump loading. Reject excessive delay or drop. Verify startup and line steps with the final VS filter.

### Operating windows take priority over U401

| State | Independent hardware requirement, subject to stricter profile |
|---|---|
| Start | With the source path off require correct polarity and both post and BAT_RAW measurements valid. Target rising permission between 10.70 and 10.95 V. Qualify cold starts only at 11.0–31.5 V |
| Run | Apply the same profile and a run window to posts, BAT_RAW and LV_IN. Target falling inhibit at 10.05–10.25 V and upper inhibit at 31.70–31.95 V including error. Qualify steady operation at 10.4–31.5 V |
| Stop | A violation during admission or operation removes local permission. Recovery requires a new arm and the rising criteria. A planned empty port is governed by §37 and can never qualify for RUN |

Gate LV_IN undervoltage only during bounded precharge and path proof. Keep overvoltage and source checks active. Never use the backup OV threshold to license operation above 32 V. Check absolute stress and clearing time at both ends. The 10 V and 32 V endpoints are boundary tests. Check UV and OV RC delay against actual slew and precharge timing.

## 22. Live clamp continuity and shutdown

### F3 • proof on both poles before and throughout discharge

An open K or J lead can leave both floating inputs near their common bias. A fresh, near-zero reading alone provides no continuity evidence. Use the §08 sequence on both sides. After K_SEN and K_PORT lock, with the breaker and battery-local bias off and R_SNS current at zero, require two consecutive valid frames and the independent post and raw voltage checks. Continue testing through precharge, operation and load changes. An empty port cannot receive PROOF_OK. During active states a timed-out proof must drop EN_FRONT and EN_PWM directly through M06.

```text
v0, v1 = retained C codes * 2.048 / (32 * 8388608)
vb     = retained B code * 2.048 / 8388608
vbase  = (v0 + v1) / 2
proof  = vb - vbase
```

Use input-referred ADC volts after offset and gain calibration. B turns on the ADS1220 burnout sources only for the test slots [4, §8.3]. The nominal step is 10 µA × (19.96 kΩ in parallel with 2 MΩ) = **197.6 mV**. The C pair brackets the challenge. The 0.990119 harness correction applies to the reported contact drop after proof.

| Check | Initial design rule |
|---|---|
| Valid challenge | Require 145–250 mV incremental step and 100–310 mV absolute B. Require both C magnitudes <55 mV and their difference ≤5 mV. Apply tighter drop and contact power limits independently |
| Missing or unstable | A hard failure, invalid register, stuck data, saturation or out-of-band step clears permission immediately. An unstable bracket invalidates the estimate. Freeze upward commands and withhold the proof pulse until a fresh complete pass |
| Expiry | Per side, pulse a retriggerable hardware timer only after a complete fresh validated frame. Design timer span 50–60 ms including tolerance. AND both timers with valid temperatures and stream status into PROOF_OK. Require gate inhibit ≤100 ms from a persistent opened lead, including the final partial frame |
| Recovery | Inhibit the source and PWM, latch and log the affected side. Rearm only after off-state isolation inspection and new zero-current proof. No silent reset or use of cached resistance |

The burnout accuracy and clamp leakage need measurement. With either lead open the differential protection can limit the challenge below ADC full scale. Prove nonoverlap of good and fault bands across temperature, contamination, cable length and switching noise. Do not widen a band to mask overlap. If a fault passes, block release and fit a separate continuity monitor.

**Limits** • A metallic bridge between jaws can mimic a good joint. Check isolation off-post. Validate V leads independently per §09. The 100 ms continuity deadline cannot replace fast electrical protection or raw thermal cutoffs. Keep separate hardware watchdog and temperature trips active.

## 23. Load admission and recovery reserve

### F2 • S02 reserves power before enabling a load

Compute continuous source capacity from §40 using only admitted modules, loaded voltage bounds and validated temperature limits. Require §§49–50 joint, tap and auxiliary limits for the actual installed order. For a requested swap omit the selected module and solve the allocation again. For any-one-source coverage use the least capacity across all individual omissions. A single group is assumed to fail at a time. Correlated losses need separate analysis. Constrain all candidate allocations by §49, including reserve delivery and recovery. Deduct transport loss only once.

```text
Pfloor  = min(2944 W, 64 A * 46 V, sum(Plo[i]))
Pres    = max(45 W, 0.10 * Pfloor)
Pplan   = max(0, Pfloor - Pres)
Puse    = min(1500 W, max(0, 0.80 * (Pplan - Pfixed)))
Pac     = max(0, Puse - sum(enabled_socket_reservations))
```

Use **Pfixed = 100 W** for screening. §40 includes through-path losses upstream of BUS48. Allocate up to 60 W at the 48 V input of S05, 20 W for enabled output idle losses and 20 W for controls, bleeds and uncertainty outside other maps. A higher measured cost lowers admission. Apply 80% to incremental conversion only. Use validated branch maps and auxiliary draw in the released controller. Do not count idle losses twice or spend reserve as steady power.

| Decision | Required action |
|---|---|
| Before arming | Prove projected auxiliary draw, minimum source count, overload handling, contactor and branch limits. Round allocations down to a proved §42 setting. No matching setting means off |
| Enabling a socket | Reserve 120 W before each enable. Reconfigure AC with load disconnected if necessary. Do not silently shrink a live appliance’s limit |
| Planned release | Reserve for all enabled loads after omitting the requested source. Serialize swaps. If insufficient, refuse uninterrupted release and show the load reduction needed. Offer an orderly unload |
| Source loss | Freeze increases. Shed AC, then socket B, then A if required. Skip staging and trip common load switch on unsafe droop or loss of protection |
| Last source | A remaining control supply is insufficient for outlet power. Open outputs, stop conversion and discharge under supervision before final release |

Require 46–50 V for admitted transients and recovery to 48 V ±1% within 100 ms. The reserve calculation alone cannot prove this. Apply the independent step and rejection envelope of §41. Freeze admission on stale or implausible measurements. Never parallel AC sources or use a regenerative appliance.

> **Two ratings on the display** • Show available continuous watts and watts sustainable with one source absent. Include temperature, VA and outlet constraints. Never advertise 1,500 W by module count alone.

## 24. Outlet architecture and ratings

### One protected feed to two kinds of load

Fit one interchangeable external inverter assembly and two individually protected 12 V outlets. Use independent metering on both branches. The isolated accessory rail and the always-on auxiliary rail are different networks.

```mermaid
flowchart TD
  B["48 V source bus"] --> P["S01 shunt and disconnect"]
  P --> A["S03 isolated accessory converter"]
  P --> I["S04 inverter branch"]
  A --> X["Protected socket A"]
  A --> Y["Protected socket B"]
  I --> Z["One 120 V or 240 V inverter"]
```

| Output | Proposed equipment | Configuration |
|---|---|---|
| Accessory rail | Victron Orion-Tr 48/12-30 candidate [20] | Isolated DC/DC, 32–70 V input, 360 W at 40 °C, independently limit outlets to 240 W combined. Set 12.0 V and verify under load |
| Sockets | Two Blue Sea Systems 1011 [21] | 15 A catalog maximum. Design each for up to 10 A, limited by plug, cable and temperature |
| 120 V AC | MEAN WELL NTS-2200-148, TB option [22, 23] | Set and prove 120 V, 60 Hz. 12.50 A at 1,500 W and unity power factor |
| 240 V AC | NTS-2200-248, TB option [22, 23] | Set and prove 240 V, 60 Hz. 6.25 A at unity power factor. Single output, no center tap |

### Maximum allocations after §23 approval

| 12 V demand reserved | AC real power ceiling | Total useful ceiling |
|---|---|---|
| Both sockets disabled | 1,500 W | 1,500 W |
| One socket enabled at 120 W | 1,380 W | 1,500 W |
| Two sockets enabled at 120 W each | 1,260 W | 1,500 W |

The 2,200 W factory inverter headroom [22] is for thermal margin. §42 must enforce the lower W, VA, current and transient limits. Use separate protected AC assemblies for the two variants. Never connect the inverter through a car socket. Never substitute a split-phase load requiring a neutral.

> **Interface qualification** • The NTS manual specifies a 40–66 V range and an example 48 V battery capacity of at least 185 Ah. A converter-fed bus is outside that design basis. Obtain written compatibility or select a qualified DC-input alternative. Demonstrate stability, grounding, inrush and load rejection on a current-limited emulator before appliance use.

## 25. Independent accessory outlets

### F5 • S03, two identical isolated control interfaces

Feed the converter from ACC48_P/N through a protected input switch with controlled slew and independent trip. Return ACC_I as measured 48 V branch current. Use a dry contact for the converter remote input, default open. Preserve the DC/DC isolation through service cables, sensing, enables, indicators and returns. Keep the local secondary negative ACC_RET separate from BUS_RET.

| Connector or port | Required circuit and meaning |
|---|---|
| J301.1 / .2 | ACC48_P / ACC48_N from S01. Provide a DC-rated branch disconnect, fuse, current shunt and inrush qualification |
| J302.1 / .2 | Socket A center / shell, positive after its fuse and switch, shell to ACC_RET |
| J303.1 / .2 | Socket B center / shell, separate positive protection, shell to ACC_RET |
| ACC_ENABLE / ACC_OK | Aggregate converter request and measured secondary rail good. Both default low. Rail loss forces both outlet switches open |
| ACC_A_EN / ACC_B_EN | Separate isolated level requests from S02, each with a secondary pulldown. An unpowered isolator must remove permission |
| ACC_A_OK / ACC_B_OK | Independent isolated feedback, asserted only when the commanded switch is on and its measured outlet voltage is in range |
| ACC_A_TRIP / ACC_B_TRIP | Independent latched switch fault indications. Use energized healthy loops and invert at S02 so open wires trip |
| ACC_A_I / ACC_B_I | Per-port shunt readings through isolated telemetry with timeout. Add outlet voltage readback for stuck-on and backfeed tests |

### Per-outlet switch and shedding

Fit a fuse, shunt, current-limited high-side switch with reverse blocking, local thermal and overcurrent latch, and post-switch voltage sensing on each positive leg. Use 10 A and 120 W as separate upper design limits per outlet. Derate for tolerances. Enforce 20 A and 240 W aggregate plus the lower §23 allowance. Verify coordination with the converter current limit and connector heating.

S02 may enable a socket only after ACC_OK and budget proof. Reserve each enabled outlet’s full permitted load or impose a correspondingly lower physical limit. A supervisor can disconnect an appliance but cannot command its watts. Require its OK within a qualified inrush interval. A local short removes that outlet immediately. On declining capacity, remove AC, then B, then A until within budget. Verify decay and branch current after each action. Skip delays and open the common disconnect on imminent collapse or stop.

If a commanded-off outlet remains live after its measured decay interval, drop ACC_ENABLE, isolate the 48 V accessory feed and latch both outlets off. Distinguish external backfeed before service. Never parallel sockets. Require manual rearm after a trip and proof of an unenergized output before re-enabling.

## 26. Inverter DC interface and wiring

### S04 • external single-phase assembly

Use one keyed, touch-safe variant at a time. Place AC equipment, protective earth, breaker, output sensing, shock protection and anti-restart assembly in the separate AC enclosure. No mains on a control PCB or removable control plug. No building wiring, shared neutral, charging or AC paralleling. Exchange assemblies only after lockout and discharge.

| Connector or port | Connection and default |
|---|---|
| J401.1 / .2 | INV48_P / INV48_N after DC branch fuse, shunt and normally open disconnect. Meter INV_V at connector, INV_I before precharge split. Include strain relief and separate protective earth |
| J402.1 / .2 | NTS remote dry contact [22]. **Short = off. Open = run.** Mount the normally closed inhibit relay at the inverter connector, de-energized to short. Energize to run only on INV_ENABLE. A severed RC wire may start the inverter. This contact is operational only |
| J403 | Isolated RS-232 adapter, manufacturer-specific connector [22]. Read status and identity where supported. Retain keyed hardware ID. No control power via data pins |
| J404 | §42 pin map. Hardwired independent energize-to-permit outputs, AC proof, two contact monitors, limiter readiness, variant and released state. No serial dependence for a protective trip |
| INV_PRE / INV_MAIN | Normally open precharge and bypass, both monitored and hardware gated. A separate series cutout removes both feeds after a weld |
| INV_TRIP | Set-dominant latch. On any trip directly drop both AC permits, the remote relay coil, precharge, main and independent DC cutout. Signal S02. Bias loss and boot must inhibit |

### Dedicated input precharge

Keep remote forced off and external AC contactors open. Close the DC safety cutout only after proofs. Measure Cin and off-state draw. Charge through a DC-rated switch and resistor. Prove residual, current, voltage and feedback, close INV_MAIN then open INV_PRE. If a broken remote lead starts the inverter early, independent AC detection or abnormal precharge must latch off.

R ≥ Vmax / Iallowed and E = 0.5 × Cin × Vmax². For an illustrative 2 mF, 51 V and 100 Ω, initial current is 0.51 A, charge energy 2.60 J and time constant 0.20 s. A stalled load dissipates 26 W. Replace the example with measured tolerances, thermal timeout, pulse energy and safe operating area. Verify every opening order including complete supply loss.

> **Installation** • Require qualified review of fault clearing from a limited DC source, polarity, grounding, bonding, output breakers, GFCI or equivalent protection and connector ratings. Follow the exact model instructions [22]. Treat the upstream AC terminal as potentially energized even when disabled.

## 27. Inverter trip detection and restart lockout

### F5 • sense actual output independently of enable

The remote contact cannot prove shutdown. Treat any internal recovery as an automatic restart. A broken remote circuit may command run [22]. Use both an external isolated proof of AC and isolated inverter telemetry. Disable power-saving search. Monitor the factory output **ahead of** the external load contactor. Enclose the upstream outlet so a user cannot bypass the interlock.

| State | Conditions and actions |
|---|---|
| OFF | INV_TRIP set, remote shorted, precharge and main open, load isolated. Verify no external source, both AC_K_FB contacts prove open and AC proof absent. Only a fresh physical reset with safe proofs and no active trip may clear the latch. A separate arm command starts one attempt. Prove the §42 limiter before energizing DC |
| PRECHARGE | Check variant ID, budget, input protection, stop and feedback. Complete §26 while remote stays shorted. Loss of any prerequisite aborts |
| PROVE | Enable the inverter with the AC contactor pair held open. Require valid model, status and an in-range AC waveform stable for ≥1 s. Bound startup to 10 s, then latch off. Do not mask DC faults. Arm the missing-cycle detector as soon as AC appears |
| RUN | Allow a deliberate local reset of the external contactor pair. Require closure feedback within the qualified interval. Alarm or unexpected opening trips immediately. Maintain all permits, fresh valid telemetry and AC proof |
| TRIPPED | Unconditionally drop both AC permissions, remote relay coil, INV_PRE, INV_MAIN and DC cutout. Record first fault, isolate the load and check contact feedback and discharge. Require fault clearance, deliberate local reset and a new arm sequence |

### Two independent paths into INV_TRIP

- **Hardware** • Specify a qualified external line monitor with isolated line-synchronous pulse return while voltage and frequency meet the selected load window. At 60 Hz expect an edge each cycle. Use a window watchdog with loss timeout ≤40 ms and reject stuck levels. Hardwire monitor failure, unexpected AC, missing proof after startup, contact mismatch, watchdog loss, branch trips and stop to the latch. Gate the missing-pulse input only until first AC or the startup timeout. Default to inhibit on open wiring.
- **Status** • Use an isolated, read-only NTS status poll and a qualified model-specific parser [22]. Target fresh responses at 5 Hz, trip on alarm, unexpected off in RUN, invalid ID or 600 ms timeout. Validate framing, actual firmware, polling latency and reported fault coverage. If unavailable, qualify an independent equivalent or inhibit this variant. Serial load percentages never enforce a power ceiling.

Require a rated, external no-voltage release with monitored contacts and physical reset. Validate complete loss-to-open timing against the earliest possible return of the inverter for every trip class, including thermal and overvoltage recovery. Do not assume a universal 30 s delay. If the assembly cannot keep the appliance isolated across recovery, disable the AC option until a suitable assembly is qualified. Treat upstream AC as live until directly verified safe.

## 28. Agent implementation plan

### Work in independently testable blocks

1. Create the project roots in §03, a net-name dictionary, the connector mating drawings and a power-domain table. Check symbol pin numbers against the linked manufacturer revisions. Archive those revisions or record their dates.
2. Deliver H01 and M01–04 with M06 and M07 first. Add sense simulators, protected test points and a connector for a floating bench load. Fit a clearly named do-not-populate link between LV_IN and the converter for this build. Use keyed fixture-only substitutes for PATH_OK and K_OUT proof in this variant, with independent PWM lockout. Exercise both polarities and power-off states.
3. Add H02–H04, S05, S06 and M08 with energy-limited proof fixtures. Add M05 with Q_ISO, D_FREE, D_GUARD, proof injection, the output shunt and K_OUT. Include differential probes and tuning footprints. Capture S01 through S04, two inverter harness variants, isolated controls, timing and interlock diagrams, default states and stop logic.
4. Run electrical rules checks and export the schematic set, BOM, connectivity report, firmware signal map, fixture drawings, protection calculations and verification matrix. Assign a reason and owner to every warning waiver and unselected critical part.
5. Review a one-channel proof before replication. Simulate 1, 3, 14 and 16 modules. Build a dead two-module dock coupon and coded cap first. Sweep source ordering, sag and breaks. Release footprints only after §§31 and 46–56 checks.

### Physical design constraints

- Minimize the half-bridge commutation loop from HV ceramics through D_GUARD and the two MOSFETs. Return gate currents separately to the proper source. Keep SW copper short and away from clamp ADCs, VPOST, thermistors, compensation, clocks and CAN.
- Use true four-pad shunts, sense from the element pads and never share a measurement trace with gate or load current. Reserve footprints for differential filtering and injection. Keep ADC island copper distinct in all layers with the required creepage and clearance.
- Size paths, connectors and copper from continuous, fault and temperature-rise requirements. Analyze current sharing between vias. Show thermal paths for both output diodes, inductor, MOSFETs, precharge resistor, shunts, brake and dump. Keep their heat away from ambient sensing.
- Mark probe points by domain. Include accessible BAT_RAW, PROT, LV_IN, LEG_H, both shunt pairs, both raw contact inputs, HV_LOCAL, BUS_TAP, bus and load rails, COMP1, SS, ISETA, EN1, FAULT_N and differential gate points. Shroud power points. Keep compensated values in telemetry only.

**First submission** • Include a checklist mapping F1–F5 and the §43 and §55 matrices to sheets, pins, fault actions and tests. Include the native editable project, exported PDF, an electrical rules report, a connector CSV with pin, wire, domain and destination, plus an open-issues log keyed to §31. Provide a schematic-only variant and an instrument-only population variant. Keep placeholder parts excluded from ordering. Gate each powered stage on §31.

**Acceptance for schematic handoff** • A second reviewer must be able to trace every fault from sensor to disconnect, determine all unpowered logic states, identify what remains energized, and reproduce the example calculations independently. Never mark a simulated design as tested.

## 29. Verification matrix

Use protected fixtures, remote shutdown, eye protection and appropriately rated isolated instrumentation. First tests use current-limited supplies and resistor simulators. Never create a hard short, weak connection or reverse-polarity fault on an actual battery. Progress to batteries only after independent electrical and safety review.

| ID / stage | Test | Expected evidence or acceptance target |
|---|---|---|
| V01 • passive | Map each jaw and resistor path off-post. Check polarity, open insulation and flex at full jaw travel | Correct mating view, no force/sense bridge, lead resistance and insulation recorded |
| V02 • fixture | Inject 0, ±1, ±5 and ±50 mV on both contact channels at representative floating potentials. Repeat with PWM noise | Correct signs. Goal ≤25 µV error at 1 mV and ≤1% above 5 mV after calibration. Demonstrate overload detection |
| V03 • clamp faults | Open K, J, V, TH and TL. Short each signal pair. Kill island power, freeze ADC. Repeat after arming with V13 | Show fault traces, bounded inhibition and no unsafe pin injection. Document blind spots |
| V04 • thermal | Simulate §07 points, then compare bonded probes to independent post sensors over 0–60 °C | Electronics goal ±1 °C after calibration. Characterize gradients separately. Raw trip remains effective under large correction |
| V05 • source | Check ±32 V connection, missing returns, no auxiliary, dead MCU, stuck DAC, arm/reset and unexpected external grounds by analysis first | Default off. Verify every device stress and interruption path before any rated test |
| V06 • precharge | Empty bus, live bus, weak source, stalled precharge, stuck bypass and load connected inadvertently | No bypass on mismatch. Record resistor energy, closure current, latching and decay. Abort inside SOA |
| V07 • conversion | Run at qualified 10.4, 12, 24 and 31.5 V points with increasing approved loads. Measure gates, VDS, ripple, temperatures and efficiency | Start within §21 then reduce to the run floor. Meet §14 margins and no saturation, shoot-through or limit violation |
| V08 • isolation | Simulate open D_OR, blown branch fuse, welded K_OUT, inactive module on live bus, loss of drive. Inject comparator faults | Verify local protection, no unintended charging and ≤10 µs gate inhibition target. Record leakage. See V11 for D_GUARD |
| V09 • sharing | One, three, fourteen and sixteen modules. Unequal ratings, removal, reconnect, stale frames, reset and load rejection | 48 V ±1% settled within available power. No oscillation, current-limit cascade or uncontrolled restart |
| V10 • chain | Admitted-load thermal soak until stable, bus discharge, emergency stop, short response on limited fixture | Document junction margins, DC fault coordination and shutdown. Record every residual energized node |

For V09 qualify the admitted step envelope using §23 and V12. Include resistance, constant current and constant power loads. Use the measured bounds in §41 to set the largest admitted step. Require recovery under the actual configured load and reserve. Test excess demand by verifying documented rejection or shedding on a limited fixture.

## 30. Release tests for the core protections

Each row is a required test specification. No row is recorded as passed. Include V18–V26 in §43 and V27–V38 in §55. Simulate destructive faults first. Use isolated, energy-limited surrogates for physical injection with documented aborts. Never short a live power transistor to perform these tests.

| ID and finding | Stimulus | Required evidence |
|---|---|---|
| V11 • F1 | Short QH_BOOST in simulation at zero and both peak-current polarities, QL on and off, before and after isolation. Sweep hot leakage, L(i,T), ESR, wiring, bus present and absent. Test D_GUARD open and short separately | No bulk reverse discharge on the upper short. Show all local peaks, reverse energy, residual path and SOA, including QL and clamp. Simulate an in-service QL short per V18. Prove pre-arm rejection with low-energy fault links. Record simultaneous failures separately |
| V12 • F2 | Sweep 120–180 mF, ESR, warm and sleeping modules, control latency, falling source allowance, load rejection and constant-power startup. Include a high demand beyond budget | Measure I_SRC across R_SUM, capacitor recharge and brake decay. Test brake open and stuck on. Accepted steps stay within 46–50 V and recover in 100 ms. Excess demand is denied or shed without oscillation, current violation or automatic reclosure |
| V13 • F3 | Open each K/J during active acquisition at every frame boundary, low and high current. Inject bridged jaws, leakage, stale codes, frozen DRDY, stuck DOUT, bad register, lost clocks and source step | Every persistent K/J open inhibits within 100 ms. Capture independent timer expiration and failed challenge. Zero current cannot mask an open. No invalid pulse renews permission. Verify V and thermistor faults separately |
| V14 • F4 | Sweep BAT_RAW, VS, posts and LV_IN independently at tolerance corners. Start at 11 V, ramp down after start, verify 10 and 32 V rejection. Test reverse attach on a protected fixture | Record start and falling bands, supply droop, latching and restart. Check U401 RTN isolated in symbol, footprint, plots and bare-board continuity. Confirm LM5170 pad grounding |
| V15 • F5 | Load A and B separately and together. Simulate one short, hot plug, welded switch, open isolator, falling capacity and external backfeed | Prove per-port limit and isolation, AC then B then A priority, common cutoff on stuck-on fault, and no loss of isolation through signals |
| V16 • F5 | Simulate internal trips, status loss, static proof, wrong variant, monitor loss, failed contactor and automatic returns. Test each inverter with its protection assembly | Measure worst detection and isolation time. No automatic appliance restart. Require reset even with healthy AC restored. Verify true off and both contact states |
| V17 • F2/F5 | Start converters separately and together in permitted order. Check 120 Hz input ripple, inrush, crest factor, thermal soak, combined power, stop and discharge | Confirm DC source compatibility, derating and startup energy. Prove outlet protection and disconnect timing. Exclude unqualified motor and compressor starts |

Attach source settings, fixture limits, calibration IDs, waveforms and reviewer dispositions to the schematic issue log.

## 31. Build decisions and release blockers

### Starting component register

| Block | Per module | Freeze status |
|---|---|---|
| Harness | 1 red BU-111-2, 1 black BU-111-0, 2 NTCLE413E2103F106A | Selected. Prove fit, retention, strain relief and insulation |
| Contact ADCs | 2 ADS1220, 2 ISOW7741, 2 DRDY isolators, proof timers, dividers and windows | Proposed. Verify isolated supply ripple and leakage at low signal |
| Precision voltage | 1 dual low-offset amplifier plus buffers, matched divider networks, optional third ADS1220 | Populate precision ADC if estimating battery milliohms. Verify ADC common mode at both voltage extremes |
| Current | 2 INA241A4, reverse comparator, 1 / 5 / 2 mΩ shunts | Proposed. Confirm footprint and Kelvin routing for each |
| Front end | LM74930-Q1, 2 protection FETs, K_PRE, K_MAIN, R_PRE, F_SRC, suppression | Select exact interrupting parts from actual source fault envelope |
| Boost | LM5170-Q1, 2 switching FETs, 68 µH, D_GUARD, D_OR, K_OUT, clamp, proof circuit, local storage | Calculate losses, ratings, compensation and thermal path |
| Logic | STM32G474RE, isolated CAN interface, watchdog, latch, comparators and reference | Verify pin allocation, common-mode limits and default inhibits |
| Stored energy | Q_ISO pair, D_FREE, independent comparators, hold-off and clamp network | §39. Select after worst-case simulations. Recheck CSA/CSB signed voltage and inductor saturation |
| Battery service | K_PORT, K_SEN, K_START, redundant start isolation, interlock and discharge monitor | M08, segregated protected wiring, §37. Specify proof contacts, no phantom powering |
| Per module and head | One H02 and M08 per module. One S01–S06, H03 and H04 per chain | J105A/B selected in §47. Validate fusing, terminations, keep-alive, pilots and drop before release |

### Close these before buying power hardware

- **Source and installation** — verified pack profiles, maximum available fault current, permitted grounding, number of simultaneously enabled modules, ambient range, attachment style and actual harness length. Unknown ratings remain zero-permission.
- **Load** — record surge, permitted voltage limits, external input capacitance, backfeed and behavior under brownout. A motor drive or regenerative load needs energy absorption beyond this design.
- **Power-path safety** — select DC fuses, connectors, relay ratings, FETs, suppressors, discharge hardware, reverse leakage budget and redundant fault actions. Verify the full current path through a disabled stage and the negative return fault model.
- **Control** — document comparator tolerance stacks, minimum current resolution and pulse response, unused LM5170 channel pins, sampled-loop margins, EMI, switching waveforms and worst-case CAN delay. Close the firmware timing and calibration plan.

> **Stage gates** • Submit schematics with open issues marked. Before any powered fixture, review its energy limits, supply isolation and aborts. Qualify instrumentation with M05 disconnected. Before enabling PWM require design review of F1–F5 and §§43, 51, 55, stress simulations, passive checks and low-energy interlock proofs. Qualify S03/S04 separately. Fabrication release requires resolved parts, hazard review and approved test plans. Battery and appliance use requires separate sign-off on applicable bench evidence.

## 32. Battery and converter references

The links below identify the design basis. Check the applicable package, revision, errata and operating conditions when assigning symbols. A source circuit supports its own example. The complete module, thresholds and acceptance targets proposed here remain unvalidated.

| ID | Primary document or reference | Apply to |
|---|---|---|
| 1 | [Mueller Electric • BU-111 drawing and specifications](https://www.muellerelectric.com/product_files/1046/DS-BU-111-%40.pdf) | Isolated jaws, construction, color codes and geometry |
| 2 | [Vishay • NTCLE413, document 29078](https://www.vishay.com/docs/29078/ntcle413.pdf) | Table 3, 10 kΩ ±1%, B3435 K curve |
| 3 | [DigiKey • Vishay NTCLE413E2103F106A](https://www.digikey.com/en/products/detail/vishay-beyschlag-draloric-bc-components/NTCLE413E2103F106A/16530193) | Selected 1 m lead variant |
| 4 | [TI • ADS1220 data sheet](https://www.ti.com/lit/ds/symlink/ads1220.pdf) | Tables 8-4 and 8-8, SPI, DRDY and burnout currents |
| 5 | [TI • ISOW7741 data sheet](https://www.ti.com/lit/ds/symlink/isow7741.pdf) | Isolated power, signal directions and sequencing |
| 6 | [TI • INA241A data sheet](https://www.ti.com/lit/ds/symlink/ina241a.pdf) | A4 gain and reference pins |
| 7 | [TI • LM74930-Q1 data sheet](https://www.ti.com/lit/ds/symlink/lm74930-q1.pdf) | Table 5-1, §§6.5, 7.3, 8.3, Fig. 8-1, RTN and thresholds |
| 8 | [TI • LM5170-Q1 data sheet](https://www.ti.com/lit/ds/symlink/lm5170-q1.pdf) | Table 6-1, §7.5, Figs. 8-18 and 9-8, §§8.3 and 9.1 |
| 9 | [ST • STM32G474RE data sheet](https://www.st.com/resource/en/datasheet/stm32g474re.pdf) | Pin mux, peripherals, ADC and DAC limits |
| 10 | [Victron • Wiring Unlimited, DC wiring](https://www.victronenergy.com/media/pg/The_Wiring_Unlimited_book/en/dc-wiring.html) | DC fuse selection and breaking capacity |
| 11 | [TI • TCAN1042HGV transceiver](https://www.ti.com/product/TCAN1042HGV) | CAN FD physical layer |
| 12 | [INL • 48 Volt Mild Hybrid Electric Vehicle Battery Test Manual](https://inldigitallibrary.inl.gov/sites/sti/sti/7364006.pdf) | Pulse duration, power and operating limits |
| 13 | [UL Research Institutes • Know Your Battery](https://ul.org/institutes-offices/electrochemical-safety/know-your-battery/) | Risks of suspect battery provenance |
| 14 | [Victron • VE.Bus BMS V2](https://www.victronenergy.com/media/pg/VE.Bus_BMS_V2/en/general-description.html) | LFP cell-level protection |
| 15 | [UL Solutions • Second-life battery evaluation](https://www.ul.com/services/second-life-electric-vehicle-battery-repurposing-facility-certification) | Qualification and grading of repurposed packs |
| 16 | [Sandia • DC Energy Storage](https://documents.pserc.wisc.edu/documents/research_documents/certs_documents/certs_publications/certs_microgrid/CERTS_Microgrid_DC_Energy_Storage_SNL.pdf) | Terminal versus case sensing, pp. 14–15 |
| 17 | [Keithley • Two-wire and four-wire resistance measurement](https://www.tek.com/en/documents/technical-article/two-wire-vs-four-wire-resistance-measurements-which-configuration-makes-s) | Sense points and lead error |
| 18 | [ZVEI • Thermal simulation models](https://www.zvei.org/fileadmin/user_upload/Presse_und_Medien/Publikationen/2020/Maerz/ZVEI_TLF_technischer_Leitfaden_0101_Thermosimulationsmodelle/ZVEI-TLF-0101-Thermosimulationsmodelle-Englisch-Juli-2020.pdf) | Thermal paths and connector models |

## 33. System references and handoff index

Use the manufacturer documentation for the exact device and hardware revision. A storefront identifies a model only. Confirm availability, cable and connector requirements, applicable approvals and support for a regulated DC input before procurement.

| ID | Document | Application |
|---|---|---|
| 19 | [ST • STPS30100ST candidate](https://www.st.com/resource/en/datasheet/stps30100st.pdf) | Reverse leakage, forward curves, junction and package limits |
| 20 | [Victron • Orion-Tr isolated DC/DC](https://www.victronenergy.com/upload/documents/Datasheet-Orion-Tr-DC-DC-converters-isolated-100-250-400W-EN-.pdf) | 48/12-30, page 2, operating range and derating |
| 21 | [Blue Sea Systems • 1011](https://www.bluesea.com/products/1011/Dash_Socket_12V_DC_with_Watertight_Cap) | Socket ratings and contact requirements |
| 22 | [MEAN WELL • NTS and NTU user manual, English](https://www.meanwell.com.tw/Upload/PDF/NTS%2CNTU-E.pdf) | Use the NTS-2200 tables, capacity guidance, external GFCI, remote connector, serial protocol and recovery |
| 23 | [MEAN WELL Australia • NTS-2200](https://www.meanwellaustralia.com.au/products/NTS-2200) | Voltage settings, continuous output and terminal variants. Verify exact suffix |
| 24 | [TI • TPS25947](https://www.ti.com/product/TPS25947) | Candidate auxiliary branch limiter. Use on 12 V only. Check minimum current setting and breaker curves |
| 25 | [TI • TPS2121](https://www.ti.com/product/TPS2121) | Optional low-power local logic selection only. Never place this device in the full rail path |
| 26 | [Rockwell • Guardmaster configurable safety relay](https://literature.rockwellautomation.com/idc/groups/literature/documents/um/440c-um001_-en-p.pdf) | Multi-channel evaluation, pulse diagnostics and cross-short detection principles |
| 27 | [SICK • Safe series connection](https://www.sick.com/media/docs/8/68/468/special_information_safe_series_connection_en_im0059468.pdf) | Fault masking in series contacts. Evaluate diagnostics for this design separately |
| 28 | [Analog Devices • Isolating data buses](https://www.analog.com/en/resources/analog-dialogue/articles/digital-isolators-protect-rs232-bus.html) | Control isolation and unintended ground paths |
| 29 | [CCOHS • Lead-acid battery precautions](https://www.ccohs.ca/oshanswers/safety_haz/garages/batteries.pdf) | Connection hazards and ignition precautions |
| 30 | [TI • dual-channel hardware shutdown reference](https://www.ti.com/lit/ug/tiduds9b/tiduds9b.pdf) | Independent interruption paths. Application-specific qualification required |

### Drawing index

- **H01–H04 and M01** • §§03–05, 34, 37, 46–54. Harness, dock assemblies, branch wiring and enclosures.
- **M02–M05** • §§06–14, 18–22, 39. Analog islands, breaker, boot, energy containment.
- **M06–M08 and S05–S06** • §§15, 34–39. Bias, permits, exchange, latch and timing.
- **S01–S04** • §§16–17, 23–27, 40–42. Dispatch, outlets and power train.
- **Design owner** • §§28–31, 43–45, 55–56. Evidence, unresolved choices and expansion.

> **Authority** • Check data sheets for the purchased revision. Resolve every conflict in the safe direction before authorizing a powered test.

## 34. The through bus inside each module

### H02 • one identical assembly in every converter

Dock in one direction. From left to right the head J106 accepts J105A of module 1. Its J105B accepts the next A. The last B takes the operating end cap J107. No jumpers, shelf or controller home runs. Every seam carries a parallel DC bus. Number modules from the head. Current ordinarily flows back toward the head.

```mermaid
flowchart TD
  A["J105A toward head"] --- T["Protected internal tee"]
  T --- B["J105B toward cap"]
  C["M05 output via K_OUT"] --> F["F_TAP at tee"]
  F --> T
  T --- N["Local PGND return"]
  U["P3 and P4 through pair"] --> K["Protected isolated M08 tap"]
```

### Construction and isolation

- **Main path** • Carry P1 and P2 directly between shells on paired, restrained copper leads and insulated junction blocks. No neighbor current through a converter PCB, output shunt, relay, wire splice on a board or battery clamp. Continue both poles when K_OUT, K_PORT or F_TAP opens.
- **Branch** • From D_OR use the §16 shunt, K_OUT, BUS_TAP, J104.1, source-end protection where required and F_TAP at the P1 tee. Keep the unprotected stub short and shielded. Return J104.2 directly to the P2 tee. Protect both feed directions. Independently measure the tee and branch side of the fuse, even with K_OUT open.
- **Auxiliary path** • P3 and P4 pass independently, with a protected local load and a reverse-blocked selectable starter injection. Signal paths follow §§05 and 48. Electronics may be idle while all through circuits remain connected.
- **Fault boundary** • F_HEAD covers the bank contribution. F_TAP protects a local branch. Neither limits every source feeding a trunk short. Each source needs independent cutoff. See §51 for open and short faults.

> **Service rule** • An empty battery port preserves the through path. Removing any converter separates it. Never unlatch, slide or replace a converter or the end cap with any feed connected.

## 35. Permanent 12 V auxiliary supply

### S05 and M08 • power through battery loss

Distribute an isolated two-wire AUX12 / AUX_R rail to each H02 tee and S02/S06. Target 12.0 V nominal and 10.8–13.2 V at each load. No tie from AUX_R to PGND or BUS_RET. Use isolated tap converters to local electronic domains and isolate all source feeds. Separate this network from ACC_RET. No current can use shields, debug leads or sense wiring as a substitute power return [28].

| Source or load | Hardware and sequencing |
|---|---|
| Cold start | One selected verified pack supplies an isolated, wide-input, current-limited starter from PORT_P/N through its own fuse, reverse protection, profile UV/OV, normally open two-pole K_START and separate shutdown FETs. Use a guarded local START with hardware time limit and keyed profile. Require §48 mechanical proof. No automatic draw on attachment |
| Normal run | Fuse BUS48 ahead of the appliance switch. Feed an isolated 48-to-12 converter with controlled inrush, run-feed current sensor, power-good and independent OVP. Give it priority using reverse-blocked OR paths. Do not parallel raw battery outputs or rely on OR devices to share current |
| Transfer | Start with main outputs inhibited. Supply all installed safety circuits, then enable one qualified stage. Verify normal feed under load, open the starter and prove its zero current and isolation before allowing appliances or a swap. A starter must not wake on brownout. Permit an isolated bench source for bring-up |
| Each tap | Current-limited, fused and reverse-blocked tee before its reservoir, isolated converter, local undervoltage supervisor and watchdog. Consider TPS25947 [24] on 12 V branches only. Qualify short selectivity. Use separate switched driver bias. Safety, CAN, presence and contact feedback stay awake |
| Shutdown | Dedicated hold-up for S06, safety telemetry and contact state as required by measured opening times. Always drop permits and coils on unsafe voltage. Loss of all bias must leave passive isolation and normally engaged discharge functional |

### Initial sizing contract

Target 75 W installed capacity with suitably protected ≥8 A trunk contacts. At 10.8 V, 75 W takes 6.94 A. Budget at the trunk for ≤2 W per active module, ≤0.5 W empty and ≤12 W central, including tap losses. Keep boost gate and power-stage relay loads on a current-sensed protected battery-local branch after K_PORT and before U401. Include those currents in §40. At 16 active, 44 W requires 55 W at 80% conversion. Require ≤60 W measured bus draw or revise §23.

Rate a starter for ≥30 W delivered for the entire qualified start, at most 60 s initially. Prove 15 waiting nodes plus one transitioning within the budget. At 11 V and 80%, 30 W needs 3.41 A before main precharge. Deny weak-source startup. Limit inrush, sequence taps and verify the starter’s own cutout without firmware. Keep all clamps locked until every starter path is off. For cold attachment use a trapped-key OFF position mechanically isolating all paths, including K_START, with all docks locked and the chain isolated and proven dead. Re-lock access before START. If this interlock is unavailable, require an isolated service feed for first attachment. Never bypass a lock. Verify hold-up from measured power and drop time, C ≥ 2Pt / (Vstart² − Vmin²), adding loss, ESR and tolerance. Example for a 2 W tap at 12 to 10.8 V for 20 ms gives 2.93 mF ideal. Only retain safety logic, never the power permits.

## 36. Shared shutdown and health logic

### S06 • one hardwired permission system for the whole chain

Use a dual-channel stop device, manual reset, independent supervisor watchdog, DOCK_OK, bus comparators, branch protection and set-dominant RACK_TRIP. S06 hardware interrupts both transmitters, DC load permission and both external AC permits. A stopped CPU cannot keep the chain running. An E-stop is distinct from service isolation.

| Link | First implementation for fault testing |
|---|---|
| RUN_A and RUN_B | Two separate isolated current-limited differential pairs, parallel high-impedance receivers. Distinct monitored pulse trains, e.g. 2 kHz and 3 kHz at 50% duty. Validate both high and low durations within ±15%, correct channel and four consecutive periods before assertion. Local independent clocks and hardware timeout ≤1 ms on missing/invalid pulses. Prove tolerance, loading and cross-short detection [26, 30] |
| Trip paths | Each decoder loss clears RUN_OK. A directly inhibits driver EN and UVLO. B directly removes U401, Q_ISO and conversion relay permission. Cross-trip both latches. Monitor both paths at their loads. Neither firmware nor a stuck data pin may defeat either independent inhibit. Fast local comparators bypass all pulse timing |
| HEALTH | S7 passes through two energized-healthy contacts per module and the independent B latch contacts. H04 joins S7 to S8 through 2.20 kΩ. At 2 mA expect 4.40 V before wiring. S8 returns uninterrupted. See §48 for the separate passive dock loop |
| Proof | With power stages blocked, open each contact in turn and verify loss centrally while others remain closed. Prove each RUN path by withdrawal. Require matching physical roster, feedback and contact-count challenge. Reject bypass, crossed pairs, welded contacts, diagnostic failure or cable loss. Repeat after any roster change and at a validated proof interval [27] |

### Avoid a circular start requirement

HEALTH reports containment. It can assert before RUN. Require DOCK_LOCAL_OK, valid safety power, watchdogs, no critical fault and one independently verified state from §37 at each module. S06 separately requires DOCK_OK before accepting HEALTH. Before initial RUN require all main paths proved open, end proof, emergency reset and outlets isolated. Allow only the locked, protected start feed and inspection state. A swapped pack repeats local checks under a fresh local arm while the other modules keep their permits. Global pulses are permission only. Each module also needs an expiring individually addressed command and local proofs.

Unexpected loss of a safety path opens HEALTH and latches stop. Require the failed-source transition to match §37. HEALTH remains valid through a proved isolation sequence, never by a blind fault mask. The common series loop cannot identify the failed unit or reveal every masked contact. Use feedback, witnessed self-tests and CAN diagnosis. Demonstrate single-fault coverage or add monitored independent return channels before release. No safety integrity level is claimed.

## 37. Controlled battery exchange

### M08 • battery removal with the closed chain energized

Use monitored, normally open K_PORT for both force leads, K_SEN for all Kelvin, voltage and thermistor leads and K_START for both isolated starter leads. Independently block the battery-local bias feed. Mechanically interlock starter selection, port access and exchange. Use positively linked feedback plus independent voltage and current proof. Never leave a permanently powered tap on a detached clamp. Port-side presence detection must be passive or isolated and energy-limited.

| State | Hardware evidence required to maintain HEALTH |
|---|---|
| SAFE_OFF / empty | Gates inhibited, breaker and Q_ISO off, precharge, bypass, output, starter, port and sense paths proved open. No backfeed, local voltage safe and safety logic alive. Battery absence is permitted |
| Inspect / qualify | Harness locked. Verify polarity and physical profile with protected sensing before closing main force path. K_SEN may close for checks. Pre-arm and §20 stimuli interlocked against external energy. Timed startup permits a protected starter only with service lock engaged |
| Active / unload | §15 and §22 proofs continuously valid for live conversion. Track capacity, contacts and protection. Zero command alone never authorizes removal |
| Isolating | Hardware latches off all power commands. Permit only a bounded decay with verified current direction, gate inhibition and expected contact transitions. Any overcurrent, lost safety supply, failed feedback or overdue transition opens HEALTH immediately |
| Trip | Loss of containment, detected weld or indeterminate state opens HEALTH, drops permits and locks release. Manual inspection and reset required |

### Release sequence

1. Latch the local request. S02 serializes requests and re-solves §23 without this battery. Transfer its contribution while it is still connected. If unavailable, reduce load by explicit branch shedding or deny uninterrupted service.
2. Command zero and verify decay. Block PWM, open Q_ISO and U401, K_MAIN, K_PRE and K_OUT in the validated order. Turn off local draw and the starter. Verify open feedback. Remove all sensing stimuli. Isolate K_SEN and both K_PORT poles. Hardware must supervise the full sequence without relying on CAN status alone.
3. Require independent bidirectional low-current proof on all force and starter paths, decay of every isolated reservoir and backfeed checks per §45. Then allow the hardware-driven **REMOVE** lamp and unlock only that port. No green on power loss. The battery terminals themselves remain live [29].
4. Secure replacement clamps while isolated. Lock, withdraw release and recheck identity, polarity, limits and all fresh proofs. Require a deliberate rearm, precharge and ramp. Never treat voltage recovery or insertion as a run request.

The service interlock can return from SAFE_OFF to locked inspection only after the access cover is shut. A BMS dropout invokes immediate local inhibition. Continue only if bounded safe isolation and the remaining source response are proven. Otherwise trip. No intentional live clamp pull, dock work or module exchange is allowed.

## 38. Discovery, commands and loss of data

### CAN FD • preliminary wire contract

Provide 120 Ω only in H03 and H04. Bond the isolated transceiver bus-side reference to AUX_R at each protected tap, with no path to BUS_RET. Use isolated data channels and regulated bus-side power. Prevent phantom return via CAN or shields. Start at 1 Mbit/s arbitration and 5 Mbit/s data with bit-rate switching. Validate delay including isolation, transceiver speed grade, stubs and every seam (§50).

1. Disable conversion and loads. Scan the factory ID of every module from head to cap during cold commissioning. Discover electrically by collision-managed polling. CAN cannot infer order. Resolve duplicates with power off.
2. Compare against signed-off order, node count and §36 proof. Issue a fresh session and acknowledged indices 0–15. No automatic reuse on reset. Recommission on any dock change. Requalify a swapped battery separately.
3. Broadcast standard 11-bit CAN ID 0x040 every 1 ms. One atomic 48-byte application message, unsigned little-endian fields. Normal operation never depends on a partial multi-frame update.

| Bytes | Command semantics |
|---|---|
| 0–3 / 4–5 | Session ID and 16-bit sequence. Wrap sequence modulo 65,536. Permit only strictly fresh frames in a bounded forward window. Session changes require a stopped enrollment |
| 6–7 / 8–9 | Enable mask and unload mask. Unload dominates and forces zero. Prepare transfers by ramping currents before asserting unload |
| 10–41 | Sixteen 16-bit current commands, mA into the controlled boost path. Zero for unused IDs. Reject any out-of-range value or command inconsistent with state |
| 42–43 / 44–47 | Protocol version 4 and flags as one byte each. Reserved flags zero. CRC-32C over bytes 0–43 with reflected polynomial 0x82F63B78, initial and final XOR 0xFFFFFFFF. No security claim |

Status IDs 0x180 + index, 32 bytes at 50 Hz per module. Bytes 0–3 session, 4–5 sequence, 6–9 post/tap mV, 10–13 signed total input/output mA, 14–15 lower W, 16–19 signed jaw temperatures in 0.1 °C, 20 state, 21 proof bits, 22–23 fault, 24–27 uptime ms, 28–31 CRC over preceding bytes. Use little-endian 16-bit pairs where applicable. Negative polarity is a fault state, not a wrapped voltage. Allocate high-priority 0x080 + index event messages with bounded rate. Freeze state and diagnostic bit definitions before firmware coding.

No valid command for 3 ms forces local inhibition. Expire status at 60 ms or earlier on hardware fault. Reject wrong session, duplicates and stale status. Revoke unresponsive nodes. Require worst-case utilization below 60% with stuffing, status, fault bursts and bounded retries. Verify 1 ms priority blocking, trip latency and bus-off. Disable rather than extrapolate on overload.

Add CAN ID 0x280 + index, 24 bytes at 10 Hz. Bytes 0–3 session, 4–5 independent sequence, 6–7 tee mV, 8–9 AUX mV, 10–17 four signed 0.1 °C terminal temperatures in §53 order, 18 latch flags, 19 validity flags, 20–23 CRC-32C. Require a valid frame before dispatch. Inhibit on 300 ms expiry. Local protection acts asynchronously.

## 39. Low-side short containment

### M05 • limit the energy remaining after source cutoff

A QL drain-to-source short during operation connects the LV_IN bank through R_CS and L501 even if the battery is isolated. D_GUARD alone cannot interrupt this path. A 470 µF bank at 31.5 V stores 0.233 J. With 54.4 µH and zero initial current the ideal peak is 92.6 A. A linear 25 mΩ loop predicts 87.5 A at 245 µs, 0.438 V at the shunt and an unclamped reversal near −28.1 V. The LM5170-Q1 CSA/CSB differential absolute maximum is ±0.3 V and each pin has a −5 V lower limit [8, §7.1].

```mermaid
flowchart TD
  LV["LV_IN bank"] --> Q["Q_ISO pair"]
  Q --> N["LV_FAST"]
  G["PGND"] --> D["D_FREE anode"]
  D --> N
  N --> R["R_CS then L501"]
  R --> S["SW1"]
  S --> L["QL to PGND"]
  S --> H["Upper path to D_GUARD"]
```

### Schematic change and initial screening limits

- Insert independently driven, default-off back-to-back MOSFETs Q_ISO after **all** LV bulk. Use a charge-pump driver suitable for continuous conduction, fast commanded release and active discharge. Separate its gate supply and disable path from QL. Keep effective LV_FAST capacitance ≤1 µF including parasitics. With 31.5 V and 54.4 µH, 1 µF alone contributes a 4.27 A zero-current lossless bound. Include existing current by energy summation.
- Place D_FREE anode at PGND, cathode at LV_FAST with low loop inductance. This lets current circulate through R_CS, L501 and a shorted QL. Add an upstream clamp and evaluate MOSFET avalanche, signed voltages on U401 and driver pins, conductor energy and reverse voltage on electrolytics. Retain the §19 SW clamp for other opening sequences.
- Independently sense R_CS with a fast comparator. Aim at 18 A, worst threshold ≤20 A, ≤5 µs from threshold to isolation. At 32 V and 54.4 µH the added current is 2.94 A in 5 µs. Verify saturation above this peak with margin. Trip both gates, Q_ISO and U401 and release contacts. Qualify balanced pin resistors, differential filtering and a low-leakage clamp against ringing. Target <0.25 V differential including transients. Respect peak-limit and stability constraints.
- In §20 test mode allow Q_ISO only on a verified energy-limited stimulus. Feed LV_IN and pull LV_FAST low. Prove blocking, then conduction. Reverse the test with LV_IN pulled low. Verify actual turn-off and discharge. A weld, ambiguous result or failed freewheel test inhibits.

> **V18 hold** • Replace all linear estimates by switching simulations with hot nonlinear parts, existing current, dead control power, shorted devices and real clamps. Require fault containment evidence before PWM.

## 40. Two-sided current and power limits

### S02 and M07 • guarantee power without exceeding commands

For each interval use lower and upper post voltage, efficiency and tracking bounds over delay, ripple, tolerance, temperature and all permissible pack recovery. Estimate at the BUS48 delivery boundary including cable, switch, diode, tee, dock, fuse and R_SUM losses (§49). Use a separate upper bound at the source branch before trunk losses, default 1.00. Bound release of stored energy separately in §41. Missing lower evidence means zero admitted watts.

```text
Ilim = min(verified profile, hardware, thermal, sag, harness, 10 A)
B    = min(240 W, 5 A * 46 V) - branch_error_W
Icap = max(0, min(Ilim - Iother_hi, B / (eta_hi * Vhi)) - dI)
Plo  = eta_lo * Vlo * max(0, Icap - dI)
Phi  = eta_hi * Vhi * (Icap + dI)
```

Iother_hi includes start, local gate bias, coils and upstream draws on this battery. dI bounds absolute boost current error. Treat a disabled and physically isolated branch as zero. Include bias when verifying total battery fusing. Reduce Icap further for every unmodeled limit. Clip to verified operating windows, then round down before summing. Require direct output protection per §16. Check every command against the path model in §49.

Sum Phi for the simultaneous ceilings, including any stale contributions still possible until timeout and in-flight changes. Enforce ≤2,944 W and ≤64 A at the worst bus floor. When necessary scale down the command caps, recompute Plo and check the bounds again. Charge tracking error once per active source even during a downward handoff. Reduce departing current and verify its decay before reusing headroom. Apply the same test to every dispatched vector and transition. Under-limit the independent aggregate hardware trip to respect 70 A / 3,220 W with all tolerances, including a separate power bound above 46 V.

### Worked mixed-source screening case

Assume an approved total 10 A per source, local draws ≤0.8 A, additional 9.00 A command cap, dI = 0.10 A, net lower efficiency 0.88, branch upper 1.00, branch margin 5 W. Use 24.0–24.4 V and 12.0–12.2 V as **bounded loaded intervals**. Prove them over the command horizon or widen Vhi and reduce commands. The high branch is 222.04 W, below 225 W. The aggregate high bound is 2,886.52 W or 62.75 A at 46 V.

| Installed set | Lower bus W | Useful W before cap |
|---|---|---|
| Twelve 24 V and two 12 V | 2,443.58 | 1,679.38 |
| One 24 V pack removed | 2,255.62 | 1,544.04 |
| Two 24 V packs unavailable | 2,067.65 | 1,408.71 |

The example assumes §49 losses fit the efficiency envelope. Check each exchange. Enforce the bound using the most restrictive posted voltage across all taps, including rise and fall during delay. Outside 46–50 V exclude normal dispatch. In §11 use only one current-limited starter module, with direct input and output hardware limits through the entire voltage ramp. A recovered 26 V pack invalidates a 24.4 V upper bound. Recalculate before granting permission. Never use the lower efficiency as the command divisor.

## 41. Ripple, step response and braking

### S01 and S04 • distinct current waveforms

A resistive 60 Hz appliance draws pulsating power at 120 Hz. Screen the unbuffered inverter against a mean of 1,500 / 0.80 = 1,875 W plus a 1,875 W cosine term. At 46 V, including a conservative 100 W fixed load on the common path gives 42.93 A mean, 51.71 A RMS and 83.70 A peak. The AC conversion term alone gives 49.92 A RMS. Actual idle draw, filtering, crest factor, nonlinear loads and input controls change the waveforms. Test at the inverter switch itself.

| Check | Calculation or initial acceptance rule |
|---|---|
| Bulk ripple | At 48 V a constant source leaves 27.62 A RMS of sinusoidal capacitor current. At 120 mF, ideal voltage amplitude = 1,875 / (2π × 120 × 48 × 0.120) = 0.432 V. Start with bank ESR ≤2 mΩ over temperature, verify all harmonics. Settled ±1% applies to the cycle mean. Set continuous ripple ≤1.2 V peak-to-peak and preserve absolute limits |
| Droop | From 48 to 46 V, 120 mF supplies 11.28 J, only 5.71 ms at 1,975 W before ESR. From 47.52 V it supplies 8.53 J before ripple. Evaluate each step at the lowest instantaneous starting voltage. One missing 230 W contribution for 3 ms costs 0.69 J |
| Rejection | From 48 to 50 V there is 11.76 J of headroom. Residual 2,944 W consumes that in 4.0 ms. At 48.9 V only 6.53 J remains to 50 V at the head. Subtract remote voltage rise per §49. Cut drive locally and size the brake independently of CAN |
| Recovery | 180 mF rising from 46 to 48 V needs 16.92 J. With 220 W reserve this takes 76.9 ms, leaving 23.1 ms for all other delay. Smaller systems need more reserve or smaller admitted steps |

### Required transient controls

1. Fit independent fast hardware droop/load cutoff, overvoltage gate inhibit and brake sensing. Prototype a normally off pulsed 0.75 Ω bank with blocking switch, local comparator, current sense, separate fuse and latched temperature/energy trip. At 49 V it draws 65.3 A and 3.20 kW. Start at ≥100 J pulse capability, verify repeated pulses and DC interruption. Never rely on it for sustained source faults.
2. Target 48.9 V turn-on, 48.4 V release and 51 V independent hard trip. Verify nuisance margin against maximum ripple, temperature and errors. Reject continuous brake cycling. Include switch-short and open-brake faults. Keep the shutdown dump separate.
3. Qualify source step, hot restart, 120 Hz, loss and rejection at all phases. Integrate actual net energy deficit and excess to the first protective action. If the bank cannot bridge detection and disconnection, add independent fast control/storage or restrict appliance classes. No surge or instantaneous 1,500 W step is promised.

## 42. AC permission and load enforcement

### J404 • isolated low-voltage interface to a qualified AC assembly

Use two independent normally open series power contactors with monitored auxiliary contacts, manual no-voltage release and a separately powered AC line and power monitor. Specify coil interruption at both controller and external latch. All control pairs are isolated, energized to permit and fail off on lost power. Return AC proof as pulses. Test all short combinations. No protective-earth switching.

| Pins, each pair + / return | Function |
|---|---|
| 1–2 and 3–4 | AC_PERMIT_A and AC_PERMIT_B. Independent S06 safety outputs via INV_TRIP and contactor logic to K_AC1 and K_AC2. Both required, no bypass by a serial command |
| 5–6 and 7–8 | AC_K_FB1 and AC_K_FB2 monitored mirror feedback. Detect weld or commanded-state mismatch. Latch off and open DC isolation on disagreement |
| 9–10 and 11–12 | AC_PROOF from upstream qualified waveform and LIMIT_OK from independent W/VA/current limiter. Assert LIMIT_OK only with valid measured channels, valid setting, self-test and no trip |
| 13–14 and 15–16 | Variant ID and contactor assembly ID using supervised codes. Require correct voltage, keyed mating and test readback |
| 17–18 and 19–20 | Dual encoded isolated limit request and independent measured setting echo. Use a validated coded interface with heartbeat, timeout and invalid-state lockout. No static open circuit can mean full power |
| 21–22 and 23–24 | Downstream dead-output proof and monitored manual reset request. External reset cannot bridge either permit or clear an active latch |

### Enforcement contract

- Provide calibrated, simultaneous isolated voltage and current measurement. Compute true real power as mean(v × i), apparent power as Vrms × Irms and direct current/crest thresholds. Start with physical profiles 0, 100, 200, 300, 600, 900, 1,200, 1,260, 1,380 or 1,500 W. Select the highest supported value within Pac. Default to zero. Change only with contacts open and the setting echo verified.
- For first qualification cap VA at the selected numerical W limit. Enforce the lesser of profile VA / nominal voltage, approved continuous assembly current, breaker/cable limits and variant current. Independent instantaneous short and overcurrent hardware precedes any software window. Account for sensor and threshold error by derating. A 1,500 W unity-PF load needs a genuine continuous 12.5 A at 120 V or 6.25 A at 240 V.
- Require hardware peak/energy trip, full-cycle W and VA check every cycle and direct DC protection during the detection and opening interval. Demonstrate total let-through against §41, including nonlinear surge, a welded pole, both restart paths and a severed RC lead. Reduce load or disallow the assembly if the timing cannot be met. The 1,500 W target does not permit an unbounded first cycle.

No AC operation before the exact protective assembly, rated disconnects, grounding, leakage, dead-output monitor, tested timing and reset behavior are documented.

## 43. Review closure and added tests

### Traceability to the independent review of Revision B

These are design dispositions and required evidence. They are not recorded test passes. Retain the full V01–V17 matrix. Each test owner supplies a controlled fixture plan, waveforms, limits including uncertainty and a pass/fail record.

| Review finding | Retained action | Qualification |
|---|---|---|
| 1 • Live QL short | Q_ISO after local storage, D_FREE, independent latch, signed pin limits, §§12–13, 19–20, 39 | V11 and V18 |
| 2 • AC power and contactor | Dual direct permits, hard limit, feedback and independent shutdown, §§24–27, 42 | V15–17 and V19 |
| 3 • RMS and peak load | Separate boundary shunts and waveform requirements, §§16, 41 | V17 and V20 |
| 4 • Source ceiling | Two-sided dispatch, measured trip and transient bounds, §§17, 23, 40 | V09, V12 and V21 |
| 5 • Precharge proof | Dedicated residual and error budget, §11 | V06 and V21 |
| 6 • ADC and bypass | WREG invalidation, conversion token, per-pin decoupling, §§06, 08 | V03, V13 and V22 |

### Additional qualification matrix

| Test | Required evidence |
|---|---|
| V18 • Fault energy | Simulate live QL short at all phases with battery present, isolated and losing bias. Sweep saturation, initial current, Q_ISO failures, diodes, parasitics and clamps. Document SOA, energy, signed pins and safe decay. Use limited surrogates only |
| V19 • AC | Test all codes, wrong model, broken enable lead, false telemetry, welded contact, early AC, W and VA overloads, low PF and power return. No reclosure. Verify setting readback, clearing and downstream proof |
| V20 • Power train | Capture synchronized tap, source, load, inverter and bank currents. Check 120 Hz ripple, step envelope, peak current, hot ESR, temperature, brake duty, fuse clearing and rejection without comms |
| V21 • Margins | Test at both efficiency extremes and 46 V. Include recovered source voltage, quantization, stale commands, ramps, residual offset, minimum resistance and precharge leakage. Prove ceilings even during handoff |
| V22 • Sensing | Trigger on power-up, WREG, START and DRDY. Prove 5 ms slots on both islands, 100 ms cutoff and pin bypass placement. Check hold-up and no unpowered injection |
| V23 • Auxiliary | Start worst roster from one approved source. Transfer at light and full bias. Test shorted tap, open return, reverse feed, deep discharge, brownout and last-source loss |
| V24 • Safety trunk | Open, bridge or cross each conductor on an isolated fixture. Force both pulse failures, missed stations, contact weld and masking. No restart after stop or reset |
| V25 • Exchange | Apply §45 at worst load and every position. Include a stuck starter and unplanned loss. Verify no release unless all proofs agree |
| V26 • Sustained rating | Complete §44 thermal, endurance, source-loss and cooling tests. Record actual reduced limits if any target fails |

## 44. Rating validation and 3 kW expansion

### Continuous 1,500 W acceptance

The reference installation is a power example, independent of energy capacity. For one hour at 1,500 W useful, the 1,975 W bus model at 88% battery-to-bus conversion consumes approximately 2.24 kWh at the posts before locally supplied bias. Verify installed usable energy, thermal reserve and cell-level limits separately. Use emulators for long runs before supervised qualified packs.

1. Start at 20–30 °C in a protected fixture. Measure every source and sink, isolated auxiliary draw, actual loaded-voltage intervals, efficiency and precharge limits. Bin sources by proven intervals. Validate over the proposed enclosure ambient range and derate to the hottest qualified point.
2. Hold each intended continuous profile at its highest reproducible admitted load for ≥3 h and until all monitored hot spots change <1 °C over 30 min under fixed ambient, whichever takes longer. Include both inverter variants separately, combined outlet cases, low bus, high current and restricted cooling. Enforce all rated temperatures with uncertainty. Blocked fins or loss of any external equipment fan must cause derating or shutdown.
3. Record thermal images and probes at both jaws, disconnects, shunts, seams, connectors, diodes, magnetics, bank and brake. The conservative 1,975 / 0.88 − 1,500 ≈ 744 W loss envelope spans the whole system before battery-local bias. Measure where it is dissipated. Keep battery ventilation away from switching hardware.
4. Demonstrate each single planned exchange with reserve. Repeat with one pack declining, too little reserve, controller reset and full electrical loss on a limited simulator. Do not grant uninterrupted status outside the measured envelope. Publish only validated continuous W, VA, ambient, transient and reserve limits.

### Future derivative • physically and electrically separate release

| Sizing example | Rev D | Future 3,000 W |
|---|---|---|
| Useful load | 1,500 W combined | 3,000 W, prefer 240 V single phase |
| Fixed allowance / incremental efficiency | 100 W / 80% | 160 W / 80%, provisional |
| DC demand / at 48 V | 1,975 W / 41.15 A | 3,910 W / 81.46 A |
| DC capacity with 10% reserve | 2,194.45 W minimum | 4,344.45 W minimum |
| Source capability at 46 V | 47.71 A | 94.45 A |
| 24 V example in §40 | 12 active, 13 installed for one loss | 24 active, 25 installed for one loss |

Reserve room for a separate two-input head and two independently protected, independently terminated chains of up to 16 converters each. No direct connection between chain ends. Require new protection, sharing, synchronized dispatch, CAN, auxiliary, brake, storage, thermal and AC qualification. The present 16-entry command and 70 A limit exclude a 32-unit string or software-only 3 kW upgrade.

## 45. Release-proof details and final handoff

### M08 • what the REMOVE lamp certifies

Require an independent service interlock powered by AUX12, an isolated fixture for its proof inputs and a visible distinction between EMPTY, OPERATING, WAIT, REMOVE and FAULT. Only the module-side port may be handled under this sequence. The dock contacts and through conductors remain hazardous. Cold service with all power isolated uses §35. Isolate and discharge the whole chain for servicing the fixed equipment.

| Proof | Initial acceptance target for a controlled bench design |
|---|---|
| Port current | Dedicated DC-capable bidirectional low range at both force conductors encompassing every branch, including the startup feed. Use protected range switching or isolated high-sensitivity measurement. Require abs(I) plus uncertainty ≤10 mA for ≥200 ms on each after disabling every local and starter draw, before port separation and again afterward. This diagnostic threshold never permits load breaking |
| Contacts | Independent positive opening evidence for K_PORT both poles, K_START both poles, K_SEN all channels, local bias path, K_MAIN, K_PRE and K_OUT. Monitor actual contact state and prove no welded parallel path with a bounded diagnostic while locked. No inference from coil command alone |
| Energy | Verify local LV_IN, LV_FAST, LEG_H and HV_LOCAL <0.5 V and no rebound. Discharge isolated electronics, prove absence of transfer from the live tap and remove all tests before release. Do not apply an absence-of-voltage rule to still-attached live battery posts |
| Timing | After a zero command require rapid inhibition on any abnormality. Start with ≤100 ms for commanded isolation and contact feedback after current has decayed, plus a separately supervised ≤60 s bleed interval. A 22 kΩ × 470 µF local bleed from 53 to 0.5 V takes 48.2 s nominal. Add switched discharge for margin, including LV_IN |
| Failures | Keep the access lock engaged on stale signals, lost auxiliary power, open return, connector disagreement or any uncertainty. Use a physical guarded exchange position or locked battery tray for a released build. Exposed loose clamps alone cannot enforce the sequence |

### Final schematic submission

- Supply domain netlists and failure states for every interface, proof-latch truth tables including startup and empty stations, sequencing diagrams, calibration equations and expected pin waveforms. Include the program-independent shutdown paths.
- Provide component stress, PCB isolation, harness, fuse, power, thermal and CAN timing workbooks. Map open issues to V01–V38 and preserve failed results. Record which hardware revision and firmware were tested.
- First release is the instrumentation fixture with switching locked out. Test a single independently supplied module first. Expand to multiple modules only after acceptance of the preceding stage. No live module exchange or certification is implied.

> **Approval boundary** • A green indication requires affirmative electrical and mechanical proof. If a practical sensor or contact assembly cannot meet these requirements, retain power-down battery service until the design is revised and requalified.

## 46. Physical layout and expansion

### One repeatable enclosure

Arrange the units side by side on individually supported feet. From the operator’s view the left face carries A, the right face B. Engage the guides and draw the faces together horizontally. Add a module only at the cap end with the system isolated. All repeated modules use the same housing, electronics, connectors, harness and firmware. A four-module assembly is one example of a variable-length chain.

```mermaid
flowchart TD
  H["Head and protected outputs"] --- A["Module 01"]
  A --- B["Module 02"]
  B --- C["Module 03"]
  C --- D["04 · Empty port"]
  D --- E["Coded end cap"]
  H --> X["External dry inverter"]
  P1["24 V LFP"] --> A
  P2["12 V AGM"] --> B
  P3["24 V LFP"] --> C
```

| Physical item | Quantity for N converters | Electrical role |
|---|---|---|
| Supervisor head | 1 at left | S01–S06, J106, stop, display, two capped 12 V ports and protected feed to separate dry AC assembly |
| Source enclosure | N, from 1 to 16 | One independent battery per port. Internal H02 passes all circuits and carries accumulated current |
| Operating end cap | 1 at right | Keyed J107 closes diagnostics and terminates CAN. Relocate only during cold expansion |
| Joined faces | N load-carrying seams plus one cap seam | Count head-to-first and every inter-module joint. Include both end assemblies in the parts list |

### Worked placement

In the illustration modules 01 and 03 each use a qualified 24 V LFP battery. Module 02 uses a separate 12 V AGM. Module 04 stays docked in SAFE_OFF and receives auxiliary power. Following §40, 469.92 W of net lower-bound capacity allows 258.34 W useful. With the 12 V outlets disabled this permits a 200 W AC profile only if the remaining checks pass.

> **Expansion** • No external carrier, common chassis or loose links are required. Specify length as head width + N × installed module pitch + cap projection. Derive pitch from connector travel, wire bends, heat rejection and access. Never use a connector to support another case.

## 47. Controlled connector and harness schedule

### H02–H04 • Amphenol Floating Mate 4+12

Select the standard 4+12, black housings without a protective-earth contact [31, 32]. One upstream plug A and one downstream receptacle B per module. J106 matches B. J107 matches A with only the termination circuits populated. All mating pairs follow §05. Freeze the functional assignments here and on every harness drawing.

| Item per converter | Manufacturer part number | Quantity and installation |
|---|---|---|
| J105A plug | C10-781650-1000 | 1 on left, pin contacts, proposed fixed face |
| J105B receptacle | C10-781651-1000 | 1 on right, sockets, proposed floating face |
| P1–P4 at A | C10-781685-021 | 4 silver pins, 25 mm² catalog option |
| P1–P4 at B | C10-781690-021 | 4 silver sockets, same conductor option |
| S1–S10 at A | ZH-795850-161 | 10 tin-plated machined signal pins, 16 AWG |
| S1–S10 at B | C10-780107-161 | 10 tin-plated sockets, 16 AWG |
| Floating attachment | C10-781688-000 | M4 candidate. Confirm side, quantity, torque, washers and float travel from released drawings |
| S11 and S12 | No metal contacts | Reserved. Fit approved cavity treatments if required by the housing design |

Start with manufacturer-approved 25 mm² flexible pigtails on the four power circuits. Keep flexibility at the moving shell. The 12 V pair may use the 16 mm² option C10-781685-011 / C10-781690-011 after drawing and crimp approval. Transition to smaller branches only at protected tees. For CAN or signal pairs evaluate the matched 20 AWG ZH-795850-201 / C10-780107-201 option. Never trim strands or double-crimp an unapproved barrel.

### Footprint and drawing hold

- Catalog maxima are 120 A per power contact and 5 A per signal. The table gives 45 K power temperature rise, pollution degree 2, IP2XB and 100 cycles. No protective earth, mains, weather seal or load-breaking function is assigned to this connector.
- The catalog gives 2.4 mm floating space without a signed travel envelope. Do not assume ±2.4 mm. Obtain both dimensioned mating and cable-entry views, polarization, panel keepouts, contact depths, crimp specs, low-level contact performance and insertion force. Confirm which member may float. Mechanical guidance must work even with minimum available float.
- Use P1–P4 and S1–S12 as aliases on provisional symbols. Provide a controlled translation to molded cavity numbers, pin face, socket face and both rear views. Verify by continuity through a real pair before generating crimp lists. No invented pad numbers or automatic mirror. Keep branches electrically distinct in the model even where copper joins them.

## 48. Dock interlocks and end networks

### H03 at the head and H04 at the tail

H03 is the only electrical head. It transmits RUN_A/B, measures both coded loops, connects the run supply and terminates CAN. At each right-hand face, including J106, fit two opposing, lockable draw latches. Each latch must independently prove its own final travel on two isolated contacts. Use mechanically positive opening on release or an equivalent monitored arrangement. Prove face seating separately from handle position. Test each path before power enable.

| Circuit | Physical connection and supervision |
|---|---|
| P1–P4 | H04 has insulated blind wells and no conductive jumpers or power takeoff. Confirm omitted contact retention and fit. A mated cap encloses potentially live contacts |
| S1/S2 | 120 Ω at J106 and 120 Ω across J107 only. Nominal 60 Ω DC across the isolated, unpowered bus. Verify tolerance and both physical ends |
| S3–S6 | No RUN loopback or DC bridge in H04. Receiver pairs continue through H02. Define transmitter loading and line damping separately from CAN |
| S7/S8 | HEALTH_F via H03 latch group B, each H02’s two monitored healthy contacts and both downstream latch B contacts. H04 returns through 2.20 kΩ, 1%, to HEALTH_R |
| S9/S10 | DOCK_F via H03 latch group A and each downstream latch A pair. Passive even with every converter off. H04 returns through 3.32 kΩ, 1%, to DOCK_R |
| S11/S12 | No connection at either end. A weather cap for storage must lack the operating codes |

### Decode and prove

Drive HEALTH with a supervised 2 mA source and DOCK with a separate 1 mA source. Expect 4.40 and 3.32 V respectively before lead drops. Start bench windows at 4.1–4.7 and 3.1–3.55 V. Check source accuracy, compliance, leakage, switch wetting, wire resistance and worst-case contamination. Independently modulate and monitor the two test currents to expose cross-coupling. Reject open, short, swapped loads, bad response or stuck comparators. A valid code proves neither count nor power continuity.

DOCK_OK requires a valid passive path and head lock proof. DOCK_LOCAL_OK requires local seat and latch feedback. Use separate sensing poles where needed to keep loops floating. Open either loop in RUN to latch RACK_TRIP directly. Keep main energy off until both paths, individual contacts and the enrolled roster pass. A qualified isolated starter may provide diagnostic auxiliary power first (§50). No timed blanking of a running dock fault.

> **Release prevention** • The switch must change before seal unload or contact motion. A separate trapped mechanical lock holds the faces together until cold service. Never credit connector pin length or human reaction time with interrupting DC.

## 49. Distributed voltage drop and heating

### S02 • enforce the installed order

Index units from 1 nearest the head to N at the tail. Segment k extends from the preceding tee to tee k, with the first starting at the head collector. Include both poles, the mated interface, pigtails, crimps, junctions and all intermediate copper exactly once. Measure the worst hot, aged loop resistance r[k] in ohms. Treat F_HEAD, R_SUM and the head return separately as rH. A cap carries zero main current.

```text
Iseg[k] = sum(Iout[j] for j = k ... N)
Vtee[i] = Vbus + Iseg[1] * rH + sum(Iseg[k] * r[k] for k = 1 ... i)
Ppath   = Iseg[1]^2 * rH + sum(Iseg[k]^2 * r[k] for k = 1 ... N)
```

These are steady source-only equations. Include any measured tee drains with sign. Use upper currents for heating and rise, and include ripple RMS and transients separately. Enforce each conductor, contact and temperature limit. Apply path losses once at BUS48 (§40). When the available efficiencies stop at the local tees, subtract the upper path loss before computing reserve. Check branch power and current before those losses.

### Sixteen-position sensitivity check

With 5 A maximum per source, an upper envelope is Iseg[k] ≤ min(Itotal, 5 × (N − k + 1)). Loading the far positions first is conservative for a common resistance. The examples use **0.60 mΩ loop per segment** solely for sensitivity. They exclude rH.

| Total current | Sum of segment currents | Tail rise | Loss in segments |
|---|---|---|---|
| 41.15 A at 48 V (§44) | 509.20 A | 0.306 V | 11.19 W |
| 64 A scheduling ceiling | 646 A | 0.388 V | 19.58 W |
| 70 A protection boundary | 665 A | 0.399 V | 21.11 W |

Retain **0.20 V maximum** through the complete main path at the approved steady operating point, including rH and uncertainty. For 70 A and 16 positions, even zero rH permits 0.30075 mΩ per equal segment before any margin. The example fails that target. As a copper-only check, 150 mm per pole at 25 mm² and 17.2 nΩ·m already costs 0.206 mΩ before heating and joints. No full-chain power rating follows from the contact current rating.

For each requested vector, simulate loss of each source, its transfer ramp and all allowed reorderings. Place stronger sources near the head. Reduce power or length when needed. Require 46–50 V at every active tee through dynamics and 48 V ±1% settled mean at BUS48. Reduce §41 rejection headroom for the highest remote voltage. Never raise the head setpoint to hide a bad joint.

### Resistance target for the 14-module example

Place the twelve 24 V sources nearest the head, followed by both 12 V units. At the §40 upper bounds each contributes at most 222.04/46 A or half that value, respectively. The sum across segments is 441.67 A. With rH = 0.40 mΩ, equal 0.35 mΩ segments give 0.180 V rise and 8.26 W total loss. At 0.50 mΩ the rise reaches 0.246 V. These are design examples. Measure hot resistance before setting current limits.

## 50. Startup, CAN and auxiliary continuity

### Start from either end of the chain

1. With all energy isolated, latch the head, every module and the coded cap. Check continuity, polarity, isolation, identities and no alternate return. Commission a physical order record. Reconfiguration invalidates prior proof.
2. A single trapped START key may select one protected starter. In this state the other starters are physically inhibited. The key is obtainable only with every face locked, cables guarded and the cold-service lock closed. K_START requires local mechanical proof and hardware timeout. A missing cap or open seam must prevent starter access. If this cannot be implemented, use a protected isolated service feed for commissioning and disable field black start.
3. Apply diagnostic AUX12 only. S06 checks DOCK before requesting healthy contacts. Prove both end codes, roster, latch feedback, emergency channels, contact opening challenges, branch isolation and watchdogs. Require no uncontrolled injection through the interface. Abort on mismatch. Only then issue restricted startup permission.
4. Permit one selected source to precharge and raise the bus per §11. Require a coherent voltage rise at every tee and at S01. Run outputs stay off. On normal-feed transfer prove K_START open, starter current zero, AUX_OK at every unit and §51 integrity checks complete. Then admit other sources individually and re-evaluate load limits. Loss of proof latches off.

### Auxiliary budget and return isolation

Use the §49 signed model on P3/P4 with the actual injection node. For the normal head supply, remote loads see a drop. A tail starter feeds toward the head. Test both directions, each possible starter position, OR transition, holdup recharge and open P4. Require 10.8–13.2 V everywhere including ripple, current-limiter drop and inrush. Example only, a guaranteed 11.8 V feed with 0.4 V reserved for dynamics leaves 0.6 V for copper and connections. At 75 W and 10.8 V end-to-end the total loop must be ≤86.4 mΩ. Rate and fuse both injection paths. Keep every local protection channel powered with its own battery absent.

### Communications release checks

- Maintain pair twist up to contact entry. Target ≤30 mm electrical stubs and choose a provisional ≤3 m overall trunk. Confirm final length, pair geometry, loading, transceiver loop delays, bit timing, sampling and EMC with all 16 units and the end cap installed. No return through a case.
- Require the version 4 schedule in §38. Reject mixed versions. Capture CRC errors, retries and worst-case occupancy during load steps and interlock events. A slower rate requires a new schedule and timing proof. Provide isolated tap test pads at both ends.
- Verify that an open CAN conductor, dead node, electrical midpoint or lost cap cannot mask a hardware stop. Never use message receipt as a dock or contact proof.

## 51. Broken conductors and fault containment

### M06, H02 and S01 • protection without a working network

A broken main contact can leave the signal contacts intact. A separated group can keep converting into its own small capacitance, with the central brake on the other side of the break. A short between two sources can also circulate current without crossing R_SUM. Neither the coded cap nor a healthy CAN bus proves power-path integrity.

| Fault or condition | Required path and response |
|---|---|
| P1 or P2 opens under load | Independently sense local tee voltage, BUS_TAP and HV_LOCAL. Provide fast direct gate cut, Q_ISO cutoff and safe commutation. Inhibit on excessive rise, fall, reverse current or loss of the validated tap window. Drop HEALTH, open K_OUT after safe decay and trip head loads. Do not wait for heartbeat loss |
| Loss of head storage | Analyze the smallest isolated segment at peak current. Provide local pulse absorption on the correct side of each possible break, including the through wiring. Coordinate clamps with §§14, 19, 39. No credit for S01 bulk across an open pole |
| Main pair short | Fuse the bank contribution and every branch in both available feed directions. Independently stop source drive on local bus collapse, branch overcurrent and input faults. Calculate clearing I²t including current-limited sources below fuse pickup. F_HEAD opening alone cannot clear a distributed fault |
| Open sense lead or return | Inhibit on invalid dividers, unexpected common mode or loss of isolated supply. Verify every shield, debug tool, AUX_R, battery-negative bond and metal case against alternate fault current |
| Power-to-signal bridge | Use protected isolated receivers, current limiting and transient protection. Analyze P1 into AUX12, CAN, RUN, HEALTH and DOCK individually with sources present. A cross-fault must drop permits without propagating damaging voltage |
| Resistive contact | Monitor both ends for local heat per §53. Compare calibrated voltage profiles against predicted drop. Remove permits on unsafe heating or inconsistent readings. A cold high-resistance joint can evade open-circuit checks |

### Proof and sizing

TAP_OK requires healthy monitors and the correct state-dependent window. Allow a dead bus before precharge. During precharge supervise direction, minimum and maximum slope, and a bounded deadline. Before normal dispatch exercise a small known test load with each source separately under a restricted envelope. Compare tee and head voltage, delivered current and R_SUM response. Limit an unverified tail to the proof fixture. Include empty positions in cold path tests. Use branch-local fast cut throughout startup.

Provide fail-safe bleeds and protected test points for every separable energy store. For each island, bound absorbed energy by Cmin × (Vlimit² − Vtrip²) / 2. Subtract residual inductive energy and compare the remainder to integrated source energy during shutdown. Meet the §14 gate deadline or a tighter value where required.

Screen all paths for 100 A thermal design and ≥125 A pulse scenarios. Keep inverter peaks behind the head bank. Compare both forward and reverse connector currents to manufacturer limits. A 120 A catalog maximum gives no authorization for a 125 A test. Obtain written pulse data or bound the actual connector waveform below the derated limit by design. Otherwise restrict the system or reopen connector selection.

## 52. Rugged enclosure and sealed interface

### Mechanical requirements for a freestanding module

The connector provides touch protection only. Protect it inside a dry joint formed by the two enclosure faces. Preserve independent sealed electronics cavities behind both halves. Maintain pollution degree 2 or better in the protected connector volume. Keep water, loose conductive debris and battery gases away from the seam.

| Feature | Proposed implementation and drawing checks |
|---|---|
| Frame and support | Rigid coated heat-spreading body, insulated internal barriers, replaceable corner bumpers, feet and individual handle. Carry bending and impact loads through the case. Allow case expansion and minor support variation without prying contacts |
| Locating features | Recess both electrical faces below impact ribs. Engage asymmetric tapered guides first, then electrical guides, contacts and finally gasket stops. Reject upside-down, reversed, wrong-cap or half-seated engagement |
| Latch and lock | Two recessed opposing over-center latches per seam with secondary retention, captive lock and independent A/B sensing per §48. Hard stops bound seal compression and prevent contact bottoming. Prove force and release travel at extremes |
| Environmental boundary | Captive replaceable perimeter face seal on the B side, flat protected mating land on A. Seal fasteners and rear harness feedthrough separately. Use a compliant sealed boot or an independent dry bulkhead behind the moving insert. Keep drainage outside the seal |
| Field surfaces | UV-resistant polymer guards, corrosion-compatible fasteners, insulated handles, clear ON, WAIT, REMOVE and FAULT text. Recess controls. Preserve direct emergency-stop access. Shield the pressure vent from splash and abrasion [36] |
| Cap and port closure | Keyed operating cap and distinct plain transport covers with the same crush stops. Seal unused battery and accessory ports. A plug-in cable needs its own qualified strain-relieved entry and mated rating |

### Mechanical release checks

Set the design targets to IP66 and IP67 separately on each exposed configuration [33], a 1 m handling drop of a disconnected, discharged, capped module onto concrete, and vibration qualification [34, 35]. Qualify the supported assembled chain separately. No drop with live batteries attached. Validate guides, flex leads, dielectric barriers, seal compression, vent and continuity after abuse. Measure compression at the least and most favorable tolerance stacks, including latch wear, cable spring force and thermal cycling.

> **Guarded boundary** • Never wet-mate or separate under load. Close only clean, dry faces. No chaining across unsupported gaps, lifting a chain by one handle or moving it with batteries connected. No approved whole-system outdoor rating exists.

## 53. Thermal design and weather limits

### Keep the power path cool inside a closed case

Use an electrically insulated heat spreader coupled to external fins on the back or top of each unit. Keep fin paths clear at every pitch. Use no unfiltered through-air openings in sealed electronics. Seal or isolate fasteners crossing thermal interfaces. Select a pressure-equalization vent by enclosure volume, thermal ramps and specified ingress tests. Verify condensation after hot shutdown and cold soak. A vent does not establish ingress performance.

| Measurement | Location and action |
|---|---|
| DOCK_A_P / DOCK_A_N | Insulated sensors on the P1 and P2 terminations behind A. Monitor actual crimp region and open/short faults |
| DOCK_B_P / DOCK_B_N | Same on B, including head J106. Monitor loaded auxiliary contacts on thermal coupons and add production sensors if warranted |
| T_CASE and T_STAGE | Case reference away from local hot spots plus hottest semiconductor, magnetics and brake regions. Separate from clamp NTCs. Never compensate away a dock alarm |
| Moisture and inspection | Provide a protected leak indicator in the seam or validate equivalent inspection. Contamination, condensation at contacts or compromised barriers require shutdown, lockout and inspection |

### Quantify heat before choosing the pitch

- At 70 A a 0.10 mΩ resistance produces 0.49 W in one pole. A degraded 1 mΩ contact produces 4.90 W at that point. Test the first seam with an empty nearest battery port and strong remote sources. Through heating continues with local PWM disabled.
- Establish a measured upper bound on contact-to-sensor lag and temperature difference. Derive the independent raw trip below the weakest material limit by subtracting sensor error, gradient, delayed heating and a documented margin. Provide a lower derating point, hysteresis and fault latch. Reduce **aggregate downstream current** through the affected seam. A hot through joint requires shutdown if derating cannot guarantee margin.
- Screen a 200 W local transfer at 88% stage efficiency as roughly 27.3 W conversion loss. A 30 K case-rise allowance would require ≤1.10 K/W to ambient before bias, neighboring heat, sunlight and connector dissipation. Use stage-specific losses for final sizing. Include passive loss, solar loading, still air, clogged fins, adjacent inverters and device junction-to-case paths.

### Operating boundary

Target −20 to +50 °C operation with derating and −40 to +70 °C storage for the disconnected module. Restrict use to the intersection of tested module, battery, harness, head and load limits. Start only at 20–30 °C on the dry bench. Keep the MEAN WELL inverter in a separate dry ventilated location per [22]. Shield the AC system and 12 V outlets during use. Retain battery ventilation, terminal guards and ignition separation [29]. No rain-exposed clamp exchange, wet outlets or sealed battery compartment.

## 54. Service, expansion and cycle life

### What may stay energized

| Operator action | Permission and physical boundary |
|---|---|
| Exchange one battery | Only §37 and §45 after affirmative REMOVE for this port. Require sheltered dry access. Keep dock latches, cap, auxiliary through wiring and all adjacent covers locked |
| Operate with a port empty | SAFE_OFF with safety electronics, permissions, temperature sensing and through links healthy. No battery power credited. Fit the port cover |
| Add, remove or reorder a module | Full cold service below. A failed converter body cannot be bypassed live. Rejoin the remaining identical modules and move the coded cap |
| Clean or replace a connector, latch, gasket or cap | Full cold service. Reject wet, pitted, bent, overheated or loose contacts. Replace damaged parts and repeat proof tests |
| Missing, inconsistent or stale proof | Deny unlock. Remove power under the approved isolation procedure. Never equate a dark indicator with zero voltage |

### Cold service sequence

1. Stop appliances, remove AC/DC load permissions and open monitored isolation. Ramp sources down, verify zero flow, inhibit switching and latch shutdown. Block remote and automatic starts.
2. Isolate all battery feeds including every starter, test supply, normal auxiliary feed and external backfeed. Secure batteries separately. Lock and tag every source. Provide an independent means to establish and verify physical disconnection with control power absent.
3. Let monitored bleeds discharge head, branch, isolated auxiliary and any separated segment. Provide protected service test points on both sides of possible opens. With a proved instrument verify absence of hazardous voltage and current, including relative to the case. Verify local <0.5 V limits and no rebound. Require a documented zero-energy criterion for every node. Never rely on elapsed time or one head measurement.
4. Release the captive service lock only after independent proof. Support both bodies, release both latches and slide axially. Fit transport covers to each loose face. Inspect, dry, document and reassemble with the coded end at the new tail. Restore all barriers.
5. Confirm position record, cycle counts, continuity, polarity and insulated returns. Repeat §50 with a new session. Invalidate stored power limits and rerun the installed-order checks. No automatic reclose.

### Wear policy

Track physical mate/unmate cycles for each serialized plug and receptacle, including the head and operating cap. Include factory testing, repairs and any contacting cover. Count conservatively when service history is incomplete. Use the maintenance record because mating occurs unpowered. Flag inspection and spares at 80 cycles. Retire at 100 cycles or earlier on damage or unknown history unless the supplier approves a validated alternative. Apply a separate life limit to the frequently handled battery harness.

## 55. Dock and enclosure qualification

### Add to V01–V26

Use isolated, current-limited fixtures and rated protective barriers. Simulate destructive faults before physical injection. Log test unit, connector IDs, order, age, temperature, conditions, instruments, calibration, uncertainty, pass rule and outcome. Every row below is open.

| Test | Minimum acceptance evidence |
|---|---|
| V27 • Mapping | Check A-to-B and J106/J107 mappings against production drawings and real parts. Verify all contacts in both views, polarity, NCs, barriers and incorrect-mate rejection |
| V28 • Mechanics | Record guide engagement, insertion and extraction forces, float, stops, cable loads and seal compression at tolerance limits. Prove closed contacts cannot authorize motion. Test partial seating and one latch only |
| V29 • End loops | Try absent, swapped, shorted, bridged or wrong end codes, a plain cover, stale membership, welded switches and crossed signals. No hazardous start or automatic reset. Each latch independently stops the chain |
| V30 • Joint resistance | Four-wire map both main poles and the auxiliary loop, cold and stabilized hot. Repeat at 0, 25, 50, 80 and 100 cycles on dedicated samples. Meet §49 drop and §53 thermal margins after aging |
| V31 • Loading | Validate 1, 3, 14 and 16 positions, strongest sources first and last, empty middle module, all single exchanges, phase extremes and stale commands. Reject loads outside §49 even if §23 passes |
| V32 • Split bus | Open each pole separately with control intact on an energy-limited surrogate. Include separated sources, bank-side fuse loss, shorted tee and open return. Prove §51 response, discharge and no unintended return |
| V33 • Auxiliary | Start at both ends and in the middle. Test simultaneous start attempts, lost P3 or P4, run transfer, shorted tap and brownout. Require selective shutdown or safe stop and no starter restart |
| V34 • Data | Measure eye margin, termination, latency, bus utilization, error response and CAN isolation with maximum chain and powered-down nodes. Confirm no hazardous output after wrong-order commissioning |
| V35 • Environment | Test dust, jet and temporary immersion independently on representative mated and capped assemblies, including ports and vents. Inspect for ingress, insulation failure and corrosion. Repeat after abuse |
| V36 • Handling | Perform 1 m drop on isolated capped samples, face/edge/corner, plus supported transport vibration and latch retention. Repeat V27–V30, insulation and ingress. No exposed conductors or unintended release |
| V37 • Heat | Soak sealed cases, adverse airflow and solar load. Inject engineered resistive joints and sensor faults. Confirm aggregate derating, independent latch and post-trip peak temperature limits |
| V38 • Service | Demonstrate trapped-key exclusion, dead-chain test points, out-of-order recovery, cycle retirement and dry battery-only release. Verify no remaining startup path or mixed protocol version |

## 56. Schematic handoff and controlled references

### Rev D delivery checklist

| Owner | Deliverable and release gate |
|---|---|
| Electrical | H02 on M01, H03 on head, passive H04 and complete J104–J107 mating matrix. Include fuse direction, test points, pin protection, tap and dock monitoring. Show both nominal and fault-current routes |
| Mechanical | Datum stack, two-sided guide and latch drawings, strain relief, replaceable seal detail, fin clearance, operating and transport caps, lock dependency and battery guard. Provide insertion force and mate sequencing proof |
| Controls | Version 4 signal dictionary and state tables for dock, loss, empty, battery release, inhibit and recovery. Supply ordered path model with worst-case dispatch, capacity, dropout and post-swap records |
| Safety and test | Independent review of the full design, V01–V38 reports and explicit measured limits. Keep hardware, production, wet-operation and appliance releases separate. No live dock exchange |

### References for the new interface

The design references in §§32–33 remain applicable. Verify current supplier drawings, applicable test editions and exact equipment variants before release.

| ID | Source | Use |
|---|---|---|
| 31 | [Amphenol • Floating Mate catalog](https://amphenol-industrial.com/wp-content/uploads/amphenol/floating-mate-connector-series-ic-27.pdf) | Standard 4+12, pages 6–8. Housings, contacts, wire options, cycle rating and limits |
| 32 | [Amphenol • Floating Mate series](https://amphenol-industrial.com/products/floating-mate-connector-series/) | Alignment features and product selection. Obtain controlled mating drawings separately |
| 33 | [IEC 60529 • Enclosure protection](https://webstore.iec.ch/en/publication/2452) | Dust and water test basis. Each claimed protection level requires evidence |
| 34 | [IEC 60068-2-31 • Rough handling](https://webstore.iec.ch/en/publication/516) | Handling test methods. The 1 m target is a project choice |
| 35 | [IEC 60068-2-64 • Random vibration](https://webstore.iec.ch/en/publication/104354) | Establish mounting, axes, spectrum and duration for the intended transport environment |
| 36 | [Gore • Enclosure vent guidance](https://www.gore.com/resources/faq-gorer-protective-vents) | Pressure cycling, moisture, installation and limits. Verify the full enclosure |

> **First hardware** • Build the harness measurement fixture, an unenergized two-module mechanical sample with both end pieces and an isolated safety simulator. Keep source and appliance energy disconnected until the applicable gates in §§31, 43 and 55 close. No test in this document is recorded as passed.
