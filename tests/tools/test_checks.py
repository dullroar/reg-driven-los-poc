"""The small gate scripts: specification issues, review records, rule reads."""

import textwrap

GOOD_ISSUE = textwrap.dedent("""\
    ---
    id: b05-ar05-apor-term
    spec_ids: [AR-05]
    kind: gap
    status: open
    ---
    ## What the specification says
    ## The problem
    ## What this step did (the working assumption, the more restrictive reading)
    ## Proposed change to the specification
    """)


def test_issue_file_rules(tmp_path, script):
    check_issues = script("scripts/check_issues.py")
    good = tmp_path / "b05-ar05-apor-term.md"
    good.write_text(GOOD_ISSUE, encoding="utf-8")
    assert check_issues.problems(good, closed=False) == []
    assert check_issues.problems(good, closed=True) == ["the issue is still open"]
    good.write_text(GOOD_ISSUE.replace("status: open", "status: applied") + "## Resolution\nDone.\n", encoding="utf-8")
    assert check_issues.problems(good, closed=True) == []
    bad = tmp_path / "other-name.md"
    bad.write_text(GOOD_ISSUE.replace("kind: gap", "kind: wish"), encoding="utf-8")
    assert len(check_issues.problems(bad, closed=False)) == 2  # wrong id, wrong kind


def test_review_record_must_answer_each_finding(tmp_path, script):
    check_review = script("scripts/check_review.py")
    assert check_review.check("rules", tmp_path) == ["rules.findings.md is missing or empty"]
    (tmp_path / "rules.findings.md").write_text("### R1 Wrong boundary\ntext\n### R2 Missing cite\n", encoding="utf-8")
    (tmp_path / "rules.tsv").write_text("finding\tverdict\taction\nR1\tconfirmed\tfixed in ar05\n", encoding="utf-8")
    assert check_review.check("rules", tmp_path) == ["R2: 0 rows in the record (must be 1)"]
    with (tmp_path / "rules.tsv").open("a", encoding="utf-8") as handle:
        handle.write("R2\tmaybe\t\n")
    assert "R2: the verdict" in check_review.check("rules", tmp_path)[0]
    (tmp_path / "web.findings.md").write_text("No findings.\n", encoding="utf-8")
    (tmp_path / "web.tsv").write_text("finding\tverdict\taction\n", encoding="utf-8")
    assert check_review.check("web", tmp_path) == []


def test_rule_reads_must_be_in_the_catalog(tmp_path, script):
    check_rule_reads = script("scripts/check_rule_reads.py")
    rule = tmp_path / "ar99_example.py"
    rule.write_text(
        textwrap.dedent("""\
            def example(ctx, credit_request_id, name):
                ctx.fact("credit_request", credit_request_id, "credit_form")
                ctx.fact("credit_request", credit_request_id, "not_in_catalog")
                ctx.fact("credit_request", credit_request_id, name)
                ctx.fact("credit_request", credit_request_id, name)  # check_rule_reads: ignore (test)
                ctx.param("lending_limit_pct")
                ctx.param("conforming_limit.2027.baseline_1_unit")
                ctx.param("no_such_parameter")
            """),
        encoding="utf-8",
    )
    attributes = {("credit_request", "credit_form")}
    parameters = {("lending_limit_pct",)}
    found = check_rule_reads.problems_in(rule, attributes, parameters)
    assert [line.split(": ", 1)[1] for line in found] == [
        "credit_request.not_in_catalog is not in the attribute catalog",
        "ctx.fact needs the entity and the attribute as plain texts",
        "parameter no_such_parameter is not in data/reference/parameters/",
    ]
