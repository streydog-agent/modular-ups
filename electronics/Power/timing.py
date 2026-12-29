"""Inputs and sensitivities of the relay station. No C1 timer is populated.
The former fixed-slope circuit is preserved in the b539b03 revision of this file.
"""
from math import log


def charge(v0, vs, ohms, cap_f, target, load):
    """Illustrative linear RC charge to a voltage difference target, constant sink.
    A clamp or load with steady drop exceeding target can never meet the condition.
    """
    assert min(ohms, cap_f, target)>0 and load>=0 and vs>v0
    floor = ohms * load
    if target <= floor:
        return None
    return max(0.,ohms*cap_f*log((vs-v0-floor)/(target-floor)))
