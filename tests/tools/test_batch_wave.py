"""The batch wave tool: requests, reply parsing, records, import of drafts. No test calls the vendor."""

import json

import pytest

GOOD_REPLY = """<<<FILE src/los/rules/ar02.py>>>
def evaluate():
    return "ok"
<<<END FILE>>>

<<<NOTES>>>
The specification does not say what a missing unit count means.
<<<END NOTES>>>"""

USAGE = {
    "input_tokens": 1000,
    "output_tokens": 500,
    "cache_creation_input_tokens": 0,
    "cache_read_input_tokens": 0,
}


class FakeProvider:
    """Stands in for the vendor. `replies` maps a unit id to (result type, stop reason, text)."""

    submitted = []

    def __init__(self, replies):
        self.replies = replies

    def submit(self, requests):
        FakeProvider.submitted.append(requests)
        return "batch_fake_1"

    def ended(self, batch_id):
        return True

    def cancel(self, batch_id):
        raise AssertionError("no cancel expected")

    def results(self, batch_id):
        for unit_id, (kind, stop, text) in self.replies.items():
            yield unit_id, kind, stop, text, USAGE if kind == "succeeded" else {}


@pytest.fixture
def wave(batch_wave, tmp_path):
    plan = tmp_path / "plans" / "demo"
    (plan / "waves").mkdir(parents=True)
    (tmp_path / "shared.md").write_text("Shared rules.\n", encoding="utf-8")
    (plan / "steps").mkdir()
    (plan / "steps" / "31-ar02.md").write_text("Step text.\n", encoding="utf-8")
    manifest = {
        "model": "claude-opus-5-5",
        "max_usd": 5,
        "system_files": ["shared.md"],
        "units": [
            {
                "id": "ar02-impl",
                "step": "31-ar02",
                "prompt": "Write the rule.",
                "context": ["plans/demo/steps/31-ar02.md"],
                "outputs": ["src/los/rules/ar02.py"],
            },
            {
                "id": "ar02-tests",
                "step": "31-ar02",
                "prompt": "Write the tests.",
                "outputs": ["tests/rules/test_ar02.py"],
            },
        ],
    }
    path = plan / "waves" / "rules.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    FakeProvider.submitted = []
    return batch_wave.load_wave(path)


def run(batch_wave, wave, replies, env=None):
    env = {"ANTHROPIC_API_KEY": "test-key-not-real"} if env is None else env
    return batch_wave.cmd_run(wave, env, provider_factory=lambda key: FakeProvider(replies), sleep=lambda s: None)


def test_requests_share_one_cached_system_prompt(batch_wave, wave):
    requests = batch_wave.build_requests(wave)
    assert [r["custom_id"] for r in requests] == ["ar02-impl", "ar02-tests"]
    assert requests[0]["params"]["system"] == requests[1]["params"]["system"]
    assert requests[0]["params"]["system"][-1]["cache_control"] == {"type": "ephemeral", "ttl": "1h"}
    assert "Step text." in requests[0]["params"]["messages"][0]["content"]
    assert "src/los/rules/ar02.py" in requests[0]["params"]["messages"][0]["content"]


def test_a_good_reply_becomes_a_draft_and_a_record(batch_wave, wave):
    replies = {"ar02-impl": ("succeeded", "end_turn", GOOD_REPLY), "ar02-tests": ("errored", "", "")}
    assert run(batch_wave, wave, replies) == 0
    record = json.loads(wave.record.read_text(encoding="utf-8"))
    assert record["units"]["ar02-impl"]["status"] == "drafted"
    assert record["units"]["ar02-tests"] == {"status": "no-draft", "reason": "errored"}
    assert (wave.drafts / "ar02-impl" / "src/los/rules/ar02.py").read_text(encoding="utf-8").startswith("def evaluate")
    assert "missing unit count" in (wave.drafts / "ar02-impl" / "NOTES.md").read_text(encoding="utf-8")
    assert record["cost_usd"] > 0
    assert batch_wave.cmd_check(wave) == 0


def test_a_second_run_does_not_submit_again(batch_wave, wave):
    replies = {"ar02-impl": ("succeeded", "end_turn", GOOD_REPLY)}
    run(batch_wave, wave, replies)
    run(batch_wave, wave, replies)
    assert len(FakeProvider.submitted) == 1


def test_a_stopped_run_continues_the_same_batch(batch_wave, wave):
    digest = batch_wave.requests_digest(batch_wave.build_requests(wave))
    wave.state.parent.mkdir(parents=True)
    wave.state.write_text(json.dumps({"batch_id": "batch_old", "requests_sha256": digest}), encoding="utf-8")
    run(batch_wave, wave, {"ar02-impl": ("succeeded", "end_turn", GOOD_REPLY)})
    assert FakeProvider.submitted == []
    assert "batch_old" in json.loads(wave.record.read_text(encoding="utf-8"))["note"]


@pytest.mark.parametrize(
    ("reply", "reason"),
    [
        (("succeeded", "max_tokens", GOOD_REPLY), "stop reason max_tokens"),
        (("succeeded", "refusal", ""), "stop reason refusal"),
        (("succeeded", "end_turn", "no blocks here"), "no file block"),
        (
            ("succeeded", "end_turn", GOOD_REPLY.replace("src/los/rules/ar02.py", "../../etc/passwd")),
            "not allowed",
        ),
        (
            ("succeeded", "end_turn", GOOD_REPLY.replace("src/los/rules/ar02.py", "pyproject.toml")),
            "not allowed",
        ),
    ],
)
def test_a_bad_reply_is_no_draft(batch_wave, wave, reply, reason):
    run(batch_wave, wave, {"ar02-impl": reply})
    entry = json.loads(wave.record.read_text(encoding="utf-8"))["units"]["ar02-impl"]
    assert entry["status"] == "no-draft"
    assert reason in entry["reason"]
    assert not (wave.drafts / "ar02-impl").exists()


def test_without_a_key_the_wave_is_skipped_and_the_plan_continues(batch_wave, wave):
    assert run(batch_wave, wave, {}, env={"LOS_BATCH_KEY_CMD": "false"}) == 0
    record = json.loads(wave.record.read_text(encoding="utf-8"))
    assert {u["status"] for u in record["units"].values()} == {"no-draft"}
    assert FakeProvider.submitted == []
    assert batch_wave.cmd_check(wave) == 0


def test_over_the_cost_cap_nothing_is_submitted(batch_wave, wave):
    (wave.root / "shared.md").write_text("x" * 20_000_000, encoding="utf-8")
    assert run(batch_wave, wave, {}) == 0
    assert FakeProvider.submitted == []
    assert "over the cap" in json.loads(wave.record.read_text(encoding="utf-8"))["note"]


def test_a_vendor_error_does_not_block_the_plan(batch_wave, wave):
    def broken(key):
        raise ConnectionError("network down")

    assert batch_wave.cmd_run(wave, {"ANTHROPIC_API_KEY": "test-key-not-real"}, provider_factory=broken) == 0
    assert "vendor error" in json.loads(wave.record.read_text(encoding="utf-8"))["note"]


def test_the_key_is_never_written(batch_wave, wave):
    leaking = GOOD_REPLY.replace('"ok"', '"test-key-not-real"')
    with pytest.raises(batch_wave.WaveError):
        run(batch_wave, wave, {"ar02-impl": ("succeeded", "end_turn", leaking)})


def test_apply_copies_the_drafts_of_one_step(batch_wave, wave, tmp_path):
    run(batch_wave, wave, {"ar02-impl": ("succeeded", "end_turn", GOOD_REPLY)})
    target = tmp_path / "worktree"
    assert batch_wave.cmd_apply(wave, "31-ar02", target) == 1  # the tests unit has no draft
    assert (target / "src/los/rules/ar02.py").is_file()
    assert batch_wave.cmd_apply(wave, "99-none", target) == 1


def test_check_fails_when_a_unit_is_not_in_the_record(batch_wave, wave):
    assert batch_wave.cmd_check(wave) == 1  # no record
    run(batch_wave, wave, {"ar02-impl": ("succeeded", "end_turn", GOOD_REPLY)})
    record = json.loads(wave.record.read_text(encoding="utf-8"))
    del record["units"]["ar02-tests"]
    wave.record.write_text(json.dumps(record), encoding="utf-8")
    assert batch_wave.cmd_check(wave) == 1


def test_patterns_expand_in_name_order_and_plain_paths_must_exist(batch_wave, tmp_path):
    (tmp_path / "src").mkdir()
    for name in ("b.py", "a.py", "c.txt"):
        (tmp_path / "src" / name).write_text(name, encoding="utf-8")
    assert batch_wave.expand(tmp_path, ("src/*.py", "src/a.py", "none/*.py")) == ["src/a.py", "src/b.py"]
    text = batch_wave.read_files(tmp_path, ("src/*.py",))
    assert text.index("FILE src/a.py") < text.index("FILE src/b.py")
    with pytest.raises(batch_wave.WaveError):
        batch_wave.expand(tmp_path, ("src/missing.py",))
    assert batch_wave.expand(tmp_path, ("?src/missing.py", "?src/b.py")) == ["src/b.py"]
