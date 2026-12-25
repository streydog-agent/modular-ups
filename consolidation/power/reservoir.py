"""Board coordinates for the In2/B center-fed capacitor pair (mm)."""
# Broadside trunk and a neck feeding two mirrored arms around D504's
# 3.5 mm NPTH at (11.5,41.01). Preserve the 5 mm lead pitch on both cans.
def paired_star():
    return [(5.5,39.1),(7,39.1),(7,28.25),(22.5,28.25),(22.5,37.5),
            (9,37.5),(9,43.5),(22.5,43.5),(22.5,52.75),(7,52.75),
            (7,41.9),(.8,41.9)]

def supply():
    return [(.8,20.5),(7.9,20.5),(7.9,18.4),(35.8,18.4),(35.8,22.35),
            (22.5,22.35),(22.5,27.5),(5.5,27.5),*paired_star()]

def return_path():
    return [(.8,16.8),(5.5,16.8),*paired_star()]

def quiet_plane():
    # No parallel path through the PGND barrels at 35.5 and 50.5 mm.
    return [(7,.65),(61,.65),(61,7),(67.35,7),(67.35,38),
            (23.5,38),(23.5,28),(.65,28),(.65,7),(7,7)]

def stitches():
    return [(x,y) for y in (17.5,19.05) for x in (1.4,2.55,3.7,4.85)]
