# PK01 · release engineering review

**HOLD.** This is an offline design package for [#74](https://github.com/streydog-agent/modular-ups/issues/74). Zero authorized units, zero electrical energy. No signed approvals, physical records, supplier offers, hardware programming, handling or connection. Use [the guide](../../START-HERE.pdf), [offline index](../../index.html), [ordered files](Files.csv), [applicability register](Applicability.csv) and [builder's review](../../BUILD_PACKAGE.md). Preserve contacts, external service links and historical paths only as background.

## What the two editions contain

* **Full review** preserves tracked repository files for CAD, drawings, software, studies, drafts, blank forms and comparison history. Keep paths unchanged. Unzip into a new folder. Allow about 1.3 GB for the extracted files and additional temporary space for generation. No private checkout, Git installation or server is needed to read the archive.
* **Highlights** is an abridged reader with the illustrated guide, electronic atlas and board prints, purchasing tables, illustrated manual, key drawings and blank forms. Its index includes only selected links. Path fields and source citations in the excerpts refer to the full edition. Use the full edition for complete links, source CAD, drafts, firmware, comparisons, acceptance records and desk verification. Never use the highlights edition for disposition of a lot.

Before running code, compare the ZIP SHA-256 to a trusted independent copy of the published digest. Extract the entire folder. CANDIDATE.txt identifies the edition, full Git revision and hold. The pair of edition and revision identifies the snapshot. Only the external ZIP digest identifies the exact bytes. Checksums inside an archive detect corruption and cannot authenticate the sender or a decision. The manifest covers each payload by path, scope, responsible discipline, revision, identity, size and digest. SHA256SUMS also covers the manifest. A ZIP's external checksum covers the checksum list itself.

## Check the handoff

Use Python 3.11 or later with assertions enabled from the folder containing index.html. The first command works on either extracted edition. The second needs the full edition or a Git checkout. The third intentionally returns exit status 3 after a successful preflight.

~~~sh
python3 -B manufacturing/package/verify.py
python3 -B manufacturing/package/verify.py --desk
python3 -B manufacturing/package/verify.py --check-release
~~~

Read the results in order. In an extracted folder the checker rejects extra or missing files, links, mixed editions, checksum differences, unresolved local file targets and changed status. Keep scratch work, browser downloads, completed forms and CAD autosaves elsewhere. Git mode checks the current working tree and omits the archive completeness claim. Desk mode rechecks the navigation and scope, purchasing model, installed masks, inhibited diagnostic identities, serial route and test coverage, adverse controls, engineering review, and IE01 and FM01 evidence. A document check cannot determine whether the design is physically safe. The underlying checks retain failures as evidence.

The full [native replay](../../studies/active-checks/README.md) is optional for browsing. Use the documented Debian builds and a disposable extraction. Set the native compiler, Icarus, Yosys, ABC and KiCad CLI tools on PATH. Keep the host Python with Unicorn 2.1.4 separate from the system Python with pcbnew. See [exact tool versions](../../firmware/kit/Tools.csv) and [installed tool instructions](../../firmware/kit/README.md). The developer environment example in that pinned firmware note and the archived preliminary brief describe earlier workspaces. Ignore their local paths. They supply no dependencies and are unnecessary with installed tools. No downloaded toolchains, physical interfaces, credentials, absolute local links or setup scripts are needed for the PK01 desk checks.

~~~sh
python3 -B manufacturing/build-test/verify.py --pdf
python3 -B studies/active-checks/check.py --kit
~~~

Do not confuse a successful successor replay with the open reference Power rebuild mismatch. Compare the [replay matrix](../../studies/active-checks/Replay.csv) before considering a changed board. The hold applies to every configuration.

## Recreate the archive

From a clean Git checkout of the exact revision, use Git, tar and Python with zlib. No external source downloads. Supply a destination outside the repository with unused ZIP names.

~~~sh
python3 -B manufacturing/package/archive.py ../pk01-output
~~~

The generator snapshots HEAD, compares tracked paths, checks the committed hub, sorts entries and fixes timestamps and ZIP permissions. Full and highlights have separate manifests, external digest files and distinct revisioned internal folders. Each ZIP is extracted independently. The checker requires an intentional release denial and detects a changed release quantity on the disposable extraction. If any step fails, discard the attempted output. Only trust an independently validated archive and digest pair. For byte comparisons use the same Python and zlib versions. CAD and PDF files are copied from Git without regeneration.

To revise the entry points deliberately in a working copy, use `python3 -B manufacturing/package/hub.py` and `python3 -B manufacturing/package/guide.py` before review and commit. The guide uses ReportLab, Debian Open Sans and DejaVu fonts, ImageMagick JPEG encoding, the original K01 views and Power R1 pad data. Inspect all six pages after any change. The intended archive checks use only the standard library. No regenerated file can clear a hold.

## What still needs independent review

The [unsigned design review](../../reviews/architecture/README.md) and [first-lot inputs](../../reviews/architecture/Prototype.md) identify technical and safety blockers. An independent reviewer must recreate one scenario from [the allocation](../purchasing/Allocation.csv), trace each of the 138 visits in [BT01](../build-test/Route.csv), check access, tools, drawings and forms, and record every intervention or missing decision. An exact prototype decision under #25 must name the immutable digest, population, supplier process, quantities, serials and exclusions. Three-source replication remains outside it. #30, #77 and #39 require their own evidence and reviews. This package cannot supply those signatures.
