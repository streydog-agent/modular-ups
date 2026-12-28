"""Replay the A3 pin, role, loading and dry RTL trials. No hardware I/O."""
import argparse
from collections import Counter, defaultdict
import csv
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from budget import budget
from trial import paths

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = "26fc20b35c18c2f14d08493c9752dbcb4cdce60b"


def pins(historical):
    def rows(name):
        content = (subprocess.check_output(["git","show",f"{BASE}:{name}"],cwd=ROOT,text=True)
                   if historical else (ROOT/name).read_text())
        return list(csv.DictReader(StringIO(content)))

    new = defaultdict(dict)
    mpn = {}
    for row in csv.DictReader((HERE/"Pins.csv").read_text().splitlines()):
        device = row["device"]
        assert mpn.setdefault(device,row["candidate"])==row["candidate"]
        for pin,net in zip(row["pin_order"].split(),row["trial_nets"].split(),strict=True):
            assert pin not in new[device], (device,pin)
            new[device][pin]=net
    old = {r["Ref"]:{p.split("=")[0]:p.split("=")[1] for p in r["Pin_nets"].split()}
           for r in rows("electronics/Control/Netlist.csv")}
    assert old["U1801"]["12"]=="CLK_A" and old["U1801"]["5"]==old["U1801"]["6"]=="PGND"
    assert old["U707"]["2"]=="PGND" and old["U707"]["3"]=="V5"
    assert old["J7502"]["1"]==old["U701"]["20"]=="DOUT_P"
    assert old["R725"]=={"1":"FDCAN_TX","2":"V3V3"}
    assert old["X1801"]==new["X1801"]
    for pin,net in new["U701"].items():
        assert old["U701"][pin]==net
    assert old["J7402"]["1"]==new["U707"]["12"]=="CANL"
    assert old["J7403"]["1"]==new["U707"]["13"]=="CANH"
    assert mpn["U1801"]=="ISO1452DWR" and mpn["U707"]=="ISO1042DWR"
    assert mpn["U1802"]=="LCMXO2-1200HC-6TG100I"

    def trace(device,sequence,expected):
        assert [new[device][str(i)] for i in sequence]==expected.split(),device

    trace("U1801",range(1,17),
          "V3V3 PGND CLK_RX PGND CLK_DE CLK_D NC PGND CLK_R_ISO NC TX_Y TX_Z CLK_B CLK_A CLK_R_ISO ISO5")
    trace("U707",range(1,17),
          "V3V3 PGND FDCAN_TX NC FDCAN_RX NC NC PGND CLK_R_ISO CLK_R_ISO ISO5 CANL CANH NC CLK_R_ISO ISO5")
    trace("UMUX",range(1,9),"JAW_DOUT_P STATUS_P NC PGND DOUT_P CS_N_P PGND V3V3")
    trace("UDE",range(1,7),"KEY_HW PGND DE_REQ CLK_DE V3V3 CHAIN_HW")
    trace("UKEN",range(1,7),"K1_NO PGND K2_NO KEY_HW V3V3 SOURCE_OK")
    trace("UISO",[1,2,3,6,7],"PGND V12_LOCAL NC ISO5 CLK_R_ISO")
    trace("KREF",range(1,7),"REF_LED PGND NC REF_LIMIT NC ISO5")
    trace("ULINK",range(1,5),"LED_ISO LED_RETURN LINK_OK V3V3")
    trace("QLED",range(1,4),"WINDOW_OK_ISO CLK_R_ISO LED_RETURN")
    for part,net in (("UWIN","ISO"),("URET","C1")):
        trace(part,range(1,7),f"WINDOW_OK_ISO CLK_R_ISO {net}_UV {net}_OV ISO5 WINDOW_OK_ISO")
    pads = {r["pin"]:r for r in rows("firmware/consolidated/Pins.csv")}
    free = [68,69,70,71,74,75,78,83,84,96,97,98,99]
    for i in free:
        row=pads[str(i)]
        assert row["dual"]=="-" and row["direction"]=="no_connect" and row["net"]=="NC"
        assert old["U1802"][str(i)].startswith("unconnected-")
    trace("U1802",free,"DE_REQ CLK_D K1_NC K1_NO K2_NC K2_NO DOCK_OK HEALTH_OK LINK_OK CS_N_P SCLK_P DIN_P STATUS_P")
    trace("U1802",[3,7,8,9,10,17,45,47,51,52,53,60],
          "XO_100M CLK_RX CLK_FB CLK_RST_N CK_WD_OK RET_OK ISO_POST_OK WAKE_PROVED CLK_TX_S UVLO_D PWM_GATE CLK_OK")
    assert [old["U1802"][i] for i in ("45","47")]==["TAP_OK","TAP_PARK"]
    assert sum(x["direction"] in ("input","output") and int(x["pin"]) not in
               (48,76,77,81,82,90,91,94,95) for x in pads.values())==37
    for i in (1,2):
        trace("UK"+str(i),range(1,7),f"K{i}_NC5 PGND K{i}_NO5 K{i}_NO V3V3 K{i}_NC")
        trace("S967"+str(2*i-1),range(1,4),f"V5 K{i}_NC5 K{i}_NO5")
    for part in ("J1801","J1802","JINV"):
        trace(part,("C1","C2","C3","C4"),"REF_TEST CLK_A CLK_B CLK_R_ISO")
    trace("J1803",("C1","C2","C3","C4"),"NC CLK_A CLK_B NC")
    for part,pair in (("J9105A","NC NC"),("J9105B","TX_Y TX_Z"),
                      ("J9107","CLK_A CLK_B"),("J9106","NC NC")):
        trace(part,("S1","S2","S11","S12"),"CANH CANL "+pair)
        assert len(new[part])==12
    contacts={r["alias"]:r for r in rows("mechanical/reports/DockContacts.csv")}
    for pin,z in (("S11",58.5),("S12",61.5)):
        c=contacts[pin]
        assert (c["function"],float(c["Y"]),float(c["Z"]))==("NC",118.5,z)
        assert c["left"]==mpn["J9105B"] and c["right"]==mpn["J9105A"]
    print(f"PASS {sum(map(len,new.values()))} proposed endpoints. TG100 37+13 user sites. Nine configuration sites unchanged")
    return rows("firmware/controls/network/Processor.csv")


def logic():
    def run(*args):
        subprocess.run(args,cwd=tmp,check=True)
    ivl = ["-B"+os.environ["IVL_PATH"]] if "IVL_PATH" in os.environ else []
    with TemporaryDirectory() as tmp:
        for n in (3,4):
            run("iverilog",*ivl,"-g2012","-Wall","-s","bench",f"-Pbench.N={n}",
                "-o","tb",HERE/"reference.v",HERE/"bench.sv")
            run("vvp","tb")
        for trial in (0,1):
            run("yosys","-qp",f'read_verilog "{HERE}/reference.v"; chparam -set TRIAL {trial} reference; '
                'synth_lattice -family xo2 -top reference -json dry.json; check -assert')
            core=json.loads((Path(tmp)/"dry.json").read_text())["modules"]["reference"]
            if not trial:
                assert all(core["ports"][name]["bits"]==["0"] for name in ("de_req","data_bit","rx_ok"))
            else:
                cells=Counter(c["type"] for c in core["cells"].values())
                assert set(cells) <= {"TRELLIS_FF","LUT4","CCU2D","$scopeinfo"}
                print("Dry XO2 increment",dict(cells))


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--historical",action="store_true",help="read the inherited pin and workload evidence from 26fc20b")
    parser.add_argument("--rtl",action="store_true",help="run Icarus and Yosys sizing without producing an image")
    args=parser.parse_args()
    workload=pins(args.historical)
    paths()
    budget(workload)
    if args.rtl:
        logic()
    print("HOLD. Dry role and timing trial only. No export or configuration authorization.")
