"""C4 direct DC harness, chain end and remote contact on a single sheet."""
from circuit import add, products, res
from outlet import appliance


def build():
    products.clear()
    ids = ["P1", "P2"] + [f"S{i}" for i in range(1, 13)]
    add("J9106", "Chain end", "1327FP + 1327G6FP + 43020-1200", "", "LoadPort",
        "P1 P2 H L EN RET NC NC LOOP RTN NC NC NC NC",
        "P1 P2 CANH CANL LOAD_EN LOAD_RET NC NC INTERLOCK INTERLOCK_R NC NC NC NC",
        "One P pair and one keyed signal insert. Omit all six spare contacts",
        ids=ids, left=ids[:2]+ids[2::2])
    add("JINV1", "Clock end", "4 x P70-1000045R", "", "ClockPort", "TEST A B RET",
        "REF_TEST CLK_A CLK_B CLK_R_ISO", "Clock termination and unused reference pair",
        ids=("C1", "C2", "C3", "C4"), left=("C1", "C2"))
    res(2205, "120R", "CANH", "CANL", "CAN end termination", size="2512")
    res(2206, "120R", "CLK_A", "CLK_B", "Clock end termination", size="2512")
    res(2207, "330R", "REF_TEST", "CLK_R_ISO", "Passive termination on the spare pair")
    for ref, net in [("J9191", "P2"), ("J9192", "CLK_R_ISO")]:
        add(ref, net, "Captive return target", "C4:ReturnProbe", "Wire", "P", net,
            "Separate flush land facing a dielectric blank on S01", fit="LAND")
    add("U9122", "AQY412EHAX  Form B", "AQY412EHAX", "C4:AQY412EHAX",
        "AQY412EHAX", "LED+ LED- NC_B NC_A", "LOAD_EN LOAD_RET RC2 RC1",
        "Dark closes the isolated remote contact. Verify resistance and leakage")
    add("J402", "RC harness", "XHP-2", "", "RCPlug", "RC1 RC2", "RC1 RC2",
        "Retained two-wire mating plug at appliance. Do not bridge to P2")
    add("S90007", "D4NS-1BF   seat", "D4NS-1BF", "", "GuardNC", "11 12 NC NC",
        "INTERLOCK SEAT NC NC", "Seat contact, closed with key engaged",
        ids=(11, 12, 21, 22), left=(11, 21))
    add("S90008", "D4NS-1BF   lock", "D4NS-1BF", "", "GuardNC", "11 12 NC NC",
        "SEAT LOCK NC NC", "Lock contact, closed with key engaged",
        ids=(11, 12, 21, 22), left=(11, 21))
    add("S9150", "ZBE102   stop", "ZBE102", "", "StopNC", "NC1 NC2",
        "LOCK STOP", "One normally closed stop contact", ids=(11, 12))
    res(9115, "2K2", "STOP", "INTERLOCK_R", "Single series end resistor")
    add("F2101", "DC fuse   TBD", "Unselected", "", "Fuse", "IN OUT", "P1 INV48_P",
        "Inline at bus entry. Select fuse and holder against conductor and DC fault duty")
    appliance()
