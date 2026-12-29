"""Direct reset and trip mask, progress watchdog and physical output enables."""
from circuit import *


def witnesses():
    sheet("Contacts","C3 hardware evidence and service lock",
          "Dry contact pairs belong to C3    •    Request lines cannot serve as feedback    •    A missing channel is an inhibit")
    block("01    Local positive proofs","The thermal chain shares the manual stop.",
          "U1802 must latch every sampled opening.", "V3V3 returns must remain local to Control.")
    for n,sig,target,duty in [
            (7601,"FAULT_N","Local.Healthy","Local E-stop and thermal chain healthy"),
            (7602,"PORT_LOCKED","Local.Lock","Key, cover and seam mechanically retained"),
            (7613,"EXT_OK","Local.External","Independent external safety interlock"),
            (7617,"BR_CLEAR","Local.Reset","New manual cold reset only")]:
        external(n,sig,target,"in",duty)
        res({7613:769}.get(n,n),"10K",sig,G)
    external(7616,"INPUT_LOSS","Local.Loss","in","Independent normally grounded loss contact","high trips")
    res(7616,"10K",V,"INPUT_LOSS")
    external(7618,G,"Local.Return","return","Local panel only","open inhibits")
    tp(1205,"BR_CLEAR")
    tp(1311,"INPUT_LOSS")
    block("02    Panel and appointment", "S9685 selects member or pilot.",
          "The start switch at C1 gives no permission.", "The MCU must sustain AUX_HOLD after boot.")
    external(7642,"WITNESS_V","Local.Wet","out","Limited wetting for positive contacts")
    # A single 1 k common source would collapse into several 10 k returns.
    res(7642,"120R",V,"WITNESS_V",size="1206")
    external(7650,"PILOT_OK","Local.Pilot","in","Pilot pole, other pole is MEMBER_OK")
    res(7650,"10K","PILOT_OK",G)
    tp(7651,"PILOT_OK")
    tp(7643,S)
    block("03    Progress independent of the FPGA clock", "U1859 requires new rising edges.",
          "Each edge needs a fresh CPU heartbeat.", "A stalled clock or DC level must time out.")
    res(1850,"4K7","FPGA_SAFE_KICK",G)
    timer(1859,"FPGA_SAFE_KICK","PROGRESS_OK",2,"200K")
    tp(1888,"PROGRESS_OK")
    tp(1889,"FPGA_SAFE_KICK")


def acquisition():
    sheet("Cold","Common output inhibit and gate supply",
          "U1859 watches CPU and FPGA progress    •    U1880 masks U711 and clears the arm in U1802    •    Check PB8 option bytes before use")
    block("01    Direct disable","U1880 disables both banks on any low input.",
          "STOP_N includes the six current and loss", "trips. U1802 handles contact sequencing.")
    chip(1880,"SN74HCS30PWR",PW,"A B C D E F GND Y NC NC G H NC VCC",
         "CLK_RST_N NRST CK_PROGRAM_N CK_DONE CK_INIT_N STOP_N PGND OUTPUT_DISABLE NC NC PROGRESS_OK COMP_OK NC V3V3_LOCAL",
         inputs=(1,2,3,4,5,6,11,12),out=(8,),supplies=(7,14),left=(1,2,3,4,5,6,11,12))
    res(1881,"4K7",V,"OUTPUT_DISABLE")
    res(701,"10K","COMP_OK",G,role="PB8 fail low. No external boot drive")
    block("02    Live request to Power","U1850 has an active HIGH enable.",
          "R8201 holds LIVE low without FPGA drive.", "Power R5812 pulls down the disabled output.")
    chip(1850,"SN74AHCT1G126DBVR",DBV,"OE A GND Y VCC",
         ["LIVE","PROGRESS_OK",G,"MR_OK",S],inputs=(1,2),out=(4,),supplies=(3,5),supply=S)
    res(1851,"10K","PROGRESS_OK",G)
    power(683)
    block("03    Cold arm and clock checks","U1802 requires a new AUX_ARM edge.",
          "Verify manual reset, watchdog expiry and", "no rearm when a short trip disappears.")
    tp(1854,"OUTPUT_DISABLE")
    tp(1891,"LIVE")
    res(1935,"4K7","UVLO_CMD",G)
    res(1936,"4K7","SYNC_GATE",G)


def actuator():
    sheet("Sequence","Eight requests with one physical inhibit",
          "U1802 owns order    •    Both U711 enables share the direct trip and watchdog    •    Disabled outputs return low through resistors")
    block("01    Common physical cutoff","U1880 on Cold disables both banks.",
          "Observe the Power commands downstream.", "Check decay and leakage while disabled.")
    chip(711,"SN74LVC244APWR",SO+"TSSOP-20_4.4x6.5mm_P0.65mm",
         "OE1_N A1 B4Y A2 B3Y A3 B2Y A4 B1Y GND B1 A4Y B2 A3Y B3 A2Y B4 A1Y OE2_N VCC",
         "OUTPUT_DISABLE PRE_CMD TEST_DRIVE MAIN_CMD LOAD_RAW JOIN_CMD PWM_DRV K_OUT_CMD UVLO_D PGND "
         "UVLO_CMD K_OUT_REQ PWM_GATE JOIN_REQ LOAD_REQUEST MAIN_REQ TEST_FIRE PRE_REQ OUTPUT_DISABLE V3V3_LOCAL",
         left=(1,2,4,6,8,19,11,13,15,17),inputs=(1,2,4,6,8,19,11,13,15,17),
         out=(18,16,14,12,9,7,5,3),supplies=(10,20))
    power(7612,7632,7633,7634)
    block("02    Relay and resistor paths","Bias both sides during configuration.",
          "U1802 enforces the PRE and JOIN exclusion.", "Do not infer contact position from a request.")
    for j,name in enumerate(("PRE","MAIN","K_OUT","JOIN")):
        res(1920+j,"4K7",name+"_REQ",G)
        res(1930+j,"4K7",name+"_CMD",G)
    for n,sig in enumerate(("PRE_REQ","MAIN_REQ","JOIN_REQ","K_OUT_REQ"),1953):
        tp(n,sig)
    block("03    Independent load lock","R8619 interrupts the physical load request.",
          "The separate EN_PWM lock is on Drive.", "Power has its own omitted links.")
    res(8619,"0R","LOAD_RAW","LOAD_DRIVE",omit=True,role="No inverter permission")
    res(8620,"10K","LOAD_RAW",G)
    tp(1957,"LOAD_RAW")


def enrollment():
    sheet("Pulse","Pickup evidence and battery characterization",
          "D0 prepare    •    D1 fire once in U1802    •    D2 requires measured recovery    •    Do not substitute a timer for measured pickup")
    block("01    Pickup evidence to U1802","Keep the MCU match inputs asserted.",
          "Pickup requires an actual response.", "Equal static readings do not prove closure.")
    for n,sig in enumerate(("LV_MATCH","OUT_MATCH","MAIN_VERIFIED","OUT_VERIFIED"),1926):
        res(n,"10K",sig,G)
    tp(1933,"MAIN_VERIFIED")
    tp(1934,"OUT_VERIFIED")
    block("02    One FPGA interval","U711 masks TEST_FIRE during loss of progress.",
          "No separate analog pulse limit remains.", "Verify TS415 and failed-on switch behavior.")
    res(1961,"4K7","TEST_FIRE",G)
    tp(1961,"TEST_FIRE")
    tp(1963,"TEST_DRIVE")
    block("03    Read back the actual request","The FPGA checks J7636 after U711.",
          "This cannot prove current or recovery.", "R97702 remains absent on Power.")
    res(1962,"330R","TEST_DRIVE","TEST_REQ")
    res(1963,"10K","TEST_REQ",G)
    power(7636)
    tp(1964,"TEST_REQ")


def final_stage():
    sheet("Drive","Synchronization, feedback and PWM inhibit",
          "SYNCIN at 100 kHz    •    PA8 command at 20 kHz only after EN_PWM    •    Remove gate permission on missing LM5170 feedback")
    block("01    Launch and return","Return actual SYNCOUT via U1807.",
          "The Power side supplies the nFAULT pull-up.", "Do not substitute outgoing SYNCIN.")
    power(675,672,677,681,674)
    res(1801,"33R","SYNC_GATE","SYNCIN")
    res(8322,"2K2","UVLO_D",G)
    res(8305,"100K","NFAULT_D",G)
    schmitt(1807,"SYNCOUT","NFAULT_D","CLK_FB","DRIVE_OK")
    tp(8202,"AGND")
    tp(1308,"DRIVE_OK")
    tp(1940,"SYNCIN")
    tp(1941,"CLK_FB")
    tp(1949,"NFAULT_D")
    tp(1951,"UVLO_D")
    block("02    Physical PWM inhibit","JP602 interrupts the enable after U711.",
          "Verify withdrawal with a stuck command", "and stopped oscillator. No output authority.")
    res(8323,"2K2","PWM_DRV",G)
    res(8324,"4K7","PWM_GATE",G)
    add("JP602","OPEN PWM lock","DNP","Resistor_SMD:R_0603_1608Metric","Link","1 2",
        ["PWM_DRV","EN_PWM"],"Physical PWM inhibit",fit="DNP")
    res(8309,"10K","EN_PWM",G)
    power(673)
    block("03    Pulse and readback","U1802 masks PA8 with the actual EN_PWM.",
          "Observe CMD_DIG after the series part.", "U1802 also checks the returned clock.")
    res(8220,"10K","CMD_PWM",G)
    res(8224,"4K7","PWM_AND",G)
    res(8223,"33R","PWM_AND","CMD_DIG")
    power(676)
    for i,sig in enumerate(("PWM_GATE","PWM_DRV","EN_PWM","PWM_AND","CMD_PWM","CMD_DIG"),1943):
        tp(i,sig)


def interlocks():
    witnesses()
    acquisition()
    actuator()
    enrollment()
    final_stage()
