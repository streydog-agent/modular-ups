"""Dry simulation and XO2 cell pressure. TRIAL=0 must be constant low."""
from collections import Counter
import json
import os
import subprocess
from circuit import HERE


def test_logic(work,board):
    def run(*args):
        subprocess.run(args,cwd=work,check=True)
    ivl=["-B"+os.environ["IVL_PATH"]] if "IVL_PATH" in os.environ else []
    run("iverilog",*ivl,"-g2012","-s","c2_history_tb","-o","sim",HERE/"history.v",HERE/"history_tb.sv")
    run("vvp","sim")
    for trial in (0,1):
        run("yosys","-qp",f'read_verilog "{HERE}/history.v"; chparam -set TRIAL {trial} c2_history; '
            'synth_lattice -family xo2 -top c2_history -json history.json; check -assert')
        module=json.loads((work/"history.json").read_text())["modules"]["c2_history"]
        ports=module["ports"]
        for label,t in ports.items():
            if label=="STEP_TOGGLE":
                continue
            pin=[k for k,v in board.wires["U1802"].items() if v==label]
            assert len(pin)==1,label
            direction="output" if label in ("POWER_OK","RX_VALID","CLK_OK","HARD_OK") else t["direction"]
            assert board.pin_types["U1802"][pin[0]]==direction,label
        if not trial:
            assert all(ports[n]["bits"]==["0"] for n in ("SEQUENCE_OK","FPGA_SAFE_KICK","CMD_OK","LOAD_REQUEST","PRE_CMD","MAIN_CMD","JOIN_CMD","K_OUT_CMD","TEST_FIRE","TEST_MODE"))
        else:
            count=Counter(c["type"] for c in module["cells"].values())
            print("Dry history",dict(count))
            area=count["LUT4"]+2*count["CCU2D"]
            assert area>0
            print(f"Preliminary LUT screen {925+area}/1280, integration, timing and fit deferred")
