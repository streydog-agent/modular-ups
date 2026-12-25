# Pin review for D.01

The cited PDFs are identified by publication number and SHA-256 in [the source manifest](sources.csv). The [attached specification](Battery_Module_Design_RevD.md) contains links to the remaining design references. Numbers below identify document sections in the supplier PDFs. No component or package has received procurement approval.

| Function | Source used | Result and remaining work |
|---|---|---|
| U201 / U901 isolation | TI SLLSFK1C, Fig. 6-2 and pin descriptions | ISOW7741 DFM-20. Primary 1–10, secondary 11–20. Three forward channels and one reverse. VSEL low for 3.3 V, EN/FLT pulled up. Confirm rail startup, EN behavior, filter choice, ripple, clearances and effective bypass capacitance. |
| U203 / U903, optional U306 | TI SBAS501D, Table 5-1 and §9.1.5 | ADS1220 PW-16. Pin 3 to local digital ground, 6/8/9 floating, DRDY on 14. Negative clamp swaps AIN0 and AIN1 at parent. U306 is a separate optional post measurement, held DNP. |
| U307 | TI SBOSA30D, Table 5-1 | INA241A4D pin 4 grounded, REF2 on 3 and REF1 on 7. Pin 8 senses high. Prove common mode and differential under reversed connection and interruption. The −20 to +120 V input and ±30 V differential absolute limits do not imply linear operation. |
| U401 | TI SNOSDF6, Table 5-1 and Fig. 8-1 | LM74930-Q1 RGE. Switch 3 and RTN left open, GND 13 connected. Logical 25 means the isolated RTN exposed pad. Confirm land naming from the selected package before footprint work. CS+ receives 50 Ω. U409 qualifies FLT with supply, drive and state. Pump, VS conditioning, safe operating area and threshold tolerances remain open. |
| U701 | ST DS12288 Rev 6, Fig. 7 and Tables 12–13 | STM32G474RE LQFP64. SPI1 PA5–7, SPI2 PB13–15, FDCAN1 PA11–12, DAC1_OUT1 PA4. PC6/PC7 for independent DRDY capture. Final DMA, clock, timer, ADC sampling and option-byte audit required. |
| U501 | TI SNVSAQ6D | Functional boundary only. Symbol numbers are logical, with no mapping to the PHP package. Audit unused channel, power pad and all controller supports before physical implementation. |
| J105A / B, J106 / J107 | Amphenol IC-27-2 pp. 6–8 | 4+12 catalog selection only. No signed travel, panel cutout, pin mirror, ordered crimps or IP qualification. |
 
## Reset interactions

ST Table 12 notes 3, 5 and 6 describe retained PC13–15 options, JTAG pull-ups, and the 5.1 kΩ USB-C dead-battery pulls on PB6/PB4 controlled by PA9/PA10. D.01 moves reset intent to PB9, uses PB3 only for a buffered observation and adds unidirectional U711/U712 readback boundaries. Choose fail-safe, partial-power-down tolerant buffers. Do not let a GPIO authorize reset or drive back into proof logic. Configure SWD only, disable SWO, keep PC13–15 clear of RTC/LSE functions and set UCPD1_DBDIS before driving PA9 or PA10. Verify power transitions at the pins.

## Symbol conventions

These project-local symbols are editable. The six named IC types above have different maturity levels. Only the first five types carry reviewed physical pin maps. Remaining blocks use functional terminals. For the study diodes, terminal 1 is the **anode** and 2 the **cathode**. This may differ from standard footprint conventions. Explicit remapping and independent review are required before physical assignment. The shunts use distinct force and sense pads. No copper, footprint library, fabricated land, routed creepage or measured isolation is implied.
