"""Make HTML from the Markdown that the operations return. Only the screen makes HTML."""

from __future__ import annotations

from markdown_it import MarkdownIt

# "commonmark" keeps raw HTML on, so turn it off: HTML in the source is escaped.
_PARSER = MarkdownIt("commonmark", {"html": False}).enable("table")


def to_html(markdown_text: str) -> str:
    """Return HTML for the Markdown text. HTML in the source is escaped, not passed on."""
    return _PARSER.render(markdown_text or "")
