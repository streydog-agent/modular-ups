"""Offline safety oracle for the proposed handoff. No field I/O or AC permit."""
from itertools import permutations, product
from loads import PHASES, RAILS

# Advance only on a new, independently confirmed event. Entries are the
# states immediately *after* the transition and the proofs for the transition.
ORDER = (
    ('key', 'manual_edge first_position polarity pack_profile post_budget cold_dead bus_open'),
    ('charge', 'held raw_window current_limit reverse_block bus_open input_residual'),
    ('aux', 'held raw_window current_limit bus_open primary_enabled rail_windows'),
    ('clock', 'held ports_safe roster clock_phase proof_A proof_B'),
    ('fan', 'held fan_alone airflow'),
    ('precharge', 'held airflow branch_profile precharge_current residual convergence'),
    ('boost', 'held airflow bypass_proof arms fresh_request duty_limits'),
    ('stable', 'held stable_100ms bus_48p2_to_48p4 budget'),
    ('break', 'held zero_current pos_off neg_off bus_open'),
    ('bus', 'held pos_off neg_off dead_time path_slew'),
    ('prove', 'held pos_off neg_off bus_loaded path_window current_proof'),
    ('ready', 'mechanical_open cold_discharged bus_loaded recovery'),
)
NAMES = tuple(entry for entry, _ in ORDER)
OFF = (-1, False)
TRIP = (-1, True)


def needs(stage):
    i = NAMES.index(stage)
    base = set(ORDER[i][1].split())
    if i >= NAMES.index('aux'):
        base.update(('rail_windows', 'p2_ok', 'primary_enabled'))
    if i >= NAMES.index('clock'):
        base.update(('clock_phase', 'proof_A', 'proof_B', 'roster', 'p40_registered'))
    if NAMES.index('clock') <= i < NAMES.index('boost'):
        base.add('both_legs_off')
    if stage == 'boost':
        # This is an external prerequisite. No timed permission or first
        # pulse can be derived from a dry clock or from future waveforms.
        base.add('first_cycle_guard')
    if i >= NAMES.index('boost'):
        base.update(('airflow', 'duty_limits', 'arms'))
    if i >= NAMES.index('stable'):
        base.update(('sync_at_pin', 'fresh_epoch', 'leg1_observed', 'leg2_observed'))
    if i >= NAMES.index('break'):
        base.add('lock_cold')
        # X91100 loses bias on release. Its output can never certify K9671.
        if stage == 'ready':
            base.update(('x9672_fresh', 'zero_current', 'key_released'))
        else:
            base.update(('pos_off', 'neg_off', 'x91100_live'))
    if stage != 'ready':
        base.add('before_timeout')
    if i < NAMES.index('break'):
        base.add('bus_open')
    return base


def advance(state, event, supplied):
    position, latched = state
    if latched or position == len(NAMES)-1 or event != NAMES[position+1]:
        return TRIP
    return (position+1, False) if needs(event) <= supplied else TRIP


def walk(events, remove=None, when=None):
    state = OFF
    commands = []
    for event in events:
        proofs = needs(event)
        if event == when:
            proofs.discard(remove)
        state = advance(state, event, proofs)
        if event == when:
            assert state == TRIP
        if state == TRIP:
            # Restored proofs/new start may not exit a failed session.
            assert advance(state, 'key', needs('key')) == TRIP
            return event
        i = state[0]
        cold = i < NAMES.index('break')
        bus = i >= NAMES.index('bus')
        assert not (cold and bus)
        commands.append((cold, bus))
    assert commands.count((False, False)) == 1
    return 'ready'


def cases():
    assert walk(NAMES) == 'ready'
    for stage in NAMES:
        for proof in sorted(needs(stage)):
            stopped = walk(NAMES, proof, stage)
            assert stopped == stage
            yield dict(state=stage, challenge='missing ' + proof, stopped_at=stopped)
    for stage,absent in (('boost',{'first_cycle_guard'}),
                         ('stable',{'leg1_observed','leg2_observed'}),
                         ('break',{'leg1_observed'}),('bus',{'leg2_observed'}),
                         ('prove',{'sync_at_pin'}),('ready',{'fresh_epoch'})):
        supplied = (needs(stage)-absent) | {'coherent_feedback', 'last_epoch', 'request_sent'}
        assert advance((NAMES.index(stage)-1,False),stage,supplied)==TRIP
        yield dict(state=stage,challenge='forged return without '+' and '.join(sorted(absent)),
                   stopped_at=stage)
    # Neither default level on an unpowered COLD_OPEN replaces fresh
    # proof from the separately supplied monitor. Reject a second press.
    ready = (NAMES.index('prove'), False)
    for level in (0, 1):
        stale = (needs('ready') - {'x9672_fresh'}) | {f'cold_open_{level}', 'pos_off', 'neg_off'}
        assert advance(ready, 'ready', stale) == TRIP
        yield dict(state='ready', challenge=f'unpowered COLD_OPEN={level}', stopped_at='ready')
    for where in ('bus', 'prove', 'ready'):
        assert advance((NAMES.index(where), False), 'key', needs('key')) == TRIP
        yield dict(state=where, challenge='re-press', stopped_at='key')
    for i in range(len(NAMES)-1):
        stopped = walk(NAMES[:i]+NAMES[i+1:])
        assert stopped == NAMES[i+1]
        yield dict(state=NAMES[i], challenge='out of order', stopped_at=stopped)


def positions():
    # Mask is indexed by physical bay. The short mating pair can attach at
    # exactly one position. Identity follows the cold roster after any swap.
    for bays in permutations('ABC'):
        for presence in product((0, 1), repeat=3):
            for link in (0, 1, 2, 3):
                proofs = needs('key')
                if link != 1:
                    proofs.remove('first_position')
                if not presence[0]:
                    proofs.remove('pack_profile')
                source = bays[link-1] if advance(OFF, 'key', proofs) != TRIP else '-'
                assert (source != '-') == (presence[0] and link == 1)
                yield dict(order=''.join(bays), packs=''.join(map(str, presence)), plug=link,
                           hypothetical_starter=source)


def clock(rails_mV=10., missing=False, drift=0, high_ticks=400):
    # Three asynchronous positions retain the same 10 ns offsets. Sweep
    # reference edges across the break and both changeover ramps. A missing
    # pulse, 6 ticks of displacement or an out-of-window rail rejects proof.
    volts = all(rails_mV < min(room) for room in RAILS.values())
    for station in PHASES:
        for offset in station:
            last = None
            for k in range(-82, 2002):
                if missing and k == 5:
                    continue
                t = k*1000 + offset + (drift if k == 5 else 0)
                if last is not None and not 995 <= t-last <= 1005:
                    return False
                last = t
    return volts and 380<=high_ticks<=420
