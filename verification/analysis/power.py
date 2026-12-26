"""Diode conduction estimate for the thermal balance."""
DT = .1728


def dead_loss(x):
    """Body diode conducts during the first and last part of delivery.
    The trailing interval in DCM approaches zero. This is a timing probe.
    """
    b = x.off*x.T
    t = min(DT, b/2)
    # Area of both equal-duration edges on a linear decreasing pulse
    return 1.1*(x.lo+x.hi)*t/x.T
