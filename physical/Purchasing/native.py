"""Complete native links, pane splits, filters and print areas after XLSX export.

Only these presentation features are touched. The builder owns the formulas,
numeric caches, fitting and source data. Run once, before the font formatter.
"""
from copy import deepcopy
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
RNS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
REL = "http://schemas.openxmlformats.org/package/2006/relationships"
XL = "{"+NS+"}"
RID = "{"+RNS+"}id"
ET.register_namespace("x", NS)
ET.register_namespace("r", RNS)
ET.register_namespace("p", REL)
SEQUENCE = """sheetPr dimension sheetViews sheetFormatPr cols sheetData sheetCalcPr
sheetProtection protectedRanges scenarios autoFilter sortState dataConsolidate
customSheetViews mergeCells phoneticPr conditionalFormatting dataValidations
hyperlinks printOptions pageMargins pageSetup headerFooter rowBreaks colBreaks
customProperties cellWatches ignoredErrors smartTags drawing legacyDrawing
legacyDrawingHF drawingHF picture oleObjects controls webPublishItems tableParts extLst""".split()


def element(parent, tag):
    existing = parent.find(XL+tag)
    if existing is not None:
        return existing
    n = SEQUENCE.index(tag)
    for i, other in enumerate(parent):
        if other.tag.startswith(XL) and SEQUENCE.index(other.tag[len(XL):]) > n:
            child = ET.Element(XL+tag)
            parent.insert(i, child)
            return child
    return ET.SubElement(parent, XL+tag)


def binary(node):
    return ET.tostring(node, encoding="utf-8", xml_declaration=True)


def panes(root, xsplit, ysplit):
    if not ysplit:
        return
    views = element(root, "sheetViews")
    view = views.find(XL+"sheetView")
    if view is None:
        view = ET.SubElement(views, XL+"sheetView", workbookViewId="0", showGridLines="0")
    for tag in ["pane", "selection"]:
        for old in view.findall(XL+tag):
            view.remove(old)
    split_col = chr(65+xsplit)
    split_row = str(1+ysplit)
    pane = ET.Element(XL+"pane", xSplit=str(xsplit), ySplit=str(ysplit), topLeftCell=split_col+split_row,
                      activePane="bottomRight", state="frozen")
    view.insert(0, pane)
    for i, (position, active) in enumerate([("topRight", split_col+"1"), ("bottomLeft", "A"+split_row),
                                            ("bottomRight", split_col+split_row)], 1):
        view.insert(i, ET.Element(XL+"selection", pane=position, activeCell=active, sqref=active))


def add_links(root, relpath, links, bundle, styles, mapping):
    if not links:
        return
    assert root.find(XL+"hyperlinks") is None
    addresses = {c.get("r"): c for c in root.iter(XL+"c")}
    related = ET.fromstring(bundle[relpath]) if relpath in bundle else ET.Element("{"+REL+"}Relationships")
    ids = {r.get("Id") for r in related}
    hyper = element(root, "hyperlinks")
    fonts, xfs = styles.find(XL+"fonts"), styles.find(XL+"cellXfs")
    by_url = {}
    for cell, url in links.items():
        assert cell in addresses and url.startswith("https://")
        if url not in by_url:
            code = "link"+str(len(by_url)+1)
            assert code not in ids
            ET.SubElement(related, "{"+REL+"}Relationship", Id=code, Type=RNS+"/hyperlink",
                          Target=url, TargetMode="External")
            by_url[url] = code
        ET.SubElement(hyper, XL+"hyperlink", {"ref": cell, RID: by_url[url]})
        c = addresses[cell]
        old_style = int(c.get("s", "0"))
        if old_style not in mapping:
            style = deepcopy(xfs[old_style])
            font = deepcopy(fonts[int(style.get("fontId", "0"))])
            if font.find(XL+"u") is None:
                ET.SubElement(font, XL+"u", val="single")
            style.set("fontId", str(len(fonts)))
            style.set("applyFont", "1")
            fonts.append(font)
            mapping[old_style] = str(len(xfs))
            xfs.append(style)
        c.set("s", mapping[old_style])
    fonts.set("count", str(len(fonts)))
    xfs.set("count", str(len(xfs)))
    bundle[relpath] = binary(related)


def native():
    filename = Path("Purchasing.xlsx")
    with ZipFile(filename) as z:
        content = {n: z.read(n) for n in z.namelist()}
    data = json.loads(Path("meta.json").read_text())["sheets"]
    book = ET.fromstring(content["xl/workbook.xml"])
    styles = ET.fromstring(content["xl/styles.xml"])
    changes = {}
    names = book.find(XL+"definedNames")
    if names is None:
        names = ET.Element(XL+"definedNames")
        book.insert(list(book).index(book.find(XL+"sheets"))+1, names)
    for i, sheet in enumerate(book.find(XL+"sheets")):
        title = sheet.get("name")
        s = data[title]
        path = f"xl/worksheets/sheet{i+1}.xml"
        rel = f"xl/worksheets/_rels/sheet{i+1}.xml.rels"
        root = ET.fromstring(content[path])
        panes(root, s["lock"], s["freeze"])
        if s["filter"]:
            assert root.find(XL+"tableParts") is None
            element(root, "autoFilter").set("ref", s["filter"])
        add_links(root, rel, s["links"], content, styles, changes)
        if s["printArea"]:
            assert re.fullmatch(r"[A-Z]+[0-9]+:[A-Z]+[0-9]+", s["printArea"])
            area = re.sub(r"([A-Z]+)([0-9]+)", r"$\1$\2", s["printArea"])
            ET.SubElement(names, XL+"definedName", name="_xlnm.Print_Area",
                          localSheetId=str(i)).text = "'"+title+"'!"+area
        content[path] = binary(root)
    content["xl/workbook.xml"] = binary(book)
    content["xl/styles.xml"] = binary(styles)
    newfile = filename.with_suffix(".tmp")
    with ZipFile(newfile, "w", compression=ZIP_DEFLATED) as z:
        for name, b in content.items():
            z.writestr(name, b)
    newfile.replace(filename)


if __name__ == "__main__":
    native()
