"""Exercise collection, execution and artifact validation for CI shards."""

import importlib.util
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "ci_test_shards", Path(__file__).resolve().parents[2] / "scripts/ci_test_shards.py"
)
shards = importlib.util.module_from_spec(spec)
spec.loader.exec_module(shards)


def test_partition_is_deterministic_and_uses_all_nodes(monkeypatch):
    monkeypatch.setattr(shards, "WEIGHTS", {"tests/a.py": "300", "tests/b.py": "200"})
    nodes = [
        "tests/test_catalog.py::test_c",
        "tests/a.py::test_a[1]",
        "tests/a.py::test_a[2]",
        "tests/b.py::test_b",
        "tests/new.py::test_new",
        "tests/z.py::test_z",
    ]
    result, totals = shards.partition(nodes, 2)
    assert result == shards.partition(list(reversed(nodes)), 2)[0]
    assert totals == [300, 252]
    assert set(sum(result.values(), [])) == set(nodes)
    assert any(set(result[str(i)]) >= set(nodes[1:3]) for i in range(2))
    changed, _ = shards.partition(nodes + ["tests/new.py::test_more"], 2)
    assert "tests/new.py::test_more" in sum(changed.values(), [])
    removed, _ = shards.partition([n for n in nodes if not n.startswith("tests/b.py")], 2)
    assert "tests/b.py::test_b" not in sum(removed.values(), [])
    with pytest.raises(ValueError, match="duplicate"):
        shards.partition(nodes + nodes[:1], 2)
    with pytest.raises(ValueError, match="catalog"):
        shards.partition(nodes[1:], 2)


def test_actual_collection_and_execution(tmp_path):
    case = tmp_path / "test_sample.py"
    case.write_text("""import pytest
@pytest.fixture(scope="module")
def ready():
    yield "ready"
@pytest.mark.parametrize("number", [1, 2])
def test_param(number, ready): assert number > 0 and ready == "ready"
@pytest.mark.skip(reason="sample skip")
def test_skip(): pass
@pytest.mark.xfail(reason="sample xfail", strict=True)
def test_xfail(): assert False
""")
    collection = shards.invoke_pytest(["--collect-only", str(case)])["collected"]
    assert len(collection) == 4
    outcomes = []
    for workers in ([], ["-n", "2"]):
        report = shards.invoke_pytest([*workers, str(case)])
        assert sorted(report["started"]) == sorted(collection)
        assert report["exitstatus"] == 0
        outcomes.append(sorted(report["outcomes"], key=lambda x: x["nodeid"]))
    assert outcomes[0] == outcomes[1]
    assert [(o["phase"], o["outcome"]) for o in outcomes[0]] == [("setup", "skipped"), ("call", "skipped")]
    assert "sample skip" in outcomes[0][0]["reason"]
    assert "sample xfail" in outcomes[0][1]["reason"]
    case.write_text("def test_failure(): assert False\n")
    with pytest.raises(ValueError, match="pytest failed"):
        shards.invoke_pytest([str(case)])
    case.unlink()
    with pytest.raises(ValueError, match="pytest failed"):
        shards.invoke_pytest([str(case)])


def test_artifact_identity_and_exact_execution():
    manifest = {"sha": "abc", "run_id": "12", "attempt": "1", "groups": 2, "shards": {"0": ["a::1", "a::2"]}}
    artifact = {k: manifest[k] for k in ("sha", "run_id", "attempt", "groups")}
    artifact.update(group="0", started=["a::1", "a::2"], outcomes=[], exitstatus=0)
    shards.validate_artifact(artifact, manifest, "0")
    for patch in (
        {"started": ["a::1"]},
        {"started": ["a::1", "a::1"]},
        {"started": ["a::1", "a::3"]},
        {"started": []},
        {"exitstatus": 1},
        {"run_id": "old"},
        {"attempt": "2"},
        {"sha": "old"},
        {"group": "1"},
    ):
        with pytest.raises(ValueError):
            shards.validate_artifact({**artifact, **patch}, manifest, "0")


def test_missing_artifact_and_stale_identity(tmp_path, monkeypatch, capsys):
    manifest = {
        "sha": "abc",
        "run_id": "12",
        "attempt": "1",
        "groups": 2,
        "shards": {"catalog": ["tests/test_catalog.py::x"], "0": ["a::x"], "1": ["b::x"]},
    }
    manifest["inventory"] = sum(manifest["shards"].values(), [])
    manifest["shards"], _ = shards.partition(manifest["inventory"], 2)
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    monkeypatch.setattr(shards, "sha", lambda: "abc")
    args = ["verify", "--dir", str(tmp_path), "--sha", "abc", "--run-id", "12", "--attempt", "1"]
    monkeypatch.setattr("sys.argv", ["ci_test_shards.py", *args])
    assert shards.main() == 1
    assert "missing or unexpected" in capsys.readouterr().err
    monkeypatch.setattr("sys.argv", ["ci_test_shards.py", *args[:-1], "2"])
    assert shards.main() == 1
    assert "identity" in capsys.readouterr().err


def test_verify_complete_and_rejects_tampering(tmp_path, monkeypatch):
    nodes = ["tests/test_catalog.py::test_one", "tests/a.py::test_a", "tests/b.py::test_b"]
    groups, totals = shards.partition(nodes, 2)
    manifest = {
        "sha": "abc",
        "run_id": "12",
        "attempt": "1",
        "groups": 2,
        "inventory": nodes,
        "shards": groups,
        "weights": totals,
    }
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    for group, members in groups.items():
        artifact = {k: manifest[k] for k in ("sha", "run_id", "attempt", "groups")}
        artifact.update(group=group, started=members, outcomes=[], exitstatus=0)
        path = tmp_path / ("catalog.json" if group == "catalog" else f"shard-{group}.json")
        path.write_text(json.dumps(artifact))
    monkeypatch.setattr(shards, "sha", lambda: "abc")
    monkeypatch.setattr(
        "sys.argv",
        ["ci_test_shards.py", "verify", "--dir", str(tmp_path), "--sha", "abc", "--run-id", "12", "--attempt", "1"],
    )
    assert shards.main() == 0
    extra = tmp_path / "shard-2.json"
    extra.write_text("{}")
    assert shards.main() == 1
    extra.unlink()
    manifest["inventory"].append("tests/missing.py::test_missing")
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    assert shards.main() == 1
