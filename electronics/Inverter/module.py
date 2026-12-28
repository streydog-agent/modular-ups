from outlet import appliance, ac_voltage, currents, burden, enable, bond
from dock import dock, matched
from safety import rails, cooling, run_channels, permission
from meter import endpoint, metering
from front import terminals_and_bank, bias, wire_ends


def build():
    terminals_and_bank()
    bias()
    endpoint()
    metering()
    rails()
    cooling()
    run_channels()
    permission()
    dock()
    matched()
    appliance()
    ac_voltage()
    currents()
    burden()
    enable()
    bond()
    wire_ends()
