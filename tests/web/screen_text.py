"""The text test of a screen: find in the visible text what the screen standard does not allow.

Use it in a test of a page: `assert screen_problems(page.text) == []`. An element with the attribute `data-raw`, and
all that it holds, is not checked. Use that attribute only on the pages that show the specification, the operations
and the trace.
"""

from __future__ import annotations

import importlib.util
import re
import sys
from functools import cache
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TERMS_FILE = ROOT / "data" / "reference" / "terms.csv"
VOID = frozenset("area base br col embed hr img input link meta source track wbr".split())
HIDDEN = frozenset({"script", "style"})
# A citation holds numbers such as "1026.19". They are not amounts.
CITATION = re.compile(r"(?:CFR|U\.S\.C\.|§§?)\s*(?:part\s+)?\d[\w.()-]*(?:\s+(?:to|and)\s+\d[\w.()-]*)*")
RULES = (
    ("a code in snake_case", re.compile(r"\b[A-Za-z0-9]+(?:_[A-Za-z0-9]+)+\b")),
    ("an ID of 32 characters", re.compile(r"\b[0-9a-fA-F]{32}\b")),
    ("a Python value", re.compile(r"\b(?:None|True|False)\b")),
    ("a time with seconds", re.compile(r"\b(?:\d{4}-\d{2}-\d{2}[T ])?\d{2}:\d{2}:\d{2}[\d.:+-]*")),
    (
        "an amount with no separator of thousands",
        re.compile(r"(?<![\d.,-])(?:\d{4,}\.\d{2}(?![\d(])|\d{4,}(?:\.\d+)?(?=\s*USD\b))"),
    ),
)


class _Visible(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.open: list[tuple[str, bool]] = []  # (tag, the text in it is not checked)
        self.parts: list[str] = []

    def _skipped(self) -> bool:
        return bool(self.open) and self.open[-1][1]

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag not in VOID:
            skip = self._skipped() or tag in HIDDEN or any(key == "data-raw" for key, _ in attrs)
            self.open.append((tag, skip))

    def handle_endtag(self, tag: str) -> None:
        for index in range(len(self.open) - 1, -1, -1):
            if self.open[index][0] == tag:
                del self.open[index:]
                return

    def handle_data(self, data: str) -> None:
        if not self._skipped() and data.strip():
            self.parts.append(" ".join(data.split()))


def visible_text(html: str) -> str:
    """The text that a person reads, one part on each line."""
    parser = _Visible()
    parser.feed(html)
    parser.close()
    return "\n".join(parser.parts)


@cache
def _term_check():
    """The check of terms of `scripts/check_terms.py` and the terms of `terms.csv`."""
    spec = importlib.util.spec_from_file_location("check_terms", ROOT / "scripts" / "check_terms.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # a dataclass in the script needs its module in `sys.modules`
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(spec.name, None)
    return module, module.load_terms(TERMS_FILE)


def screen_problems(html: str) -> list[str]:
    """The problems of one page, each as one line of text. An empty list: the page passes."""
    text = visible_text(html)
    checked = CITATION.sub(" ", text)
    problems = [f"{what}: {found.group(0)}" for what, rule in RULES for found in rule.finditer(checked)]
    module, terms = _term_check()
    # The check reads text with no tags. A "<" in the visible text must not start one.
    problems += [message for _, message in module.check_text(text.replace("<", " "), ".html", terms)]
    return problems
