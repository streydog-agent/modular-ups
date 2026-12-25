# Reproduce the review

Use a clean checkout. The quick check uses the unapproved review data and has no permission path. The SHA-256 inventory detects drift relative to the archived design. It is not a signature. The repository commit identifies the review revision.

| Check | Command from repository root | Evidence |
|---|---|---|
| Quick regression | `python3 -B engineering/check.py` | Design hashes, two deliberate faults, system net assertions, CAD inventories, C and dispatch tests |
| Nine project audit | `python3 -B engineering/native.py` | All severities, schematic parity, every numbered pad against exported XML, zero unconnected items |
| RTL | `python3 -B engineering/controls/profiles.py` and `bash l32/clock/simulate.sh` | 136 synthetic profiles and separate clock fault bench |
| Clean regeneration | `bash engineering/rebuild.sh --fit` | Rebuild in a temporary copy and compare study CSVs and placements. Omit --fit to skip FreeCAD and rendering. |
| Original system CAD | `bash l32/reproduce.sh --cad` in a disposable copy | Regenerate original CAD, meshes, STEP, viewer and packing study separately |

Tool versions used here are KiCad CLI and pcbnew 9.0.2 with Debian KiCad 9 footprint libraries, FreeCAD 1.0.0, Blender 4.3.2, GCC and G++ 14.2, Icarus Verilog 12 with vvp, Inkscape, DejaVu Sans, Python 3.13.5 for the system bindings and Python 3.12.14 with NumPy 2.3.5, SciPy 1.17.0 and PyMuPDF 1.26.6 for the analysis and atlas. Use an ordinary writable HOME for library initialization. Ensure iverilog and vvp are on PATH. IVL_PATH may point to the Icarus backend modules for an unpacked installation.

[Checksums](checksums.sha256) cover the committed inputs and artifacts. The two negative controls replace the poles digest and swap the positive DRDY assignment in memory. Both must be rejected. The quick check also requires zero physical permissions, empty nominal interference results and the existing L3.2 critical mappings and disable links. Full regeneration checks the population masks and physical assignments in the subsystem tests. Compare semantic connectivity and tables across builds. UUIDs, library caches, timestamps, meshes and rendered bytes can differ.

After intentional design edits regenerate the affected artifacts, run the native card and functional checks and inspect the deltas. The maintainer records reviewed native counts with `python3 engineering/native.py --record` and the design inventory with `python3 engineering/check.py --record`. Never refresh a baseline to bypass a failed regression. Archive the command output with each review revision.

The [test record](Results.txt) and [native counts](../boards/review/Native.csv) are computational evidence. [Gates](GATES.md) identifies separate physical and independent reviews. No configured or installed tool can establish those results by examining the files alone.
