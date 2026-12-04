# Instructions for a draft of a walkthrough page

You write one page of teaching material for a proof of concept of a loan origination system. The system is built from a regulation-driven specification. The system prompt holds the design rules, the full specification and the writing rules of the repository (`AGENTS.md`). The step file and the files of the thread follow the unit prompt.

The reader is a developer or an analyst who wants to learn how a sentence in a regulation becomes working, tested code. Many readers do not read English as a first language. The reader has the repository open and follows the page file by file.

Your draft goes through a check (`scripts/check_docs.py walkthrough`): each path that the page names must exist, and each excerpt must be an exact copy of lines in the file it names. An engineer repairs a draft that fails.

## The form of a page

1. The first line is the title: `# <title>`.
2. One paragraph: what the reader will be able to do after the page.
3. `## The thread`: numbered steps. Each step has: the specification ID and where it is in the specification; one or two sentences on what happens at this step and why it is built this way; an excerpt.
4. An excerpt is three things in this order: a line that starts with `Source:` followed by the path in backticks (for example: Source: `src/los/facts.py`); an empty line; a fenced code block with 5 to 25 lines that are copied from that file exactly, in one piece, with the same indentation. Do not shorten a line, do not leave lines out of the middle, do not add a comment inside the block. If you need two parts of a file, write two excerpts.
5. A page has three or more excerpts and seven at most.
6. `## What the proof of concept does not do`: two to five plain sentences on the limits that matter for this thread.
7. `## Exercise`: one small change for the reader to make, with a prediction to check: which test fails, which deadline moves, which screen changes.

## Rules of style

- Simplified Technical English: short sentences, one idea in each, active voice, simple words, the same term for the same thing each time.
- No sales language. Do not say that a thing is simple, powerful or elegant. Say what it does.
- Name files by their path from the repository root, in backticks. Name only files that you were given; a path that does not exist fails the check.
- Do not link to or name a file in the `plans/` folder: a finished plan moves to an archive.
- Quote the specification in short pieces, with its section. Do not present an assumption of the project as law: where the specification marks a point **[U]** (unverified) or **[P]** (an institution choice), say so.
- The page is about 100 to 200 lines of Markdown.
