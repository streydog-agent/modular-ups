"""Read only functional keys of the historical inventories. Refs are scoped to their old assembly."""
from collections import defaultdict
import csv
import io
import subprocess

from circuit import ROOT,rows,products
from schedule import csvfile


BASE="26fc20b35c18c2f14d08493c9752dbcb4cdce60b"
# Every H line has an A1 assignment. These are the C-design deltas, including deletions.
DEST={
    "Raw starter":"Remove central pickup. C1 post wake only",
    "Head witness":"Remove shared feed witnesses. C1 post and C2 rail supervision at each source",
    "Selector":"Remove head selection and OR. No tap harness",
    "Central converter":"Remove common brick. U2501 is one local endpoint supply only",
    "Former auxiliary shunt":"Remove head total. Each C1 measures source. R2501 measures endpoint only",
    "Logic 5":"U2510 local and C2 per station",
    "Logic 3":"U2520 local and C2 per station",
    "Gate bias":"C2 distributed. U2430 U2431 self-isolated DC drivers",
    "Return bond":"NT91001 P2 one star. J9191 separate C3 probe",
    "Positive trunk":"J9106 P1 via F2101 R2101",
    "Service proof":"Cold test lands. Service custody and individual impedance proofs open",
    "Enrolment and sharing":"C2 keyed station U701 only. U2202 reports the observed load",
    "Signal seam":"J9106 S11 and S12 empty here. C3 cap folds clock",
    "Reference":"C2 keyed U1802 only. No clock drive at endpoint",
    "Clock side power":"U2530 floating ISO5 local only",
    "Clock pair":"JINV1 C2 C3 listen-end termination only",
    "Clock terminations":"R2206 R2207 and C3 passive cap",
    "CAN data":"U2201 U2202 and C2 station nodes",
    "CAN terminations":"R2205 and C3 cap",
    "Run permits":"U9122 U9123 U2601 U2611 series loops and local validity",
    "Health loop":"S90007 S9150 R9115 U9121. Powered shunt only in qualified session",
    "Dock loop":"S90008 S9151 R9116 passive",
    "Stop":"S9150 S9151 S9152 common latching head",
    "Endpoint bias":"F2501 R2501 U2502 U2501 local before either DC pole",
    "User keys and display":"S2630 S2631 U2202. Retire display and shared tap keys",
    "Power-on reset and start":"U2550 U2551 U2552 and manual start and reset",
    "Variant and custody":"S90009 S90010 keyed bracket and yoke. No automatic identity",
    "Status capture":"U2202 direct inputs and hard sequence logic. Retire head expanders",
    "Input metering":"F2101 R2101 U2120 U2103",
    "Load metering":"R2102 U98611 U2103",
    "Bank voltage":"U2128 U2103 plus U2130",
    "Meter and transfer":"U2103 U2202 U2201. C5 firmware and B8 schedule",
    "Independent bus trip":"U2130 outside firmware",
    "Energy bank":"F2111 through F2116 and C2111 through C2116",
    "Discharge":"R2111 through R2116 permanent plus individual cold probes",
    "Brake":"Delete active head dump. U2130 drops receipt. C1 local OVPA and C2 veto",
    "Residual custody":"U2141 U2143 U2145 U2775 windows. Locks and independent measurement still required",
    "Hard interlocks":"U2601 U2611 U2650 U2660 and U2900 U2910 hard withdrawal and retained states",
    "Overvoltage veto":"U2130 bus, U2701 U2721 independent residuals and U2775 pin voltage",
    "DC feed":"F2401 K2101 K2102 K2401 and opposed banks",
    "Fast cut":"U2430 U2431 and Q98705 through Q98712",
    "Dock precharge":"K2402 R2401 R2404 and K2403 with U2701 U2721",
    "Port drains":"U98712 U98713 R2402 R2403 appliance side",
    "Remote inhibit":"Retire external remote. S90010 OEM switch position only. Keep manual restart interlock",
    "Field monitor":"Retire onboard AC measurement. External verification required",
    "Power limit":"Physical pack limits and DC vetoes remain. Verify supported AC loads externally",
    "Bond and protection":"W90001 PE90001 QF90001. Fixed earth and branch protection",
    "Appliance":"INV90001 manual OEM and protected field cord J9301 J9302",
    "Mechanical integration":"WireEnds table and assembly gaps. No carried placement"
}

# A legacy project can occur in several inventories with different aliases.
PROJECT={
    "Supervisor":"U2202 endpoint only. Timing, election, sharing and local veto belong to C2",
    "Carrier":"Retire common U2501, front leads and old R2504. New local supply at F2501",
    "ClockHead":"Retire oscillator and driver. C2 keyed source. JINV1 receiver end",
    "HeadOV":"U2130 plus independent local station protection. No remote trip cards",
    "HeadIO":"Direct U2202 and analog witnesses without status hubs",
    "CarrierFeed":"Remove selector harness. J9106 P1, F2101 and R2101 local",
    "ColdSwitch":"C1 wake per pack. Remove head selection, old omission straps and cards",
    "TapWitness":"Remove shared supply election. Station rail proofs and C3 return challenges",
    "Rail5":"Local U2510. No downstream distribution",
    "Rail3V3":"Local U2520. No downstream distribution",
    "Rail10V5":"C2 station bias only. No shared gate rail",
    "H1":"Remove head housing, sensor emulators and common channels. See Migration by H row",
    "HeadZero":"Keep individual capacitor access and U2775 DC measurement. No AC extinction proof",
    "Guardian":"Dual physical RUN receipts, renewal and retained local permissions",
    "Loops":"J9106 S3 to S10 only. C2 drives. S7 powered shunt, S9 passive",
    "Collector":"R2101 R2102 R2501 F2101 F2401 F2501. Remove obsolete K2501 input selection",
    "Bank":"Six individually protected 10 mF stores on inverter only",
    "Brake":"Delete head dump. Verify local OVPA, withdrawal and containment",
    "Panel":"Guarded manual demands, stop, seat and lock contacts. Remove shared display",
    "Integration":"Replace complete mechanical set. No release or reuse of old placement",
    "HeadBias":"F2501 U2502 U2501 U2530 from protected BUS48 before appliance",
    "Access":"No remote release. Retain independent physical custody through loss",
    "AC1":"INV90001 GFCI plus QF90001, no AC control overlay",
    "Meter":"Direct U2103 SPI, three signed shunts and bank voltage. Remove outlet waveform channels",
    "Inverter":"INV90001 S90010 and external DC cuts. No remote or AC staging"
}
EXTRA={
    "J2201":"Isolated cold SWD lands only",
    "J2204 J2205 U2203":"No carrier supply. Local Input and Rails pages",
    "J2208 J2601":"S2630 S2631 manual demands",
    "J2607 J2608 R2627 R2628":"U2600 U2610 independent execution deadlines",
    "J2209":"U2201 on J9106 S1 S2, no debug trunk",
    "J3101 J3102 J3111 J3112 R3120 R3121 R3122 R3123 R3220 R3221 R3222 R3223":"Retire custom AC harness. Keep protected field cord and permanent PE",
    "J2401":"K2101 K2102 K2401 and U2430 U2431",
    "J2101 U2110":"U2103 local SPI. Retire board handoff",
    "J2120 J2121 J2122 U2121":"Local R2101 R2102 R2501",
    "J2104 J2105 C2150 R2150 R2151 R2152":"Independent U2130 and local U2103",
    "H2201 H2202 H2203 H2204":"Retire old holes. New placement held"
}


def git(*args):
    return subprocess.check_output(["git",*args],cwd=ROOT,text=True)


def inventory(path):
    return list(csv.DictReader(io.StringIO(git("show",BASE+":electronics/"+path+".csv"))))


def provenance():
    destinations={}
    for record in rows(ROOT/"verification/distributed/systems/Allocation.csv"):
        for token in record["Rows"].split():
            if not token.startswith("H"):
                continue
            lo,_,hi=token[1:].partition("-")
            for k in range(int(lo),int(hi or lo)+1):
                assert k not in destinations
                destinations[k]=record["Function"]
    old=inventory("head/results/HeadLines")
    assert len(old)==917 and set(destinations)==set(range(2,919))
    assert set(destinations.values())==set(DEST)
    expanded=defaultdict(set)
    buckets=defaultdict(list)
    for i,record in enumerate(old,2):
        project=record["Project"]
        refs=[s.split("×")[0] for s in record["Refs"].split()]
        assert not expanded[project].intersection(refs)
        expanded[project].update(refs)
        buckets[destinations[i],project].append((i,record["Refs"]))
    migrate=[]
    for (d,p),records in sorted(buckets.items()):
        migrate.append([d,p," ".join(f"H{n}" for n,x in records)," ".join(x for n,x in records),DEST[d],"C6","HOLD"])
    assert sum(map(len,expanded.values()))==1538
    result={"Migration.csv":csvfile("A1_function,Old_project,Rows,Refs,Disposition,Review,State",migrate)}
    checked=[]
    def cover(source,p,refs):
        key={"HeadOV":"OV1","HeadIO":"IO1","ColdSwitch":"T4","CarrierFeed":"T4"}.get(p,p)
        missing=refs-expanded.get(key,set())
        checked.append([source,p,len(refs),len(refs)-len(missing)," ".join(sorted(missing)),PROJECT[p],"HOLD"])
        return missing
    for source,field in [("head/results/Hosts","Project"),("interfaces/Pins","Assembly")]:
        byname=defaultdict(set)
        for record in inventory(source):
            if record.get("Scope","head")=="head":
                byname[record[field]].add(record["Ref"])
        for p,refs in sorted(byname.items()):
            cover(source,p,refs)
        assert sum(map(len,byname.values()))==(1579 if field=="Project" else 580)
    for p,table,field,n in [("Carrier","Pads","Ref",7),("Supervisor","Parts","Reference",224),
                            ("ClockHead","parts","Reference",15)]:
        path=p+"/"+table
        refs={record[field] for record in inventory(path)}
        assert len(refs)==n
        missing=cover(path,p,refs)
        if p=="Supervisor":
            assert missing==set(" ".join(EXTRA).split())
            for group,dest in EXTRA.items():
                checked.append([path+" detail",p,len(group.split()),0,group,dest,"HOLD"])
    result["ProjectMap.csv"]=csvfile("Baseline_table,Assembly,Refs,In_H_by_name,Other_refs,Disposition,State",checked)
    return result


def consumers():
    pattern="ClockHead|Carrier|Supervisor|head/results|HeadBias|HeadZero|HeadOV|HeadIO"
    hits=git("grep","-l","-E",pattern,BASE,"--","*.py","*.mk","Makefile","*.sh").splitlines()
    entries=[]
    for line in hits:
        _,path=line.split(":",1)
        if "/cost/" in path or path.endswith(("/budget.py","/cost.py")):
            action="Defer accounting rerun to A4 after C6"
        elif path.startswith("electronics/head/"):
            action="Freeze on historical reference only. Remove as active generator"
        elif path.startswith("electronics/"):
            action="Register C1 through C4 and retire head or dock inputs"
        elif path.startswith("firmware/"):
            action="C5 rebind endpoints and pin contracts. No old target"
        elif path.startswith("mechanical/"):
            action="Archive old integration and compare B7 to actual new parts"
        elif path.startswith("tools/"):
            action="Redirect active project discovery and checks"
        else:
            action="Separate historical replay from validation of current projects"
        entries.append([path,action,"HOLD"])
    assert len(entries)>=68
    return {"Consumers.csv":csvfile("Baseline_path,Integration_action,State",entries)}


def run():
    # C4 physical anchors are tested even if the old projects disappear after C6.
    import re
    for mapping in (DEST,EXTRA,PROJECT):
        for text in mapping.values():
            for anchor in re.findall(r"\b(?:NT|[URFJKSQ])\d{4,}\b",text):
                assert anchor in products or anchor in {"U1802","K2501"},anchor
    return {**provenance(),**consumers()}
