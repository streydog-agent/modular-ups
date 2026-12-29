"""Control review only. Exercise an in-memory placement of three existing OR functions."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "electronics" / "Control"))
import behavior
import native
from circuit import G, V, X
from station import build

def logic(board):
    return [tuple(map(Counter, behavior.parse_logic(board, field))) for field in (False, True)]

def pack(board, old, new, moves):
    for ref in (old, new):
        assert board.assembly[ref] == "FIT" and board.models[ref] == "SN74LVC32APWR"
        assert board.wires[ref][7] == G and board.wires[ref][14] == V
    for origin, destination in moves:
        assert tuple(board.wires[new][i] for i in destination) == (G, G, X)
        for src, dest in zip(origin, destination, strict=True):
            board.wires[new][dest] = board.wires[old][src]
    cap, = [k for k, v in board.bypass.items() if v == old]
    assert set(board.wires[cap].values()) == {G, V}
    for item in vars(board).values():
        del item[old], item[cap]
    print(f"Modeled {old} in {new}, omitting {cap}")

if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    build()
    with TemporaryDirectory() as scratch:
        baseline = native.parse(native.export(Path(scratch)))
    native.check_source(baseline)
    test = deepcopy(baseline)
    pack(test, "U1933", "U1910", [((1,2,3), (9,10,8)), ((4,5,6), (12,13,11))])
    pack(test, "U31209", "U1924", [((1,2,3), (12,13,11))])
    assert logic(test) == logic(baseline)
    for gs, fs in logic(test):
        print(f"Matched {gs.total()} gate and {fs.total()} flip-flop connections")
    print("Fitted positions", *(Counter(b.assembly.values())["FIT"] for b in (baseline, test)))
    behavior.exercise(test)
    behavior.pulse_trials(test)
    print("Sequence and pulse replays passed")
    for key, pin in (("U1910",9), ("U1910",12), ("U1924",12)):
        bad = deepcopy(test)
        bad.wires[key][pin] = G
        assert logic(bad) != logic(baseline)
    print("Detected three deliberately grounded inputs. Physical timing and common failures remain open.")
