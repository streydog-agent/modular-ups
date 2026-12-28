"""A3 physical-contact and role thought experiment. No hardware or bus access."""
from dataclasses import dataclass, replace
from itertools import permutations, product

KEY, PLAIN = 0b0101, 0b1010


@dataclass(frozen=True)
class Chain:
    # Slot 1 abuts inverter. A cut at i separates slots i and i-1.
    # Slot 0 is the inverter. Only a cap can join TX_Y/TX_Z to C2/C3.
    serials: tuple
    contacts: tuple
    cap: bool = True
    end: tuple = (2200, 3320)
    dark: int = 0
    cut: int = 0
    opened: tuple = ()
    forced_de: int = 0
    forced_role: int = 0
    missing_rx: int = 0
    trip: int = 0
    return_shunt: float = float("inf")

    def link(self, pair):
        return bool(set(pair.split()) & set(self.opened))

    def observe(self, start, expected, pilot, witnessed=True):
        """One observation after bounded detection. Not a zero-time global veto."""
        n = len(self.serials)
        sites = set(range(1, n+1))
        live = sites - {self.dark}
        roles = dict(enumerate(self.contacts, 1))
        # An isolated partition can only obtain reports on its own side.
        # Both legs cut is loss. A single-leg cut MAY be invisible.
        can_cut = {"S1", "S2"} <= set(self.opened)
        clk_cut = {"C2", "C3"} <= set(self.opened)
        seen = {i for i in live if not can_cut or i>=self.cut}
        keyed = {i for i in seen if roles[i]==KEY}
        reports = tuple(sorted(self.serials[i-1] for i in seen))
        roster = (reports == expected and len(set(reports))==len(expected) and
                  all(roles[i] in (KEY, PLAIN) for i in seen) and len(keyed)==1)
        # Distinct passive return impedances on two contacts at a dark inverter.
        # The two serial HEALTH poles on every occupied station drop on loss.
        health, dock = self.end
        health_ok = (not self.link("S7 S8") and live==sites and not self.trip
                     and 2000 <= health <= 2400)
        dock_ok = self.cap and not self.link("S9 S10") and 3050 <= dock <= 3600
        # Ratio at the source of a 330/330 reference continuity circuit.
        r = self.return_shunt if self.link("C1 C4") else 0
        vtest = 5*(1 - 330/(660+r))
        link_ok = not witnessed or 2.1<=vtest<=2.9
        permit = roster and health_ok and dock_ok and link_ok and start
        request = (keyed if permit else set()) | ({self.forced_role} & live)
        # Hard local contacts and independent external veto. A stuck output
        # bypasses both gates, but a blind socket cannot touch the bus.
        driven = {i for i in request if roles[i]==KEY and health_ok and dock_ok and link_ok}
        driven |= {self.forced_de} & live
        connected = driven & ({n} if self.cap else set())
        clocks = {i for i in live if connected and i!=self.missing_rx
                  and not (clk_cut and i<self.cut)}
        all_rx = permit and seen==clocks==sites
        # No early inverter response. RUN requires both channels, reception
        # at each station and withdrawal via HEALTH on an unexpected loss.
        run = all_rx and not self.link("S3 S4 S5 S6")
        selected = {pilot} if run and pilot in sites else set()
        return connected, all_rx, selected


def adverse(n, stations):
    c = Chain(stations, (PLAIN,)*(n-1)+(KEY,))
    ids = tuple(sorted(stations))
    source = {n}

    def sample(chain, **opt):
        return chain.observe(True, ids, 2, **opt)

    assert sample(c)==(source, True, {2})
    assert c.observe(False,ids,2)==(set(), False, set())
    # All 16 possible NO/NC codes independently at all installed places.
    # A follower falsely becoming keyed still cannot take a bus contact.
    for contact in product(range(16), repeat=n):
        driven, lock, pilot = sample(replace(c, contacts=contact))
        assert driven<=source and (lock and bool(pilot))==(contact==c.contacts)
    cases = [replace(c, cap=False), replace(c, contacts=(PLAIN,)*n),
             replace(c, contacts=(KEY,)+(PLAIN,)*(n-2)+(KEY,)),
             replace(c, cap=False, end=(0, 0)), replace(c, end=c.end[::-1]),
             replace(c, end=(1100, 1660)), replace(c, end=(0, 3320)),
             replace(c, end=(2200, float("inf"))),
             replace(c, serials=stations[:-1]+stations[:1])]
    # Disconnect each joint, including the dark end. The loop contacts and
    # the fixed peer set independently rule out a new cap on a peeled subset.
    for i in range(1, n+1):
        cases.extend([replace(c, dark=i), replace(c, missing_rx=i), replace(c, trip=i)])
        for line in ("S7","S8","S9","S10","C1","C4","S3","S4","S5","S6"):
            cases.append(replace(c, opened=(line,), cut=i))
        cases.append(replace(c, opened=("S7","S8","S9","S10","S1","S2","C2","C3"),cut=i))
        if i>1:
            cases.extend([replace(c, opened=pair,cut=i)
                          for pair in (("C2","C3"),("S1","S2"))])
            peeled=Chain(stations[:i-1],(PLAIN,)*(i-2)+(KEY,))
            assert not sample(peeled)[2]
            # An unkeyed source forced on or requested on remains isolated.
            assert sample(replace(c, forced_de=i-1, forced_role=i-1))==(source,True,{2})
    for fault in cases:
        connected, _, pilot = sample(fault)
        assert not pilot and connected<=source, fault
        # A fresh cold start can clear the physical latch. Recovery alone
        # supplies no new start. bench.sv tests persistence inside the core.
        assert not c.observe(False,ids,2)[2]
    # Deliberate counterexamples. Do not mistake a decoded stream or an
    # impedance signature for a conductor-by-conductor proof.
    c4 = replace(c, cut=2, opened=("C4",))
    assert sample(c4,witnessed=False)[2] and not sample(c4)[2]
    blind = [replace(c4, return_shunt=20), replace(c,cut=2,opened=("C2",)),
             replace(c,cut=2,opened=("S1",)), replace(c,cut=1,opened=("C2","C3")),
             replace(c,cut=1,opened=("S1","S2"))]
    assert all(sample(fault)[2] for fault in blind)
    print(f"PASS N={n} | {16**n} contact combinations, {len(cases)} interruptions, "
          f"{len(blind)} known blind cases reproduced")


def paths():
    for n in (3,4):
        ids=tuple(range(101,101+n))
        trials=0
        for fitted in permutations(ids):
            c=Chain(fitted,(PLAIN,)*(n-1)+(KEY,))
            for pilot in range(1,n+1):
                assert c.observe(True,ids,pilot)==({n},True,{pilot})
                trials+=1
        print(f"PASS N={n} | {trials} orders × pilot choices")
        adverse(n,ids)
