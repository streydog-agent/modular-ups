"""C2 native release-inhibit replay. No target access or programming."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from circuit import HERE, ROOT, X, rows, terminals
from station import build, mcu, fpga
import draw
import native
from checks import guard, domains, mutations, peers
from behavior import exercise, pulse_trials, timers


def record(name,head,lines,write):
    buf=io.StringIO()
    csvout=csv.writer(buf,lineterminator="\n")
    fields=head.split() if isinstance(head,str) else list(head)
    csvout.writerow(fields)
    for row in lines:
        assert len(row)==len(fields),(name,row)
        csvout.writerow(row)
    target=HERE/(name+".csv")
    if write:
        target.write_text(buf.getvalue(),encoding="utf-8")
    elif not target.exists() or target.read_text(encoding="utf-8")!=buf.getvalue():
        raise SystemExit("Stale native projection "+target.name)


def previous(b,write):
    frozen=ROOT/"verification/fixtures/central/Control"
    pinned={"Endpoints":"e4360174eb6239b602c0784207085e30212a3bafa49daf365d11c43fae19f6c2",
            "Netlist":"43040cd2df89f098944a90207ce3d956159c70440459d3d3f0b15489ecb0c733",
            "BOM":"349c81cc0865885c292765d8d801662955e4b7fa4c50e1468b453c7572d627eb",
            "MCU":"6d4268919c1e16ee23cb88d32fc7ac9d301691eacc1b3445b04ecdba3cada32b"}
    for name,digest in pinned.items():
        assert sha256((frozen/(name+".csv")).read_bytes()).hexdigest()==digest,name
    entries=rows(frozen/"Endpoints.csv")
    assert len(entries)==85
    body=[]
    for i,row in enumerate(entries,2):
        key=row["Control"]
        ref,pin=key.split(".")
        net=b.wires.get(ref,{}).get(int(pin),"-")
        action="Recheck"
        if i in (2,6):
            action="Replace shared positive supply by limited C1 proof through R1813"
        elif 10<=i<=14:
            action="Move all L_IN force parts to Power, no Control terminal"
        elif 27<=i<=30:
            action="Retire common logic rails, replace by U740 and U750"
        elif i==32:
            action="Direct status reply from the sequencer on dedicated SPI"
        elif i==47:
            action="PC0 indicates LV_MATCH, PC2 monitors signed R9670"
        elif i==67:
            action="Retire external branch request, local U1855 and U1856 assert STOP_N"
        elif i==71:
            action="Replace common post permission with local AUX_HOLD"
        elif i==72:
            action="Replace cold clear by fresh qualified capture in U1802"
        elif i==76:
            action="Retire TAP_OK, use local supply checks"
        elif key not in terminals:
            action="No current external connection at this pad"
        elif i in (25,26):
            action="Move to shared-return U707 field side"
        elif 55<=i<=70:
            action="Demand positive local physical evidence or the signed C1 link"
        else:
            action="Bind again at station level"
        mate=terminals[key][2] if key in terminals else "Local" if net!="-" else "-"
        body.append([f"C{i}",key,row["Net"],row["Mate"],net,mate,action,"HOLD"])
    record("Migration","A1 Pad Prior_net Prior_mate Control_net New_mate Action State",body,write)


def publish(b,write):
    domain=domains(b)
    counts=Counter(b.assembly.values())
    old={r["reference"]:r for r in rows(HERE.parent/"Parts.csv") if r["board"]=="Control"}
    bom,netlist,pinout,diff=[],[],[],[]
    for ref in sorted(set(old)|set(b.wires)):
        prior=old.get(ref)
        if ref not in b.wires:
            diff.append([ref,"removed",prior["value"],"","HOLD"])
            continue
        val,land,fit,mpn,page=b.values[ref],b.footprints[ref],b.assembly[ref],b.models[ref],b.sheets[ref]
        links=" ".join(f"{i}={v}" for i,v in sorted(b.wires[ref].items()))
        netlist.append([ref,fit,val,land,links,"HOLD",page,b.purposes[ref],b.bypass[ref]])
        if fit=="FIT":
            assert mpn and mpn not in ("DNP","OPEN")
            bom.append([ref,val,mpn,land,1,3,"HOLD",page])
        if prior:
            for k,tag,item in (("value","value",val),("land","land",land),("dnp","DNP",str(int(fit=="DNP"))),
                               ("pins","pins",links)):
                if prior[k]!=item:
                    diff.append([ref,tag,prior[k],item,"HOLD"])
        else:
            diff.append([ref,"added","",val,"HOLD"])
        for i,v in sorted(b.wires[ref].items()):
            pinout.append([ref,i,b.pin_names[ref][i],v,b.pin_types[ref][i],domain.get(v,"NC"),
                           page,fit,land,mpn,"HOLD"])
    record("BOM","Ref Value Candidate_MPN Footprint Per_station Kit State Sheet",bom,write)
    record("Netlist","Ref Population Value Footprint Pin_nets State Sheet Function Bypass",netlist,write)
    record("Pinout","Ref Pin Function Net Type Domain Sheet Population Footprint Candidate_MPN State",pinout,write)
    record("LayoutGap","Ref Change DP2 Control State",diff,write)
    record("Endpoints","Control Net Mate Remote_net Link State Domain Direction Default Purpose Owner",
           [terminals[p] for p in sorted(terminals)],write)
    for ref,pin_key,name,table in [("U701","pad","MCU",mcu),("U1802","name","FPGA",fpga)]:
        assert len(table)==len(b.wires[ref])
        for item in table:
            i=int(item["pin"])
            assert b.wires[ref][i]==item["net"] and b.pin_names[ref][i]==item[pin_key]
        record(name,table[0].keys(),[list(r.values()) for r in table],write)
    clock=[]
    for t in sorted(timers(b),key=lambda u:u.ref):
        clock.append([t.ref,t.trigger,t.output,"single" if t.once else "retriggerable",
                      f"{t.us:.3f}","HOLD"])
    record("Timers","Ref Trigger Evidence Mode Nominal_us State",clock,write)
    previous(b,write)
    from screens import tables
    tables(b,record,write)
    print(f"{len(netlist)} parts / {len(pinout)} pins / {counts['FIT']} fitted / "
          f"{counts['LAND']} lands / {counts['DNP']} inhibited / {len(diff)} differences from former copper")


def main():
    if not __debug__:
        raise SystemExit("Enable assertions")
    ap=argparse.ArgumentParser(description=__doc__)
    group=ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--write",action="store_true",help="render native and tabular files")
    group.add_argument("--check",action="store_true")
    ap.add_argument("--full",action="store_true",help="include FPGA host simulation and resource screen")
    mode=ap.parse_args()
    build()
    draw.verify(draw.render(),mode.write)
    assert json.loads((HERE/"Control.kicad_pro").read_text())["sheets"][0][0]==draw.ROOT_ID
    with TemporaryDirectory() as td:
        work=Path(td)
        board=native.parse(native.export(work))
        native.check_source(board)
        print("Native ERC clear, all symbol pin sets match their footprint numbers")
        guard(board)
        mutations(board)
        exercise(board)
        pulse_trials(board)
        peers(board,work)
        publish(board,mode.write)
        if mode.full:
            from logic_test import test_logic
            test_logic(work,board)
    print("One U701 and U1802 per station. Dry checks only. HOLD.")


if __name__=="__main__":
    main()
