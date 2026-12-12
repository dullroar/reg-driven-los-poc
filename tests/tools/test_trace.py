"""The traceability check reads IDs from the specification and markers from code, data and tests."""

SPEC_TEXT = """
#### AR-03 Regulation Z coverage **[V]**
| DL-01 | Deliver or mail Loan Estimate | EV-03 |
| AT-08 | First-lien loan | APR is 8.050 | HPML |
| 012 | Collateral type | FCA | Initial |
- **F-1 (E).** Every collected value is stored as a fact.
- **DL-R2 (D).** `earliest_consummation_date` is the latest date.
"""


def make_tree(tmp_path):
    (tmp_path / "docs" / "spec").mkdir(parents=True)
    spec = tmp_path / "docs" / "spec" / "spec.md"
    spec.write_text(SPEC_TEXT, encoding="utf-8")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "rule.py").write_text('@implements("AR-03", "012")\ndef f():\n    pass\n', encoding="utf-8")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_rule.py").write_text(
        'import pytest\npytestmark = pytest.mark.spec("AR-03")\n\n\n'
        '@pytest.mark.spec("AT-08")\ndef test_x():\n    pass\n',
        encoding="utf-8",
    )
    (tmp_path / "data" / "reference").mkdir(parents=True)
    (tmp_path / "data" / "reference" / "deadline_rules.csv").write_text("spec_id,days\nDL-01,3\n", encoding="utf-8")
    return spec


def test_ids_come_from_headings_rows_and_bullets(trace):
    ids = trace.spec_ids(SPEC_TEXT)
    assert list(ids) == ["AR-03", "DL-01", "AT-08", "012", "F-1", "DL-R2"]
    assert trace.kind_of("DL-R2") == "DL-R"
    assert trace.kind_of("012") == "REQ"


def test_states_follow_the_markers(trace, tmp_path, monkeypatch):
    spec = make_tree(tmp_path)
    monkeypatch.setattr(trace, "ROOT", tmp_path)
    monkeypatch.setattr(trace, "DEFERRED", tmp_path / "docs" / "spec" / "deferred.csv")
    found = trace.Trace(root=tmp_path, spec=spec)
    assert found.state("AR-03") == "done"  # code and test
    assert found.state("AT-08") == "done"  # an acceptance test needs only a test
    assert found.state("012") == "done"  # a requirement needs only code or data
    assert found.state("DL-01") == "missing: test"  # the data row counts as code
    assert found.state("F-1") == "missing: code and test"


def test_a_deferred_id_is_not_missing(trace, tmp_path, monkeypatch):
    spec = make_tree(tmp_path)
    deferred = tmp_path / "docs" / "spec" / "deferred.csv"
    deferred.write_text("id,reason\nF-1,later\n", encoding="utf-8")
    monkeypatch.setattr(trace, "ROOT", tmp_path)
    monkeypatch.setattr(trace, "DEFERRED", deferred)
    found = trace.Trace(root=tmp_path, spec=spec)
    assert found.state("F-1") == "deferred"
    assert trace.cmd_require(found, ["F-1"]) == 1  # `require` wants the real thing
    assert trace.cmd_require(found, ["AR-03", "AT-08"]) == 0
    assert trace.cmd_require(found, ["ZZ-9"]) == 1


def test_explicit_part_i_deferral_overrides_catalog_evidence(trace, tmp_path, monkeypatch, capsys):
    spec = make_tree(tmp_path)
    spec.write_text(spec.read_text() + "\n| 077 | Tolerances |\n| 177 | Tax identifier protection |\n")
    deferred = tmp_path / "docs" / "spec" / "deferred.csv"
    deferred.write_text("id,reason\n077,Correction later\n177,Protection deferred\nAR-03,Rule already implemented\n")
    (tmp_path / "data" / "reference" / "attributes.csv").write_text("attribute,spec_id\nfees,077\ntax_id,177\n")
    monkeypatch.setattr(trace, "ROOT", tmp_path)
    monkeypatch.setattr(trace, "DEFERRED", deferred)
    found = trace.Trace(root=tmp_path, spec=spec)
    assert found.state("077") == found.state("177") == "deferred"
    assert found.state("AR-03") == found.state("AT-08") == "done"
    assert found.state("DL-01") == "missing: test"
    assert trace.cmd_matrix(found) == 0
    matrix = capsys.readouterr().out
    assert "| 077 | Tolerances | deferred: Correction later | data/reference/attributes.csv | - |" in matrix
    assert (
        "| 177 | Tax identifier protection | deferred: Protection deferred | data/reference/attributes.csv | - |"
        in matrix
    )
    assert trace.report(found, ["077", "177", "AR-03"], True) == 0
    assert trace.cmd_require(found, ["077"]) == 1
    assert trace.report(found, ["DL-01"], True) == 1
