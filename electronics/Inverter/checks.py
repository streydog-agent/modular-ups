"""Independent C4 pin contract and cut tests on the flattened KiCad design."""
from copy import deepcopy
from itertools import product
from schedule import csvfile


# Include every passive tap, unused contact and chassis bond. Never infer a
# connection by comparing KiCad's names for unconnected pins.
EXPECTED={
    "P1":"J9106.P1 F2101.1",
    "INV48_P":"F2101.2 INV90001.DCP",
    "P2":"J9106.P2 INV90001.DCN J9191.1",
    "CANH":"J9106.S1 R2205.1",
    "CANL":"J9106.S2 R2205.2",
    "REF_TEST":"JINV1.C1 R2207.1",
    "CLK_R_ISO":"JINV1.C4 R2207.2 J9192.1",
    "CLK_A":"JINV1.C2 R2206.1",
    "CLK_B":"JINV1.C3 R2206.2",
    "LOAD_EN":"J9106.S3 U9122.1",
    "LOAD_RET":"J9106.S4 U9122.2",
    "RC1":"U9122.4 J402.1 INV90001.R1",
    "RC2":"U9122.3 J402.2 INV90001.R2",
    "INTERLOCK":"J9106.S7 S90007.11",
    "SEAT":"S90007.12 S90008.11",
    "LOCK":"S90008.12 S9150.11",
    "STOP":"S9150.12 R9115.1",
    "INTERLOCK_R":"R9115.2 J9106.S8",
    "OEM_L":"INV90001.L",
    "OEM_N":"INV90001.N",
    "PE_HEAD":"INV90001.PE INV90001.FG PE90001.1",
    "NC":"J9106.S5 J9106.S6 J9106.S9 J9106.S10 J9106.S11 J9106.S12 "
         "S90007.21 S90007.22 S90008.21 S90008.22",
}


def verify(board):
    assert {n for pins in board.wires.values() for n in pins.values()}==set(EXPECTED)
    for net,points in EXPECTED.items():
        board.require(net,points,only=True)
    assert {r for r,v in board.assembly.items() if v=="LAND"}=={"J9191","J9192"}
    assert {r for r,v in board.footprints.items() if v}=={
        "U9122","R2205","R2206","R2207","R9115","J9191","J9192"}
    assert all(v=="FIT" for r,v in board.assembly.items() if r not in ("J9191","J9192"))
    for ref,model in {"INV90001":"NTS-450-148GFCI","U9122":"AQY412EHAX",
                      "PE90001":"130191","J402":"XHP-2","F2101":"Unselected",
                      "S90007":"D4NS-1BF","S90008":"D4NS-1BF","S9150":"ZBE102"}.items():
        assert board.models[ref]==model,ref
    for ref,value in [("R2205","120R"),("R2206","120R"),("R2207","330R"),("R9115","2K2")]:
        assert board.values[ref]==value+" 1%",ref
    assert board.pin_names["U9122"]=={"1":"LED+","2":"LED-","3":"NC_B","4":"NC_A"}
    assert board.footprints["U9122"]=="C4:AQY412EHAX"


def mutation_test(board):
    rows=[]
    for pin,target,fault in [
        ("F2101.2","P1","Fuse bypass"),
        ("INV90001.DCN","PE_HEAD","DC return on earth"),
        ("J9192.1","P2","Clock target on power return"),
        ("R2205.2","CLK_B","CAN and clock joined"),
        ("U9122.1","LOAD_RET","LED inputs tied"),
        ("U9122.2","P2","Enable return bypass"),
        ("J402.1","NC","Remote lead lost"),
        ("J402.2","LOAD_RET","Dry contact driven from source"),
        ("S90007.12","INTERLOCK","Seat bypass"),
        ("S90008.12","SEAT","Lock bypass"),
        ("S9150.12","LOCK","Stop bypass"),
        ("R9115.1","INTERLOCK_R","End resistor bypass"),
        ("J9106.S5","LOAD_EN","Unwanted spare pin tap"),
        ("J9106.S9","SEAT","Second interlock path retained"),
        ("INV90001.L","OEM_N","Factory outputs shorted"),
        ("INV90001.N","P2","AC load returned via DC wiring"),
        ("INV90001.N","PE_HEAD","Neutral bonded to frame"),
        ("INV90001.L","NC","Factory output lost"),
        ("INV90001.FG","NC","Factory frame terminal omitted"),
        ("INV90001.PE","NC","Factory earth continuity missing"),
        ("PE90001.1","NC","Protective bond interrupted"),
        ("PE90001.1","P2","Frame bonded to power return"),
        ("J9301.1","OEM_L","Captive AC plug reinstated"),
        ("J9302.2","OEM_N","External receptacle reinstated"),
        ("QF90001.1","OEM_L","Branch breaker reinstated"),
        ("W90001.1","PE_HEAD","Cord earth reinstated"),
    ]:
        mutated=deepcopy(board)
        ref,n=pin.split(".")
        original=mutated.wires.setdefault(ref,{}).get(n,"absent")
        assert original!=target
        mutated.wires[ref][n]=target
        try:
            verify(mutated)
        except AssertionError:
            rows.append([pin,original,target,fault,"Rejected"])
        else:
            raise AssertionError(f"Undetected rewire at {pin}")
    return csvfile("Pin,Native,Substituted,Fault,Result",rows)


def paths(board):
    """Trace the installed series path for every contact state and end resistor open."""
    closed_only=0
    for seat,lock,stop,resistor in product((False,True),repeat=4):
        edges=[]
        for state,ref in [(seat,"S90007"),(lock,"S90008"),(stop,"S9150")]:
            if state:
                edges.append({board[ref+".11"],board[ref+".12"]})
        if resistor:
            edges.append({board["R9115.1"],board["R9115.2"]})
        reachable={board["J9106.S7"]}
        for _ in edges:
            for edge in edges:
                if reachable & edge:
                    reachable.update(edge)
        connected=board["J9106.S8"] in reachable
        assert connected==all((seat,lock,stop,resistor))
        closed_only+=int(connected)
    assert closed_only==1

    # Source integrity and RC cable integrity are independent. Assume a
    # functioning PhotoMOS, adequate drive, and factory switch ON.
    rows=[]
    for command,s3,s4,rc1,rc2 in product((0,1),repeat=5):
        led=command and s3 and s4
        rc_short=not led and rc1 and rc2
        if not command or not s3 or not s4:
            assert bool(rc_short)==bool(rc1 and rc2)
        if not rc1 or not rc2:
            assert not rc_short
        rows.append([command,s3,s4,rc1,rc2,led,"short" if rc_short else "open",
                     "request OFF" if rc_short else "permit ON","HOLD"])
    return csvfile("Master_enable,S3_intact,S4_intact,RC1_intact,RC2_intact,LED,OEM_input,Request,State",rows)
