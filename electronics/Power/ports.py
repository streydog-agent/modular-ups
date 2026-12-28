"""C1 wire-end contract. One electrical contact per pad. Mates are explicit proposals.
The selector, post disconnect, holders, trunk and pilot are owned by C3.
"""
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
    ("V10_AUX", "in", "10V62", "absent", "gate bias"),
    ("PGND", "return", "10V62", "open inhibits", "bias pair"),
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
control(583, "MR_OK", 683, "in", "U7803.3 hard reset", domain="5V / PGND")
control(584, "LEG_OK", 684, "out", "window valid to 5 V tolerant input", "22k down at Control", "5V / PGND")
control(585, "RAW_SDA", 685, "both", "ISO1540 secondary U1802.85", "3k9 high on Power")
control(586, "RAW_SCL", 686, "in", "ISO1540 secondary U1802.86", "3k9 high on Power")
control(587, "BANK_PRE_REQ", 687, "in", "U1802.27 hard gated K502")
control(588, "BANK_PRE_OK", 688, "out", "U1802.31 first K501 residual window", "pull down at Control")
control(7801, "SYS5", 6801, "in", "protected logic supply", "absent", "5V / PGND", "V5")
control(7802, "PGND", 6802, "return", "logic reference", "open inhibits", "5V / PGND")
for port, net, to, purpose in [
    (7807, "VLV_A", 7524, "U311 at L_IN to PA0"),
    (7808, "VHV_A", 7525, "U312 at HV_LOCAL to PA1"),
    (7810, "VBUS_A", 7526, "U313 at P1 to PA2"),
    (7817, "VRAW_A_IN", 7522, "BAT_RAW to PC1"),
    (7818, "VPROT_A", 7523, "PROT to PC3"),
    (7839, "BANK_GAP_A", 7521, "PC0 = 0.5 V + 1.198*(LOCAL_SW - OUT_F) near make"),
]:
    control(port, net, to, "out", purpose, "invalid", "3V3 analog / PGND")
control(7809, "V3V3", 6809, "in", "protected sensor and logic supply", "absent")
for ix, (net, direction, purpose) in enumerate([
    ("ISO_POST_OK", "out", "U97320.14 to U1808.1"),
    ("WAKE_PROVED", "out", "U97320.13 to U1808.3"),
    ("EDGE_KEEP", "in", "U1850.3 to U97320.12"),
    ("LOCAL_PERMIT", "in", "U1850.6 to U97320.11"),
]):
    control(7811 + ix, net, 7620 + ix, direction, purpose, domain="5V / PGND")
control(7815, "V12_LOCAL", 6815, "out", "isolated Cincon output", "absent", "12V / PGND")
control(7816, "PGND", 6816, "return", "isolated supply pair", "open inhibits", "12V / PGND")
for ix, (net, tp) in enumerate([("SNS_HI", 8401), ("SNS_LO", 8402), ("OUT_KP", 1203), ("OUT_KN", 1202)]):
    control(7819 + ix, net, f"TP{tp}", "out", "Kelvin only to signed receiver", "invalid", "floating Kelvin / PGND")
for ix, (net, to, purpose) in enumerate([
    ("CONTACT_ARM", 7611, "qualified hard contact authorization"),
    ("FRONT_REQ", 7612, "K8101P and K8101N"),
    ("PRE_REQ", 7632, "K401 single shot"),
    ("MAIN_REQ", 7633, "K402 after match"),
    ("K_OUT_REQ", 7634, "K501 after match"),
    ("ALLOW_A", 7635, "local branch pair"),
    ("ALLOW_B", 7636, "trunk branch pair"),
    ("FRONT_OK", 7607, "U401 FLT and live front"),
    ("LOCAL_PRE_OK", 7638, "K402 residual window"),
]):
    control(7830 + ix, net, to, "in" if ix < 7 else "out", purpose,
            "low" if ix < 7 else "pull down at Control", remote="PERMIT" if ix == 0 else net)


def external(n, net, target, direction, domain, purpose, default="open inhibits", remote=None):
    mate(f"J{n}", net, target, direction, domain, default, purpose, owner="C3", remote=remote)


external(554, "PGND", "Disconnect.J104.2", "return", "force", "permanent P2 via W9601")
external(7840, "PORT_P", "Jaw.J101.1", "in", "force", "SW positive from fused jaw")
external(7841, "PORT_N", "Jaw.J101.2", "return", "force", "SW negative from jaw")
external(7842, "OUT_F", "F501.1", "out", "force", "F501 then J104.1 then F1101")
external(7843, "TEE_F", "F1101.2", "in", "force", "second barrier after both holders")
external(7844, "P1", "W9601.P1", "out", "force", "trunk side of both export cuts")


external(7845, "FIRE_P", "SW.1", "in", "floating start", "via R9668 and D9668 to BIAS_IN")
external(7846, "PORT_N", "SW.4", "return", "floating start", "only FIRE connects the detached negative")
external(7847, "RELEASE_24", "X3120.A1", "out", "raw 24V", "release positive")
external(7848, "RELEASE_K", "X3120.A2", "sink", "raw 24V", "independent low-side release cut")
external(7849, "ARM_FEED", "Cam.Supply", "out", "BREF / PORT_N", "current-limited feed to isolated dry cams")
for n, net, target, role in [
    (7850, "KEYED", "Key.Permit", "physical nonzero key and polarity interlock"),
    (7851, "LEVER_OFF", "Cam.S0.NC", "S0 lever released only"),
    (7852, "LEVER_ON", "Cam.S0.NO", "S0 lever operated only"),
    (7853, "CENTER", "Cam.Center.NO", "selector center witness only"),
    (7854, "STROKE", "Cam.Fire.NO", "separate late action after FIRE and PG"),
]:
    external(n, net, target, "in", "BREF / PORT_N", role, "low")
for n, net, target, direction, role in [
    (7856, "REF3", "Key.REF", "out", "3V current and OV feed"),
    (7857, "PORT_N", "Key.N", "return", "UV sink"),
    (7858, "OC_K", "Key.Limit", "in", "physical current code series resistor"),
    (7859, "RAW_UV", "Key.UV", "in", "21k5 to N in high profile"),
    (7860, "RAW_OV", "Key.OV", "in", "2k to REF in high profile"),
]:
    external(n, net, target, direction, "raw key", role)
external(7861, "CHARGE_F", "F_START.2", "in", "floating charge", "after source fuse")
external(7862, "CHARGE_D", "R_START_P.1", "out", "floating charge", "to 68 ohm plus arm then SW.3")
external(7863, "THERM_FEED", "Thermal.Start", "out", "3V3 / PGND", "series thermal trips on all precharge bodies")
external(7864, "PRE_COOL", "Thermal.End", "in", "3V3 / PGND", "latched upstream on loss", "low")

# C3 limited diagnostic stimulation only. All active parts on the existing PCBs.
witness = "L_BIAS B_BIAS L_PLUS B_PLUS L_MINUS B_MINUS D_REVERSE B_REVERSE L_LOAD B_LOAD EQ_REQ".split()
for i,net in enumerate(witness):
    external(31700+i,net,f"Control.J{31700+i}.1","in" if i>=8 else "out","3V3 / PGND",
             "C3 arm test "+net,"low")
dead = ("CAP_P","HV_LOCAL","L_IN","LV_IN","BAT_RAW","PROT","PGND","PORT_N","RAW_POST_PWR",
        "LOCAL_SW","P1","RES_HI","RES_MID","RELEASE_24")
for i,net in enumerate(dead):
    external(31800+i,"CHECK_"+net,"JSRV."+str(1+i),"out","isolated meter",
             "Limited closed-cover test of "+net,"open invalid")
