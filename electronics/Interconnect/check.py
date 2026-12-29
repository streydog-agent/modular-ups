#!/usr/bin/env python3
"""Rebuild or verify the offline field hierarchy and cross-check the live C1, C2 and C4 native exports."""
import argparse
import csv
from io import StringIO
from tempfile import TemporaryDirectory
from time import monotonic
import os,subprocess
from render import render
from assembly import *
import topology,handshake,physics,thermal


def main(write):
    if not __debug__:
        raise SystemExit("Assertions required")
    start=monotonic()
    def file(name,expected):
        dest=HERE/name
        if write:
            dest.write_text(expected,encoding="utf-8")
        elif not dest.exists() or dest.read_text(encoding="utf-8")!=expected:
            raise SystemExit("Missing or stale "+name)
    def report(name,columns,rows):
        ref=columns.split()
        body=StringIO()
        writer=csv.writer(body,lineterminator="\n")
        writer.writerow(ref)
        for row in rows:
            assert len(row)==len(ref) and row[-1]==HOLD,(name,row)
            writer.writerow(row)
        file(name+".csv",body.getvalue())
    build()
    sheets=render()
    for name,data in sheets.items():
        file(name,data)
    assert {i.name for i in HERE.glob("*.kicad_sch")}=={n for n in sheets if n.endswith(".kicad_sch")}
    with TemporaryDirectory() as d:
        def run(*args):
            proc=subprocess.run(["kicad-cli","sch",*map(str,args)],env=dict(os.environ,HOME=d),
                                capture_output=True,text=True)
            if "annotation errors" in (proc.stdout+proc.stderr).lower():
                raise AssertionError(f"KiCad annotation warning on {args[-1]}")
            if proc.returncode:
                print(proc.stdout,proc.stderr)
                erc=Path(d)/"erc.txt"
                if erc.exists():
                    print(erc.read_text())
                proc.check_returncode()
        run("erc","--severity-all","--exit-code-violations","-o",Path(d)/"erc.txt",HERE/"Interconnect.kicad_sch")
        docs={}
        for name in ("Interconnect","Power","Control","Inverter"):
            temp=Path(d)/(name+".xml")
            run("export","netlist","--format","kicadxml","-o",temp,EL/name/(name+".kicad_sch"))
            docs[name]=ET.parse(temp)
    native={k:flatten(v) for k,v in docs.items()}
    f=inspect(docs["Interconnect"],report)
    print("C3 all-severity ERC clean,",len(pages)+1,"sheets,",len(parts),"symbols,",len(f),"pins.")
    links(f,native,report)
    mat=mates(f,native,report)
    counts=inventory(f,report)
    print("31 board pairs, 48 field ends,",len(mat),"installed encounters,",len(counts),"kit lines.")
    checks=topology.audit(f,native,mat,report)
    print(checks,"whole-chain assertions from native pins.")
    # Separate negative checks exercise field, board and inverter failures.
    rejected=0
    for unit,pin,wrong in [
            ("Power","J7846.1","P1"),("Power","J7845.1","PGND"),("Power","F9671.1","PORT_P"),
            ("Power","D9673.2","BRICK_IN"),("Power","D9671.1","AUX_B"),("Power","JP401.1","L_IN"),
            ("Power","R415.1","BAT_F"),("Power","R415.2","PGND"),("Power","Q415.5","L_IN"),
            ("Power","R97702.2","TEST_REQ"),("Power","U415.6","MAIN_REQ"),("Power","D415.1","L_IN"),
            ("Control","J7636.1","PRE_REQ"),("Control","U530.10","BR_I"),("Control","U1856.1","BR_REVERSE"),
            ("Power","R414.2","BAT_F"),("Power","Q90009.5","OUT_AN"),("Power","Q90010.5","HV_LOCAL"),
            ("Power","R504.2","OUT_F"),("Power","K501.2","OUT_F"),("Power","J554.1","PORT_N"),
            ("Power","R9670.3","PORT_P"),("Power","R502.4","OUT_KP"),
            ("Control","J7612.1","PRE_REQ"),("Control","J7635.1","JOIN_REQ"),
            ("Control","U1801.9","PGND"),
            ("Control","J2611.1","S4_T"),("Control","J90071.1","PGND"),
            ("Inverter","J9106.S9","INTERLOCK"),("Inverter","R9115.2","P2"),
            ("Inverter","U9122.1","LOAD_RET"),("Inverter","U9122.3","P2"),
            ("Inverter","S90008.12","STOP"),("Inverter","R2207.2","P2"),
            ("Control","U1802.42","V3V3_LOCAL"),("Control","U1802.18","RAILS_OK"),
            ("Control","U1856.6","PGND"),("Control","F1401.2","V12_LOCAL"),
            ("Control","R31319.2","P_WINDOW_OK"),("Control","U31003.5","N_T"),
            ("Control","U31003.10","P_T"),("Control","R31115.1","P_COM"),
            ("Control","U1802.34","V3V3_LOCAL"),("Control","J1401.1","PGND"),
            ("Interconnect","B1401.3","TACH"),("Interconnect","B1401.4","MOTOR"),
            ("Interconnect","S9400.21","WET"),("Interconnect","W9603.1","P1"),
            ("Interconnect","W9602.1","LOAD_RET"),("Interconnect","J1801.C4","P2"),
            ("Interconnect","J110.1","CLIP_P_TH"),("Interconnect","R10106.1","POST_P"),
            ("Interconnect","R10117.2","TOOTH_N"),("Interconnect","J103.9","P_T"),
            ("Interconnect","F101.1","FUSED_P"),("Interconnect","F101.2","TOOTH_P"),
            ("Interconnect","W101.1","TOOTH_P"),("Interconnect","W102.1","FUSED_P"),
            ("Interconnect","JBAT1.1","CABLE_N"),("Interconnect","JBAT2.2","JBAT_P"),
            ("Control","U707.7","CANL"),("Control","R90101.2","PGND"),
            ("Control","J1801.1","V5_LOCAL"),("Control","J1802.4","PGND"),
            ("Interconnect","R1802.1","END_H"),("Inverter","R2205.1","CLK_A")]:
        trial={**native,unit:{**native[unit],pin:wrong}}
        try:
            topology.coverage(trial)
        except AssertionError:
            rejected+=1
        else:
            raise AssertionError("Uncaught wrong pin "+unit+"."+pin)
    for pair in read(ROOT/"docs"/"relay-pairs.csv"):
        pad=pair["Control"]
        bad={**native,"Control":{**native["Control"],pad:"OPEN"}}
        try:
            topology.coverage(bad)
        except AssertionError:
            rejected+=1
        else:
            raise AssertionError("Uncaught open interface "+pad)
    print(handshake.evaluate(native,docs,report),"conditional contact scenarios.")
    physics.evaluate(report,docs["Power"])
    thermal.evaluate(docs,report)
    physics.reference(docs,report)
    print(rejected,"wrong pins rejected. Numerical failures are preserved. HOLD.")
    print(f"Dry verification took {monotonic()-start:.1f} s.")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write",action="store_true")
    mode.add_argument("--check",action="store_true")
    main(p.parse_args().write)
