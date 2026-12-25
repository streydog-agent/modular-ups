"""Boundary checks independent of the single-proof removal enumeration."""
from dataclasses import replace
import unittest
from replay import crosscheck, KITS, NORMAL, RECOVER, nominal, snapshot
from supervisor import advance, Basis, Evidence, Kit, State


class Supervision(unittest.TestCase):
    def setUp(self):
        self.steps = {k: {e: (s, x) for s, e, x, _ in nominal(k, NORMAL + " STOP DECAY DEAD")}
                      for k in KITS}

    def check(self, event, *, ok=False, kits=KITS, remove=None, add=None, **updates):
        for k in kits:
            with self.subTest(event=event, kit=k, updates=updates, remove=remove):
                s, x = self.steps[k][event]
                proofs = set(x.proofs)
                if remove:
                    proofs.discard(remove)
                if add:
                    proofs.add(add)
                dest, why = advance(s, event, replace(x, proofs=frozenset(proofs), **updates))
                self.assertEqual(not why, ok)
                self.assertEqual(dest.phase == "TRIPPED", not ok)

    def test_population_and_fixture(self):
        crosscheck()
        for k in Kit:
            for basis in Basis:
                if basis == Basis.HYPOTHESIS and k != Kit.FIXTURE:
                    continue
                s = State(k, basis)
                self.assertEqual(advance(s, "COLD_PROOF", snapshot(s, "COLD_PROOF"))[0].phase,
                                 "TRIPPED")
        for event in ("RESET", "SAMPLE"):
            self.check(event, remove="FX_clear")

    def test_windows(self):
        for k, lo, hi in ((Kit.COMPACT, 32, 50), (Kit.UPGRADE, 120, 160)):
            for cap in (lo, hi):
                self.check("RESET", ok=True, kits=[k], cap_mf=cap, leakage_ma=1)
            for cap in (lo - 0.01, hi + 0.01, float("nan"), None):
                self.check("RESET", kits=[k], cap_mf=cap)
        self.check("ARM", leakage_ma=1.01)
        self.check("ARM", leakage_ma=-0.1)

    def test_bank_and_locks(self):
        for event in ("COLD_PROOF", "ARM", "SAMPLE", "DEAD"):
            for combination in ((True, True), (False, False), (None, None)):
                self.check(event, blank=combination[0], pod=combination[1])
            self.check(event, code="unknown")
        for proof in ("J406_head_dead", "J406_pod_dead", "pod_no_rebound", "can_20_dead"):
            self.check("COLD_PROOF", kits=[Kit.UPGRADE], remove=proof)
            self.check("DEAD", kits=[Kit.UPGRADE], remove=proof)
        self.check("SAMPLE", kits=[Kit.UPGRADE], remove="K3501_locked")
        self.check("SAMPLE", kits=[Kit.COMPACT], remove="blank_key")
        self.check("ARM", add="NC_bleeds_closed")

    def test_tail_and_early_ac(self):
        self.check("TAIL", hold_ms=100, elapsed_ms=32000, ok=True)
        self.check("TAIL", hold_ms=99)
        self.check("TAIL", elapsed_ms=32001)
        self.check("DC_CHECK", remove="monitor_ready")
        self.check("RESET", remove="J401_off")
        self.check("DC_READY", upstream_ac=True)
        self.check("ARM", remove="LV_FAST_bleed_open")
        self.check("TAIL", remove="bleed_6_open")

    def test_contacts_and_monitor(self):
        self.check("LOCAL_RESET", remove="local_edge")
        self.check("LOCAL_RESET", add="AC2_closed")
        self.check("CLOSED", remove="time_qualified")
        self.check("SAMPLE", remove="AC1_closed")
        self.check("SAMPLE", pulse_age_ms=39, status_age_ms=599, ok=True)
        self.check("SAMPLE", pulse_age_ms=40)
        self.check("SAMPLE", status_age_ms=600)
        self.check("SAMPLE", remove="telemetry_model")
        self.check("SAMPLE", remove="setting_echo")

    def test_first_waveform_latches_watchdog(self):
        self.check("WAIT", remove="waveform_in_window", upstream_ac=False, ok=True)
        self.check("WAIT", remove="waveform_in_window", upstream_ac=False, elapsed_ms=10000)
        self.check("WAIT", pulse_age_ms=40)
        self.check("AC_STABLE", elapsed_ms=10000, stable_ms=1000, ok=True)
        self.check("AC_STABLE", elapsed_ms=10001)
        self.check("AC_STABLE", stable_ms=999)
        s, x = self.steps[Kit.UPGRADE]["AC_STABLE"]  # first pulse in WAIT
        self.assertTrue(s.seen_edge)
        self.assertTrue(advance(s, "WAIT", replace(snapshot(s, "WAIT"),
                            upstream_ac=False, elapsed_ms=1500))[1])
        self.check("AC_STABLE", elapsed_ms=1100, stable_ms=1000)

    def test_dual_stop_and_brownout(self):
        for fault in ("stop_A", "stop_B", "bias_A", "bias_B", "P4", "AUX12_all",
                      "starter_inhibited", "hard_A", "hard_B", "thermal_all", "dock_locked"):
            self.check("SAMPLE", remove=fault)   # shared STOP_N still permissive

    def test_isolation_and_discharge(self):
        for event in ("DECAY", "DEAD"):
            self.check(event, current_ma=10, hold_ms=200, ok=True)
            self.check(event, current_ma=10.01)
            self.check(event, hold_ms=199)
            self.check(event, current_ma=float("inf"))
        self.check("DEAD", elapsed_ms=60000, local_v=0.499, contact_ms=100, ok=True)
        self.check("DEAD", elapsed_ms=60001)
        self.check("DEAD", contact_ms=101)
        self.check("DEAD", local_v=0.5)
        for proof in ("K_SEN_all_open", "K_START_neg_open", "no_rebound", "case_test",
                      "both_sides_all_opens", "independent_test", "no_backfeed"):
            self.check("DEAD", remove=proof)

    def test_cold_reset_session_first_cause(self):
        for k in KITS:
            s, x = self.steps[k]["SAMPLE"]
            s, cause = advance(s, "SAMPLE", replace(x, upstream_ac=False))
            self.assertTrue(cause)
            for event in "RESET ARM SAMPLE LOCAL_RESET".split():
                s, why = advance(s, event, snapshot(s, event))
                self.assertTrue(why)
                self.assertEqual(s.first_fault, cause)
            for event in RECOVER.split():
                x = snapshot(s, event)
                if event == "COLD_PROOF":
                    self.assertTrue(advance(s, event, replace(x, session=1))[1])
                s, why = advance(s, event, x)
                self.assertFalse(why)
                self.assertEqual(s.first_fault, "" if event == "RESET" else cause)
            self.assertEqual((s.phase, s.attempt, s.session), ("READY", 1, 2))
            s, why = advance(s, "ARM", snapshot(s, "ARM"))
            self.assertEqual((s.phase, s.attempt), ("PRECHARGE", 2))

    def test_default_denial(self):
        for steps in self.steps.values():
            for event, (s, x) in steps.items():
                self.assertTrue(advance(s, event, Evidence())[1])
                for invalid in ("EXCHANGE", "UNLOCK", "STARTER", "REORDER", "REMOVE"):
                    self.assertTrue(advance(s, invalid, x)[1])


if __name__ == "__main__":
    unittest.main()
