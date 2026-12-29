"""Intact appliance and protected, field-wired load cord. No AC on the PCB."""
from circuit import add


def appliance():
    add("INV90001","NTS-450-148GFCI","NTS-450-148GFCI","","NTS450",
        "DC+ DC- RC1 RC2 L N PE FG","INV48_P P2 RC1 RC2 OEM_L OEM_N PE_HEAD PE_HEAD",
        "Factory GFCI and local switch. No internal alterations. Confirm FG bond and suffix",
        ids=("DCP","DCN","R1","R2","L","N","PE","FG"),left=("DCP","DCN","R1","R2"))
    add("J9301","NEMA 5-15P","HBL5266C","","CordPlug","HOT NEUTRAL PE","OEM_L OEM_N PE_HEAD",
        "Captive mating plug. Verify complete output assembly before use")
    add("QF90001","SU202M-C6","2CDS272337R0064","","SU202M","1 2 3 4","OEM_L LOAD_L OEM_N LOAD_N",
        "Branch-rated two-pole breaker in retained enclosure. Installation approval pending",left=(1,3))
    add("J9302","NEMA 5-15R","HBL5269C","","CordConnector","HOT NEUTRAL PE","LOAD_L LOAD_N PE_LOAD",
        "Single protected cord outlet. No parallel sources. Verify cord OD and ratings")
    add("W90001","Permanent PE","12 AWG cord earth","","EarthWire","BOND OUTLET",
        "PE_HEAD PE_LOAD","Continuous cord earth including breaker enclosure bonding")
    add("PE90001","PE bonding point","Panduit LCA12-10-L","","Bond","PE","PE_HEAD",
        "OEM case bond point. Confirm approved terminal and first-make last-break")
