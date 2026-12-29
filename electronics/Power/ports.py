"""Live C1 Power lands.  C2 owns 31 matching board pads, C3 owns field wiring."""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
fields = "Power Net Mate Remote_net Link Change State Domain Direction Default Owner".split()
ports = {}


def mate(ref, net, target, direction, domain, default, change, owner="C2", remote=None, link=None):
    assert ref not in ports
    pin = ref + ".1"
    ports[ref] = dict(zip(fields, [pin, net, target, remote or net, link or f"C1-{ref}",
                                   change, "HOLD", domain, direction, default, owner], strict=True))


def control(n, net, to, direction, purpose, default="low", domain="3V3 / PGND", remote=None, link=None):
    to = str(to)
    if to.isdigit():
        to = "J" + to
    mate(f"J{n}", net, f"Control.{to}.1", direction, domain, default, purpose, remote=remote, link=link)


for i, (net, direction, domain, default, purpose) in enumerate([
    ("BIAS_OK", "out", "3V3 / PGND", "low", "U8200 voltage window, 10k down at Control"),
    ("PGND", "return", "3V3 / PGND", "open inhibits", "voltage status return"),
    ("UVLO_D", "in", "logic", "low", "UVLO veto"),
    ("EN_REQ_IN", "in", "3V3", "low", "R7807 ahead of clamp"),
    ("NFAULT_D", "both", "open drain", "wired veto", "U501 and clamps"),
    ("SYNCIN", "in", "3V3", "no edges", "100 kHz phase clock"),
    ("CMD_DIG", "in", "3V3", "low", "gated PA8 to ISETD at 20 kHz"),
    ("AGND", "return", "analog", "open inhibits", "Kelvin only"),
    ("SYNCOUT", "out", "logic", "monitor", "phase readback"),
    ("FAST_TRIP", "in", "3V3", "low", "high trips Q570"),
]):
    p = 570 + i if i < 8 else 573 + i
    control(p, net, p + 100, direction, purpose, default, domain, "EN_PWM" if i == 3 else net,
            f"B{i + (1 if i < 8 else 4):04}")
control(583, "MR_OK", 683, "in", "U7803.3 reset and gate request via open R91701", domain="5V / PGND")
control(584, "LEG_OK", 684, "out", "window valid to 5 V tolerant input", "22k down at Control", "5V / PGND")
control(7801, "SYS5", 6801, "in", "protected logic supply", "absent", "5V / PGND", "V5")
control(7802, "PGND", 6802, "return", "logic reference", "open inhibits", "5V / PGND")
for port, net, to, purpose in [
    (7807, "VLV_A", 7524, "U311 at L_IN to PA0"),
    (7808, "VHV_A", 7525, "U312 at HV_LOCAL to PA1"),
    (7810, "VBUS_A", 7526, "U313 at P1 to PA2"),
    (7817, "VRAW_A_IN", 7522, "BAT_F after R9670 to PC1"),
]:
    control(port, net, to, "out", purpose, "invalid", "3V3 analog / PGND")
control(7809, "V3V3", 6809, "in", "protected sensor and logic supply", "absent")
control(7815, "V12_LOCAL", 6815, "out", "Cincon output, both returns at PGND", "absent", "12V / PGND")
control(7816, "PGND", 6816, "return", "12 V return", "open inhibits", "12V / PGND")
for ix, (net, tp) in enumerate([("SNS_HI", 8401), ("SNS_LO", 8402), ("OUT_KP", 1203), ("OUT_KN", 1202)]):
    control(7819 + ix, net, f"TP{tp}", "out", "Kelvin only to signed receiver", "invalid", "floating Kelvin / PGND")
for n, net, to, purpose in [
    (7831, "JOIN_REQ", 7612, "Follower only, switched resistor across K501"),
    (7832, "PRE_REQ", 7632, "Input precharge across K402"),
    (7833, "MAIN_REQ", 7633, "K402 input relay"),
    (7834, "K_OUT_REQ", 7634, "K501 output relay"),
    (7835, "AUX_HOLD", 7635, "MCU holds active-low START through Q9650"),
    (7836, "TEST_REQ", 7636, "Timed test, K402 closed, K501 held only for cold pilot"),
]:
    control(n,net,to,"in",purpose)


def external(n, net, target, direction, domain, purpose, default="open inhibits", remote=None):
    mate(f"J{n}", net, target, direction, domain, default, purpose, owner="C3", remote=remote)


external(554, "PGND", "Disconnect.J104.2", "return", "force", "permanent P2 via W9601")
external(7840, "PORT_P", "Jaw.J101.1", "in", "force", "Fused positive from jaw")
external(7841, "PGND", "Jaw.J101.2", "return", "force", "Jaw return permanently at P2")
external(7842, "OUT_F", "F501.1", "out", "force", "F501 then J104.1 then F1101")
external(7843, "P1", "F1101.2", "in", "force", "Copper tee after both holders")
external(7844, "P1", "W9601.P1", "both", "force", "Trunk and fused auxiliary input")
external(7845, "START_N", "S9672.1", "in", "U9652 remote", "Start while pressed")
external(7846, "PGND", "S9672.3", "return", "U9652 remote", "Dedicated START return")
