"""Cross-check the cold tap and replay settled contact changes. No target image."""
from dataclasses import dataclass, replace
from itertools import product
from pathlib import Path
import csv
import xml.etree.ElementTree as ET
import os
import subprocess
import sys
import tempfile

TAP = Path(__file__).resolve().parents[2] / 'electronics/distribution/SharedStation'
sys.path.insert(0, str(TAP.parent/'Assembly'))
from native import SNAPSHOT, central_project


def export(sheet):
    with tempfile.TemporaryDirectory() as tmp:
        xml = Path(tmp, 'net.xml')
        subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '--format', 'kicadxml',
                        '-o', xml, sheet], check=True,
                       env=dict(os.environ, HOME=tmp))
        design = ET.parse(xml)
    pins = {(p.get('ref'), p.get('pin')): n.get('name').lstrip('/')
            for n in design.findall('nets/net') for p in n.findall('node')}
    parts = {p.get('ref'): p for p in design.findall('components/comp')}
    assert not any('ATTINY' in p.findtext('value').upper() for p in parts.values())
    return pins, parts


def verify_sheet():
    pins, parts = export(TAP / 'SharedStation.kicad_sch')
    with tempfile.TemporaryDirectory() as tmp:
        central_project('Control', Path(tmp)/'Control')
        control, populated = export(Path(tmp)/'Control/Control.kicad_sch')
    assert populated['U1808'].findtext('value') == 'SN74LVC2G17DCKR'
    assert control['U1808','2'] == 'PGND' and control['U1808','5'] == 'V3V3'
    for i, raw, logic, iso, inp, out, fpga in (
            (0, 'POST_OK', 'TAP_OK', '14', '1', '6', '45'),
            (1, 'COLD_CLEAR', 'TAP_PARK', '13', '3', '4', '47')):
        assert pins['U97320',iso] == pins['X9620',str(28+i)] == raw
        assert control[f'J{7620+i}','1'] == control['U1808',inp] == raw
        assert control['U1808',out] == control['U1802',fpga] == logic
        for ref, node in ((f'R{8320+i}', raw),(f'R{8324+i}', logic)):
            assert control[ref,'1'] == node and control[ref,'2'] == 'PGND'
            assert populated[ref].find("property[@name='dnp']") is None
    assert {'U97200', 'U98300', 'R501', 'R8400', 'Q561', 'Q562'}.isdisjoint(parts)
    n = 0
    with (TAP / 'TapPins.csv').open() as f:
        for item in csv.DictReader(f):
            for num, net in enumerate(item['Pin_order'].split(), 1):
                key = item['Ref'], str(num)
                actual = pins[key]
                assert actual == net or (net == 'NC' and actual.startswith('unconnected-')), key
                n += 1
    with (TAP / 'Parts.csv').open() as f:
        for item in csv.DictReader(f):
            ref = item['Ref']
            part = parts[ref]
            assert (part.find("property[@name='dnp']") is not None) == (item['Status']=='DNP'), ref
            assert item['Value'] == part.findtext('value'), ref
            assert item['Candidate_MPN'] == part.find("property[@name='MPN']").get('value'), ref
    for ref in ('R97700','R97701','Q9675','R97040','R97041','R97042','JP401'):
        assert parts[ref].find("property[@name='dnp']") is not None, ref
    # These checks survive a simultaneous edit to the pin register.
    for ref, nets in {
        'U97210': 'HEALTH BGOOD NC REF_OK PILOT READY PORT_N COLD_REQ WIN_2 POST_GATED NC WINDOW STARTED BREF',
        'U97211': 'READY ARM_INTENT ARM_RELEASE BREF POST_REQ BLOCK PORT_N C_BLOCK STARTED BREF FIRE_CLK TOKEN STROKE BREF',
        'U97212': 'POST_REQ BREF STARTED BREF NC TOKEN PORT_N NC ARM_INTENT BREF ARM_TOUCH BREF PARK_OK BREF',
        'U97213': 'HOME_P HOME_N NC PARK_WIN C_BLOCK HOME_OK PORT_N PARK_OK HOME_OK READY NC BREF BREF BREF',
        'U97214': 'PARK_WIN PARK_WIN BREF M_CI ZERO_HI ZERO_LO M_CI PRESS MID ARM_TOUCH MID PORT_N ARM_RELEASE PARK_WIN',
        'U97204': 'PRESS POST_REQ POST_GATED PORT_N POST_REQ READY STROKE BREF',
        'U97002': 'HEALTH HEALTH BREF AI I_SET NEG AI UV V_CELL V_CELL OV PORT_N HEALTH HEALTH',
        'U97320': 'BREF PORT_N POST_GATED PARK_OK ON_LIVE ON_ZERO BREF PORT_N STN_RET_HIGH_CURRENT STN_OK QUIET_OK LIVE_OK COLD_CLEAR POST_OK STN_RET_HIGH_CURRENT V5',
        'U9670': 'ADG PORT_P DIR_P DIR_P BLOCK POST_EN PORT_N AHG POST_P DIR_P CAP9670 DIR_P',
        'U9671': 'CDG TAP_F CATH CATH C_BLOCK COLD_EN PORT_N CHG TAP_OUT CATH CAP9671 CATH',
    }.items():
        for idx, net in enumerate(nets.split(), 1):
            actual = pins[ref, str(idx)].split('/')[-1]
            assert actual == net or (net == 'NC' and actual.startswith('unconnected-')), (ref, idx)
    print(f'Central Control at {SNAPSHOT[:7]}, {n} tap pins. Both driver links and all fixture loads DNP.')


def distributed():
    """The pilot and cap now act through six distinct station contacts."""
    control, populated = export(TAP.parents[1]/'Control/Control.kicad_sch')
    harness, _ = export(TAP.parents[1]/'Interconnect/Interconnect.kicad_sch')
    assert 'U1808' not in populated
    assert control['U1802','45']=='AUX_HOLD' and control['U1802','47']=='LIVE'
    with (TAP.parents[2]/'physical/Harness/Cuts.csv').open() as f:
        cuts = list(csv.DictReader(f))
    for sheet, switch, contact, pad, fpga, signal in (
            ('Start', 'S9685', '2', 'J31200', '63', 'MEMBER_OK'),
            ('Start', 'S9685', '3', 'J7650', '66', 'PILOT_OK'),
            ('Clock', 'S9671', '2', 'J1872', '70', 'K1_NC'),
            ('Clock', 'S9671', '3', 'J1873', '71', 'K1_NO'),
            ('Clock', 'S9673', '2', 'J1875', '74', 'K2_NC'),
            ('Clock', 'S9673', '3', 'J1876', '75', 'K2_NO')):
        assert harness[switch,contact]==harness['XC'+pad+'P1','1']==sheet+'/'+signal
        assert [(r['A'],r['B']) for r in cuts if r['Group']==signal] == [
            (switch+'.'+contact, 'Control.'+pad+'.1')]
        assert control[pad,'1']==control['U1802',fpga]==signal
    print('Distributed pilot and key contacts agree from C3 switches through the loom to U1802.')


@dataclass(frozen=True)
class Contacts:
    # State after a single event, with stable logic supply. Windows are external timer outputs.
    health: bool = True
    good: bool = True
    reference: bool = True
    key: bool = True
    plus_home: bool = True
    minus_home: bool = True
    quiet: bool = True
    arm: bool = False
    press: bool = False
    fire_clk: bool = False
    window: bool = False
    win2: bool = False
    v5: bool = False


@dataclass(frozen=True)
class Latches:
    contact: Contacts = Contacts()
    intent: bool = False
    post: bool = False
    used: bool = False
    started: bool = False

    def change(self, **kwargs):
        prev = self.contact
        c = replace(prev, **kwargs)
        ready = c.health and c.good and c.reference and c.key
        parked = ready and c.plus_home and c.minus_home and c.quiet and not c.press
        intent = parked and (self.intent or (c.arm and not prev.arm))
        post = ready and (intent if prev.arm and not c.arm else self.post)
        started = post and c.press and (
            not self.used if c.fire_clk and not prev.fire_clk else self.started)
        used = post and (self.used or started)
        return Latches(c, intent, post, used, started)

    @property
    def cold(self):
        return self.started and self.post and self.contact.window and self.contact.win2

    @property
    def park_out(self):
        c = self.contact
        return (c.v5 and c.health and c.good and c.reference and c.key and c.quiet
                and c.plus_home and c.minus_home and not c.press and not self.started)


def replay():
    initial = Latches()
    armed = initial.change(arm=True).change(arm=False)
    assert armed.post and not armed.cold and not armed.park_out  # MCU rail is still dead
    stroke = armed.change(plus_home=False, minus_home=False).change(press=True)
    assert not stroke.cold
    start = stroke.change(fire_clk=True)
    assert start.started and not start.cold
    cold = start.change(window=True, win2=True)
    assert cold.cold and not cold.contact.v5
    awake = cold.change(v5=True)
    assert awake.cold and not awake.park_out
    for timer in ('window', 'win2'):
        assert not awake.change(**{timer:False}).cold
    released = awake.change(press=False).change(fire_clk=False)
    assert released.post and not released.cold and not released.park_out
    assert not released.change(press=True).change(fire_clk=True).cold
    restored = released.change(plus_home=True, minus_home=True)
    assert restored.park_out and restored.post and not restored.cold
    assert not restored.change(quiet=False).park_out
    assert not restored.change(v5=False).park_out
    for loss in ('key', 'good', 'reference', 'health'):
        tripped = awake.change(**{loss: False})
        assert not tripped.cold and not tripped.post and not tripped.started
        assert not tripped.change(**{loss:True}).post
        held = initial.change(**{loss: False}).change(arm=True)
        assert not held.change(**{loss: True}).change(arm=False).post
    keys = ('health','good','reference','key','plus_home','minus_home','quiet','press')
    for values in product((False, True), repeat=len(keys)):
        case = initial.change(**dict(zip(keys, values)))
        assert case.change(arm=True).change(arm=False).post == (all(values[:-1]) and not values[-1])
    # Blind example. A stuck midpoint with both home inputs high can give a false parked indication.
    assert restored.change(quiet=True).park_out
    print('256 settled arm combinations, two deadline losses, release, restroke and four fault recoveries passed.')


def windows():
    # INA241A3 over 5 mOhm gives 0.25 V/A. R97039 and R97209 load the signal.
    def bounds(a, b, c, r, load):
        return tuple(((3 * x / (a + b + c)) * (1+r/load)-1.5)/.25 for x in (c, c+b))
    nominal = (20000,590,20000,1000,1e6)
    limits = bounds(*nominal)
    resistors = product(*[(v*(1-t),v*(1+t)) for v,t in zip(nominal,(.001,.001,.001,.01,.01))])
    corners = [bounds(*vals) for vals in resistors]
    assert all(lo < 0 < hi for lo,hi in corners)
    print('Signed park input, nominal %.3f to %.3f A. Resistor-only extremes %.3f to %.3f A.'
          % (*limits,min(x[0] for x in corners),max(x[1] for x in corners)))
    # An L key at S01 omits the BREF link. The positive ID resistor can still bias PRESS.
    # DOG path sees 680 ohms in series with 4.32k, parallel with 680 ohms to PORT_N.
    req = 1/(1/680 + 1/(680+4320))
    l = 5*req/(2000+req)*4320/(680+4320)
    print(f'Seated L-key pressure voltage {l:.3f} V nominal. Open key pilot defaults low.')
    assert l < 1.5


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    verify_sheet()
    distributed()
    replay()
    windows()
