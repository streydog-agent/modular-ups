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
    # Q415 body diode and unidirectional TVS both face from PGND to drain.
    # Below avalanche only. A short on either bypasses the command but not R415.
    join("R415")
    join("Q415","1","5", "TEST" in closed or "Q415" in short)
    join("D415","2","1", "D415" in short)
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
    # Independence of mechanical and driver cuts. Use a notional closed input
    # relay to avoid crediting the separate inhibited K402 command twice.
    for cut, request in product([omitted, {"R97702"}, {"JP401"}, set()], [False,True]):
        test=request and "R97702" not in cut
        walk=graph(pins,cut,{"K402","TEST"} if test else {"K402"})
        desc=("TEST high" if request else "TEST low")+" / "+(" ".join(sorted(cut)) or "no cuts")
        for start, expect in [("L_IN",test), ("PORT_P",test and "JP401" not in cut),
                              ("HV_LOCAL",False), ("OUT_F",False)]:
            rows.append(row(desc,"K402 closed",start,"PGND",expect,walk,
                            "Pulse branch only. Healthy high-side devices cannot drain storage backward"))
    for fail in ["Q415","D415"]:
        for path in [set(),{"K402"},{"A"}]:
            rows.append(row("short "+fail," ".join(path) or "both input paths open","PORT_P","PGND",
                            bool(path),graph(pins,{"R97702"},path,short={fail}),
                            "A stuck load can defeat input precharge or overheat below fuse pickup"))
    for fail in ["Q415","R415"]:
        rows.append(row("open "+fail,"test active","PORT_P","PGND",False,
                        graph(pins,{fail},{"K402","TEST"}),"Missing measured step must reject result"))
    rows.append(row("test during PRE","illegal overlap","PORT_P","PGND",True,
                    graph(pins,set(),{"A","TEST"}),"R414 and R415 in series, C2 must exclude"))
    for pilot in (True,False):
        # A pilot closes only onto an already verified dead bus, then retains the
        # same contact throughout. A follower does not export until later JOIN.
        role="pilot" if pilot else "follower"
        held={"K501"} if pilot else set()
        for stage,path in [("dead decision",set()),("precharge",{"A"}),
                           ("transfer",{"A","K402"}),("before",{"K402"}),
                           ("pulse",{"K402","TEST"}),("recover",{"K402"})]:
            walk=graph(pins,set(),held | path)
            for start,end,expected in [("PORT_P","PGND",stage=="pulse"),
                                       ("PORT_P","OUT_F",pilot and bool(path)),
                                       ("HV_LOCAL","OUT_F",pilot),
                                       ("OUT_F","PGND",False)]:
                rows.append(row(stage,role,start,end,expected,walk,
                                "Bridge and inverter off. Keep charge. Pilot K501 held from dead closure only"))
    rows.append(row("pulse with shorted high FET","fault trial","OUT_F","PGND",True,
                    graph(pins,set(),{"K402","K501","TEST"},short={"Q503"}),
                    "An unintended bus feed can corrupt the step. No reverse interruption credit"))
    return rows
