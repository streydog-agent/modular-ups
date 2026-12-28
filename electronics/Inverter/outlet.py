"""Intact appliance and protected, field-wired load cord. No AC on the PCB."""
from circuit import *


def appliance():
    sheet("Appliance","Manual appliance and branch protection",
          "MEAN WELL NTS-450-148GFCI    •    120 V 60 Hz candidate    •    DIP ON ON OFF OFF    •    No J402 cable    •    OEM switch OFF until DC_READY")
    block("01    Intact appliance","The remote remains physically unused.",
          "Open permits operation at the local switch.",
          "Blank the second factory socket.")
    add("INV90001","NTS-450-148GFCI","NTS-450-148GFCI","","NTS450",
        "DC+ DC- RC1 RC2 L N PE FG","INV48_P INV48_N NC NC OEM_L OEM_N PE_HEAD PE_HEAD",
        "Factory GFCI and local switch. No internal alterations. Confirm FG bond and suffix",
        ids=("DCP","DCN","R1","R2","L","N","PE","FG"),left=("DCP","DCN","R1","R2"))
    add("J9301","NEMA 5-15P","HBL5266C","","CordPlug","HOT NEUTRAL PE","OEM_L OEM_N PE_HEAD",
        "Captive mating plug. Verify complete output assembly before use")
    block("02    Protected output cord","Field wiring only. No remote disconnect.",
          "Verify common trip, available current and",
          "fault clearing on this exact inverter.")
    add("QF90001","SU202M-C6","2CDS272337R0064","","SU202M","1 2 3 4","OEM_L LOAD_L OEM_N LOAD_N",
        "Branch-rated two-pole breaker in retained enclosure. Installation approval pending",left=(1,3))
    add("J9302","NEMA 5-15R","HBL5269C","","CordConnector","HOT NEUTRAL PE","LOAD_L LOAD_N PE_LOAD",
        "Single protected cord outlet. No parallel sources. Verify cord OD and ratings")
    block("03    Protective earth","Continuous through all operating states.",
          "Never join P2, neutral or a pilot to PE.",
          "Verify installed bond and GFCI function.")
    add("W90001","Permanent PE","12 AWG cord earth","","EarthWire","BOND OUTLET",
        ["PE_HEAD","PE_LOAD"],"Continuous cord earth including breaker enclosure bonding")
    add("PE90001","PE bonding point","Panduit LCA12-10-L","","Bond","PE",["PE_HEAD"],
        "OEM case bond point. Confirm approved terminal and first-make last-break")
