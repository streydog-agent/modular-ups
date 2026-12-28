"""Offline U1802 site and dry timing replay. Does not build or program an image."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
RTL = [HERE.parent / "sync/station.v", HERE / "control.v"]
VENDOR = "51bae3e9db407a10845d068c0d067e33435669ce19578334221ae30b1c0d4e53"
CFG = {48, 76, 77, 81, 82, 90, 91, 94, 95}


def read_pins(source):
    with (HERE / "Pins.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert [int(r["pin"]) for r in rows] == list(range(1,101))
    assert [r["name"] for r in rows if r["net"]=="PGND"] == ["GND"]*8
    assert all(r["name"].startswith("VCC") == (r["net"]=="V3V3") for r in rows)
    assert rows[2]["dual"]=="PCLKT3_2" and rows[2]["net"]=="XO_100M"
    assert rows[88]["name"]=="NC" and rows[88]["net"]=="NC"
    if source:
        assert sha256(source.read_bytes()).hexdigest()==VENDOR
        with source.open() as f:
            tqfp={r[10]:r[1:4] for r in csv.reader(f) if r[10].isdigit()}
        assert tqfp == {r["pin"]:[r["name"],r["bank"],r["dual"]] for r in rows}
        print("PASS Lattice FPGA-SC-02009 rev 1.44, TQFP100")
    return rows


def netlist(rows, path):
    doc=ElementTree.parse(path)
    fpga=doc.find("components/comp[@ref='U1802']")
    assert fpga.findtext("value")=="LCMXO2-1200HC-6TG100I"
    assert fpga.findtext("footprint")=="Package_QFP:TQFP-100_14x14mm_P0.5mm"
    pins={(n.get("ref"),n.get("pin")):(net.get("name"),n.get("pinfunction"),n.get("pintype"))
          for net in doc.findall("nets/net") for n in net}
    assert sum(ref=="U1802" for ref,_ in pins)==100
    for r in rows:
        i=r["pin"]
        net,fn,direction=pins["U1802",i]
        assert fn==(r["dual"] if int(i) in CFG else r["name"]), (i,fn)
        if r["net"]=="NC":
            assert net.startswith("unconnected-") and "no_connect" in direction, i
        else:
            assert (net,direction)==(r["net"],r["direction"]), (i,net,direction)
    for ref,nets in {
        "U617":"PWM_GATE CK_WD_OK TAP_OK EXT_OK RET_OK PORT_READY PGND PWM_DRV PORT_READY RAILS_OK DRIVE_ENABLE DRIVE_ENABLE DRIVE_OK V3V3",
        "U1803":"PGND SYNCIN CLK_RST_N PGND CK_WD_OK WD_C WD_RC V3V3",
        "JP602":"PWM_DRV EN_PWM"
    }.items():
        for i,name in enumerate(nets.split(),1):
            assert pins[ref,str(i)][0]==name,(ref,i,name)
    assert pins["U701","43"][0]=="WD_KICK" and pins["U701","44"][0]=="CMD_FRESH"
    print("PASS all 100 U1802 pins, U617 hardware veto, U1803, MCU kicks and JP602")


def constraints(ports):
    lines=["# LCMXO2-1200HC-6TG100I. Offline review only. Keep JTAG and sysCONFIG pins reserved."]
    for net,(pin,direction) in ports.items():
        drive=" DRIVE=8 SLEWRATE=SLOW" if direction=="output" else ""
        lines.append(f'LOCATE COMP "{net}" SITE "{pin}";')
        lines.append(f'IOBUF PORT "{net}" IO_TYPE=LVCMOS33{drive} PULLMODE=NONE;')
    lines.append('FREQUENCY PORT "XO_100M" 102 MHz;')
    return "\n".join(lines)+"\n"


def synth(ports,tmp,name,params):
    script="read_verilog "+" ".join(f'"{p}"' for p in RTL)+"; "
    if params:
        script+="chparam "+" ".join("-set "+k+" "+str(v) for k,v in params.items())+" control; "
    script+="synth_lattice -family xo2 -top control -json control.json; check -assert"
    subprocess.run(["yosys","-qp",script],cwd=tmp,check=True)
    module=json.loads((tmp/"control.json").read_text())["modules"]["control"]
    assert {k:v["direction"] for k,v in module["ports"].items()}=={k:v[1] for k,v in ports.items()}
    bits={k:v["bits"][0] for k,v in module["ports"].items()}
    if name=="active":
        assert all(isinstance(bits[k],int) for k in ports)
    else:
        for k in ["CLK_TX_S","UVLO_D","PWM_GATE","HARD_OK","RUN_OK"]:
            assert bits[k]=="0", (name,k,bits[k])
        assert bits["BRANCH_TRIP"]==bits["BR_LATCH"]=="1"
    cells=Counter(c["type"] for c in module["cells"].values())
    ff,lut,cc=[cells.pop(k,0) for k in ("TRELLIS_FF","LUT4","CCU2D")]
    assert set(cells)<={"$scopeinfo"} and ff<1280 and lut+2*cc<1280
    print(f"PASS {name} sizing, {ff} FF, {lut} LUT4, {cc} CCU2D, {lut+2*cc} LUT-equivalents")


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--vendor",type=Path,help="Lattice document 39442 CSV as received")
    ap.add_argument("--xml",type=Path,help="Control XML export from KiCad 9")
    ap.add_argument("--write-lpf",action="store_true")
    ap.add_argument("--full",action="store_true",help="include Icarus and Yosys")
    args=ap.parse_args()
    rows=read_pins(args.vendor)
    ports={r["net"]:(r["pin"],r["direction"]) for r in rows
           if int(r["pin"]) not in CFG and r["direction"] in ("input","output")}
    assert Counter(d for p,d in ports.values())=={"input":25,"output":12}
    path=HERE/"control.lpf"
    if args.write_lpf:
        path.write_text(constraints(ports))
    assert path.read_text()==constraints(ports)
    print("PASS 37 constrained user sites and nine reserved JTAG/configuration connections")
    if args.xml:
        netlist(rows,args.xml)
    if args.full:
        with TemporaryDirectory() as directory:
            tmp=Path(directory)
            dry=dict(COUNT=3,POS=2,FB=253,PROFILE=1,MAX_HIGH=500,MIN_PERIOD=995,
                     ACQUIRE_TICKS=220000)
            for name,params in [("default",{}),("invalid slot",dict(dry,POS=4)),
                                ("unset duty",dict(dry,MAX_HIGH=0)),
                                ("unset acquisition",dict(dry,ACQUIRE_TICKS=0)),("active",dry)]:
                synth(ports,tmp,name,params)
            opts=["-B"+os.environ["IVL_PATH"]] if "IVL_PATH" in os.environ else []
            subprocess.run(["iverilog",*opts,"-Wall","-g2012","-s","control_tb",
                            "-o","tb",*RTL,HERE/"control_tb.sv"],cwd=tmp,check=True)
            subprocess.run(["vvp","tb"],cwd=tmp,check=True)
    print("HOLD. No bitstream, routing, hardware delay or actual current proof.")


if __name__=="__main__":
    main()
