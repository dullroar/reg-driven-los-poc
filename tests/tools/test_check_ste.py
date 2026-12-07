"""Tests for scripts/check_ste.py, on small samples in a temporary folder."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]

CSV = """avoid,use,reason
utilize,use,Simple.
prior to,before,Simple.
"""


@pytest.fixture
def check(script):
    return script("scripts/check_ste.py")


@pytest.fixture
def words_file(tmp_path):
    path = tmp_path / "words.csv"
    path.write_text(CSV, encoding="utf-8")
    return path


@pytest.fixture
def run(check, words_file, tmp_path, capsys):
    def call(text: str, *options: str) -> tuple[int, str]:
        path = tmp_path / "sample.md"
        path.write_text(text, encoding="utf-8")
        code = check.main(["--words", str(words_file), *options, str(path)])
        return code, capsys.readouterr().out

    return call


def words(count: int) -> str:
    return " ".join(["word"] * count)


def test_a_clean_file_passes(run):
    text = (
        "# A job aid\n\nThe data is fictional.\n\n1. Click **Save**.\n2. If the page shows an error, read it.\n"
        "3. When the status changes, then select **Close**.\n4. Make sure that the date is correct.\n"
        "5. Do not close the page.\n"
    )
    code, out = run(text)
    assert code == 0, out
    assert "0 problem(s)" in out


def test_the_limit_of_a_sentence_of_a_step_is_20_words(run):
    assert run(f"1. Click {words(19)}.\n")[0] == 0
    code, out = run(f"1. Click {words(20)}.\n")
    assert code == 1
    assert "sample.md:1: a sentence of a numbered step has 21 words" in out


def test_the_limit_of_each_other_sentence_is_25_words(run):
    assert run(f"{words(25)}. {words(25)}.\n\n- {words(25)}\n")[0] == 0
    code, out = run(f"Short.\n\nShort. {words(13)}\n{words(13)}.\n")
    assert code == 1
    assert "sample.md:3: a sentence has 26 words" in out
    assert run(f"## {words(26)}\n")[0] == 1


@pytest.mark.parametrize(
    "step",
    [
        "The page opens.",
        "You click **Save**.",
        "If the page shows an error.",
        "When you finish, you can go.",
        "250 USD.",
    ],
)
def test_a_step_starts_with_a_verb_or_a_condition_and_a_verb(run, step):
    code, out = run(f"1. {step}\n")
    assert code == 1
    assert "start the step with an instruction verb" in out


@pytest.mark.parametrize("step", ["Click **Save** and then close the page.", "Click **Save**; close the page."])
def test_two_instructions_in_one_step_are_reported(run, step):
    code, out = run(f"1. {step}\n")
    assert code == 1
    assert "joins two instructions" in out
    assert run("The page saves the data and then closes; this is correct.\n")[0] == 0


def test_a_paragraph_has_six_sentences_or_less(run):
    assert run("It is. " * 6 + "\n\nIt is.\n")[0] == 0
    code, out = run("It is.\n" * 7)
    assert code == 1
    assert "sample.md:1: a paragraph has 7 sentences" in out


def test_a_word_of_the_list_is_reported_with_its_line(run):
    code, out = run("# Title\n\nUtilize the page prior\nto the close.\n\nA utilized-form is another word.\n")
    assert code == 1
    assert 'sample.md:3: do not use "Utilize": use "use"' in out
    assert 'sample.md:3: do not use "prior to": use "before"' in out
    assert "2 problem(s)" in out


def test_code_tables_quotes_addresses_and_front_matter_are_not_read(run):
    long = words(40)
    text = (
        f'---\ngist: "utilize {long}"\n---\n\nRead `utilize` now.\n\n```\nutilize\n```\n\n    utilize\n\n'
        f"| A | B |\n| --- | --- |\n| utilize | {long} |\n\nA | B\n--- | ---\nutilize | {long}\n\n"
        f"> {long} utilize\nutilize on the next line.\n\n"
        "See [the page](https://example.com/utilize) and <https://example.com/utilize>.\n"
        "<!-- utilize -->\n"
    )
    code, out = run(text)
    assert code == 0, out


def test_text_of_a_link_and_a_continued_step_are_read(run):
    code, out = run(f"1. Open [the page](a.md) {words(10)}\n   {words(10)}.\n\n[utilize](b.md)\n")
    assert code == 1
    assert "sample.md:1: a sentence of a numbered step has 23 words" in out
    assert 'sample.md:4: do not use "utilize"' in out


def test_a_number_in_a_wrapped_paragraph_is_not_a_step(run):
    code, out = run("The year of the sample is\n2027. The data is fictional.\n")
    assert code == 0, out


def test_the_ignore_mark_needs_a_reason(run):
    assert run("Utilize it. <!-- check_ste: ignore the name of a button -->\n")[0] == 0
    assert run(f"{words(13)}\n{words(13)}. <!-- check_ste: ignore the text of a notice -->\n")[0] == 0
    code, out = run("Utilize it. <!-- check_ste: ignore -->\n")
    assert code == 1
    assert "needs a reason" in out
    assert 'do not use "Utilize"' in out


def test_a_line_with_only_a_comment_does_not_end_a_paragraph(run):
    code, out = run("It is. It is. It is. It is.\n<!-- note -->\nIt is. It is. It is.\n")
    assert code == 1
    assert "7 sentences" in out


def test_max_problems_accepts_a_count(run):
    text = "Utilize it. Utilize it.\n"
    assert run(text)[0] == 1
    assert run(text, "--max-problems", "1")[0] == 1
    assert run(text, "--max-problems", "2")[0] == 0


def test_a_folder_is_checked_and_a_bad_input_is_an_error(check, words_file, tmp_path, capsys):
    folder = tmp_path / "docs"
    folder.mkdir()
    (folder / "a.md").write_text("Utilize it.\n", encoding="utf-8")
    (folder / "b.txt").write_text("Utilize it.\n", encoding="utf-8")
    assert check.main(["--words", str(words_file), str(folder)]) == 1
    assert "1 file(s), 1 problem(s)" in capsys.readouterr().out
    assert check.main(["--words", str(words_file), str(tmp_path / "none.md")]) == 2
    assert check.main(["--words", str(words_file), str(folder / "b.txt")]) == 2
    words_file.write_text("avoid,use\nx,y\n", encoding="utf-8")
    assert check.main(["--words", str(words_file), str(folder)]) == 2


def test_the_list_of_words_and_the_glossary_of_the_repository(check, capsys):
    assert len(check.load_words(check.WORDS)) >= 60
    code = check.main([str(ROOT / "docs" / "glossary.md")])
    assert code == 0, capsys.readouterr().out
