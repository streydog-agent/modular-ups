# L3.1 offline supervision study

**All three populations remain blocked at 0 W. There is no service release.** This review model covers Rev D §§27–28, 36–37, 42, 45, 50 and 54–56 under the proposed cold-only change. It has no hardware interface. No powered work, restart or physical access is authorized. A06–A08 and A15 remain open.

Run in this directory with Python 3.10 or newer.

```sh
python3 -B test_supervisor.py -v
python3 -B replay.py
```

The ten tests include numerical boundaries, contradictory contacts and restart attempts. The replay checks the electrical [interface summary](../electrical/verification/interfaces.csv) and [population](../electrical/population.csv), then regenerates three reports.

- [Transitions](Transitions.csv) records 87 outcomes. The default model rejects every start, including when presented with ideal proof records. The instrument population remains blocked even in the hypothetical model. The omitted links, starter and normal key and the FX01 straps require separate physical verification.
- [Guards](Guards.csv) lists 23 accepted event boundaries per hypothetical kit. Each record represents independently decoded evidence. [Supervisor](supervisor.py) adds identity, numeric and historical checks. Every unlisted transition trips. The event labels describe simulated observations only.
- [Injections](Injections.csv) withdraws one affirmative proof per row. All 4,454 cases trip, including loss of either stop channel with shared STOP_N still permissive. This checks the declared proof lists for enforcement. It cannot reveal missing requirements or establish independence. See also the [two-lane truth table](../electrical/verification/stop_logic.csv).

## Review sequence

| Boundary | Evidence represented |
|---|---|
| LOCKED and EMPTY | No battery credit for a covered empty station. Independent diagnostic supply assumed. Field black start excluded. An occupied cold record needs a new ordered session. |
| COLD and READY | Compact needs a keyed blank and open K3501. Upgrade needs independent dead proofs on both sides of J406 before K3501 lock feedback, plus continued pod captivity. Assumed effective capacitances are 45 and 145 mF within proposed 32–50 and 120–160 mF windows. Synthetic aggregate leakage is 0.8 mA against 1 mA maximum. These are hypothetical values. |
| PRECHARGE through INV_PRE | Separate reset and arm edges. Bleed proofs cover each can and the four local reservoirs. The 100 ms tail must fit inside 32 s. J405 and limiter feedback precede J401 admission. Supply transfer, signed residual, ordered dispatch and protection remain external proof obligations. |
| PROVE through RUN | Upstream AC stability for at least 1 s within 10 s, pulse expiry at 40 ms once seen, telemetry expiry at 600 ms. A separate local reset and two closure proofs precede simulated RUN. The 49, 50 and 51 V recovery labels all assume unexpected AC returns. The latch rejects it regardless of DC voltage. No inverter behavior or contact timing was measured. |
| TRIPPED through LOCKED | First fault survives inspection, isolation, discharge and a fresh session until deliberate reset. Both current records require at most 10 mA including error for at least 200 ms. Contact feedback has its own 100 ms interval after decay. Separate bleed allowance is 60 s. Local voltage must be below 0.5 V with independent segment and no-rebound evidence. Battery posts remain hazardous. |

The model evaluates discrete records. It assumes continuous monitoring between records, validated sensors, explicit fault clearance and separately qualified contact timing. Its session history is volatile. Review [CAN v4](../electrical/can_v4.csv), [dispatch](../dispatch/README.md) and [electrical holds](../electrical/README.md) alongside it. Analog behavior, unpowered isolation, timing margins, alternate returns, fault energy, calibration and physical key custody still need independent evidence.
