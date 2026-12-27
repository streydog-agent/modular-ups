"""Required overdrive vs static tolerance, finite C and nuisance margins."""
from itertools import product
from records import row


def thresholds():
    gain=1.+150000.*.999/(10000.*1.001)
    for stud,spread,center,trial in [
            (6650.,.0554,48.79125,'first_pair'),
            (5760.,.0554,48.76900,'changed_only'),
            (5760.,.0400,48.77000,'calibrated'),
            (5760.,.0300,48.77000,'tighter')]:
        for charge,amps in product((32.5,39.,58.752),(1.,7.3,21.9,25.5)):
            top=1845000.+stud
            ideal=(1.+top/100000.)*2.5
            # Includes top/bottom mismatch for the worst gain, without
            # credit for a cancellation with the calibrated threshold.
            scale=(1.+top*1.0002/(100000.*.9998))/gain
            over=.020*scale
            latest=center+spread+over
            early=center-spread
            high=48.6061+.1+.020
            gap=48.8715-latest
            remain=gap*charge*1.e3/amps
            yield row(trial=trial,stud_ohm=stud,nominal_V=ideal,center_V=center,
                      static_tolerance_mV=1e3*spread,min_pickup_V=early,
                      max_static_V=center+spread,C_mF=charge,rise_A=amps,
                      required_input_mV=20.,overdrive_bank_mV=over*1e3,
                      to_overdrive_us=over*charge*1.e3/amps,qualified_V=latest,
                      dwell_room_mV=(early-48.4-.12)*1e3,normal_room_mV=(early-high)*1e3,
                      to_brake_mV=gap*1e3,to_brake_us=remain,after_35us_mV=(gap-amps*.035/charge)*1e3,
                      screen='scalar_only' if early>=48.730-1e-9 and latest<=48.835 and
                      remain>=35. else 'refuse')


def reports():
    return {'Overdrive.csv':list(thresholds())}
