"""Explicit routes for Control's local analog, timing and power circuits."""
import bias
import pickups
import timing
import processor
import ancillary


def all_routes(b):
    bias.populate(b)
    bias.protected_outputs(b)
    pickups.shunts(b)
    timing.links(b)
    timing.can(b)
    processor.cpu(b)
    processor.voltage(b)
    processor.fpga(b)
    ancillary.supervisors(b)
    ancillary.logic(b)
    pickups.limits(b)
    pickups.measured(b)
    pickups.filters(b)
    timing.turnaround(b)
    timing.spi(b)
    ancillary.handoff(b)
    ancillary.test_group(b)
