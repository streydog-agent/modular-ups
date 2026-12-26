"""C502 component data. All frequencies except 100 kHz here are sensitivity assumptions."""
MPN = "APL90A821LH080"
CAP_UF = 820.
RATED_V = 80.
ESR_MOHM = 7.5           # maximum at 100 kHz and +20 C
RIPPLE_A = {85:19.4, 105:15.9, 125:11.2}  # natural convection, 100 kHz
# Initial tolerance and the separate +/-15% sensitivity from the endurance test.
AGED_MIN_UF = CAP_UF * .8 * .85
AGED_MAX_UF = CAP_UF * 1.2 * 1.15

def ripple_probe(khz, deg_c):
    # KEMET's 10 kHz factor used below 100 kHz without interpolating credit.
    # No manufacturer qualification above 100 kHz inferred for harmonics.
    if not 67.5 <= khz <= 110:
        raise ValueError("Outside the clock study")
    return RIPPLE_A[deg_c] * (.95 if khz < 100 else 1)
