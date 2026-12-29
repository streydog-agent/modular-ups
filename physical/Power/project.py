"""Project-specific rules and fabrication stack. No historical board is read."""
import json
from board import HERE, SCH


def create_project(folder, *, artwork=False):
    project = json.loads((SCH/'Power.kicad_pro').read_text())
    design = project['board']['design_settings']
    assert not design['drc_exclusions']
    design['rules'].update(min_clearance=.20, min_track_width=.20, min_connection=.15,
                           solder_mask_to_copper_clearance=.09,
                           min_copper_edge_clearance=.50, min_hole_clearance=.30,
                           min_hole_to_hole=.25, min_through_hole_diameter=.30,
                           min_via_annular_width=.15, min_via_diameter=.60,
                           min_silk_clearance=.15, min_text_height=1.,
                           min_text_thickness=.15)
    design['defaults'].update(silk_line_width=.15, silk_text_size_h=1.,
                              silk_text_size_v=1., silk_text_thickness=.16)
    design['track_widths'] = [0, .20, .25, .30, .40, .60, 1., 1.5, 2., 3., 4.]
    design['via_dimensions'] = [{'diameter': a, 'drill': b}
                                 for a,b in [(0,0),(.65,.30),(.75,.35),(.8,.4)]]
    project['net_settings']['classes'][0].update(track_width=.2, clearance=.2,
                                                   via_diameter=.65, via_drill=.3)
    folder.mkdir(exist_ok=True, parents=True)
    (folder/'Power.kicad_pro').write_text(json.dumps(project, indent=2)+'\n')
    if not artwork:
        table = (SCH/'fp-lib-table').read_text().replace('${KIPRJMOD}', str(SCH))
        (folder/'fp-lib-table').write_text(table)
