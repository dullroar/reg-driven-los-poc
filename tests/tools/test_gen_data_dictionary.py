"""Tests for scripts/gen_data_dictionary.py, on a small tree in a temporary folder and on the repository."""

import sqlite3
from pathlib import Path

import pytest

from los.catalog import load_catalog
from los.db.schema import init_db

ROOT = Path(__file__).resolve().parents[2]

ENTITY_HEADER = "entity,parents,spec_section,restricted,description\n"
ATTRIBUTE_HEADER = "entity,attribute,type,code_set,obligation_class,spec_id,spec_section,label,help\n"
CODE_HEADER = "code_set,code,label,external_scheme,external_code,sort_order,spec_section\n"
DESCRIPTIONS = (
    "table,column,description\n"
    "note,,A note.\n"
    "note,note_id,The number.\n"
    'note,row,"The text, as JSON."\n'
    "note,kind,The kind.\n"
)
SQL = """-- A comment with a CREATE TABLE inside (it is not read).
CREATE TABLE IF NOT EXISTS note (
    note_id INTEGER PRIMARY KEY,  -- a comment, with a comma
    "row" TEXT NOT NULL DEFAULT '{}',
    kind TEXT NOT NULL CHECK (kind IN ('a', 'b--c')),
    UNIQUE (note_id, kind)
) STRICT;

CREATE UNIQUE INDEX IF NOT EXISTS note_one ON note (kind) WHERE kind = 'a';

CREATE TRIGGER IF NOT EXISTS note_no_delete BEFORE DELETE ON note
BEGIN
    SELECT RAISE(ABORT, 'a note is never deleted');
END;
"""


def write(root: Path, name: str, text: str) -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture
def generator(script):
    return script("scripts/gen_data_dictionary.py")


@pytest.fixture
def tree(tmp_path):
    reference = "data/reference"
    write(tmp_path, f"{reference}/entities.csv", ENTITY_HEADER + "party,,3.1,N,A party.\n")
    write(
        tmp_path,
        f"{reference}/entities.d/extra.csv",
        ENTITY_HEADER + "secret,party_id,3.8,Y,A restricted thing.\n",
    )
    write(
        tmp_path,
        f"{reference}/attributes.csv",
        ATTRIBUTE_HEADER + "party,name,Text,,M,003,3.1,Legal name,Use the full name.\n",
    )
    write(
        tmp_path,
        f"{reference}/attributes.d/extra.csv",
        ATTRIBUTE_HEADER + "party,kind,Code,party.kind,E,004 001,3.1,Party kind,Person | entity.\n",
    )
    write(tmp_path, f"{reference}/code_sets.csv", CODE_HEADER + "party.kind,b,Second,,,2,3.1\n")
    write(tmp_path, f"{reference}/code_sets.d/extra.csv", CODE_HEADER + "party.kind,z,First,HMDA,1,1,3.1\n")
    write(tmp_path, f"{reference}/system_tables.csv", DESCRIPTIONS)
    write(tmp_path, "src/los/db/schema/10_note.sql", SQL)
    return tmp_path


def run(generator, root: Path, *extra: str) -> int:
    return generator.main(["--root", str(root), *extra])


def document(root: Path) -> str:
    return (root / "docs/data-dictionary.md").read_text(encoding="utf-8")


def test_the_document_has_the_extra_rows(generator, tree):
    assert run(generator, tree) == 0
    text = document(tree)
    assert "### Entity `secret`" in text
    assert "- Parents: `party` (column `party_id`)" in text
    assert "- View: none, because the entity is restricted" in text
    assert "- View: `party_current`" in text
    assert "| `kind` | Party kind | Code | `party.kind` | Election | 001, 004 | Person \\| entity. |" in text
    # Attributes are in the order of the alphabet; codes are in the order of `sort_order`.
    assert text.index("| `kind` | Party kind") < text.index("| `name` | Legal name")
    assert text.index("| `z` | First | HMDA | 1 |") < text.index("| `b` | Second | - | - |")


def test_the_document_has_the_system_table(generator, tree):
    assert run(generator, tree) == 0
    text = document(tree)
    assert "### Table `note`" in text
    assert "| `row` | TEXT | `NOT NULL DEFAULT '{}'` | The text, as JSON. |" in text
    assert "| `kind` | TEXT | `NOT NULL CHECK (kind IN ('a', 'b--c'))` | The kind. |" in text
    assert "- Table constraint: `UNIQUE (note_id, kind)`" in text
    assert "- Unique index: `(kind) WHERE kind = 'a'`" in text
    assert "- Trigger `note_no_delete` (delete): a note is never deleted" in text


def test_the_same_input_gives_the_same_document(generator, tree):
    assert run(generator, tree) == 0
    first = document(tree)
    assert run(generator, tree) == 0
    assert document(tree) == first
    assert run(generator, tree, "--check") == 0


@pytest.mark.parametrize(
    ("removed", "message"),
    [("note,,A note.\n", "no description for the table note"), ("note,kind,The kind.\n", "the column note.kind")],
)
def test_a_table_or_column_with_no_description_fails(generator, tree, capsys, removed, message):
    write(tree, "data/reference/system_tables.csv", DESCRIPTIONS.replace(removed, ""))
    assert run(generator, tree) == 2
    assert message in capsys.readouterr().err
    assert not (tree / "docs/data-dictionary.md").exists()


DESCRIPTION_HEADER = "table,column,description\n"


def test_a_description_in_a_fragment_counts(generator, tree):
    write(tree, "data/reference/system_tables.csv", DESCRIPTIONS.replace("note,kind,The kind.\n", ""))
    write(tree, "data/reference/system_tables.d/s01.csv", DESCRIPTION_HEADER + "note,kind,The kind from a fragment.\n")
    assert run(generator, tree) == 0
    assert "| The kind from a fragment. |" in document(tree)


def test_a_row_in_a_fragment_and_in_the_main_file_fails(generator, tree, capsys):
    write(tree, "data/reference/system_tables.d/s01.csv", DESCRIPTION_HEADER + "note,kind,Another kind.\n")
    assert run(generator, tree) == 2
    error = capsys.readouterr().err
    assert "system_tables.d/s01.csv: two rows for the column note.kind" in error
    assert not (tree / "docs/data-dictionary.md").exists()


def test_a_row_in_two_fragments_fails(generator, tree, capsys):
    write(tree, "data/reference/system_tables.csv", DESCRIPTIONS.replace("note,kind,The kind.\n", ""))
    write(tree, "data/reference/system_tables.d/s01.csv", DESCRIPTION_HEADER + "note,kind,One.\n")
    write(tree, "data/reference/system_tables.d/s02.csv", DESCRIPTION_HEADER + "note,kind,Two.\n")
    assert run(generator, tree) == 2
    assert "system_tables.d/s02.csv: two rows for the column note.kind" in capsys.readouterr().err


def test_a_fragment_with_a_wrong_header_fails(generator, tree, capsys):
    write(tree, "data/reference/system_tables.d/s01.csv", "table,description\nnote,Text.\n")
    assert run(generator, tree) == 2
    assert "s01.csv: the columns must be table,column,description" in capsys.readouterr().err


def test_a_missing_fragment_folder_is_fine(generator, tree):
    assert not (tree / "data/reference/system_tables.d").exists()
    assert run(generator, tree) == 0


def test_a_description_of_an_unknown_column_fails(generator, tree, capsys):
    write(tree, "data/reference/system_tables.csv", DESCRIPTIONS + "note,gone,An old column.\n")
    assert run(generator, tree) == 2
    assert "note.gone" in capsys.readouterr().err


def test_check_fails_for_a_stale_document_and_writes_nothing(generator, tree):
    assert run(generator, tree, "--check") == 1
    assert not (tree / "docs/data-dictionary.md").exists()
    assert run(generator, tree) == 0
    old = document(tree)
    write(tree, "data/reference/entities.d/extra.csv", ENTITY_HEADER + "secret,party_id,3.8,Y,A new text.\n")
    assert run(generator, tree, "--check") == 1
    assert document(tree) == old


def test_the_parser_agrees_with_the_database(generator):
    """The columns that the script reads are the columns that SQLite makes from the same files."""
    conn = sqlite3.connect(":memory:")
    for path in sorted((ROOT / "src/los/db/schema").glob("*.sql")):
        conn.executescript(path.read_text(encoding="utf-8"))
    names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'") if "sqlite_" not in r[0]}
    tables = generator.system_tables(ROOT)
    assert set(tables) == names
    for name, table in tables.items():
        made = [(r[1], r[2]) for r in conn.execute(f"PRAGMA table_info({name})")]
        assert [(c.name, c.type) for c in table.columns] == made, name


def test_the_document_agrees_with_the_database(generator):
    """Each table and view of a new database is in the document, and the SQL example runs."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    init_db(conn, load_catalog(ROOT / "data/reference"))
    text = generator.render(ROOT)
    for kind, name in conn.execute("SELECT type, name FROM sqlite_master WHERE type IN ('table', 'view')"):
        if kind == "view":
            assert f"- View: `{name}`" in text
        elif not name.startswith("sqlite_"):
            assert f"### Table `{name}`" in text or f"- Key table: `{name}` with" in text
    example = text.split("```sql\n", 1)[1].split("```", 1)[0]
    for statement in filter(str.strip, example.split(";")):
        conn.execute(statement, {"application_id": "none"}).fetchall()
