"""Tests for scripts/check_terms.py, on small samples in a temporary folder."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]

CSV = """term,definition,do_not_use,kind
application,The record of one request for credit.,file;files;+data file,term
credit request,One loan that an application asks for.,request;+request for,term
party,A person with a role.,customer,term
Loan Officer,The role that owns the relationship.,,role
"""


@pytest.fixture
def check(script):
    return script("scripts/check_terms.py")


@pytest.fixture
def terms_file(tmp_path):
    path = tmp_path / "terms.csv"
    path.write_text(CSV, encoding="utf-8")
    return path


@pytest.fixture
def run(check, terms_file, tmp_path, capsys):
    def call(name: str, text: str) -> tuple[int, str]:
        path = tmp_path / name
        path.write_text(text, encoding="utf-8")
        code = check.main(["--terms", str(terms_file), str(path)])
        return code, capsys.readouterr().out

    return call


def test_a_clean_file_passes(run):
    code, out = run("clean.md", "# An application\n\nThe party adds a credit request to the application.\n")
    assert code == 0, out
    assert "0 problem(s)" in out


def test_a_forbidden_word_is_reported_with_line_and_term(run):
    code, out = run("bad.md", "# Title\n\nOpen the FILE of the customer.\n")
    assert code == 1
    assert 'bad.md:3: do not use "FILE": use "application"' in out
    assert 'bad.md:3: do not use "customer": use "party"' in out


def test_only_a_full_word_is_a_problem(run):
    code, out = run("words.md", "The profile and the filed form. A file-name rule. The customer_id.\n")
    assert code == 0, out


def test_terms_and_exceptions_are_correct_text(run):
    code, out = run("ok.md", "Open the data file. Add credit requests. Record the request for review.\nA data\nfile.\n")
    assert code == 0, out
    code, out = run("alone.md", "Price the request.\n")
    assert code == 1
    assert 'use "credit request"' in out


def test_code_and_link_addresses_are_not_read(run):
    text = (
        "Use `file` and ``a ` file``.\n\n```\nfile\n```\n\n~~~text\ncustomer\n~~~\n\n    file = open()\n\n"
        "A [link](https://example.com/file) and <https://example.com/customer>.\n\n[name]: docs/file.md\n"
    )
    code, out = run("code.md", text)
    assert code == 0, out


def test_text_after_a_code_block_and_in_a_list_is_read(run):
    code, out = run("list.md", "```\nx\n```\n\n- One item.\n\n    The file of the item.\n")
    assert code == 1
    assert "list.md:7:" in out


def test_the_ignore_mark_needs_a_reason(run):
    code, out = run("mark.md", "The file. <!-- check_terms: ignore the name of a menu of the browser -->\n")
    assert code == 0, out
    code, out = run("noreason.md", "The file. <!-- check_terms: ignore -->\n")
    assert code == 1
    assert "needs a reason" in out
    assert 'do not use "file"' in out


def test_html_template_reads_only_the_text(run):
    template = (
        '<form class="file" title="a > file">\n{% for file in files %}{{ file.name }}{% endfor %}\n'
        "{# the file #}<!-- the file --><script>var file = 1;</script>\n"
        "<p>Add a party.</p>\n{# check_terms: ignore the word of a regulation #} <p>customer</p>\n</form>\n"
    )
    code, out = run("clean.html", template)
    assert code == 0, out
    code, out = run("bad.html", template + "<label>Your file</label>\n")
    assert code == 1
    assert 'bad.html:7: do not use "file"' in out


def test_a_folder_is_checked(check, terms_file, tmp_path, capsys):
    folder = tmp_path / "docs"
    (folder / "sub").mkdir(parents=True)
    (folder / "sub" / "a.md").write_text("The customer.\n", encoding="utf-8")
    (folder / "notes.txt").write_text("The customer.\n", encoding="utf-8")
    assert check.main(["--terms", str(terms_file), str(folder)]) == 1
    assert "1 file(s), 1 problem(s)" in capsys.readouterr().out


def test_a_path_that_does_not_exist_is_an_input_error(check, terms_file, tmp_path):
    assert check.main(["--terms", str(terms_file), str(tmp_path / "none.md")]) == 2


def test_a_glossary_equal_to_the_csv_passes_and_a_different_one_fails(check, terms_file, tmp_path, capsys):
    glossary = tmp_path / "glossary.md"
    glossary.write_text(f"# Glossary\n\n{check.HEADER}\n| --- | --- | --- | --- |\n\nAfter.\n", encoding="utf-8")
    argv = ["--terms", str(terms_file), "--glossary", str(glossary)]
    assert check.main(["--write-glossary", *argv]) == 0
    assert check.main(argv) == 0
    good = glossary.read_text(encoding="utf-8")
    assert good.endswith("\nAfter.\n")
    capsys.readouterr()

    glossary.write_text(good.replace("A person with a role.", "A person."), encoding="utf-8")
    assert check.main(argv) == 1
    assert "party: the definition differs from the CSV" in capsys.readouterr().out

    glossary.write_text("\n".join(x for x in good.split("\n") if not x.startswith("| party ")), encoding="utf-8")
    assert check.main(argv) == 1
    assert "party: the term is missing" in capsys.readouterr().out

    glossary.write_text(good.replace("| party |", "| person |"), encoding="utf-8")
    assert check.main(argv) == 1
    assert "person: the term is not in the CSV" in capsys.readouterr().out


def test_a_bad_csv_is_an_input_error(check, tmp_path):
    path = tmp_path / "terms.csv"
    path.write_text("term,definition,do_not_use,kind\nfile,A thing.,,term\napp,A thing.,file,term\n", encoding="utf-8")
    assert check.main(["--terms", str(path), "--glossary"]) == 2


def test_the_glossary_of_the_repository_is_equal_to_the_csv_and_clean(check, capsys):
    code = check.main(["--glossary", str(ROOT / "docs" / "glossary.md")])
    assert code == 0, capsys.readouterr().out
