#!/usr/bin/env python3
"""Check text for people against the terms of `data/reference/terms.csv`.

Run me when: I wrote or changed a screen, a job aid, a help text or the glossary, or a term in
`data/reference/terms.csv`.

Usage:
  python3 scripts/check_terms.py PATH [PATH ...]    report each forbidden word in the files or folders
  python3 scripts/check_terms.py --glossary [FILE]  check that the glossary and the CSV are equal
                                                    (default FILE: docs/glossary.md)
  python3 scripts/check_terms.py --write-glossary   make the table of docs/glossary.md again from the CSV

`--terms FILE` reads another CSV. A folder gives each `.md` and `.html` file below it.

What the script reads:
  Markdown       the text outside code blocks, code spans, comments and link addresses
  HTML template  the text outside tags, comments, scripts, styles and Jinja marks

The CSV has the columns `term,definition,do_not_use,kind`. `do_not_use` is a list with `;` between the items.
An item is a word or a phrase that the term replaces. An item that starts with `+` is an exception: a phrase
in which a forbidden word has a second, correct meaning (for example `+data file`). A term of the CSV is
also correct text, so `credit request` does not report `request`.

A word is a problem only as a full word. Capital and small letters are equal. A plural is another word:
the CSV names it. The script cannot see a meaning, so it does not check `loan` before booking.

To keep one line, put `check_terms: ignore <reason>` in a comment on that line:
`<!-- check_terms: ignore the text of the regulation -->` or `{# check_terms: ignore ... #}`.

Exit 0 when all pass, 1 when the script finds a problem, 2 when it cannot read its input.
Standard library only.
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TERMS = ROOT / "data" / "reference" / "terms.csv"
GLOSSARY = ROOT / "docs" / "glossary.md"
COLUMNS = ["term", "definition", "do_not_use", "kind"]
KINDS = ("term", "role", "abbreviation", "technical_name")
SUFFIXES = (".md", ".html")
HEADER = "| Term | Meaning | Do not use | Kind |"
IGNORE = re.compile(r"(?:<!--|\{#)\s*check_terms:\s*ignore\b(?P<reason>.*?)(?:-->|#\}|$)")


class InputError(Exception):
    """The script cannot read its input."""


@dataclass(frozen=True)
class Term:
    term: str
    definition: str
    forbidden: tuple[str, ...]
    exceptions: tuple[str, ...]
    kind: str


def load_terms(path: Path) -> list[Term]:
    try:
        with path.open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames != COLUMNS:
                raise InputError(f"{path}: the columns must be {','.join(COLUMNS)}")
            rows = list(reader)
    except OSError as exc:
        raise InputError(f"{path}: cannot read ({exc.strerror})") from exc
    terms: list[Term] = []
    seen: set[str] = set()
    for row in rows:
        name = (row["term"] or "").strip()
        definition = (row["definition"] or "").strip()
        if not name or not definition:
            raise InputError(f"{path}: a row has no term or no definition: {name!r}")
        if row["kind"] not in KINDS:
            raise InputError(f"{path}: {name}: `kind` must be one of {', '.join(KINDS)}")
        if name.casefold() in seen:
            raise InputError(f"{path}: {name}: the term occurs two times")
        seen.add(name.casefold())
        items = [item.strip() for item in (row["do_not_use"] or "").split(";") if item.strip()]
        forbidden = tuple(item for item in items if not item.startswith("+"))
        exceptions = tuple(item[1:].strip() for item in items if item.startswith("+"))
        terms.append(Term(name, definition, forbidden, exceptions, row["kind"]))
    for term in terms:
        for word in term.forbidden:
            if word.casefold() in seen:
                raise InputError(f"{path}: {term.term}: `{word}` is a term, so it cannot be forbidden")
    return terms


def phrase_pattern(phrase: str, plural: bool = False) -> re.Pattern[str]:
    """Match a phrase as full words. The words of a phrase can be on two lines of one paragraph."""
    body = r"(?:[ \t]+|[ \t]*\n[ \t]*)".join(re.escape(word) for word in phrase.split())
    if plural:
        body += r"(?:e?s)?"
    return re.compile(rf"(?<![\w-]){body}(?![\w-])", re.IGNORECASE)


def blank(match: re.Match[str]) -> str:
    """Remove a part of the text and keep its line breaks, so that line numbers stay correct."""
    return re.sub(r"[^\n]", " ", match.group(0))


def blank_group(match: re.Match[str]) -> str:
    """Keep group `keep` of the match and remove the rest."""
    start, end = match.span("keep")
    start, end = start - match.start(), end - match.start()
    whole = match.group(0)
    return re.sub(r"[^\n]", " ", whole[:start]) + whole[start:end] + re.sub(r"[^\n]", " ", whole[end:])


def strip_code_blocks(text: str) -> str:
    """Blank the fenced code blocks and the indented code blocks."""
    out: list[str] = []
    fence = ""
    in_list = False
    previous_blank = True
    indented = False
    for line in text.split("\n"):
        stripped = line.lstrip(" \t>")
        if fence:
            if stripped.startswith(fence) and not stripped.strip(fence[0]).strip():
                fence = ""
            out.append("")
            continue
        opening = re.match(r"(`{3,}|~{3,})", stripped)
        if opening and not (opening[1][0] == "`" and "`" in stripped[len(opening[1]) :]):
            fence = opening[1]
            out.append("")
            continue
        empty = not line.strip()
        deep = line.startswith(("    ", "\t"))
        if not empty:
            if re.match(r"\s*(?:[-*+]|\d+[.)])\s", line) and not (deep and not in_list):
                in_list = True
            elif not line[0].isspace() and previous_blank:
                in_list = False
            indented = deep and not in_list and (previous_blank or indented)
        out.append("" if indented and not empty else line)
        previous_blank = empty
    return "\n".join(out)


def markdown_text(text: str) -> str:
    text = strip_code_blocks(text)
    # A code span ends at the next run of the same number of backticks in the same paragraph.
    text = re.sub(r"(?<!`)(`+)(?!`)(?:(?!\n[ \t]*\n).)+?(?<!`)\1(?!`)", blank, text, flags=re.S)
    text = re.sub(r"<!--.*?-->", blank, text, flags=re.S)
    # The address of a link: `](address "title")`, `[name]: address`, `<address>` and a bare address.
    text = re.sub(r"\]\((?:[^()\n]|\([^()\n]*\))*\)", blank, text)
    text = re.sub(r"^[ ]{0,3}\[[^\]\n]+\]:[ \t]*\S.*$", blank, text, flags=re.M)
    text = re.sub(r"<(?:[a-z][a-z0-9+.-]*:|/?[a-zA-Z])[^<>\n]*>", blank, text)
    return re.sub(r"\b(?:https?|mailto):[^\s)>\]]+", blank, text)


def html_text(text: str) -> str:
    text = re.sub(r"\{#.*?#\}|\{%.*?%\}|\{\{.*?\}\}|<!--.*?-->", blank, text, flags=re.S)
    text = re.sub(r"<(script|style)\b[^>]*>(?P<keep>)(?:.*?)</\1\s*>", blank, text, flags=re.S | re.I)
    # A quoted attribute value can hold `>`.
    return re.sub(r"""<[!/]?[a-zA-Z](?:"[^"]*"|'[^']*'|[^<>"'])*>""", blank, text)


def check_text(text: str, suffix: str, terms: list[Term]) -> list[tuple[int, str]]:
    """Return (line number, message) for each problem."""
    problems: list[tuple[int, str]] = []
    ignored: set[int] = set()
    for number, line in enumerate(text.split("\n"), start=1):
        mark = IGNORE.search(line)
        if mark:
            if mark["reason"].strip(" :-"):
                ignored.add(number)
            else:
                problems.append((number, "the mark `check_terms: ignore` needs a reason"))
    readable = html_text(text) if suffix == ".html" else markdown_text(text)

    allowed: list[tuple[int, int]] = []
    for term in terms:
        allowed += [m.span() for m in phrase_pattern(term.term, plural=True).finditer(readable)]
        for phrase in term.exceptions:
            # `result:` ends with a sign, so the pattern also works for a label.
            allowed += [m.span() for m in phrase_pattern(phrase).finditer(readable)]

    use: dict[str, list[str]] = {}
    for term in terms:
        for word in term.forbidden:
            use.setdefault(word.casefold(), []).append(term.term)
    for word, names in use.items():
        for match in phrase_pattern(word).finditer(readable):
            if any(start <= match.start() and match.end() <= end for start, end in allowed):
                continue
            number = readable.count("\n", 0, match.start()) + 1
            if number in ignored:
                continue
            found = " ".join(match.group(0).split())
            choice = " or ".join(f'"{name}"' for name in names)
            problems.append((number, f'do not use "{found}": use {choice}'))
    return sorted(problems)


def find_files(paths: list[Path]) -> list[Path]:
    files: list[Path] = []
    for path in paths:
        if path.is_dir():
            files += sorted(p for p in path.rglob("*") if p.is_file() and p.suffix.lower() in SUFFIXES)
        elif path.is_file():
            if path.suffix.lower() not in SUFFIXES:
                raise InputError(f"{path}: the script reads only {' and '.join(SUFFIXES)} files")
            files.append(path)
        else:
            raise InputError(f"{path}: no such file or folder")
    return files


def sort_key(name: str) -> str:
    return name.casefold()


def table_row(term: Term) -> str:
    words = ", ".join(f"`{word}`" for word in term.forbidden)
    return f"| {term.term} | {term.definition} | {words} | {term.kind.replace('_', ' ')} |"


def table(terms: list[Term]) -> list[str]:
    ordered = sorted(terms, key=lambda t: sort_key(t.term))
    return [HEADER, "| --- | --- | --- | --- |", *(table_row(t) for t in ordered)]


def glossary_rows(text: str) -> list[list[str]]:
    """Return the cells of each row of the glossary table."""
    lines = text.split("\n")
    if HEADER not in lines:
        return []
    rows = []
    for line in lines[lines.index(HEADER) + 2 :]:
        if not line.startswith("|"):
            break
        rows.append([cell.strip() for cell in line.strip().strip("|").split("|")])
    return rows


def check_glossary(text: str, terms: list[Term]) -> list[str]:
    rows = glossary_rows(text)
    if not rows:
        return [f"no table with the header `{HEADER}`"]
    problems = []
    found: dict[str, list[str]] = {}
    for row in rows:
        if len(row) != 4:
            problems.append(f"a row does not have four cells: {row[0]}")
        elif row[0] in found:
            problems.append(f"{row[0]}: the term occurs two times")
        else:
            found[row[0]] = row
    for term in terms:
        row = found.get(term.term)
        if row is None:
            problems.append(f"{term.term}: the term is missing")
            continue
        expected = [cell.strip() for cell in table_row(term).strip("|").split("|")]
        for index, column in ((1, "definition"), (2, "list of words not to use"), (3, "kind")):
            if row[index] != expected[index]:
                problems.append(f"{term.term}: the {column} differs from the CSV")
    names = {term.term for term in terms}
    problems += [f"{name}: the term is not in the CSV" for name in found if name not in names]
    order = [row[0] for row in rows]
    if order != sorted(order, key=sort_key):
        problems.append("the table is not in the order of the alphabet")
    return problems


def write_glossary(path: Path, terms: list[Term]) -> None:
    """Replace the table of the glossary. The text before and after the table stays."""
    lines = path.read_text(encoding="utf-8").split("\n")
    if HEADER not in lines:
        raise InputError(f"{path}: no table with the header `{HEADER}`")
    start = lines.index(HEADER)
    end = start
    while end < len(lines) and lines[end].startswith("|"):
        end += 1
    lines[start:end] = table(terms)
    path.write_text("\n".join(lines), encoding="utf-8")


def shown(path: Path) -> str:
    resolved = path.resolve()
    return str(resolved.relative_to(ROOT)) if resolved.is_relative_to(ROOT) else str(path)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="*", type=Path, help="files or folders to check")
    parser.add_argument("--glossary", nargs="?", const=GLOSSARY, type=Path, help="compare the glossary with the CSV")
    parser.add_argument("--write-glossary", action="store_true", help="make the glossary table again from the CSV")
    parser.add_argument("--terms", type=Path, default=TERMS, help="the CSV of terms")
    args = parser.parse_args(argv)
    if not (args.paths or args.glossary or args.write_glossary):
        parser.error("give a file, a folder, `--glossary` or `--write-glossary`")
    try:
        terms = load_terms(args.terms)
        if args.write_glossary:
            write_glossary(args.glossary or GLOSSARY, terms)
        paths = list(args.paths)
        count = 0
        if args.glossary:
            if not args.glossary.is_file():
                raise InputError(f"{args.glossary}: no such file")
            for problem in check_glossary(args.glossary.read_text(encoding="utf-8"), terms):
                print(f"{shown(args.glossary)}: {problem}")
                count += 1
            # The glossary is also text for people.
            if args.glossary.resolve() not in [p.resolve() for p in paths]:
                paths.append(args.glossary)
        files = find_files(paths)
        for path in files:
            for number, message in check_text(path.read_text(encoding="utf-8"), path.suffix.lower(), terms):
                print(f"{shown(path)}:{number}: {message}")
                count += 1
    except InputError as exc:
        print(f"check_terms: {exc}", file=sys.stderr)
        return 2
    print(f"{len(files)} file(s), {count} problem(s)")
    return 1 if count else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
