"""Passive insulated clip sensors. The jaws have no electrical connection to the NTCs."""
from circuit import *


def field():
    sheet("Clips","Battery clamp temperature and pilot key",
          "Two separate floating beads with insulated leads    •    No electrical contact to either post    •    Open or short denies use")
    block("01    Insulated clamp leads","C3 adds 4.99 kΩ at both ends of each NTC.",
          "Return each pair separately to the board.", "Check jaw insulation, lead faults and heat lag.")
    for i,tag in enumerate("PN"):
        n=31000+100*i
        pins=("J102.4","J102.5") if not i else ("J103.9","J103.10")
        wire=tag+"_T"
        ret=tag+"_COM"
        external(n+3,wire,pins[0],"both","Insulated bead sense","open invalid")
        external(n+4,ret,pins[1],"both","Dedicated bead return","open invalid")
        res(n+14,"20K",V,wire,precision=True)
        res(n+15,"100R",ret,G,precision=True)
        cap(n+14,"10n",wire)
        tp(n+1,wire)
        tp(n+2,ret)
    block("02    Hot and broken sensors","Both windows use the same 3.3 V scale.",
          "40 to 75 percent are circuit trials only.", "A low on either output inhibits the station.")
    div(31220,V,"T_MIN","15K","10K")
    div(31222,V,"T_MAX","10K","30K")
    cmp4(31003,V,G,["T_MIN","P_T","P_T","T_MAX","T_MIN","N_T","N_T","T_MAX"],
         ["P_WINDOW_OK","P_WINDOW_OK","N_WINDOW_OK","N_WINDOW_OK"])
    for i,tag in enumerate("PN"):
        ok=tag+"_WINDOW_OK"
        res(31230+i,"4K7",V,ok)
        res(31232+i,"22K",ok,"CLIP_"+tag+"_OK")
        tp(31210+i,ok)
    block("03    Seat and role","Pressing START alone cannot enable the battery.",
          "R31319 stays open until returns are verified.", "The FPGA checks complementary pilot contacts.")
    external(31200,"MEMBER_OK","Pilot.NC","in","Physical member code, pilot must be low")
    res(31205,"10K","MEMBER_OK",G)
    external(31201,"CHECK_SEAT","Seat.NO","in","Both boot locks and source profile retention")
    res(31206,"10K","CHECK_SEAT",G)
    and3(31210,"P_WINDOW_OK","N_WINDOW_OK","CHECK_SEAT","CLIPS_SEATED")
    res(31319,"100R","CLIPS_SEATED","CLIP_OK",omit=True,role="Blocked pending installed return and clip qualification")
    res(31320,"10K","CLIP_OK",G)
    tp(31212,"CLIP_OK")
