# Historical S4 and R1 fit input

These four small CSV projections let the original station, transport and materials comparisons replay **only** the mechanical configuration at [d6ce2fb](https://github.com/streydog-agent/modular-ups/commit/d6ce2fb3622350455bbe7709ee9eb83b5bb525a4). Its mechanical tree and [legacy assignments](../../../verification/tap/Placement.csv) match the baseline before this change. The later consolidated electrical inventory [69b63e5](https://github.com/streydog-agent/modular-ups/commit/69b63e5) has no corresponding placement.

* [project.py](project.py) keeps only the consumed columns and project families. It collapses agreeing root pins and omits unused function text. Run `python3 -B mechanical/fixtures/station/project.py` in a repository with that history to compare every byte. Only `--write` regenerates. [station_catalog.py](../../tools/station_catalog.py) pins the digests for shallow or disconnected checks.
* S4's reference-set equality, pin, omission, envelope, placement, tool and collision checks still run on the original configuration. A replay reports the **live** missing/retired counts and grants zero placement credit to the consolidated or distributed system.
* [B7](../../../verification/distributed/fit/README.md) independently enumerates the differences, including changed fitted quantities, role or candidate. C3/C6 must reconcile the exact new board population, every device and all displaced wiring against new assignments, before a later mechanical fit may cite that revision. Never migrate by silently reusing retired coordinates or updating these fixtures to later parts.

Engineering HOLD applies.
