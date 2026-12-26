"""Electrical geometry of the single rear C502 on Power, in mm.

Keep the capacitor's force and return paths on adjacent layers. The common
corridor runs left of D504's insulated NPTH, expanding as the vias fan out.
"""
def supply():
    return [(.8,20.5),(7.9,20.5),(7.9,18.4),(35.8,18.4),(35.8,22.35),
            (22.5,22.35),(22.5,27.5),(9,27.5),(9,48.5),(.8,48.5)]

def return_path():
    return [(.8,16.8),(7.75,16.8),(7.75,27.5),(9,27.5),(9,38.5),(.8,38.5)]

def quiet_plane():
    # Avoid a second return path through C502.2 on In1.
    return [(7,.65),(61,.65),(61,7),(67.35,7),(67.35,38),
            (23.5,38),(23.5,28),(.65,28),(.65,7),(7,7)]

def stitches():
    return [(x,y) for y in (17.5,19.05) for x in (1.4,2.55,3.7,4.85)]
