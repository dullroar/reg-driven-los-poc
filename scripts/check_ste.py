#!/usr/bin/env python3
"""Find the common faults against Simplified Technical English in Markdown text for people.

Run me when: I wrote or changed a job aid, a help text or another new document for people, or a word in
`data/reference/ste_words.csv`.

Usage:
  python3 scripts/check_ste.py PATH [PATH ...]    check the files, and each `.md` file below the folders
  --max-problems N    accept N problems or less (default 0)
  --words FILE        read another list of words

The script does not prove that a text is correct STE (ASD-STE100). It finds only the faults that a rule
can find:
  - a sentence of a numbered step with more than 20 words;
  - each other sentence with more than 25 words;
  - a numbered step that does not start with an instruction verb, or with "If" or "When" and then a verb
    after a comma;
  - a numbered step with two instructions that "and then" or ";" joins;
  - a paragraph or a list item with more than six sentences;
  - a word or a phrase of the list of words (columns `avoid,use,reason`).

The script does not read code blocks, code spans, comments, link addresses, tables, quote blocks and front
matter. Thus it never checks the text of a regulation in a quote block. A code span counts as one word.

To keep one line, put the mark in a comment on that line, with a reason:
`<!-- check_ste: ignore the name of a button -->`. For a long sentence or paragraph, the mark can be on each
of its lines.

If a numbered step starts with a correct verb that the script does not know, add the verb to `VERBS`.

Exit 0 when the count of problems is N or less, 1 when it is more, 2 when the script cannot read its input.
Standard library only.
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from check_terms import InputError, blank, phrase_pattern, shown, strip_code_blocks  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
WORDS = ROOT / "data" / "reference" / "ste_words.csv"
COLUMNS = ["avoid", "use", "reason"]
MAX_STEP_WORDS = 20
MAX_WORDS = 25
MAX_SENTENCES = 6

VERBS = frozenset(
    """accept add agree answer apply approve archive ask assign attach authorize book build calculate call cancel
    change check choose clear click close collect compare complete confirm contact continue copy correct count
    create decide decline delete deliver do download draft edit enter examine expand export fill filter find
    finish follow generate get give go hold identify import install issue keep leave link load log look make mark
    move name never note open order pick point prepare press print pull put read record refresh reject release
    reload remove repeat replace report request reset resolve restart return review run save scroll search see
    select send set show sign sort start stop store submit switch take tell test turn type update upload use
    verify view wait withdraw write""".split()
)

IGNORE = re.compile(r"<!--\s*check_ste:\s*ignore\b(?P<reason>.*?)(?:-->|$)")
CODE_SPAN = re.compile(r"(?<!`)(`+)(?!`)(?:(?!\n[ \t]*\n).)+?(?<!`)\1(?!`)", re.S)
NUMBERED = re.compile(r"^\s*(?P<number>\d{1,9})[.)](?:\s+|$)(?:\[[ xX]\]\s+)?")
BULLET = re.compile(r"^\s*[-*+](?:\s+|$)(?:\[[ xX]\]\s+)?")
HEADING = re.compile(r"^\s{0,3}#{1,6}(?:\s+|$)")
RULE = re.compile(r"^\s*(?:(?:=\s*)+|(?:-\s*){2,}|(?:\*\s*){3,}|(?:_\s*){3,})$")
TABLE_DELIMITER = re.compile(r"^\s*\|?\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)+\|?\s*$")
SENTENCE_END = re.compile(r"""[.!?]+["'”’)\]*_]*(?=\s|$)""")
ABBREVIATION = re.compile(r"(?<![\w.])(?:e\.g|i\.e|vs|u\.s|u\.s\.c|mr|mrs|ms|dr|st)$", re.IGNORECASE)


@dataclass(frozen=True)
class Word:
    avoid: str
    use: str


@dataclass
class Block:
    """One paragraph, heading, list item or numbered step."""

    kind: str  # "paragraph", "heading", "bullet" or "step"
    lines: list[tuple[int, str]] = field(default_factory=list)  # (line number, text)

    def text(self) -> str:
        return "\n".join(text for _, text in self.lines)

    def line_at(self, offset: int) -> int:
        return self.lines[self.text().count("\n", 0, offset)][0]


def load_words(path: Path) -> list[Word]:
    try:
        with path.open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames != COLUMNS:
                raise InputError(f"{path}: the columns must be {','.join(COLUMNS)}")
            rows = list(reader)
    except OSError as exc:
        raise InputError(f"{path}: cannot read ({exc.strerror})") from exc
    words: list[Word] = []
    seen: set[str] = set()
    for row in rows:
        avoid, use, reason = ((row[column] or "").strip() for column in COLUMNS)
        if not (avoid and use and reason):
            raise InputError(f"{path}: each row needs `avoid`, `use` and `reason`: {avoid!r}")
        if avoid.casefold() in seen:
            raise InputError(f"{path}: {avoid}: the word occurs two times")
        seen.add(avoid.casefold())
        words.append(Word(avoid, use))
    return words


def strip_front_matter(text: str) -> str:
    return re.sub(r"\A---[ \t]*\n.*?\n---[ \t]*(?=\n|\Z)", blank, text, flags=re.S)


def strip_code(text: str) -> str:
    """Blank the code blocks. A code span becomes the one word `code`, with the same line breaks."""
    text = strip_code_blocks(strip_front_matter(text))
    return CODE_SPAN.sub(lambda m: "code" + "\n" * m.group(0).count("\n"), text)


def strip_markup(text: str) -> str:
    """Keep the words that a reader sees."""
    text = re.sub(r"<!--.*?-->", blank, text, flags=re.S)
    text = re.sub(r"^[ ]{0,3}\[[^\]\n]+\]:[ \t]*\S.*$", blank, text, flags=re.M)
    text = re.sub(r"\]\((?:[^()\n]|\([^()\n]*\))*\)|\]\[[^\]\n]*\]", "", text)
    text = re.sub(r"!?\[", "", text).replace("]", "")
    text = re.sub(r"<(?:https?|mailto):[^<>\s]*>|\b(?:https?|mailto):[^\s)>]*[^\s)>.,;:!?]", "address", text)
    text = re.sub(r"</?[a-zA-Z][^<>\n]*>", " ", text)
    text = re.sub(r"&#?\w+;", " ", text)
    return text.replace("**", "").replace("__", "")


def blocks_of(readable: str, source: str) -> list[Block]:
    """Divide the text into blocks. `source` shows which lines held only a comment."""
    lines = readable.split("\n")
    original = source.split("\n")
    table: set[int] = set()
    for index, line in enumerate(lines):
        if TABLE_DELIMITER.match(line) and "|" in line:
            end = index + 1
            while end < len(lines) and "|" in lines[end]:
                end += 1
            table.update(range(max(index - 1, 0), end))

    blocks: list[Block] = []
    current: Block | None = None
    quote = False
    for index, line in enumerate(lines):
        stripped = line.strip()
        if not stripped and original[index].strip():
            continue  # A line with only a comment or an address does not end a paragraph.
        starts_block = NUMBERED.match(line) or BULLET.match(line) or HEADING.match(line)
        if stripped.startswith(">"):
            quote, current = True, None
            continue
        if quote and stripped and not starts_block:
            continue  # A quote can continue on a line with no `>`.
        quote = False
        if not stripped or index in table or stripped.startswith("|") or RULE.match(line):
            current = None
            continue
        number = index + 1
        step = NUMBERED.match(line)
        # As in CommonMark, only the number 1 can start a list in the middle of a paragraph.
        if step and not (current and current.kind == "paragraph" and int(step["number"]) != 1):
            current = Block("step", [(number, line[step.end() :])])
            blocks.append(current)
        elif bullet := BULLET.match(line):
            current = Block("bullet", [(number, line[bullet.end() :])])
            blocks.append(current)
        elif heading := HEADING.match(line):
            blocks.append(Block("heading", [(number, line[heading.end() :].rstrip(" #"))]))
            current = None
        elif current:
            current.lines.append((number, stripped))
        else:
            current = Block("paragraph", [(number, stripped)])
            blocks.append(current)
    return blocks


def sentences(text: str) -> list[tuple[int, int]]:
    """Return the start and the end of each sentence."""
    ends = []
    for match in SENTENCE_END.finditer(text):
        if match.group(0) == "." and ABBREVIATION.search(text[: match.start()]):
            continue
        ends.append(match.end())
    spans = []
    start = 0
    for end in [*ends, len(text)]:
        part = text[start:end]
        if re.search(r"\w", part):
            spans.append((start + len(part) - len(part.lstrip()), end))
        start = end
    return spans


def count_words(sentence: str) -> int:
    return sum(1 for token in sentence.split() if re.search(r"\w", token))


def starts_with_instruction(sentence: str) -> bool:
    words = re.findall(r"[A-Za-z]+", sentence)
    if not words or not re.match(r"""["'“‘(*_]*[A-Za-z]""", sentence):
        return False
    first = words[0].casefold()
    if first in ("if", "when"):
        after_commas = re.findall(r""",\s+(?:then\s+)?["'“‘(*_]*([A-Za-z]+)""", sentence)
        return any(word.casefold() in VERBS for word in after_commas)
    return first in VERBS


def check_text(text: str, words: list[Word]) -> list[tuple[int, str]]:
    """Return (line number, message) for each problem."""
    problems: list[tuple[int, str]] = []
    code_free = strip_code(text)
    ignored: set[int] = set()
    for number, line in enumerate(code_free.split("\n"), start=1):
        mark = IGNORE.search(line)
        if mark:
            if mark["reason"].strip(" :-"):
                ignored.add(number)
            else:
                problems.append((number, "the mark `check_ste: ignore` needs a reason"))

    def report(first: int, last: int, message: str) -> None:
        if not ignored.intersection(range(first, last + 1)):
            problems.append((first, message))

    patterns = [(word, phrase_pattern(word.avoid)) for word in words]
    for block in blocks_of(strip_markup(code_free), code_free):
        body = block.text()
        spans = sentences(body)
        step = block.kind == "step"
        limit = MAX_STEP_WORDS if step else MAX_WORDS
        for start, end in spans:
            count = count_words(body[start:end])
            if count > limit:
                kind = "a sentence of a numbered step" if step else "a sentence"
                report(
                    block.line_at(start),
                    block.line_at(end - 1),
                    f"{kind} has {count} words: use {limit} words or less",
                )
        first, last = block.lines[0][0], block.lines[-1][0]
        if step:
            opening = body[spans[0][0] : spans[0][1]] if spans else ""
            if not starts_with_instruction(opening):
                report(first, last, 'start the step with an instruction verb, or with "If" or "When" and then the verb')
            for match in re.finditer(r"\band\s+then\b|;(?=\s|$)", body, re.IGNORECASE):
                number = block.line_at(match.start())
                found = " ".join(match.group(0).split())
                report(number, number, f'"{found}" joins two instructions: write one instruction in one step')
        if len(spans) > MAX_SENTENCES:
            report(first, last, f"a paragraph has {len(spans)} sentences: use {MAX_SENTENCES} sentences or less")
        for word, pattern in patterns:
            for match in pattern.finditer(body):
                number = block.line_at(match.start())
                found = " ".join(match.group(0).split())
                report(number, number, f'do not use "{found}": use "{word.use}"')
    return sorted(problems)


def find_files(paths: list[Path]) -> list[Path]:
    files: list[Path] = []
    for path in paths:
        if path.is_dir():
            files += sorted(p for p in path.rglob("*") if p.is_file() and p.suffix.lower() == ".md")
        elif path.is_file() and path.suffix.lower() == ".md":
            files.append(path)
        elif path.is_file():
            raise InputError(f"{path}: the script reads only .md files")
        else:
            raise InputError(f"{path}: no such file or folder")
    return files


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="+", type=Path, help="Markdown files or folders to check")
    parser.add_argument("--max-problems", type=int, default=0, help="the count of problems to accept")
    parser.add_argument("--words", type=Path, default=WORDS, help="the CSV of words to avoid")
    args = parser.parse_args(argv)
    try:
        words = load_words(args.words)
        files = find_files(args.paths)
        count = 0
        for path in files:
            try:
                text = path.read_text(encoding="utf-8-sig")
            except (OSError, UnicodeDecodeError) as exc:
                raise InputError(f"{path}: cannot read ({exc})") from exc
            for number, message in check_text(text, words):
                print(f"{shown(path)}:{number}: {message}")
                count += 1
    except InputError as exc:
        print(f"check_ste: {exc}", file=sys.stderr)
        return 2
    print(f"{len(files)} file(s), {count} problem(s)")
    return 1 if count > args.max_problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
