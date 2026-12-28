"""One physical load-end. Off-board denotes a wired part, not a second power board."""
from circuit import *


def terminals_and_bank():
    sheet("Front","Load-end contacts and floating returns",
          "J9106 mates to station A only    •    P2 remains connected    •    C4 belongs to the communications island    •    S11 and S12 cavities stay empty")
    block("01    Trunk and local star", "P1 is the incoming trunk, BUS48 is after SUM.",
          "One point only between returns at NT91001.",
          "No P3 to P6. JINV1 is the B7 JINV interface.")
    pins="P1 P2 S1 S2 S3 S4 S5 S6 S7 S8 S9 S10 S11 S12".split()
    add("J9106","INV   power and signal","1327FP + 1327G6FP + 43020-1200","","InvPort",
        "P1 P2 H L A+ A- B+ B- HEALTH HR DOCK DR NC NC",
        "P1 P2 CANH CANL RUN_A_P RUN_A_N RUN_B_P RUN_B_N HEALTH_F_A HEALTH_R DOCK_F_A DOCK_R NC NC",
        ids=pins,left=pins[:2]+pins[2::2])
    add("JINV1","INV   four springs","4 x P70-1000045R","","ClockPort","TEST A B RET",
        "REF_TEST CLK_A CLK_B CLK_R_ISO",ids="C1 C2 C3 C4".split())
    add("NT91001","ONE STAR","Copper net tie","NetTie:NetTie-2_SMD_Pad2.0mm","Star",
        "BUS BRICK",[G,"INV_RET"],"Secondary and primary at P2 only",fit="LAND")
    res(2205,"120R","CANH","CANL",size="2512")
    res(2206,"120R","CLK_A","CLK_B",size="2512")
    res(2207,"330R","REF_TEST",F)
    for n,net in [(9191,G),(9192,F)]:
        add("J"+str(n),net,"Captive return target","C4:ReturnProbe","Wire","P",[net],
            "C3 separate low-energy matched return challenge only",fit="LAND")
    tp(9101,"P1")
    tp(9102,G)
    block("02    Independent passive stops","Direct-opening contacts, no shared return.",
          "S7 uses two states. S9 has no bypass.",
          "Check dry switching at the actual test current.")
    for i,(first,last,local,seat) in enumerate([("HEALTH_F_A","HC_IN","SEAT_OK","SEATED"),
                                                ("DOCK_F_A","DC_IN","LOCK_OK","LOCKED")]):
        # Dual-contact safety switch, dedicated key. Opening .11 to .12 is mechanical.
        wire="WET_"+seat
        add(f"S{90007+i}","D4NS-1BF","D4NS-1BF","","GuardNC","11 12 21 22",
            [first,seat,wire,local+"_W"],"Independent seat / lock cam",ids=(11,12,21,22),left=(11,21))
        signal(9150+i,"ZBE102",seat,last,ids=(11,12),pads="NC1 NC2",role="Red mushroom, independent NC block")
        res(9110+i,"1K",S,wire)
        down(9120+i,local+"_W","2K2")
    res(9115,"2K2","HC_IN","HEALTH_R")
    res(9116,"3K32","DC_IN","DOCK_R")
    res(9117,"330R","HC_IN","END_SHUNT")
    add("U9121","VO617A-4","VO617A-4","Package_DIP:DIP-4_W7.62mm","VO617A",
        "A K E C","END_LED END_SINK HEALTH_R END_SHUNT","Only across 2k2 through 330 ohms")
    res(9118,"560R",S,"END_LED")
    fet(9118,"END_B","P2","END_MID")
    fet(9119,"END_A","END_MID","END_SINK")
    down(9119,"END_A")
    down(9122,"END_B")
    block("03    Isolated series receivers","LEDs conduct before endpoint rails are valid.",
          "A pulse is active low, idle is high.",
          "Use separate edge acceptance and expiry.")
    for i,letter in enumerate("AB"):
        n=9122+i
        chip(n,"TLP2361(TPL,E",SO+"SO-5_4.4x3.6mm_P1.27mm","A K GND Y_N VCC",
             [f"RUN_{letter}_P",f"RUN_{letter}_N",G,"PULSE_"+letter,V],
             ids=(1,3,4,5,6),left=(1,3),supplies=(4,6),out=(5,))
        pull(n+1,"PULSE_"+letter)
    signal(9152,"ZBE102","STOP_WET","STOP_N_W",ids=(11,12),pads="NC1 NC2",role="Interlock loss independent of line test")
    res(9152,"1K",S,"STOP_WET")
    down(9153,"STOP_N_W","2K2")
    # Schmitt inputs tolerate 5 V with local 3V3 absent.
    invert(9125,("SEAT_OK_W","SEAT_N"),("SEAT_N","SEAT_OK"),
           ("LOCK_OK_W","LOCK_N"),("LOCK_N","LOCK_OK"),("STOP_N_W","STOP_OPEN"),("STOP_OPEN","STOP_N"))
    tp(9113,"PULSE_A")
    tp(9114,"PULSE_B")

    sheet("Storage","Collector and six individually protected stores",
          "Permanent bleeds and cold test points belong on the capacitor side of each fuse    •    No access from a time estimate or common voltage")
    block("01    Force and Kelvin","Both 20 A thermal comparisons remain HOLD.",
          "Use separate sense tracks from pads 2 and 3.",
          "No automatic reconnection after a fuse opens.")
    fuse(2101,20,"P1","SUM_HI")
    shunt(2101,"CSS4J-4026R-L200F","SUM_HI","SUM","BUS48")
    shunt(2102,"CSS4J-4026R-L200F","BUS48","LOAD","LOAD_BUS")
    fuse(2401,20,"LOAD_BUS","LOAD_F")
    fuse(2501,3,"BUS48","AUX_IN")
    shunt(2501,"CSS4J-4026K-2L00F","AUX_IN","AUX","AUX_F")
    tp(2101,"SUM_HI")
    tp(2102,"BUS48")
    tp(2103,G)
    tp(2104,"LOAD_F")
    tp(2105,"AUX_F")
    for i in range(6):
        if i%2==0:
            block(f"0{2+i//2}    Stores {i+1} and {i+2}","Rated 80 V. Verify vent headroom.",
                  "Two-wire isolated access per can.",
                  "Test fuse, ESR and C individually.")
        n=2111+i
        node="CAN_"+str(i+1)
        fuse(n,10,"BUS48",node)
        can(n,"10 mF   80V","LLS1K103MELC","D35.0mm_P10.00mm_SnapIn",node)
        res(n,"22K",node,G,size="2512",mpn="CRCW251222K0FKEG",role="Permanent discharge, one per capacitor")
        tp(n,node)
        tp(n+10000,G)

    sheet("Stores","Individual charge and fuse evidence",
          "Separate positive picks and limits at the bank    •    Open fuses may retain a matching voltage    •    Cold impedance evidence still required")
    for i in range(6):
        n=2140+i
        if i%2==0:
            block(f"0{1+i//2}    Charge {i+1} and {i+2}",
                  "1/31 of each actual capacitor.",
                  "Never bridge an open fuse with an amplifier.",
                  "Require tracking between 1/32 and 1/30.")
        base="CAN_"+str(i+1)
        res(10*n,"150K",base,base+"_MID",precision=True,size="0805")
        div(10*n+1,base+"_MID",base+"_V","150K","10K")
        if i%2:
            prev="CAN_"+str(i)+"_V"
            cmp4(n,S,G,["CAN_LO",prev,prev,"CAN_HI","CAN_LO",base+"_V",base+"_V","CAN_HI"],
                 ["FUSES_OK"]*4)
        tp(n,base+"_V")
    block("04    Retained qualification","Invalid branch voltage clears the endpoint.",
          "Power-off impedance test at the service pairs.",
          "Use independent pickup above 44.6 V.")
    for i,limit in enumerate(["CAN_LO","CAN_HI"]):
        res(2160+3*i,"150K","BUS48",limit+"_T",precision=True,size="0805")
        div(2161+3*i,limit+"_T",limit,"160K" if i==0 else "140K","10K")
    pull(2166,"FUSES_OK",val="3K3")
    div(2167,"REF3","BANK_LOW","3K47","10K")
    cmp2(2165,S,G,"BANK_LOW","BANK_RAW","BANK_RAW","REF3","BANK_RANGE","BANK_RANGE")
    pull(2169,"BANK_RANGE",val="3K3")
    gate(2166,"FUSES_OK","BANK_RANGE","BANK_OK")


def bias():
    sheet("Input","Protected input and brick enable",
          "Auxiliary power is taken from BUS48 ahead of both load contacts    •    Negative-logic brick disabled at the actual remote pin")
    block("01    Reverse block","Q2501 source at IN_SYS, drain at IN.",
          "Check effective 1 µF and loop inductance.",
          "Q2502 discharges the reverse gate.")
    add("Q2501","BSC035N10NS5","BSC035N10NS5ATMA1","Package_SON:Infineon_PG-TDSON-8_6.15x5.15mm",
        "OptiMOS","S S S G D","AUX_F AUX_F AUX_F B_GATE AUX_REV",inputs=(4,))
    fet(2502,"EF_DRV","AUX_F","B_GATE","2N7002-7-F")
    highcap(2500,"AUX_F",link="U2502")
    highcap(2501,"AUX_REV",link="U2502")
    highcap(2502,"AUX_OUT",link="U2502")
    div(2510,"AUX_F","UVLO","261K","10K",size="0805")
    div(2512,"AUX_F","OVP","453K","10K",size="0805")
    div(2514,"AUX_OUT","PGTH","232K","10K",size="0805")
    block("02    Current limit and slew","UV and OV are bias windows, never load permissions.",
          "MODE floating for overload latch. SHDN open.",
          "FLT and PGOOD both sink BRICK_GO.")
    chip(2502,"TPS26630RGER","Package_DFN_QFN:Texas_RGE0024H_VQFN-24-1EP_4x4mm_P0.5mm_EP2.7x2.7mm",
         "IN IN B_GATE DRV IN_SYS UVLO OVP GND dVdT ILIM MODE SHDN IMON FLT_N PGTH PGOOD OUT OUT NC NC NC NC NC NC EP",
         "AUX_REV AUX_REV B_GATE EF_DRV AUX_F UVLO OVP P2 DVDT ILIM NC NC NC BRICK_GO PGTH BRICK_GO AUX_OUT AUX_OUT NC NC NC NC NC NC P2",
         supplies=(1,2,5,8,25),out=(3,4),inputs=(6,7,15),drain=(14,16),src=(17,),bypass=False)
    cap(2503,"100n","DVDT")
    res(2516,"9K","ILIM",G,precision=True)
    res(2517,"180K","AUX_OUT","BRICK_GO",size="0805")
    down(2518,"BRICK_GO","47K")
    diode(2501,"BRICK_GO",G,"BZT52C12-7-F")
    fet(2503,"BRICK_GO",G,"EN_Q_N","2N7002-7-F")
    res(2504,"0R","EN_Q_N","BRICK_N",mpn="RC0603JR-070RL",omit=True,
        role="Brick pin 2 is physically floating in the inhibited population")
    block("03    12 V conversion","SENSE links local to the terminals.",
          "Secondary return joins only at NT91001.",
          "Do not credit isolation across that tie.")
    for i in (2504,2505):
        can(i,"180u   80V","EEU-FS1K181","D10.0mm_P5.00mm","AUX_OUT")
    chip(2501,"CQB50W8-36S12N","C1:CQB50W8","VIN+ CTRL VIN- VOUT- S- TRIM S+ VOUT+",
         ["AUX_OUT","BRICK_N",G,"INV_RET","INV_RET",X,W,W],inputs=(2,5,7),supplies=(1,3),
         src=(8,),bypass=False,left=(1,2,3))
    can(2506,"220u   25V","25SEPF220M","D10.0mm_P5.00mm",W,"INV_RET")
    cap(2507,"1u",W,"INV_RET",link="U2501")
    tp(2501,"AUX_OUT")
    tp(2502,W)
    tp(2503,"INV_RET")

    sheet("Rails","Sequenced local logic and isolated CAN power",
          "No 12 V trunk feed    •    Both switching regulators forced PWM    •    EC2SA secondary floats from P2 and PE")
    for i,(rail,upper) in enumerate([(S,"43K"),(V,"26K4")]):
        n=2510+10*i
        sw,fb,pg,en,ss=[f"B{i}_"+s for s in ("SW","FB","PG","EN","SS")]
        block(f"0{i+1}    "+rail,"TPS62147 at 1.25 MHz. Check effective C.",
              "1.5 µH requires installed peak current proof.",
              "EN defaults low on an open feed.")
        if not i:
            fuse12(2502,2,W,"BUCK_12")
        chip(n,"TPS62147RGXR","C2:RGX0011A","VIN SW GND AGND FB VOS PG EN SS MODE FSEL",
             ["BUCK_12",sw,G,G,fb,rail,pg,en,ss,"BUCK_12",G],
             supply="BUCK_12",inputs=(5,6,8,10,11),drain=(7,),supplies=(1,3,4),src=(2,))
        add("L"+str(n),"1u5","XAL5030-152ME","Inductor_SMD:L_Coilcraft_XAL5030-XXX",
            "Inductor","1 2",[sw,rail])
        for j in (1,2):
            cap(n+j,"22u","BUCK_12")
            cap(n+j+2,"47u",rail)
        cap(n+5,"10n",ss)
        div(2520+i*10,rail,fb,upper,"7K")
        res(2522+i*10,"10K","BUCK_12" if i==0 else "B0_PG",en,
            omit=True,role="Open enable, no bias commissioning")
        down(2523+i*10,en,"100K")
        pull(2524+i*10,pg,rail)
        tp(n,rail)
        res(2526+10*i,"1K",rail,G,role="Bound unpowered injection. Verify actual rail and brownout")
    block("03    Local floating field","Control low enables the field converter.",
          "Preload 110 Ω to reach 10 percent load.",
          "C4 is a reference. No power to adjacent units.")
    fuse12(2503,1,W,"FIELD12")
    chip(2530,"EC2SA-12S05N","C2:EC2SA","VIN- VIN+ CTRL NC VOUT+ VOUT- NC",
         [G,"FIELD12",G,X,I,F,X],ids=(1,2,3,5,6,7,8),left=(1,2,3),
         supply="FIELD12",supplies=(1,2),src=(6,7),inputs=(3,))
    cap(2531,"10u","FIELD12")
    cap(2532,"1u",I,F,link="U2530")
    res(2535,"110R",I,F,size="2512")
    tp(2531,I)
    tp(2532,F)


def wire_ends():
    """Actual terminations. Field-to-field joins never route through a board."""
    sheet("WireEnds","Wired component landings",
          "Names identify the exact remote terminal    •    No board in the protective-earth current path    •    All entry points are guarded    •    Check routing, strain relief and spacing")
    def end(part,pin,kind):
        num=9200+len(terminals)
        remote=f"{part}.{pin}"
        sig=products[part].nets[str(pin)]
        assert sig!=X and not products[part].land
        land,section={
            "s":("Connector_Wire:SolderWire-0.5sqmm_1x01_D0.9mm_OD2.3mm","0.5 mm2"),
            "p":("Connector_Wire:SolderWire-4sqmm_1x01_D3mm_OD6mm","12 AWG"),
            "m":("C4:M4_Feed","16 mm2 flexible, both lugs"),
            "d":("Connector_Wire:SolderWire-0.25sqmm_1x01_D0.65mm_OD2mm","26 AWG"),
            "c":("Connector_Wire:SolderWire-0.25sqmm_1x01_D0.65mm_OD2mm","24 AWG")}[kind]
        ref="J"+str(num)
        terminals[ref]=(remote,section)
        add(ref,remote,"Harness land",land,"Wire","P",[sig],section+" to "+remote,fit="LAND")
    block("01    Port","P1 and P2 short paired route.",
          "Four clock-side conductors, no C4 bond.",
          "S11 and S12 empty.")
    for k in ("P1","P2"):
        end("J9106",k,"p")
    for i in range(1,11):
        end("J9106",f"S{i}","c")
    for i in range(1,5):
        end("JINV1",f"C{i}","c")
    block("02    Stops and command panel","Wire the NC bridge within the guard.",
          "Keep the passive loops independent.",
          "No PCB return at their guarded switches.")
    for n in (90007,90008):
        for i in (11,21,22):
            end(f"S{n}",i,"s")
        end(f"S{9150+n-90007}",12,"s")
    for i in (11,12):
        end("S9152",i,"s")
    for n in range(2630,2633):
        for i in (13,14):
            end(f"S{n}",i,"s")
    for i in (11,22):
        end("S90012",i,"s")
    for i in ("COM","NO"):
        end("S90009",i,"s")
    for i in ("COM","NC","NO"):
        end("S90010",i,"s")
    for i in (1,2):
        end("R2636",i,"c")
    block("03    Motor, flow and DC cut","Insulate the unused motor lead.",
          "G9EN flexible connection, verify lugs.",
          "OEM pins land only after both barriers.")
    for pin in ("RD","BK","YE"):
        end("B2560",pin,"c")
    for i in (1,2,3):
        end("U2572",i,"d")
    for i in (1,2,7,8):
        end("K2401",i,"m" if i<7 else "s")
    for i in ("DCP","DCN"):
        end("INV90001",i,"p")
    for i in (1,2):
        end("J402",i,"c")
    block("04    Guarded AC","Line and neutral to the Hall sensors.",
          "The PE pilot is sense only.",
          "Put the high impedance taps at the terminals.")
    for ref,port in (("QF90001",(2,4)),("J90001",(1,2))):
        for i in port:
            end(ref,i,"p")
    for i in (1,2):
        end("W90001",i,"s")
