# Excluded and superseded drawings

[Back to the schematic library](../README.md)

- [Pod](Pod-Schematic.pdf) has zero compact population in the [assembly register](../../interfaces/Assemblies.csv). Its [native project](../../interfaces/Pod/Pod.kicad_pro) remains an expansion and regression input.
- Earlier standalone BusBias, Auxiliary, FanBias and Cutoff exports were retired. The historical circuits still occur in HeadBias, Disconnect and Cooling. Their complete plots are preserved with those parents in the [head](../HeadInterfaces-Schematic.pdf#page=4) and [station](../StationInterfaces-Schematic.pdf#page=7) reference volumes. Use the [migration record](../../../verification/shared/Migration.csv) and the current shared schematics for supply and return assignments.
- The fuse drawing is still required. It is now [Disconnect sheet 2, station reference page 6](../StationInterfaces-Schematic.pdf#page=6). The two external cartridges are panel hardware.
- Individual plots replaced by complete books can be recovered with Git history. Earlier design investigations are [archived as tags](../../../docs/workflow.md#active-branches-and-archived-designs). Do not reuse an old drawing as the current pin map.
