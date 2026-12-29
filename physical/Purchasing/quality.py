"""Apply the spreadsheet runtime formatter and run the saved-file checks."""
import argparse
import json
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scripts", type=Path, default=Path("."), help="spreadsheet runtime check scripts")
    parser.add_argument("--format", action="store_true", help="apply print and font defaults before checking")
    args = parser.parse_args()
    meta = json.loads(Path("meta.json").read_text())
    roles = []
    style = ["--decision-range", "Summary!B5:I39"]
    formulas = ["--business-rule", "Summary!D5", "Missing numeric kit counts must withhold all run amounts."]
    for sheet, settings in meta["sheets"].items():
        tab = sheet+"!"
        roles.extend(["--print-"+settings["role"], sheet])
        style.extend(["--gutter", tab+"A", "--title", tab+"B2:"+settings["end"]+"2"])
        groups = {"headers": "neutral-header", "single": "single-line-rows", "result": "result-body",
                  "center": "center-value", "prose": "authored-prose"}
        for key, arg in groups.items():
            for cells in settings[key]:
                style.extend(["--"+arg, tab+cells])
        if settings["filter"]:
            style.extend(["--decision-range", tab+settings["filter"]])
    for cells in meta["direct"]:
        formulas.extend(["--direct-link", cells])
    for cells in meta["totals"]:
        formulas.extend(["--subtotal", cells])
    for address, reason in meta["business"]:
        formulas.extend(["--business-rule", address, reason])

    def run(tool, *options):
        subprocess.run([sys.executable, args.scripts/tool, "Purchasing.xlsx", *options], check=True)

    if args.format:
        # The first pass creates input print areas. The second brings the
        # repeated output titles after those areas in the defined-name list.
        run("set_default_font.py", "--middle", *roles)
        run("set_default_font.py", "--middle", *roles)
    run("check_worksheet_order.py")
    run("check_style.py", "--middle", *roles, *style)
    run("check_formulas.py", *formulas)


if __name__ == "__main__":
    main()
