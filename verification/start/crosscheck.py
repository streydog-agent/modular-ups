"""Optional independent transfer calculation. Requires SciPy. Offline only."""
import csv
from math import expm1, sqrt
from pathlib import Path

from scipy.integrate import solve_ivp
from scipy.optimize import brentq

# Independent of model.py. Read the electrical assumptions from each row,
# then use a scalar root for path current and adaptive integration for charge.
HERE = Path(__file__).resolve().parent


def simulate(row):
    power = row['source_W'] / row['efficiency']
    c_in = row['Cin_uF'] * 1e-6
    c_bus = row['bank_mF'] * 1e-3
    gap = row['BBM_us'] * 1e-6
    lag = row['lag_us'] * 1e-6
    tau = row['tau_us'] * 1e-6
    rise = 5e-6
    esr = .020  # ohms at each capacitor bank

    def initial_drop(v):
        return v + row['path_ohm'] * power / v + .020 * .075 - row['post_V']

    def terminals(t, state, bypass):
        primary, bus = state
        boost = -(85 / 48.5) * expm1(-max(t - gap - lag, 0) / tau)
        path = .060 + (0 if bypass else row['R_run_ohm'])

        def volts(current):
            v = primary + esr * current
            pin = .5 * (v + sqrt(v*v - 4*esr*power))
            return pin, bus + esr * (boost - current)

        def residual(current):
            pin, head = volts(current)
            return current * path - (head - pin)

        limit = row['limit_A'] * max(0, min((t - gap) / rise, 1))
        if residual(limit) <= 0:
            current = limit
        elif residual(0) >= 0:
            current = 0.
        else:
            current = brentq(residual, 0, limit)
        return *volts(current), current, boost

    def derivative(t, state, bypass):
        pin, _, current, boost = terminals(t, state, bypass)
        return [(current - power / pin) / c_in, (boost - current) / c_bus]

    def close_bypass(t, state, bypass):
        pin, head, _, _ = terminals(t, state, bypass)
        return head - pin - row['bypass_at_V']

    close_bypass.terminal = True
    start = 0.
    initial = [brentq(initial_drop, 8, row['post_V']), row['bus_start_V']]
    minimum_pin = minimum_bus = float('inf')
    # Restart at discontinuities and solve the bypass time as an event.
    for stop, bypass, event in [(gap, False, None), (gap+rise, False, None),
                                (.020, False, close_bypass), (.020, True, None)]:
        sol = solve_ivp(derivative, (start, stop), initial, method='DOP853',
                        args=(bypass,), rtol=1e-11, atol=1e-12, max_step=10e-6,
                        events=event)
        if not sol.success or (event and sol.status != 1):
            raise RuntimeError('Check integration and bypass threshold')
        start = sol.t[-1]
        initial = sol.y[:, -1]
        for t, state in zip(sol.t, sol.y.T):
            pin, head, _, _ = terminals(t, state, bypass)
            minimum_pin = min(minimum_pin, pin)
            minimum_bus = min(minimum_bus, head)
    return minimum_pin, minimum_bus


def main():
    with (HERE / 'Sensitivity.csv').open(newline='') as f:
        trials = {r['trial']: r for r in csv.DictReader(f)}
    for name in ('720u min', '720u max plus 20u', 'late at high R'):
        raw = trials[name]
        inputs = {k: float(raw[k]) for k in (
            'source_W', 'efficiency', 'Cin_uF', 'bank_mF', 'BBM_us', 'lag_us', 'tau_us',
            'path_ohm', 'post_V', 'R_run_ohm', 'limit_A', 'bypass_at_V', 'bus_start_V')}
        pin, bus = simulate(inputs)
        print(f'{name}: minimum input {pin:.6f} V, minimum bus {bus:.6f} V')
        if name == 'late at high R':
            # Primary test stops on violation. Here we follow the unprotected
            # trajectory solely to confirm the crossing is numerically robust.
            if not bus < 46 or not float(raw['min_bus_V']) < 46:
                raise ValueError('Expected the slow-response case to cross 46 V')
        elif max(abs(pin-float(raw['min_input_V'])), abs(bus-float(raw['min_bus_V']))) > .001:
            raise ValueError('Disagreement exceeds 1 mV')
    print('Independent integration complete. Same electrical assumptions. HOLD.')


if __name__ == '__main__':
    main()
