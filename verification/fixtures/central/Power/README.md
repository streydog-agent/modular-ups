# Historical Power table inputs

These byte-for-byte inputs are from [69f3b0d](https://github.com/streydog-agent/modular-ups/commit/69f3b0ddb7f5568400ce386c3dcca020d89069a0), before C1 changed Power. No schematic, board or generated plot is archived here. A comparison can use `git show 69f3b0d:electronics/Power/Netlist.csv | sha256sum` and the analogous paths for the other tables. Offline replays do not need a checkout at that revision.

| Historical input | Reason to keep row order and coverage | SHA-256 |
|---|---|---|
| Endpoints.csv | A1 link enumeration and central assembly mating audit, including the prior X9604 splice | b230927efd4a991552c64eeebfd108f90c3b62180cc3e3a48369e41091a6976a |
| Netlist.csv | Dynamic assembly pin lookup and set comparison. B1/B2/B6 prior 5 mΩ, compensation and hardwired MR replay | dd23e2936a137d5b6942cdb76fa8c937d559a43db23bc9e810b4fc3bb9431122 |
| BOM.csv | Central assembly population comparison enumerates every reference, including the former unassigned carrier lands | b180016c4a87515b351a50e1bbd392e813af77ce554e80564d33c80c050681dc |

Only use these inputs for their identified historical tests. The sole current [Power source](../../../../electronics/Power/README.md) and its exported tables must drive new checks. The historical 5 mΩ capture fails the abnormal differential stress in [the corrective replay](../../../distributed/phase/README.md). Historical rows do not authorize population, command scaling, electrical limits or power.
