"""Make HTML from the Markdown that the operations return. Only the screen makes HTML."""

from __future__ import annotations

from collections.abc import Callable

from markdown_it import MarkdownIt
from markdown_it.token import Token

# "commonmark" keeps raw HTML on, so turn it off: HTML in the source is escaped.
_PARSER = MarkdownIt("commonmark", {"html": False}).enable("table")


def _authority_tokens(tokens: list[Token], resolve: Callable[[str], list[dict]]) -> list[Token]:
    """Link citation text without changing Markdown links, inline code or code blocks."""
    rendered = []
    in_link = False
    for token in tokens:
        if token.type == "link_open":
            in_link = True
        elif token.type == "link_close":
            in_link = False
        if token.type != "text" or in_link or not token.content.strip():
            rendered.append(token)
            continue
        parts = resolve(token.content)
        if not any(part.get("url") for part in parts):
            rendered.append(token)
            continue
        for part in parts:
            url = part.get("url")
            if url:
                rendered.append(Token("link_open", "a", 1, attrs={"href": url, "rel": "noopener noreferrer"}))
            rendered.append(Token("text", "", 0, content=part["text"]))
            if url:
                rendered.append(Token("link_close", "a", -1))
    return rendered


def to_html(markdown_text: str, *, resolve: Callable[[str], list[dict]] | None = None) -> str:
    """Return safe Markdown HTML, optionally with citation targets supplied by an operation."""
    if resolve is None:
        return _PARSER.render(markdown_text or "")
    env: dict = {}
    tokens = _PARSER.parse(markdown_text or "", env)
    for token in tokens:
        if token.type == "inline" and token.children:
            token.children = _authority_tokens(token.children, resolve)
    return _PARSER.renderer.render(tokens, _PARSER.options, env)
