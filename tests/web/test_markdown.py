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


def test_official_citations_link_prose_without_changing_existing_links_or_code():
    url = "https://www.consumerfinance.gov/rules-policy/regulations/1002/9/#c-1"

    def resolve(text):
        label = "12 CFR 1002.9(c)(1)"
        before, separator, after = text.partition(label)
        if not separator:
            return [{"text": text, "url": None}]
        return [{"text": before, "url": None}, {"text": label, "url": url}, {"text": after, "url": None}]

    html = to_html(
        "See 12 CFR 1002.9(c)(1). `12 CFR 1002.9(c)(1)` [12 CFR 1002.9(c)(1)](/trace/DL-09). <script>alert(1)</script>",
        resolve=resolve,
    )
    assert html.count(url) == 1
    assert '<a href="/trace/DL-09">12 CFR 1002.9(c)(1)</a>' in html
    assert "<code>12 CFR 1002.9(c)(1)</code>" in html
    assert "<script>" not in html and "&lt;script&gt;" in html
