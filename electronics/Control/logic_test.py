"""Dry MCU/FPGA interface, synchronized clock, station sequence and package checks."""
from collections import Counter
import json
import os
import subprocess
from circuit import HERE, ROOT


def test_logic(work,board):
    def run(*args):
        subprocess.run(args,cwd=work,check=True)
    ivl=["-B"+os.environ["IVL_PATH"]] if "IVL_PATH" in os.environ else []
    rtl=[HERE/"history.v",ROOT/"verification/distributed/timing/reference.v",
         ROOT/"firmware/sync/station.v"]
    run("iverilog",*ivl,"-g2012","-s","c2_history_tb","-o","sim",*rtl,HERE/"history_tb.sv")
    run("vvp","sim")
    source=" ".join(f'"{path}"' for path in rtl)
    chip=board.wires["U1802"]
    # All ordinary IO, including fallback states, must have exact matching
    # directions on both sides of the KiCad-to-RTL interface.
    config={48,76,77,81,82,90,91,94,95}
    package={v:board.pin_types["U1802"][i] for i,v in chip.items()
             if i not in config and v not in ("V3V3_LOCAL","PGND","NC")}
    # Check physical pad assignments separately from the RTL port names.
    # In particular the output and return must straddle each series part.
    for pin,net in {15:"STOP_N",17:"RAILS_OK",28:"UVLO_D",41:"LEG_VALID",
                    51:"SYNC_GATE",58:"N_WINDOW_OK",60:"EN_PWM",67:"CMD_DIG",
                    84:"PWM_AND",87:"CMD_PWM"}.items():
        assert chip[pin]==net,(pin,net,chip[pin])
    assert board.wires["R8223"]=={1:"PWM_AND",2:"CMD_DIG"}
    assert board.wires["R1801"]=={1:"SYNC_GATE",2:"SYNCIN"}
    for trial in (0,1):
        run("yosys","-qp",f'read_verilog {source}; chparam -set TRIAL {trial} c2_history; '
            'synth_lattice -family xo2 -top c2_history -json history.json; check -assert')
        module=json.loads((work/"history.json").read_text())["modules"]["c2_history"]
        ports=module["ports"]
        for name,t in ports.items():
            assert list(chip.values()).count(name)==1,name
            assert package.get(name)==t["direction"],name
        assert ports.keys()==package.keys(),set(ports)^set(package)
        if not trial:
            assert all(t["bits"]==["0"] for t in ports.values() if t["direction"]=="output")
            outputs=sum(kind=="output" for kind in package.values())
            print(f"{len(package)} native IO matched. TRIAL=0 ties all {outputs} FPGA user outputs low.")
        else:
            count=Counter(c["type"] for c in module["cells"].values())
            print("Integrated dry C2",dict(count))
            area=count["LUT4"]+2*count["CCU2D"]
            assert 0<area<=1280,area
            print(f"Mapped logic screen {area}/1280, installation, timing and fit unproved")
