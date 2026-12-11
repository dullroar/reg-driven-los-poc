from html.parser import HTMLParser

from tests.web.conftest import sign_in


class TraceParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.nodes = []

    def handle_starttag(self, tag, attrs):
        self.nodes.append((tag, dict(attrs)))

    def handle_data(self, data):
        if data.strip():
            self.nodes.append(("text", data.strip()))


def test_trace_rule_text_before_closed_code_and_test_fold(client, user_with):
    sign_in(client, user_with("loan_officer"))
    page = client.get("/trace/DL-09")
    assert page.status_code == 200, page.text
    parsed = TraceParser()
    parsed.feed(page.text)
    rule = next(i for i, x in enumerate(parsed.nodes) if x == ("text", "Rule text"))
    fold = next(i for i, x in enumerate(parsed.nodes) if x[0] == "details" and x[1].get("id") == "trace-technical")
    assert rule < fold
    assert "open" not in parsed.nodes[fold][1]
    assert any(x == ("text", "Code and tests") for x in parsed.nodes[fold:])
    assert "https://www.consumerfinance.gov/rules-policy/regulations/1002/9/#c-1" in page.text
    assert page.text.index("Official source") < page.text.index("trace-technical")
