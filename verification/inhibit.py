"""Independent Rev D requirement check. No board, firmware or simulator I/O.

Boundary conditions are supplied abstractly at the outputs of the watchdog,
proof timers and state machines. A high means an affirmative, valid proof.
No logic, failure coverage or timing is inferred from a schematic symbol.
"""
import csv
from itertools import product
from pathlib import Path

COMMON = ('RUN_A_OK RUN_B_OK CMD_OK ARMED POWER_OK STREAM_OK FRESH_P FRESH_N '
          'TEMP_OK_P TEMP_OK_N PORT_LOCKED PROFILE_OK WD_OK PATH_VALID '
          'DOCK_LOCAL_OK TAP_OK TAP_WINDOW FAULT_N').split()
FRONT = 'Q_ISO_OK FRONT_REQ OUT_VALID STATE_OK'.split()
DRIVE = 'FRONT_OK PRE_OK MAIN_FB RUN_WIN BIAS_OK PWM_REQ FX_CLEAR FAST_CLEAR'.split()
ALL = COMMON+FRONT+DRIVE


def requirements(proofs):
    """Conservative intended steady state. FRONT_OK must follow entry.

    STATE_OK means the correct start or run window currently holds. FX_CLEAR
    and FAST_CLEAR mean physical lockout released and fast trip absent.
    Feedback proves the commanded contact state for this step.
    """
    run = all(proofs[k] for k in ('RUN_A_OK','RUN_B_OK','CMD_OK','ARMED'))
    contact = all(proofs[k] for k in ('STREAM_OK','FRESH_P','FRESH_N','TEMP_OK_P','TEMP_OK_N'))
    permit = run and contact and all(proofs[k] for k in COMMON)
    front = permit and all(proofs[k] for k in FRONT)
    hard = front and all(proofs[k] for k in ('Q_ISO_OK','FRONT_OK','PRE_OK',
                                              'MAIN_FB','OUT_VALID','RUN_WIN'))
    pwm = hard and all(proofs[k] for k in ('PWM_REQ','BIAS_OK','FX_CLEAR','FAST_CLEAR'))
    # JP601 / JP602 absent in both study populations. R405 / R607 pull down.
    # R8926 / R8925 on the instrument fixture add a hard connection to PGND.
    # Treat an open path to a pulled-low load as ideal. Verify actual leakage.
    jp601 = jp602 = False
    return dict(RUN_OK=run, PROOF_OK=contact, PERMIT=permit,
                FRONT_DRV=front, HARD_OK=hard, PWM_DRV=pwm,
                EN_FRONT=front and jp601, EN_PWM=pwm and jp602)


def run():
    rows = []
    def check(label, absent, want, reason):
        facts = {k:k not in absent for k in ALL}
        assert set(absent)<=set(ALL)
        result = requirements(facts)
        assert (result['FRONT_DRV'], result['PWM_DRV'])==want, label
        assert not (result['EN_FRONT'] or result['EN_PWM']), label
        rows.append(dict(condition=label,**result,basis=reason))
    check('Reset or unpowered',ALL,(False,False),'No affirmative proof')
    check('SAFE_OFF / no local arm',['ARMED','FRESH_P','FRESH_N','FRONT_OK',
                                     'PRE_OK','MAIN_FB','PWM_REQ','FRONT_REQ','Q_ISO_OK',
                                     'PORT_LOCKED','PROFILE_OK','PATH_VALID','OUT_VALID'],
          (False,False),'Containment HEALTH may remain valid separately')
    check('Fixture with optimistic simulated proofs',['Q_ISO_OK','FX_CLEAR'],
          (False,False),'R608 low and R8924 asserted. Hardware kill also required')
    check('Hypothetical full stage / entering precharge',
          ['FRONT_OK','PRE_OK','MAIN_FB','PWM_REQ'],
          (True,False),'Initial front request independent of own status')
    check('Hypothetical all guards valid',[],(True,True),
          'Internal requests only. Both DNP links stay open')
    for signal in ALL:
        check('Withdraw '+signal,[signal],(signal in DRIVE, False),
              'Immediate Boolean dependency only. Check subsequent latch separately')
    # In fixture mode sweep the unaffected upstream groups optimistically, even
    # allowing valid outputs from the two keyed substitutes. Hard cutoff and
    # Q_ISO_OK still deny drive and front entry for every vector.
    count = 0
    for bits in product([False,True],repeat=len(COMMON)):
        facts = dict.fromkeys(ALL,True)
        facts.update(zip(COMMON,bits))
        facts['Q_ISO_OK'] = facts['FX_CLEAR'] = False
        result = requirements(facts)
        assert not (result['EN_FRONT'] or result['EN_PWM'])
        count += 1
        assert not (result['FRONT_DRV'] or result['PWM_DRV'])
        # Even a false-high isolation signal cannot drive the locked outputs.
        facts['Q_ISO_OK'] = True
        result = requirements(facts)
        assert not (result['EN_FRONT'] or result['EN_PWM'] or result['PWM_DRV'])
    check('False-high Q_ISO_OK in fixture',['FX_CLEAR'],
          (True,False),'JP601 open and R8926 fitted keep output low despite internal request')
    with Path(__file__).with_name('inhibit_vectors.csv').open('w',encoding='utf-8',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(f'{count:,} common-input combinations checked at each Q_ISO_OK level with FX_CLEAR low. {len(rows)} examples exported.')


if __name__=='__main__':
    run()
