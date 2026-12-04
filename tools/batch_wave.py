#!/usr/bin/env python3
"""Send one wave of independent draft requests to the Message Batches API and store the drafts.

Run me when: a plan step runs a batch wave, imports a draft, or checks the record of a wave.

A wave is a JSON manifest: `plans/<plan>/waves/<wave>.json`. It names the model, a cost cap, the files that
every request shares (sent once as a cached system prompt) and a list of units. A file path can be a
pattern (`src/los/services/*.py`) or optional (`?src/los/params.py`). A unit is one request: an ID,
the plan step that it belongs to, a prompt, context files and the paths that the answer may write.

The drafts go to `plans/<plan>/drafts/<wave>/<unit>/<path>`. They are tracked files, so each later step finds
them in its own worktree. A draft is never trusted: the step that imports it has a gate, and an agent repairs
or replaces a draft that fails the gate.

Commands (each takes --wave MANIFEST):
  estimate   Print the number of requests and a cost estimate. No key, no network.
  run        Submit the wave (or continue a submitted wave), wait, store the drafts, write `record.json`.
             A wave that cannot run (no key, over the cost cap, vendor error) still ends with exit 0 and a
             record in which each unit is `no-draft` with a reason. The plan then uses agents for those units.
  status     Print the state of the submitted batch. Needs the key.
  check      No key, no network. Exit 0 when `record.json` covers every unit of the manifest and each
             drafted file exists and is an allowed output path.
  apply      --step STEP [--root DIR]. Copy the drafts of the units of STEP to their final paths.
             Exit 0 when every unit of the step had a draft, else exit 1.

The key: the environment variable ANTHROPIC_API_KEY, else the output of the command in LOS_BATCH_KEY_CMD
(default: `secret-tool lookup service batch-submitter name anthropic`). The key is never written or printed.

`run` needs the `anthropic` package: `python3 scripts/dev.py run -- python tools/batch_wave.py run --wave ...`.
The other commands need only the standard library.
"""

from __future__ import annotations

import argparse
import datetime
import fnmatch
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

DEFAULT_KEY_CMD = "secret-tool lookup service batch-submitter name anthropic"
# USD for one million tokens (input, output) at list price, read 2026-12. A batch costs half. Confirm before
# you trust an estimate: https://platform.claude.com/docs/en/about-claude/pricing
LIST_PRICES = {
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-fable-5-2": (8.00, 40.00),
}
BATCH_DISCOUNT = 0.5
CHARS_PER_TOKEN = 3.2  # a rough figure for an estimate before submission
ASSUMED_OUTPUT_TOKENS = 8000  # for one unit, in an estimate
FILE_BLOCK = re.compile(r"^<<<FILE (?P<path>[^\n>]+)>>>\n(?P<body>.*?)\n<<<END FILE>>>$", re.S | re.M)
NOTES_BLOCK = re.compile(r"^<<<NOTES>>>\n(?P<body>.*?)\n<<<END NOTES>>>$", re.S | re.M)

REPLY_FORMAT = """Answer with complete files only, in this exact form, one block for each file:

<<<FILE relative/path/from/repository/root>>>
(the full content of the file)
<<<END FILE>>>

You may write only these paths: {outputs}
After the file blocks you may add one block of notes for the engineer who checks your draft. Use it for a
specification gap, a contradiction or an assumption that you made:

<<<NOTES>>>
(short plain text)
<<<END NOTES>>>

Write nothing outside these blocks. Do not use Markdown code fences around a file."""


class WaveError(RuntimeError):
    """A bad manifest or a refused action. The message never holds a secret."""


# ----------------------------------------------------------------------------------------------- manifest


@dataclass(frozen=True)
class Unit:
    id: str
    step: str
    prompt: str
    context: tuple[str, ...]
    outputs: tuple[str, ...]


@dataclass(frozen=True)
class Wave:
    path: Path
    root: Path
    name: str
    model: str
    effort: str
    max_tokens: int
    max_usd: float
    max_wait_minutes: int
    system_files: tuple[str, ...]
    instructions: str
    units: tuple[Unit, ...]

    @property
    def drafts(self) -> Path:
        """plans/<plan>/waves/<wave>.json -> plans/<plan>/drafts/<wave>/"""
        return self.path.parent.parent / "drafts" / self.name

    @property
    def record(self) -> Path:
        return self.drafts / "record.json"

    @property
    def state(self) -> Path:
        return self.drafts / "batch.json"


def load_wave(path: Path, root: Path | None = None) -> Wave:
    path = path.resolve()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        raise WaveError(f"cannot read the manifest {path.name}: {err}") from None
    units = tuple(
        Unit(u["id"], u["step"], u["prompt"], tuple(u.get("context", ())), tuple(u["outputs"])) for u in data["units"]
    )
    ids = [u.id for u in units]
    if len(set(ids)) != len(ids):
        raise WaveError("two units have the same id")
    for unit in units:
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", unit.id):
            raise WaveError(f"unit id '{unit.id}' must be lower-case letters, digits and hyphens")
        for out in unit.outputs:
            if not safe_relative(out):
                raise WaveError(f"unit {unit.id}: output path '{out}' is not a safe relative path")
    return Wave(
        path=path,
        root=(root or path.parent.parent.parent.parent).resolve(),
        name=path.stem,
        model=data.get("model", "claude-opus-5-5"),
        effort=data.get("effort", "high"),
        max_tokens=int(data.get("max_tokens", 32000)),
        max_usd=float(data["max_usd"]),
        max_wait_minutes=int(data.get("max_wait_minutes", 70)),
        system_files=tuple(data.get("system_files", ())),
        instructions=data.get("instructions", ""),
        units=units,
    )


def safe_relative(path: str) -> bool:
    parts = Path(path).parts
    return bool(parts) and not Path(path).is_absolute() and ".." not in parts and "\n" not in path


def allowed_output(unit: Unit, path: str) -> bool:
    return safe_relative(path) and any(path == out or fnmatch.fnmatch(path, out) for out in unit.outputs)


# ----------------------------------------------------------------------------------------------- requests


def expand(root: Path, paths: tuple[str, ...]) -> list[str]:
    """Return the files that the paths name, in order and without repeats.

    A plain path must exist. A pattern (`src/los/services/*.py`, `src/**/*.py`) gives its matches in name order;
    a pattern with no match gives nothing. A path that starts with `?` is optional (`?docs/spec/CHANGELOG.md`).
    So a manifest can name files that a later step writes.
    """
    found: list[str] = []
    for rel in paths:
        optional, rel = rel.startswith("?"), rel.removeprefix("?")
        if any(char in rel for char in "*["):
            matches = sorted(str(file.relative_to(root)) for file in root.glob(rel) if file.is_file())
        elif (root / rel).is_file():
            matches = [rel]
        elif optional:
            matches = []
        else:
            raise WaveError(f"the manifest names a file that does not exist: {rel}")
        found += [match for match in matches if match not in found]
    return found


def read_files(root: Path, paths: tuple[str, ...]) -> str:
    """Return the files as one text. Each file has a header line with its path."""
    chunks = []
    for rel in expand(root, paths):
        chunks.append(f"===== FILE {rel} =====\n{(root / rel).read_text(encoding='utf-8')}\n===== END {rel} =====")
    return "\n\n".join(chunks)


def build_requests(wave: Wave) -> list[dict]:
    """One request for each unit. The shared files are the system prompt, with a cache breakpoint at its end."""
    intro = "You draft files for a software project. The files below are the project rules and reference material."
    system = [
        {"type": "text", "text": intro},
        {
            "type": "text",
            "text": read_files(wave.root, wave.system_files),
            "cache_control": {"type": "ephemeral", "ttl": "1h"},
        },
    ]
    common = (wave.root / wave.instructions).read_text(encoding="utf-8") if wave.instructions else ""
    requests = []
    for unit in wave.units:
        parts = [common, unit.prompt]
        if unit.context:
            parts.append(read_files(wave.root, unit.context))
        parts.append(REPLY_FORMAT.format(outputs=", ".join(unit.outputs)))
        requests.append(
            {
                "custom_id": unit.id,
                "params": {
                    "model": wave.model,
                    "max_tokens": wave.max_tokens,
                    "output_config": {"effort": wave.effort},
                    "system": system,
                    "messages": [{"role": "user", "content": "\n\n".join(p for p in parts if p)}],
                },
            }
        )
    return requests


def requests_digest(requests: list[dict]) -> str:
    return hashlib.sha256(json.dumps(requests, sort_keys=True).encode("utf-8")).hexdigest()


def prices(model: str) -> tuple[float, float]:
    if model not in LIST_PRICES:
        raise WaveError(f"no price is known for model '{model}'. Add it to LIST_PRICES in tools/batch_wave.py.")
    return LIST_PRICES[model]


def estimate_usd(wave: Wave, requests: list[dict]) -> float:
    """A cautious estimate before submission: no cache hit, and ASSUMED_OUTPUT_TOKENS for each unit."""
    price_in, price_out = prices(wave.model)
    chars = sum(len(json.dumps(r["params"]["system"])) + len(r["params"]["messages"][0]["content"]) for r in requests)
    tokens_in = chars / CHARS_PER_TOKEN
    tokens_out = ASSUMED_OUTPUT_TOKENS * len(requests)
    return BATCH_DISCOUNT * (tokens_in * price_in + tokens_out * price_out) / 1_000_000


def actual_usd(model: str, usage: dict) -> float:
    """The cost of the tokens that the vendor reported. A 1-hour cache write costs 2x input; a read costs 0.1x."""
    price_in, price_out = prices(model)
    tokens_in = (
        usage.get("input_tokens", 0)
        + 2.0 * usage.get("cache_creation_input_tokens", 0)
        + 0.1 * usage.get("cache_read_input_tokens", 0)
    )
    return BATCH_DISCOUNT * (tokens_in * price_in + usage.get("output_tokens", 0) * price_out) / 1_000_000


# ----------------------------------------------------------------------------------------------- provider


def find_key(env: dict[str, str]) -> str:
    """Return the API key, or an empty text when there is none. Never print the return value."""
    if env.get("ANTHROPIC_API_KEY"):
        return env["ANTHROPIC_API_KEY"]
    command = env.get("LOS_BATCH_KEY_CMD", DEFAULT_KEY_CMD)
    try:
        done = subprocess.run(shlex.split(command), capture_output=True, text=True, timeout=15, check=False)
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return ""
    return done.stdout.strip() if done.returncode == 0 else ""


class AnthropicBatches:
    """The four calls that a wave needs, through the official SDK. Tests replace this class with a fake."""

    def __init__(self, key: str):
        import anthropic  # imported here: the other commands work without the package

        self._anthropic = anthropic
        self._client = anthropic.Anthropic(api_key=key)

    def submit(self, requests: list[dict]) -> str:
        return self._client.messages.batches.create(requests=requests).id

    def ended(self, batch_id: str) -> bool:
        return self._client.messages.batches.retrieve(batch_id).processing_status == "ended"

    def cancel(self, batch_id: str) -> None:
        self._client.messages.batches.cancel(batch_id)

    def results(self, batch_id: str):
        """Yield (unit id, result type, stop reason, text, usage) for each request, in any order."""
        for item in self._client.messages.batches.results(batch_id):
            if item.result.type != "succeeded":
                yield item.custom_id, item.result.type, "", "", {}
                continue
            message = item.result.message
            text = "".join(block.text for block in message.content if block.type == "text")
            usage = {
                name: getattr(message.usage, name, 0) or 0
                for name in (
                    "input_tokens",
                    "output_tokens",
                    "cache_creation_input_tokens",
                    "cache_read_input_tokens",
                )
            }
            yield item.custom_id, "succeeded", message.stop_reason or "", text, usage


# ----------------------------------------------------------------------------------------------- drafts


def parse_reply(unit: Unit, text: str) -> tuple[dict[str, str], str, str]:
    """Return (files, notes, problem). `problem` is empty when the reply is usable."""
    files: dict[str, str] = {}
    for match in FILE_BLOCK.finditer(text):
        path = match.group("path").strip()
        if not allowed_output(unit, path):
            return {}, "", f"the reply writes a path that is not allowed: {path[:80]}"
        files[path] = match.group("body") + "\n"
    if not files:
        return {}, "", "the reply has no file block"
    notes = NOTES_BLOCK.search(text)
    return files, (notes.group("body").strip() + "\n") if notes else "", ""


def write_text(path: Path, text: str, key: str) -> None:
    if key and key in text:
        raise WaveError("refused to write text that holds the API key")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_record(wave: Wave, units: dict[str, dict], usage: dict, note: str, key: str) -> None:
    record = {
        "wave": wave.name,
        "model": wave.model,
        "written_on": datetime.date.today().isoformat(),
        "note": note,
        "usage": usage,
        "cost_usd": round(actual_usd(wave.model, usage), 4) if usage else 0.0,
        "units": {unit.id: units.get(unit.id, {"status": "no-draft", "reason": "no result"}) for unit in wave.units},
    }
    write_text(wave.record, json.dumps(record, indent=2, sort_keys=True) + "\n", key)


def skip_wave(wave: Wave, reason: str) -> int:
    """Write a record in which no unit has a draft. The plan continues with agents."""
    write_record(wave, {u.id: {"status": "no-draft", "reason": reason} for u in wave.units}, {}, reason, "")
    print(f"wave {wave.name}: no draft for any unit ({reason}). The steps use agents instead.")
    return 0


def collect(wave: Wave, provider, batch_id: str, key: str) -> None:
    units: dict[str, dict] = {}
    total: dict[str, int] = {}
    by_id = {unit.id: unit for unit in wave.units}
    for unit_id, kind, stop_reason, text, usage in provider.results(batch_id):
        unit = by_id.get(unit_id)
        if unit is None:
            continue
        for name, count in usage.items():
            total[name] = total.get(name, 0) + count
        if kind != "succeeded":
            units[unit_id] = {"status": "no-draft", "reason": kind}
            continue
        if stop_reason != "end_turn":
            units[unit_id] = {"status": "no-draft", "reason": f"stop reason {stop_reason}"}
            continue
        files, notes, problem = parse_reply(unit, text)
        if problem:
            units[unit_id] = {"status": "no-draft", "reason": problem}
            continue
        folder = wave.drafts / unit_id
        if folder.exists():
            shutil.rmtree(folder)
        for rel, body in files.items():
            write_text(folder / rel, body, key)
        if notes:
            write_text(folder / "NOTES.md", notes, key)
        units[unit_id] = {
            "status": "drafted",
            "files": sorted(files),
            "notes": bool(notes),
            "step": unit.step,
        }
    write_record(wave, units, total, f"batch {batch_id}", key)


# ----------------------------------------------------------------------------------------------- commands


def cmd_estimate(wave: Wave) -> int:
    requests = build_requests(wave)
    print(f"wave {wave.name}: {len(requests)} requests, model {wave.model}")
    print(f"estimate: USD {estimate_usd(wave, requests):.2f} (cap USD {wave.max_usd:.2f})")
    return 0


def cmd_run(wave: Wave, env: dict[str, str], provider_factory=AnthropicBatches, sleep=time.sleep) -> int:
    if wave.record.exists():
        print(f"wave {wave.name}: the record exists already. Delete {wave.record.name} to run the wave again.")
        return 0
    try:
        requests = build_requests(wave)
        estimate = estimate_usd(wave, requests)
    except WaveError as err:
        return skip_wave(wave, f"manifest problem: {err}")
    if estimate > wave.max_usd:
        return skip_wave(wave, f"estimate USD {estimate:.2f} is over the cap USD {wave.max_usd:.2f}")
    key = find_key(env)
    if not key:
        return skip_wave(wave, "no API key (keyring locked, or no key stored)")
    try:
        provider = provider_factory(key)
        digest = requests_digest(requests)
        state = json.loads(wave.state.read_text(encoding="utf-8")) if wave.state.exists() else {}
        if state.get("requests_sha256") == digest:
            batch_id = state["batch_id"]
            print(f"wave {wave.name}: continue batch {batch_id}")
        else:
            batch_id = provider.submit(requests)
            # Write the batch ID at once. A run that stops here continues the same batch and pays once.
            write_text(wave.state, json.dumps({"batch_id": batch_id, "requests_sha256": digest}) + "\n", key)
            print(f"wave {wave.name}: submitted batch {batch_id} ({len(requests)} requests)")
        deadline = time.monotonic() + 60 * wave.max_wait_minutes
        cancelled = False
        while not provider.ended(batch_id):
            if time.monotonic() > deadline and not cancelled:
                print(f"wave {wave.name}: not finished after {wave.max_wait_minutes} minutes; cancel the rest")
                provider.cancel(batch_id)
                cancelled = True
                deadline = time.monotonic() + 600
            elif time.monotonic() > deadline:
                return skip_wave(wave, "the batch did not end after the cancel request")
            sleep(30)
        collect(wave, provider, batch_id, key)
    except WaveError:
        raise
    except Exception as err:  # noqa: BLE001 - any vendor or network error must not block the plan
        return skip_wave(wave, f"vendor error: {type(err).__name__}")
    record = json.loads(wave.record.read_text(encoding="utf-8"))
    drafted = sum(1 for u in record["units"].values() if u["status"] == "drafted")
    print(f"wave {wave.name}: {drafted} of {len(wave.units)} units drafted, cost about USD {record['cost_usd']}")
    return 0


def cmd_status(wave: Wave, env: dict[str, str]) -> int:
    if not wave.state.exists():
        print("not submitted")
        return 0
    batch_id = json.loads(wave.state.read_text(encoding="utf-8"))["batch_id"]
    key = find_key(env)
    if not key:
        print(f"batch {batch_id}: no API key, cannot ask for the state")
        return 1
    print(f"batch {batch_id}: {'ended' if AnthropicBatches(key).ended(batch_id) else 'in progress'}")
    return 0


def cmd_check(wave: Wave) -> int:
    if not wave.record.exists():
        print(f"no record: {wave.record}")
        return 1
    record = json.loads(wave.record.read_text(encoding="utf-8"))
    problems = []
    for unit in wave.units:
        entry = record.get("units", {}).get(unit.id)
        if entry is None or entry.get("status") not in ("drafted", "no-draft"):
            problems.append(f"{unit.id}: no valid entry in the record")
        elif entry["status"] == "no-draft" and not entry.get("reason"):
            problems.append(f"{unit.id}: no-draft without a reason")
        elif entry["status"] == "drafted":
            for rel in entry.get("files", []):
                if not allowed_output(unit, rel):
                    problems.append(f"{unit.id}: {rel} is not an allowed output")
                elif not (wave.drafts / unit.id / rel).is_file():
                    problems.append(f"{unit.id}: the draft file {rel} is missing")
            if not entry.get("files"):
                problems.append(f"{unit.id}: drafted without files")
    for line in problems:
        print(line)
    drafted = sum(1 for u in record.get("units", {}).values() if u.get("status") == "drafted")
    print(
        f"wave {wave.name}: {drafted} drafted, {len(wave.units) - drafted} without a draft, {len(problems)} problem(s)"
    )
    return 1 if problems else 0


def cmd_apply(wave: Wave, step: str, root: Path) -> int:
    units = [unit for unit in wave.units if unit.step == step]
    if not units:
        print(f"wave {wave.name} has no unit for step {step}")
        return 1
    record = json.loads(wave.record.read_text(encoding="utf-8")) if wave.record.exists() else {"units": {}}
    missing = 0
    for unit in units:
        entry = record["units"].get(unit.id, {})
        if entry.get("status") != "drafted":
            print(f"{unit.id}: no draft ({entry.get('reason', 'the wave has no record')})")
            missing += 1
            continue
        for rel in entry["files"]:
            if not allowed_output(unit, rel):
                raise WaveError(f"{unit.id}: {rel} is not an allowed output")
            target = root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(wave.drafts / unit.id / rel, target)
            print(f"{unit.id}: copied {rel}")
        if entry.get("notes"):
            print(f"{unit.id}: the drafter left notes in {(wave.drafts / unit.id / 'NOTES.md').relative_to(wave.root)}")
    return 1 if missing else 0


def main(argv: list[str] | None = None, env: dict[str, str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("estimate", "run", "status", "check", "apply"):
        command = sub.add_parser(name)
        command.add_argument("--wave", required=True, type=Path)
        if name == "apply":
            command.add_argument("--step", required=True)
            command.add_argument("--root", type=Path)
    args = parser.parse_args(argv)
    env = dict(os.environ) if env is None else env
    try:
        wave = load_wave(args.wave)
        if args.command == "estimate":
            return cmd_estimate(wave)
        if args.command == "run":
            return cmd_run(wave, env)
        if args.command == "status":
            return cmd_status(wave, env)
        if args.command == "check":
            return cmd_check(wave)
        return cmd_apply(wave, args.step, (args.root or wave.root).resolve())
    except WaveError as err:
        print(f"batch_wave: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
