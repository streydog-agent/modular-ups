"""Independent C3/C4 checks for the manual-output study. No firmware or hardware access."""
import csv
from itertools import product
from math import isclose
import os
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
C4 = HERE.parents[2] / "electronics" / "Inverter"


def read_schematic():
    with tempfile.TemporaryDirectory() as tmp:
        xml = Path(tmp) / "inverter.xml"
        subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml",
                        "-o", xml, C4 / "Inverter.kicad_sch"], check=True,
                       env=dict(os.environ, HOME=tmp))
        return ET.parse(xml)


def check_terminals(doc):
    # Use full KiCad net names. Two local nets with the same label are not one net.
    nets = {x.get("name"): {p.get("ref")+"."+p.get("pin") for p in x}
            for x in doc.findall("nets/net")}
    wire = {p: name for name, pins in nets.items() for p in pins}
    parts = {x.get("ref"): x for x in doc.findall("components/comp")}

    def together(terminals, exact=False):
        first, *rest = terminals.split()
        same = nets[wire[first]]
        assert set(rest) <= same, (terminals, same)
        if exact:
            assert same == {first, *rest}, (terminals, same)
        return wire[first]

    # Every mains net ends in field equipment only. Neither remote pin is wired.
    field = ("INV90001.L J9301.1 QF90001.1", "INV90001.N J9301.2 QF90001.3",
             "QF90001.2 J9302.1", "QF90001.4 J9302.2",
             "INV90001.FG INV90001.PE J9301.3 PE90001.1 W90001.1", "W90001.2 J9302.3")
    assert len({together(t, True) for t in field}) == 6
    for t in ("INV90001.R1", "INV90001.R2"):
        assert together(t, True).startswith("unconnected-")
    for ref in ("INV90001", "J9301", "J9302", "QF90001", "W90001", "PE90001"):
        assert not parts[ref].findtext("footprint")
        assert parts[ref].findtext('fields/field[@name="Population"]') == "FIT"
    assert parts["INV90001"].findtext("value") == "NTS-450-148GFCI"
    assert parts["QF90001"].findtext("value") == "SU202M-C6"

    # Rising edge at each opto output ends its active-low pulse. Neither channel
    # can use the other's recency as its sole evidence, even with a stale MCU.
    for i in range(2):
        base, gate = 2600+10*i, 2651+10*i
        link = ("R90087", "R90101")[i]
        together(f"J9106.S{3+2*i} U{9122+i}.1")
        together(f"J9106.S{4+2*i} U{9122+i}.3")
        together(f"U{9122+i}.5 U2202.{12+i} U{base+1}.1")
        together(f"U2202.{8+i} U{base}.1")
        together(f"U{base}.6 {link}.1")
        together(f"{link}.2 R{2672+i}.1 U{gate}.4", True)
        assert wire[f"R{2672+i}.2"] == wire["J9106.P2"]
        assert parts[link].findtext('fields/field[@name="Population"]') == "DNP"
        together(f"U{base+1}.6 U2202.{58+4*i} U2651.{5+i} U2661.{5+i}")
        assert parts[f"U{gate}"].findtext("value") == "SN74HCS30PWR"
        assert parts[f"U{gate+1}"].findtext("value") == "SN74LVC1G14DCKR"
        together(f"U{gate}.8 U{gate+1}.2")
        # Direct asynchronous clear, S7 response and opposed switch enable.
        together(f"U{gate+1}.4 U{gate+4}.6 U{gate+5}.13 U2782.{13-8*i}")
        together(f"U{gate+5}.12 Q{9119-i}.1")
    together("Q9119.2 Q9118.3")
    together("U2202.7 U2651.12 U2661.12")
    print("C4 field terminals, unused remote, two RUN inputs, raw expiries, S7 and DC veto paths checked")


def challenge(doc):
    # Reject an accidental PCB connection to line, lost earth, a missing RUN
    # input on one clear gate and a bypass of an omitted commissioning link.
    for ref, pin, target in (("J9302","1","P2"), ("J9302","3","P2"),
                             ("U2651","6","V3V3"), ("U2661","4","V3V3")):
        parent, node = next((x, n) for x in doc.findall("nets/net") for n in x
                            if (n.get("ref"), n.get("pin")) == (ref, pin))
        new = doc.find(f'nets/net[@name="{target}"]')
        parent.remove(node)
        new.append(node)
        try:
            check_terminals(doc)
        except AssertionError:
            pass
        else:
            raise AssertionError(f"Missed {ref}.{pin} moved to {target}")
        finally:
            new.remove(node)
            parent.append(node)
    print("Four intentionally miswired netlists rejected")


def check_losses():
    # Starting from the reported useful output and required appliance power,
    # recover the inferred resistance and check conservation in both directions.
    with (C4 / "Outlet.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert {float(r["Cord_ohm"]) for r in rows} >= {0, .03, .06}
    for r in rows:
        v, cord, out, needed = (float(r[k]) for k in
                                ("Source_V", "Cord_ohm", "Outlet_from_450_W", "OEM_for_450_W"))
        assert isclose((450-out)/(450/v)**2, 4/36+cord, abs_tol=1e-7)
        assert isclose(needed - (needed/v)**2*(4/36+cord), 450, abs_tol=1e-6)
    print(len(rows), "unity-PF cord and breaker cases checked")


def check_timing():
    # B5 timing.py pulse_cases allocations. These test a proposed input capture
    # window only. No ISR scheduling or stock STM32 code is presumed.
    with (HERE / "Timing.csv").open() as f:
        timing = {r["case"]: float(r["latest_us"]) for r in csv.DictReader(f)}
    with (C4 / "Timers.csv").open() as f:
        timers = {r["Ref"]: float(r["Nominal_us"]) for r in csv.DictReader(f)}
    for q, raw in (("U2600", "U2601"), ("U2610", "U2611")):
        assert timing["CPU progress interval"] < timers[q] < 1500
        assert timing["paired receipt interval"] < timing["paired receipt expiry"] < timers[raw] < 2000

    def compatible(af, ar, bf, br):
        return (abs(af-960) <= 1 and abs(bf-990) <= 1 and
                abs(ar-af-10) <= .7 and abs(br-bf-12) <= .7 and af < ar < bf < br < 1013)

    count = 0
    for drift, start, a, b, c, d in product((-.2, .2), (-.2, .2), *((0, .6),)*4):
        af, bf = 960+start+a, 990+start+c
        ar, br = 970+start+b+drift*.001, 1002+start+d+drift*.001
        assert compatible(af, ar, bf, br)
        # Extend A by changing only its falling edge. Both rising edges are
        # identical so both raw monostables would keep firing every 1500 us.
        assert not compatible(af-10, ar, bf, br)
        count += 1
    print(count, "N3 timing corners plus equal-rising-edge counterexamples. Nominal only, firmware unverified.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    doc = read_schematic()
    check_terminals(doc)
    challenge(doc)
    check_timing()
    check_losses()
