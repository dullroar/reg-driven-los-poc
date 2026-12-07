"""The Markdown helper of the screens."""

from los.web.markdown import to_html


def test_to_html_makes_html():
    assert "<strong>x</strong>" in to_html("**x**")


def test_to_html_escapes_html():
    html = to_html("<script>alert(1)</script> text")
    assert "<script>" not in html
    assert "&lt;script&gt;" in html


def test_to_html_makes_tables():
    assert "<table>" in to_html("| a | b |\n| - | - |\n| 1 | 2 |")
