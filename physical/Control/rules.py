"""Assert the actual KiCad 9.0.2 settings, including normally ignored DRC checks."""
from __future__ import annotations

import json
from tempfile import TemporaryDirectory
from pathlib import Path
import pcbnew as k

# Retain the KiCad error/warning split and promote its 5 ignores to warnings.
# All severities are blockers to a completed layout.
ERRORS = """
annular_width clearance copper_edge_clearance courtyards_overlap creepage
diff_pair_gap_out_of_range diff_pair_uncoupled_length_too_long drill_out_of_range
footprint hole_clearance invalid_outline item_on_disabled_layer items_not_allowed
length_out_of_range malformed_courtyard microvia_drill_out_of_range shorting_items
skew_out_of_range solder_mask_bridge starved_thermal text_on_edge_cuts
through_hole_pad_without_hole too_many_vias track_angle track_segment_length
track_width tracks_crossing unconnected_items unresolved_variable zones_intersect
"""
WARNINGS = """
connection_width copper_sliver duplicate_footprints extra_footprint
footprint_filters_mismatch footprint_symbol_mismatch footprint_type_mismatch
hole_to_hole holes_co_located isolated_copper lib_footprint_issues
lib_footprint_mismatch mirrored_text_on_front_layer missing_courtyard
missing_footprint net_conflict nonmirrored_text_on_back_layer npth_inside_courtyard
padstack pth_inside_courtyard silk_edge_clearance silk_over_copper silk_overlap
text_height text_thickness track_dangling via_dangling
"""
SEVERITY = dict(sorted([(rule,'error') for rule in ERRORS.split()] +
                       [(rule,'warning') for rule in WARNINGS.split()]))
assert len(SEVERITY)==57

# All dimensional values in millimetres.
LIMITS = {
    'min_clearance':                 (.15, 'm_MinClearance'),
    'min_connection':                (.15, 'm_MinConn'),
    'min_track_width':               (.15, 'm_TrackMinWidth'),
    'min_hole_clearance':            (.20, 'm_HoleClearance'),
    'min_hole_to_hole':              (.25, 'm_HoleToHoleMin'),
    'min_via_annular_width':        (.125, 'm_ViasMinAnnularWidth'),
    'min_via_diameter':              (.50, 'm_ViasMinSize'),
    'min_through_hole_diameter':     (.25, 'm_MinThroughDrill'),
    'min_copper_edge_clearance':     (.50, 'm_CopperEdgeClearance'),
    'min_silk_clearance':            (.15, 'm_SilkClearance'),
    'min_text_height':              (1.00, 'm_MinSilkTextHeight'),
    'min_text_thickness':            (.15, 'm_MinSilkTextThickness'),
    'solder_mask_to_copper_clearance':(.09, 'm_SolderMaskToCopperClearance'),
}
DIMENSIONS = {key:v[0] for key,v in LIMITS.items()}


def persisted(path):
    setup=json.loads(path.read_text())
    rules=setup['board']['design_settings']
    assert rules['drc_exclusions']==[]
    assert rules['rule_severities']==SEVERITY,(path,rules.get('rule_severities'))
    assert DIMENSIONS.items()<=rules['rules'].items(),(path,rules['rules'])
    assert not path.with_suffix('.kicad_dru').exists()
    classes=setup['net_settings']['classes']
    assert len(classes)==1 and classes[0]['name']=='Default'
    assert classes[0]['clearance']==DIMENSIONS['min_clearance']
    return setup


def effective(board):
    settings=board.GetDesignSettings()
    for key,(mm,attr) in LIMITS.items():
        assert getattr(settings,attr)==k.FromMM(mm),(key,mm,getattr(settings,attr))
    assert settings.m_SolderMaskExpansion==k.FromMM(.025)
    assert settings.m_SolderMaskMinWidth==k.FromMM(.10)
    assert settings.m_TentViasFront and settings.m_TentViasBack
    assert board.GetCopperLayerCount()==6
    assert settings.m_HasStackup and settings.GetBoardThickness()==k.FromMM(1.6)


def roundtrip(path):
    """Save KiCad's in-memory project settings to a disposable sibling project.

    On normal writes SaveBoard(..., True) protects an existing project. Use
    False only for this independent probe of KiCad's effective project state.
    """
    expected=persisted(path.with_suffix('.kicad_pro'))
    board=k.LoadBoard(str(path.resolve()))
    effective(board)
    with TemporaryDirectory() as tmp:
        probe=Path(tmp)/'Readback.kicad_pcb'
        assert k.SaveBoard(str(probe),board,False)
        persisted(probe.with_suffix('.kicad_pro'))
    assert persisted(path.with_suffix('.kicad_pro'))==expected
