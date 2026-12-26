# Read-only design regression · #43

**Engineering evidence only.** This checker has no release, programming or fixture authority. The [reference set](Reference.sha256) was taken at [242982e](https://github.com/streydog-agent/modular-ups/tree/242982e50dffe6d95f1e57de89fb30fba2a65069). The Power, Control C, Tail and head comparisons are unchanged from `876dc5e`. Added board families are tested separately. There is no automatic baseline update. [Design concerns](../../reviews/architecture/) and [physical gates](../stage-permissions/) remain open.

## Run from a complete checkout

```sh
python3 -B studies/active-checks/check.py
python3 -B studies/active-checks/check.py --full
python3 -B studies/active-checks/check.py --kit
```

The first command uses only Python's standard library and reads the supplied tree directly, including any uncommitted edits. No Git checkout or generation occurs. The longer commands first run that exact preflight, then copy the engineering inputs to a fresh temporary directory, check the copy again, isolate HOME and XDG paths, run [reference rebuild](rebuild.sh) or [successor audits](kit.sh) there, and recheck the submitted snapshot. Both flags can be supplied together for separate copies. Allow several GB temporary space. Use a clean tree and assertions enabled. Never run the internal shell files directly in the working tree. The wrappers call older generators that can overwrite their local evidence.

* `--full` checks the reference saved boards natively before regeneration, rebuilds KiCad Power, Control C, the separate wiring drawing, Tail and front ClockHead, rechecks both head choices, regenerates the electrical tables, runs Yosys and Icarus station and legacy RTL tests and the host controls. It rebuilds FreeCAD station, harness, head, tail and both kit poses, derives the power-package STEP models, verifies KiCad fitted assemblies, reruns the separate Control C installation study and repeats native comparisons. Original ClockHead is a retained input. No artwork or publication render is required.
* `--kit` checks the successor electronics and CAM, repeats KiCad readback, I1 witness and controller logic tests, reopens both K01 poses, regenerates and audits the harness tables, and runs the coupled numerical studies, inhibited target firmware, RTL, host and R1 regeneration including the nonlinear pickup sweep. K01 is verified against the saved solids. For a new K01 geometry revision use [its separate rebuild](../../compact-kit/rebuild.sh) in a disposable tree before rebaselining.
* Also run `python3 -B studies/requirements/check.py`, `python3 -B studies/stage-permissions/check.py` and `python3 -B reviews/architecture/audit.py` for the policy trace, energy and failure cases. These checks require the added review files.

## Frozen inputs and comparison rules

[Reference.sha256](Reference.sha256) covers 943 files from consolidation, L3.2 clock, host controls, historical manifest, firmware, K01 and electronics and harness packages. The check follows the 345 entries in the unchanged [historical manifest](../../engineering/checksums.sha256), the electronics inputs and payload, harness, kit and firmware input manifests. These bind 1,468 distinct paths after overlap. The historical manifest digest is `d29113a95894ec7b8b57eefe50e5fc1ef2be70ebc43331863a32ec3bfc0d513e`. This is a regression corpus. The independent #74 archive manifest must additionally cover documentation, images, supplier records, every shipped file and newly approved revisions. A matching digest alone provides no provenance or authority.

[Preflight](check.py) separately reads KiCad 9 footprint and pad records and checks the reference indices, R1 indices, selected saved nets, signed endpoint roles, assembly and stencil suppression, posed inventories, clock sweeps, discharge population and per-device image assignments. Count a repeated numbered pad once and require a single net. Five bare Control sites are JP602, R535, R546, R8405 and R8408. The successor includes ten additional R0 inhibits and Carrier R2504. C502.1 changes intentionally from HV_LOCAL to CAP_P through R580. C503 remains retired. No earlier lead, board or fitted capacitor is purchased twice. The independent cold slot map remains 0, 1, 2.

The read-only negative suite applies 14 independent in-memory corruptions without using the checksum comparison to reject them. Each runs through the same semantic checks and must fail for its intended reason. [Observed results](Preflight.txt) cover an altered C502 on a PCB and in a table, a fitted DNP on a PCB and in a table, swapped leads, stale kit data, a reconnected C502, single-station Kelvin reversals, direct return bypass, restored paste and an incompatible image. A malformed or changed saved input also fails the ordinary checker before scratch generation. Stop on a mismatch, preserve the input, scope the change to the responsible board, harness, mechanical, controls or analysis owner and compare both old and new evidence before accepting a new digest.

[Scratch comparison](compare.py) requires byte identity for numerical reports, topology and other stable artifacts. KiCad top-level records can reorder with generated UUIDs. Compare sorted records without those identifiers, retaining geometry, nested sequence, pad data and net references. FreeCAD comparisons preserve document object data and named BRep members, excluding timestamps, generated object numbers and document UUID. View state and thumbnails are outside the comparison. For the generated STEP dialect compare geometric entities, transforms and references independently of file headers, occurrence sequence numbers, line wrapping and presentation order. Compare linked style targets and the presentation context multiset. These checks complement the geometric reopening and KiCad assembly comparisons. None proves a fabricated part, plated via, dielectric barrier, life limit or installation.

For an intentional revision, audit changes against the old pinned inputs and review the full revised design using an isolated copy. Generate any proposed replacement list separately for diff review. The original list was produced from the selected revision with the following command and hashed from the matching tree. The filter omits transient KiCad settings, publications and the separate electronics payload tree. The payload manifest is itself pinned.

```sh
git ls-tree -r --name-only 242982e -- consolidation l32/clock engineering/controls engineering/checksums.sha256 firmware/kit compact-kit manufacturing/pcba manufacturing/harnesses |
  grep -Ev '\.(kicad_prl|pdf|png|html)$|/pcba/HOLD/' |
  LC_ALL=C sort | xargs -d '\n' sha256sum
```

## Reproduction environment

| Tool | Observed version / installation |
|---|---|
| Python for preflight and host | CPython 3.12.14, NumPy 2.3.5, SciPy 1.17.0, ReportLab 4.4.9, Unicorn 2.1.4 |
| System Python | /usr/bin/python3 3.13.5, NumPy 2.2.4, SciPy 1.15.3, ReportLab 4.3.1, pcbnew 9.0.2+dfsg-1 |
| PCB | KiCad CLI 9.0.2, Debian footprints and symbols 9.0.2-1 |
| Geometry | FreeCAD 1.0.0+dfsg-8+deb13u3 and Open CASCADE 7.8 under Debian paths |
| RTL | Icarus and vvp 12.0, Yosys 0.52 fee39a3284c90249e1d9684cf6944ffbbcbb8f90 including ABC and XO2 support |
| Compilers | GCC and G++ 14.2.0, arm-none-eabi-gcc 14.2.1 20241119, Arm binutils 2.44 |

Put the corresponding CLI executables in PATH. Relocated Icarus installations need IVL_PATH pointing to the matching ivl subprogram directory. See the [target tools](../../firmware/kit/Tools.csv) and [electronics environment](../../manufacturing/pcba/README.md) for versions and libraries. The harness shell script selects system Python for pcbnew. Calling its internal verifier with a host Python that lacks the bindings fails at import. The FreeCAD offscreen run can warn that no OpenGL context exists. Verify explicit shape and reopening results. No visual render validation follows from these checks. No vendor timing closure or MachXO2 programming file is available.

## Snapshot replay

The working evidence was compared with disposable trees from `git archive 242982e`. The preflight and two longer replays are separate jobs. See [Replay.csv](Replay.csv) for the scope and results.

### Open reproducibility failure

Reference run A with the isolated [rebuild sequence](rebuild.sh) completed and compared as recorded. A second run B through the full wrapper completed the native tests and **failed** the artifact comparison on three paths. The legacy Power board, [Control fit board digest](../../consolidation/limits/fit/Audit.csv) and [extracted geometry](../../consolidation/review/geometry.json) differed. Run B's temporary outputs were discarded before the delta could be isolated. Five subsequent direct Power regenerations and a further run through native, boost and Power steps all produced the original board and extracted geometry. Treat the failure as open. For a future replay use the optional flag below with a fresh external path to retain unexpected outputs on comparison failure. The comparator also logs their individual SHA-256 digests.

~~~sh
python3 -B studies/active-checks/check.py --full --mismatches /tmp/ups-unexpected-new
/usr/bin/python3 -B studies/active-checks/refill.py
~~~

The second command is an independent diagnostic. Refill the saved legacy board in isolation with KiCad 9.0.2 and rerun DRC including parity with the two local sibling libraries. A repeated fill changed only the In1.Cu PGND polygon. [Seven sections](Pour.csv) differed, with a maximum sampled vertex distance of 0.461140 nm to the opposite polyline. This statistic uses vertices in both directions between identical endpoints, without claiming the maximum over the entire contour. Eight trial refills returned the same alternate digest. Native DRC, connectivity and parity reported zero issues on that refill. The [probe](refill.py) checks both exact board digests and compares the changed vertices against the table. It cannot attribute B to this mechanism. This is neither a tolerance nor an accepted substitute for the submitted copper.

Power layout and verification owners must retain a divergent build, cross-check zone fills, extracted geometry, hash consumers and plotted copper, determine whether generation is reproducible and resolve or explicitly review each delta before any revision adoption. Keep the original comparison strict. Treat R1 fabrication inputs separately. The successor checks succeeded against their own pinned evidence. No order or operation follows.

A disposable negative control used the diagnostic refill, the regenerated geometry and the corresponding Power SHA-256 row in the scratch fit audit. The comparator rejected the same three paths and retained all three outputs byte for byte. This demonstrates detection of a possible mechanism without proving the origin of run B.
