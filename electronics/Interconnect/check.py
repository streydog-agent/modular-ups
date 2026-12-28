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
import topology,handshake,physics,pulse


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
    print("55 board pairs, 36 local, 102 other wire ends,",len(mat),"installed encounters,",len(counts),"kit lines.")
    checks=topology.audit(f,native,mat,report)
    tests=handshake.exercise(docs["Control"],report)
    print(checks,"whole-chain assertions and",tests,"Control states on actual pins.")
    # Separate negative checks exercise field, board and inverter failures.
    rejected=0
    for unit,pin,wrong in [
            ("Power","U8101.9","COIL12"),("Power","D504.2","HV_LOCAL"),("Power","U31706.4","P1"),
            ("Power","R31753.1","TEE_F"),("Power","J554.1","PORT_N"),("Power","R502.4","OUT_KP"),
            ("Control","U31200.4","BR_I"),("Control","U31205.3","BR_CLEAR"),("Control","U1801.9","PGND"),
            ("Control","J2611.1","S4_T"),("Control","J90071.1","PGND"),
            ("Inverter","J9106.S9","INTERLOCK"),("Inverter","R9115.2","P2"),
            ("Inverter","U9122.1","LOAD_RET"),("Inverter","U9122.3","P2"),
            ("Inverter","S90008.12","STOP"),("Inverter","R2207.2","P2"),
            ("Control","R31319.2","RAW_CHECK"),("Control","U31000.11","PGND"),
            ("Control","U31100.11","P_COM")]:
        trial={**native,unit:{**native[unit],pin:wrong}}
        try:
            topology.coverage(trial)
        except AssertionError:
            rejected+=1
        else:
            raise AssertionError("Uncaught wrong pin "+unit+"."+pin)
    physics.evaluate(report)
    pulse.evaluate(report)
    print(rejected,"wrong pins rejected. Numerical failures are preserved. HOLD.")
    print(f"Dry verification took {monotonic()-start:.1f} s.")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write",action="store_true")
    mode.add_argument("--check",action="store_true")
    main(p.parse_args().write)
