"""Assemble the single candidate, in plot order, from the six circuit modules."""
from processors import processors, mcu, fpga
from bias import bias
from measure import measure
from links import links
from interlocks import interlocks
from field import field


def build():
    for fn in (processors, bias, measure, links, interlocks, field):
        fn()
