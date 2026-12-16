#!/usr/bin/env python3
# Run me when: I change the executive overview, outline, deck or released directory.
"""Validate visible directory text and hyperlink targets in the executive artifacts."""

import json
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"


def validate(root=ROOT):
    directory = json.loads((root / "suite_data/contracts/directory.json").read_text())
    rows = directory["domains"]
    errors = []
    if len(rows) != 18 or len({r["key"] for r in rows}) != 18:
        errors.append("released directory is not 18 unique domains")
    docs = [(name, (root / "docs" / name).read_text()) for name in ("executive-overview.md", "executive-briefing.md")]
    for name, text in docs:
        for row in rows:
            target = f"{row['heading']} — {row['name']}"
            line = next((line for line in text.splitlines() if target in line), "")
            if not line or f"]({row['authority_url']})" not in line:
                errors.append(f"{name}: missing heading, expansion or link for {row['key']}")
        for term in ("TILA / Reg Z", "AUD — Cross-Regime Audit"):
            if term not in text:
                errors.append(f"{name}: missing {term}")
    with zipfile.ZipFile(root / "docs/executive-briefing.pptx") as deck:
        names = deck.namelist()
        slides = sorted(
            (n for n in names if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)),
            key=lambda n: int(re.search(r"\d+", n).group()),
        )
        if len(slides) != 15:
            errors.append(f"deck has {len(slides)} slides, expected 15")
        paragraphs = []
        for name in slides:
            xml = ET.fromstring(deck.read(name))
            if xml.get("show") in ("0", "false"):
                errors.append(f"{name}: hidden slide")
            relpath = name.replace("slides/", "slides/_rels/") + ".rels"
            rels = {}
            if relpath in names:
                for item in ET.fromstring(deck.read(relpath)).findall(REL + "Relationship"):
                    if item.get("TargetMode") == "External":
                        rels[item.get("Id")] = item.get("Target")
            for para in xml.iter(A + "p"):
                text = "".join(t.text or "" for t in para.iter(A + "t"))
                links = {rels.get(link.get(R + "id")) for link in para.iter(A + "hlinkClick")}
                paragraphs.append((name, text, links))
        for row in rows:
            target = f"{row['heading']} — {row['name']}"
            found = [(name, links) for name, text, links in paragraphs if target in text]
            expected_slide = f"ppt/slides/slide{13 + rows.index(row) // 6}.xml"
            if len(found) != 1 or found[0][0] != expected_slide or row["authority_url"] not in found[0][1]:
                errors.append(f"deck: missing, duplicate, misplaced or unlinked {row['key']}")
        for label, target in (
            (
                "YBS —",
                "https://www.fca.gov/bank-oversight/guidance-faqs/young-beginning-and-small-farmers-and-ranchers",
            ),
            ("ECOA —", "https://www.ecfr.gov/current/title-12/section-1002.14"),
            (
                "FCRA —",
                "https://uscode.house.gov/view.xhtml?req=granuleid:USC-prelim-title15-section1681m&num=0&edition=prelim",
            ),
            ("TILA / Reg Z", "https://www.ecfr.gov/current/title-12/part-1026"),
            ("AUD — Cross-Regime Audit", directory["auditor"]["policy_url"]),
        ):
            if not any(label in text and target in links for _, text, links in paragraphs):
                errors.append(f"deck: missing linked {label}")
    return errors


def main():
    try:
        errors = validate()
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, ET.ParseError) as exc:
        print(f"Executive brief cannot be checked: {exc}", file=sys.stderr)
        return 1
    for error in errors:
        print(error, file=sys.stderr)
    if errors:
        return 1
    print("Executive brief: 18 visible linked domains, TILA and auditor verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
