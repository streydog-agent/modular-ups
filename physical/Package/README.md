# Offline kit review

**Engineering HOLD · 0 serialized units · 0 J.** This package is for design review on a computer. It confers no permission to purchase, fabricate, assemble, program, connect, commission or service equipment. The [stage decisions](../../docs/Signoff.csv) govern all physical work.

## Open the kit

Extract the whole ZIP to a short local path. Open `Modular-UPS-450/Start.html`. That page links the [user manual](../../docs/User-Manual.md), the [installed kit review](../Review/README.md), the [board handoff](../Fabrication/README.md) and the [partial purchasing estimate](../Purchasing/README.md). Use the rendered HTML guides for local navigation. The seven-page `User-Manual.pdf` is also available separately. Its installer notice links to MEAN WELL online. Read it alongside the HTML manual for the local engineering references. The original Markdown and source files retain repository paths. References marked *Git source* are outside this design selection. The supplier links and GitHub references need an internet connection.

* **Geometry.** The viewer includes five views in a single HTML file. Use its Module button to open S01. If interactive graphics are unavailable, the [still views](../Case/Views/README.md) and PDFs cover the same equipment. Use the [native kit](../Case/Kit.FCStd) and the [source poses](../Case/Exchange/Poses.csv) for measurements. FreeCAD 1.0 opens the four native assemblies. Gunzip compressed STEP files before importing.
* **Electrical.** Keep the `physical` and `electronics` trees together. Use KiCad 9 with the standard symbol and footprint libraries installed. Project-local libraries and models travel with the design. The three routed layouts are in `physical`. The four editable schematic projects and [PDF exports](../../electronics/drawings/README.md) are in `electronics`. Earlier central layouts are excluded. Included control examples are inhibited studies. There is no installable firmware.
* **Fabrication.** The complete board review ZIPs are under `Boards`. Each contains its own bare CAM, stencil set, assembly data and numbered inspection sheets. The `Drawings` shortcuts are byte-identical copies of each PDF and the two SMT tables from that ZIP. Quantities on those tables are per board. One kit uses three Power boards, three Control boards and one Inverter board.
* **Costs.** Open the workbook in a spreadsheet application with automatic calculation enabled. Its catalog links go online. The calculations work offline. Blank prices and incomplete stock need supplier confirmation. Do not combine underlying subassembly bills without the [counting rules](../Review/README.md#one-kit-material-boundary).

## Verify the delivery

Keep an untouched copy. Verify the ZIP against its adjacent `.sha256` file. After extraction, run the second check in a fresh directory before opening a CAD project or saving the workbook.

~~~sh
sha256sum -c Modular-UPS-450.zip.sha256
cd Modular-UPS-450
sha256sum -c SHA256SUMS
cd Boards
sha256sum -c SHA256SUMS
~~~

The outer manifest covers every other member. `Revision.txt` identifies the Git snapshot and document renderer. [Inputs](Inputs.csv) pins the native workbook, viewer and complete board manifest to their source commits. The board manifest covers the board ZIPs, ERC records, change register and all 298 frozen path digests. A matching checksum shows file integrity only.

## Reproduce from the checkout

Use the complete Git history for development and regression tests. The ZIP is a selection of current design files. It omits historical fixtures, build environments and superseded board iterations. Keep the exact input artifacts in a separate location. Follow the [fabrication](../Fabrication/README.md), [viewer](../Case/Viewer/README.md) and [purchasing](../Purchasing/README.md) notes when reviewing intentional changes to the [input hashes](Inputs.csv).

From a clean checkout, use Git, Python 3.12, Pandoc 3.1.11.1, ReportLab 4.4.9, Pillow 13.0.0 and Debian DejaVu Sans fonts. In this example `review` is a sibling folder containing the three inputs. Verify the original board directory with system KiCad Python first. The command writes the ZIP, checksum and printable manual in that folder. The [packaging script](../../tools/kit_package.py) checks local CAD references, source hashes, board and assembly counts, release state, local links, page anchors and every archived byte. Run it again with `--verify` to compare the existing file and its checksum without replacement.

~~~sh
d=../review
/usr/bin/python3 -B physical/Fabrication/build.py --verify "$d/Boards"
python3 -B tools/kit_package.py --boards "$d/Boards" \
    --viewer "$d/Modular-UPS.html" --workbook "$d/Purchasing.xlsx" \
    --output "$d/Modular-UPS-450.zip"
python3 -B tools/kit_package.py --boards "$d/Boards" \
    --viewer "$d/Modular-UPS.html" --workbook "$d/Purchasing.xlsx" \
    --output "$d/Modular-UPS-450.zip" --verify
~~~

Keep matching renderer, font, Python and zlib versions for a byte-identical ZIP. These packaging checks complement the [fit and electrical review](../Review/README.md). They cannot validate physical dimensions, materials, workmanship, battery performance, fault protection, real execution timing or operating safety.
