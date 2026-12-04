#!/usr/bin/env python3
"""Keep the specification in this repository and its public gist equal.

Run me when: the specification changed here or in the gist, or a gate must prove that the two copies are equal.

The specification lives in two places: `docs/spec/` in this repository (the working copy, changed through
pull requests) and a public GitHub gist (the published copy). This script copies one to the other and
writes a record of the copy, so that a check without a network can prove that the two were equal.

Commands:
  status   Compare the gist with the local file. Needs `gh` and a network. Exit 0 equal, 1 different.
  pull     Copy the gist to the local file and write the record. Use it when the owner edited the gist.
  push     Copy the local file to the gist and write the record. Only the operator runs it: it needs
           the `gh` login. It refuses when the gist changed after the last recorded copy, unless
           `--overwrite-gist` is given.
  check    No network. Exit 0 when the record holds the SHA-256 of the local file. A changed
           specification without a new `push` or `pull` fails this check.

Standard library only. The gist ID is public. No secret is read or written.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import subprocess
import sys
from pathlib import Path

GIST_ID = "52eb08c42e9eead4e39e08e4fe37d2dd"
GIST_FILE = "regulation-driven-loan-origination-requirements.md"
ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "docs" / "spec" / GIST_FILE
RECORD = ROOT / "docs" / "spec" / "gist-sync.json"


class SyncError(RuntimeError):
    """A failed call or a refused action. The message is safe to print."""


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def gh_api(args: list[str], body: dict | None = None) -> dict:
    """Call the GitHub REST API through `gh` and return the JSON answer."""
    cmd = ["gh", "api", *args]
    if body is not None:
        cmd += ["--input", "-"]
    try:
        done = subprocess.run(
            cmd,
            input=json.dumps(body) if body is not None else None,
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
    except FileNotFoundError:
        raise SyncError("the `gh` command is not installed") from None
    except subprocess.TimeoutExpired:
        raise SyncError("the `gh` command gave no answer in 120 seconds") from None
    if done.returncode != 0:
        raise SyncError(f"gh api failed: {done.stderr.strip()[:300]}")
    return json.loads(done.stdout)


def fetch_gist() -> tuple[bytes, str]:
    """Return the content of the gist file and the newest gist version."""
    gist = gh_api([f"gists/{GIST_ID}"])
    entry = gist["files"].get(GIST_FILE)
    if entry is None:
        raise SyncError(f"the gist has no file {GIST_FILE}")
    if entry.get("truncated"):
        raise SyncError("the gist file is truncated in the API answer; it is too large for this script")
    return entry["content"].encode("utf-8"), gist["history"][0]["version"]


def read_record() -> dict:
    if not RECORD.exists():
        return {}
    return json.loads(RECORD.read_text(encoding="utf-8"))


def write_record(direction: str, version: str, digest: str) -> None:
    record = {
        "direction": direction,
        "gist_file": GIST_FILE,
        "gist_id": GIST_ID,
        "gist_version": version,
        "spec_sha256": digest,
        "synced_on": datetime.date.today().isoformat(),
    }
    RECORD.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def cmd_status() -> int:
    remote, version = fetch_gist()
    local = SPEC.read_bytes() if SPEC.exists() else b""
    if remote == local:
        print(f"equal: gist version {version[:12]}, sha256 {sha256(local)[:12]}")
        return 0
    print(
        f"different: gist sha256 {sha256(remote)[:12]} ({len(remote)} bytes), "
        f"local sha256 {sha256(local)[:12]} ({len(local)} bytes)"
    )
    return 1


def cmd_pull() -> int:
    remote, version = fetch_gist()
    SPEC.parent.mkdir(parents=True, exist_ok=True)
    SPEC.write_bytes(remote)
    write_record("pull", version, sha256(remote))
    print(f"pulled gist version {version[:12]} to {SPEC.relative_to(ROOT)}")
    return 0


def cmd_push(overwrite_gist: bool) -> int:
    local = SPEC.read_bytes()
    remote, version = fetch_gist()
    if remote == local:
        write_record("push", version, sha256(local))
        print("the gist is already equal to the local file; the record is written")
        return 0
    recorded = read_record().get("gist_version")
    if recorded != version and not overwrite_gist:
        raise SyncError(
            "the gist changed after the last recorded copy. Run `pull` and merge, "
            "or run `push --overwrite-gist` to replace the gist."
        )
    answer = gh_api(
        ["-X", "PATCH", f"gists/{GIST_ID}"], body={"files": {GIST_FILE: {"content": local.decode("utf-8")}}}
    )
    write_record("push", answer["history"][0]["version"], sha256(local))
    print(f"pushed {SPEC.relative_to(ROOT)} to the gist; new version {answer['history'][0]['version'][:12]}")
    return 0


def cmd_check() -> int:
    record = read_record()
    if not record or not SPEC.exists():
        print("no record or no specification file")
        return 1
    digest = sha256(SPEC.read_bytes())
    if record.get("spec_sha256") != digest:
        print(
            "the specification changed after the last copy to or from the gist.\n"
            "The operator must run: python3 scripts/spec_sync.py push"
        )
        return 1
    print(f"ok: the record of {record.get('synced_on')} ({record.get('direction')}) matches the specification")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status")
    sub.add_parser("pull")
    sub.add_parser("push").add_argument("--overwrite-gist", action="store_true")
    sub.add_parser("check")
    args = parser.parse_args(argv)
    try:
        if args.command == "status":
            return cmd_status()
        if args.command == "pull":
            return cmd_pull()
        if args.command == "push":
            return cmd_push(args.overwrite_gist)
        return cmd_check()
    except SyncError as err:
        print(f"spec_sync: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
