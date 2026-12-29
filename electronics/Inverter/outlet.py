"""Unmodified appliance, factory receptacles and the single bed bond."""
from circuit import add


def appliance():
    add("INV90001","NTS-450-148GFCI","NTS-450-148GFCI","","NTS450",
        "DC+ DC- RC1 RC2 L N PE FG","INV48_P P2 RC1 RC2 OEM_L OEM_N PE_HEAD PE_HEAD",
        "Both factory sockets accessible. No added AC wiring. Verify PE to FG and site protection",
        ids=("DCP","DCN","R1","R2","L","N","PE","FG"),left=("DCP","DCN","R1","R2"))
    add("PE90001","TE 130191   /   M5 bed","130191","","Bond","PE","PE_HEAD",
        "TE SOLISTRAND ring on LD-135. One unswitched 12 AWG bond from FG. No neutral or P2 bond")
