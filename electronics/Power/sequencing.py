"""Checks of actual branch isolation and commanded continuity extracted from KiCad.
Graph edges only model force paths. A body diode conducts source to drain.
No switching delay, analog energy, firmware or physical cutoff claim.
"""
from itertools import product


def graph(pins, omitted, closed=(), *, short=()):
    edges = {}
    def add(left,right,back=True):
        edges.setdefault(left,set()).add(right)
        if back:
            edges.setdefault(right,set()).add(left)
    def join(r,i="1",j="2",back=True):
        if r not in omitted:
            add(pins[r][i],pins[r][j],back)
    for r in ("JP401","R414","R503","R504","F9671","F9673"):
        join(r)
    for r in ("R9670","R502"):
        join(r,"1","3")
    for r in ("D9671","D9673"):
        join(r,"2","1",r in short)
    if "K402" in closed:
        join("K402","3","4")
    if "K501" in closed:
        join("K501")
    for i in range(4):
        ref = "Q"+str(90007+i)
        join(ref,"1","5",("B" if i>=2 else "A") in closed or ref in short)
    for i in (1,2):
        join(f"R59{i}","1","4")
        join(f"L50{i}")
        r = "Q503" if i==1 else "Q603"
        join(r,"1","5",r in short)
    def can(source,sink):
        seen=set()
        pending=[source]
        while pending:
            node=pending.pop()
            if node==sink:
                return True
            if node not in seen:
                seen.add(node)
                pending.extend(edges.get(node,()))
        return False
    return can


def scenarios(pins, mpn, omitted):
    def row(case, mode, source, sink, allowed, observe, note):
        actual=observe(source,sink)
        assert actual==allowed,(case,mode,source,sink,actual)
        return (case,mode,source,sink,int(actual),note,"HOLD")
    # The physical interruptions prevent electrical actuation. For a command check,
    # use the DNP mapping at the actual gates rather than assuming closed relays.
    control={"A":"R90190","B":"R90198","K402":"R97701","K501":"R90188"}
    rows=[]
    for mode,omit in [("as drawn",omitted),("hypothetical active",set())]:
        for sequence in product([False,True],repeat=4):
            request={k for k,b in zip(control,sequence) if b}
            active={k for k in request if control[k] not in omit}
            walk=graph(pins,omit,active)
            label=" ".join(sorted(request)) or "idle"
            left=bool(request & {"A","K402"}) and not omit
            right=bool(request & {"B","K501"}) and not omit
            for start,end,expect in [("PORT_P","L_IN",left),("PORT_P","HV_LOCAL",left),
                                     ("PORT_P","OUT_F",left and right),
                                     ("OUT_F","HV_LOCAL",right),
                                     ("HV_LOCAL","OUT_F",right),("HV_LOCAL","PORT_P",False)]:
                rows.append(row(label,mode,start,end,expect,walk,"Topology only, includes illegal simultaneous requests"))
    for start,end,expect in [("PORT_P","BRICK_IN",True),("P1","BRICK_IN",True),("P1","PORT_P",False),
                             ("PORT_P","P1",False),("HV_LOCAL","OUT_F",False)]:
        rows.append(row("normal","as drawn",start,end,expect,graph(pins,omitted),"Fuses assumed intact"))
    for failed,start,end,cmd in [
        ("D9671","P1","PORT_P",()), ("D9673","PORT_P","P1",()),
        ("Q503","OUT_F","PORT_P",("K501","K402")),
        ("Q603","OUT_F","PORT_P",("K501","K402")),
        ("Q90007","PORT_P","L_IN",()),("Q90008","L_IN","PORT_P",()),
        ("Q90009","HV_LOCAL","OUT_F",()),("Q90010","OUT_F","HV_LOCAL",()),
    ]:
        rows.append(row("short "+failed,"fault trial",start,end,True,graph(pins,set(),cmd,short={failed}),
                        "Conducting fault exposed. No clearing credit."))
    for name,sw,start,end in [("R414","A","PORT_P","L_IN"),("R503","B","OUT_F","HV_LOCAL"),
                              ("R504","B","OUT_F","HV_LOCAL")]:
        rows.append(row("open "+name,"hypothetical active",start,end,False,graph(pins,{name},{sw}),
                        "With relay open no route may bypass the series resistor"))
    return rows
