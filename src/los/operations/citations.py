"""Resolve displayed citations to checked public authorities without generating HTML."""

from __future__ import annotations

import re
from typing import Any

from los.operations.registry import Call, operation

CFPB = "https://www.consumerfinance.gov/rules-policy/regulations"
FCA = "https://www.govinfo.gov/content/pkg/CFR-2025-title12-vol7/xhtml/CFR-2025-title12-vol7.html"
FCRA = "https://www.govinfo.gov/content/pkg/USCODE-2024-title15/html/USCODE-2024-title15-chap41-subchapIII-sec1681m.htm"
USCODE_SECTIONS = {
    "12:2609": "https://www.govinfo.gov/content/pkg/USCODE-2024-title12/html/USCODE-2024-title12-chap27-sec2609.htm",
    "15:1681m": FCRA,
    "15:1681g": "https://www.govinfo.gov/content/pkg/USCODE-2024-title15/html/USCODE-2024-title15-chap41-subchapIII-sec1681g.htm",
    "10:987": "https://www.govinfo.gov/content/pkg/USCODE-2024-title10/html/USCODE-2024-title10-subtitleA-partII-chap49-sec987.htm",
    "5:6103": "https://www.govinfo.gov/content/pkg/USCODE-2024-title5/html/USCODE-2024-title5-partIII-subpartE-chap61-subchapI-sec6103.htm",
}
YBS = "https://ww3.fca.gov/readingrm/Handbook/FCA%20Bookletters/BL-040%20REVISED.pdf"
MLA = "https://www.govinfo.gov/content/pkg/CFR-2025-title32-vol2/pdf/CFR-2025-title32-vol2-part232.pdf"
MLA_PAGES = {"232.3": 2, "232.4": 4, "232.5": 6, "232.6": 7, "232.8": 8}

# Each section was checked against the official source. Only these paragraph IDs were found in its page.
CFPB_PARAGRAPHS = {
    "1002.7": {"d-1"},
    "1002.12": {"b-1", "b-4", "b-5"},
    "1002.9": {"a-1", "a-1-i", "a-1-iv", "a-2", "a-2-ii", "a-3-i", "a-3-ii", "b", "c-1", "c-2"},
    "1002.13": {"a-1", "b", "c"},
    "1002.14": {"a-1", "a-2", "b-2"},
    "1003.2": {"e", "f", "g"},
    "1003.3": {"c-1", "c-2", "c-3", "c-4", "c-7", "c-9", "c-10", "c-11"},
    "1003.4": {"f"},
    "1003.5": {"a-1-i"},
    "1022.72": {"a"},
    "1022.73": {"c-1"},
    "1022.74": {"d"},
    "1022.75": {"c"},
    "1024.2": set(),
    "1024.5": set(),
    "1024.6": set(),
    "1024.7": set(),
    "1024.8": set(),
    "1024.10": set(),
    "1024.12": set(),
    "1024.14": set(),
    "1024.15": set(),
    "1024.16": set(),
    "1024.17": set(),
    "1024.20": set(),
    "1026.1": {"c"},
    "1026.2": {"a-19", "a-24"},
    "1026.3": {"a", "a-1", "a-2"},
    "1026.4": set(),
    "1026.19": {
        "e",
        "e-1-i",
        "e-1-iii-A",
        "e-1-iii-B",
        "e-1-vi-C",
        "e-4",
        "e-4-ii",
        "f-1-i",
        "f-1-ii-A",
        "f-2-ii",
        "f-2-iii",
        "f-2-v",
    },
    "1026.35": {"a-1", "b-1", "b-2", "b-2-i-C", "c-2", "c-3", "c-4", "c-4-i", "c-5", "c-6"},
    "1026.22": set(),
    "1026.25": {"a", "c-1-i", "c-1-ii"},
    "1026.37": set(),
    "1026.38": set(),
    "1026.43": set(),
}
FCA_SECTIONS = frozenset(
    (
        "613.3000 613.3005 613.3010 613.3020 613.3030 613.3300 "
        "614.4070 614.4150 614.4165 614.4240 614.4250 614.4255 614.4260 614.4265 "
        "614.4350 614.4351 614.4353 614.4358 614.4359 614.4925 614.4930 614.4932 614.4935 614.4940 614.4955 "
        "617.7000 617.7010 617.7015 617.7100 617.7105 617.7110 617.7115 617.7120 617.7125 617.7130 617.7135 "
        "617.7200 617.7300 617.7310 617.7315 628.2 628.32"
    ).split()
)
_CITATION = re.compile(
    r"(?<![\w./])(?:(?P<mla_part>32\s+CFR\s+part\s+232)(?![\w.])|"
    r"(?P<mla>(?:(?:32\s+CFR\s+(?:§+\s*)?)|(?:§+\s*))(?P<mla_section>232\.(?:3|4|5|6|8))(?![\w.]))|"
    r"(?P<hvcre_appendix>12\s+CFR\s+628\s+Appendix\s+A\s+Table\s+A)|"
    r"(?P<appendix>Reg(?:ulation)?\s+B\s+Appendix\s+A|Reg(?:ulation)?\s+C\s+Appendix\s+B)|"
    r"(?P<comment>Regulation\s+Z\s+comment\s+3\(a\)-3)|(?P<prefix>12\s+CFR\s+|§{1,2}\s*)?"
    r"(?P<section>(?:1002|1003|1022|1024|1026|613|614|617|628)\.\d+)"
    r"(?P<paragraph>(?:\([A-Za-z0-9]+\))*)|(?P<short>\([A-Za-z0-9]+\))|(?P<abbrev>\d{3,4})(?![\w.])|"
    r"(?P<statute>(?P<title>5|10|12|15)\s+U\.?S\.?C\.?\s*§?\s*(?P<usc>1681m|1681g|6103|2609|987)(?:\([a-z0-9]+\))*)|"
    r"(?P<part>12\s+CFR\s+part\s+(?:1024|613|617|628))|(?P<guidance>FCA YBS reporting guidance))",
    re.IGNORECASE,
)
_CONTINUATION = re.compile(r"^\s*(?:,|;|-|–|\bto\b|\band\b)\s*$", re.IGNORECASE)


def _target(section: str, paragraphs: list[str]) -> str | None:
    if section in CFPB_PARAGRAPHS:
        part, number = section.split(".")
        url = f"{CFPB}/{part}/{number}/"
        anchor = "-".join(paragraphs)
        return f"{url}#{anchor}" if anchor in CFPB_PARAGRAPHS[section] else url
    if section in FCA_SECTIONS:
        return f"{FCA}#seqnum{section}"
    return None


def resolve_citation(citation: str) -> list[dict[str, Any]]:
    """Return exact source text as ordered safe links and unlinked pieces."""
    parts: list[dict[str, Any]] = []
    position = 0
    previous_end = -1
    previous_section = ""
    previous_paragraphs: list[str] = []
    for match in _CITATION.finditer(citation):
        section, short = match.group("section"), match.group("short")
        gap = citation[previous_end : match.start()] if previous_end >= 0 else ""
        continued = previous_end >= 0 and bool(_CONTINUATION.fullmatch(gap))
        if match.group("mla_part"):
            target = f"{MLA}#page=1"
            previous_section, previous_paragraphs = "", []
        elif match.group("mla"):
            if match.group("mla").lstrip().startswith("§") and re.search(
                r"\b\d+\s+CFR\s*$", citation[: match.start()], re.IGNORECASE
            ):
                continue
            target = f"{MLA}#page={MLA_PAGES[match.group('mla_section')]}"
            previous_section, previous_paragraphs = "", []
        elif match.group("hvcre_appendix"):
            target = "https://www.govinfo.gov/content/pkg/FR-2026-01-26/html/2026-01368.htm"
            previous_section, previous_paragraphs = "", []
        elif match.group("appendix"):
            appendix = match.group("appendix").upper()
            target = f"{CFPB}/1002/a/" if " B " in appendix else f"{CFPB}/1003/b/"
            previous_section, previous_paragraphs = "", []
        elif match.group("comment"):
            target = f"{CFPB}/1026/3/#3-a-Interp-3"
            previous_section, previous_paragraphs = "", []
        elif match.group("statute"):
            target = USCODE_SECTIONS.get(f"{match.group('title')}:{match.group('usc').lower()}")
            previous_section, previous_paragraphs = "", []
        elif match.group("part"):
            number = match.group("part").split()[-1]
            if number == "1024":
                target = f"{CFPB}/1024/"
            else:
                target = f"https://www.govinfo.gov/content/pkg/CFR-2025-title12-vol7/pdf/CFR-2025-title12-vol7-part{number}.pdf#page=1"
            previous_section, previous_paragraphs = "", []
        elif match.group("guidance"):
            target = YBS
            previous_section, previous_paragraphs = "", []
        elif section:
            if not match.group("prefix") and not continued:
                continue
            previous_section = section
            previous_paragraphs = re.findall(r"\(([^)]+)\)", match.group("paragraph") or "")
            target = _target(section, previous_paragraphs)
        elif short and continued and previous_section:
            name = short[1:-1]
            if len(name) == 1 and name.isalpha():
                previous_paragraphs = [name]
            elif previous_paragraphs:
                previous_paragraphs = [*previous_paragraphs[:-1], name]
            else:
                continue
            if "-".join(previous_paragraphs) not in CFPB_PARAGRAPHS.get(previous_section, set()):
                continue  # Do not infer an unchecked inherited paragraph.
            target = _target(previous_section, previous_paragraphs)
        elif match.group("abbrev") and continued and previous_section and gap.strip() in {"-", "–"}:
            prefix = previous_section.split(".")[0]
            section = f"{prefix}.{match.group('abbrev')}"
            target = _target(section, [])
            previous_section, previous_paragraphs = section, []
        else:
            continue
        if not target:
            continue
        if match.start() > position:
            parts.append({"text": citation[position : match.start()], "url": None})
        end = match.end("usc") if match.group("statute") and match.group("title") == "10" else match.end()
        parts.append({"text": citation[match.start() : end], "url": target})
        position = end
        previous_end = position
    if position < len(citation) or not parts:
        parts.append({"text": citation[position:], "url": None})
    return parts


@operation("citations.resolve", "GET", "/citations/resolve", summary="Find official sources for a citation")
def resolve(call: Call) -> dict:
    """Query `citation` is the text to resolve. Return ordered text and verified URLs.

    Unrecognized references stay as plain text.
    """
    return {"parts": resolve_citation(call.query.get("citation", ""))}
