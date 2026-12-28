"""B5 dry evidence. Invocations never build an image for programming."""
import argparse
from collections import Counter
import csv
import io
import json
import os
from pathlib import Path
from struct import pack
import subprocess
from tempfile import TemporaryDirectory

import electrical
import protocol as p
import timing as t

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]


def rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def pins():
    assigned={}
    for r in rows(HERE/"Pins.csv"):
        for ref in r["device"].split():
            for pin,net in zip(r["pins"].split(),r["nets"].split(),strict=True):
                assert (ref,pin) not in assigned
                assigned[ref,pin]=net
    existing={r["pin"]:r["net"] for r in rows(ROOT/"firmware/consolidated/Pins.csv")}
    a3={pin for r in rows(HERE.parent/"timing/Pins.csv") if r["device"]=="U1802"
        for pin in r["pin_order"].split()}
    control=next(r for r in rows(ROOT/"electronics/Control/Netlist.csv") if r["Ref"]=="U701")
    mcu=dict(v.split("=") for v in control["Pin_nets"].split())
    head={(r["reference"],r["pin"]):r["net"] for r in rows(ROOT/"electronics/Supervisor/Pins.csv")}
    for (device,pin),net in assigned.items():
        if device=="U1802":
            assert existing[pin]=="NC" and pin not in a3
        if device=="U701":
            assert net==mcu[pin]
        if device in ("U2202","U2101","U2103"):
            assert head[device,pin]==("BUS_3V3" if net=="REF3" else net)
    for ref,odd,even in (("U90112",3,4),("U90118",5,6)):
        assert assigned[ref,"1"]==f"S{odd}_B" and assigned[ref,"3"]==f"S{odd}_A"
        assert assigned["U1802",str(12+(even==6))]==assigned[ref,"5"]
    for k,hi,lo in (("KCAN","CANH","CANL"),("KCLK","CLK_A","CLK_B")):
        assert [assigned[k,str(i)] for i in (2,3,4,5,6,7)]==["NC","P_PLUS",hi,lo,"P_MINUS","NC"]
    for i in ("A","B"):
        assert assigned["URUN_"+i,"7"]==assigned["QTX_"+i,"2"]=="RUN_RET"
        assert assigned["URUN_"+i,"6"]=="RUN15"
    print(f"{len(assigned)} trial pin labels. Isolation, package and physical paths unproved")


def cold(n):
    # Exact provisioned presence only. CAN cannot prove the physical sender.
    serial=[0x410000+s for s in range(1,n+1)]
    roles=[0xA]*(n-1)+[5]
    ident=p.crc(bytes((n,n,2))+b"".join(pack("<I",s) for s in serial))
    assert ident==p.example(n)[0]
    def enroll(keys,ids):
        return [p.encode(0x200+s,pack("<QII4B",p.SESSION,i,ident,s,n,k,2))
                for s,(i,k) in enumerate(zip(ids,keys,strict=True),1)]
    proof=enroll(roles,serial)
    bind=[p.encode(0x220+s,pack("<QI4B",p.SESSION,ident,s,n,n,2)) for s in range(1,n+1)]
    def permit(a,b):
        return a==proof and b==bind
    assert permit(proof,bind) and not permit(proof[::-1],bind)
    for i in range(n):
        assert not permit(proof[:i]+proof[i+1:],bind)
        assert not permit(proof,bind[:i]+bind[i+1:])
        bad=roles[:]
        bad[i]^=15
        assert not permit(enroll(bad,serial),bind)
        bad=serial[:]
        bad[i]=bad[(i+1)%n]
        assert not permit(enroll(roles,bad),bind)
    # Cold trigger, pre-assigned presence and binding slots, final listener
    # barrier. The leader waits a further slot before arming the source.
    assert p.upper(24)<120 and p.upper(20)<120
    print(f"N={n} cold serialization reservation {(2*n+3)*120} us after independent tests")


def rtl():
    ivl=["-B"+os.environ["IVL_PATH"]] if "IVL_PATH" in os.environ else []
    with TemporaryDirectory() as tmp:
        def run(*args):
            subprocess.run(args,cwd=tmp,check=True)
        run("iverilog",*ivl,"-g2012","-s","run_tb","-o","pulse",HERE/"run_rx.v",HERE/"run_tb.sv")
        run("vvp","pulse")
        for trial in (0,1):
            run("yosys","-qp",f'read_verilog "{HERE}/run_rx.v"; chparam -set TRIAL {trial} run_rx; '
                'synth_lattice -family xo2 -top run_rx -json rx.json; check -assert')
            core=json.loads((Path(tmp)/"rx.json").read_text())["modules"]["run_rx"]
            if not trial:
                assert core["ports"]["receipt"]["bits"]==["0"]
            else:
                cells=Counter(c["type"] for c in core["cells"].values())
                print("RUN receiver XO2 increment",dict(cells))
        for n in (3,4):
            run("iverilog",*ivl,"-g2012","-s","phase",f"-Pphase.N={n}","-o","locks",
                HERE.parent/"timing/reference.v",ROOT/"firmware/sync/station.v",HERE/"phase.sv")
            run("vvp","locks")


def report(name,heading,records,write):
    stream=io.StringIO()
    out=csv.writer(stream,lineterminator="\n")
    fields=heading.split()
    out.writerow(fields)
    for data in records:
        assert len(data)==len(fields)
        out.writerow(f"{v:.6f}" if isinstance(v,float) else v for v in data)
    target=HERE/(name+".csv")
    data=stream.getvalue().encode()
    if write:
        target.write_bytes(data)
    assert data==target.read_bytes(),target


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Use assertions")
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument("--write",action="store_true")
    mode.add_argument("--check",action="store_true",help="compare tracked tables (default)")
    parser.add_argument("--full",action="store_true",help="add Cortex M4, Icarus and XO2 comparisons")
    args=parser.parse_args()
    pins()
    electrical.run()
    for n in (3,4):
        cold(n)
        t.pulse_cases(n)
        t.cpu(n)
    report("Frames","n role id bytes hex start_us nominal_bits data_bits exact_us max_us finish_us slow_us clearance",
           (r for n in (3,4) for r in p.schedule(n)),args.write)
    report("Ages","n input epoch_us compare_us lookback_us jitter_pm_us compare_pm_us PWM_boundary_us "
           "min_us max_us missed_us lease_outer_us clearance",t.delays(),args.write)
    report("Phases","n slot leg nominal_ns next_slot next_leg delta_ns pair_trial_ns net_ns clearance",
           t.phase(),args.write)
    report("Loss","n counts nominal_A lossless_W start_V tail_J age_us incoming_J local_V OVPA_proxy_V "
           "remaining_us residual_rise_us incremental_J clearance",t.energy(),args.write)
    p.run(args.full)
    if args.full:
        rtl()
    print("HOLD. No drive, re-entry, commissioning or power authority.")
