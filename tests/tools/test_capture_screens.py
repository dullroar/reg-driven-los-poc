"""The parts of `tools/capture_screens.py` that need no browser: the reader, the rules of --check, the images."""

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def tool(script):
    return script("tools/capture_screens.py")


def _walk(*actions):
    return [{"title": "A task", "actions": list(actions)}]


def _shot(name):
    return {"shot": name, "caption": "A page"}


def _write_walk(root: Path, name: str, data) -> Path:
    path = root / "docs" / "job-aids" / "walks" / f"{name}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    return path


def _write_image(root: Path, walk: str, name: str) -> None:
    path = root / "docs" / "job-aids" / "images" / walk / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"png")


def _write_aid(root: Path, role: str, *images: str) -> None:
    path = root / "docs" / "job-aids" / f"Job Aid-{role}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(f"![A page]({image})" for image in images), encoding="utf-8")


def test_the_reader_reads_each_action(tool, tmp_path):
    actions = [
        {"start_as": "Loan Officer"},
        {"open": "/start"},
        {"open": {"application": "A-2027-0001"}},
        {"click": "Save", "within": "Pricing", "number": 2},
        {"fill": "Amount", "value": ""},
        {"select": "Status", "value": "All"},
        {"check": "My applications"},
        {"expect": "Saved"},
        {"expect_not": "Error"},
        _shot("list"),
    ]
    walk = tool.read_walk(_write_walk(tmp_path, "loan-officer", _walk(*actions)))

    assert walk.name == "loan-officer"
    assert [task.title for task in walk.tasks] == ["A task"]
    assert [action.verb for action in walk.tasks[0].actions] == [next(iter(action)) for action in actions]


@pytest.mark.parametrize(
    "data",
    [
        "not json",
        [],
        {"tasks": []},
        [{"title": "No actions", "actions": []}],
        [{"actions": [{"open": "/start"}]}],
        _walk("click"),
        _walk({"press": "Save"}),
        _walk({"click": "Save", "expect": "Saved"}),
        _walk({"click": ""}),
        _walk({"click": "Save", "value": "x"}),
        _walk({"click": "Save", "number": 0}),
        _walk({"click": "Save", "within": ""}),
        _walk({"open": "start"}),
        _walk({"open": {"number": "A-2027-0001"}}),
        _walk({"fill": "Amount"}),
        _walk({"fill": "Amount", "value": 5}),
        _walk({"shot": "list"}),
        _walk(_shot("Bad Name")),
        _walk(_shot("../x")),
        _walk(_shot("list"), _shot("list")),
    ],
)
def test_the_reader_refuses_a_file_that_is_not_valid(tool, tmp_path, data):
    with pytest.raises(tool.WalkError):
        tool.read_walk(_write_walk(tmp_path, "bad", data))


def test_the_images_have_the_order_of_the_walk_in_their_names(tool, tmp_path):
    data = [
        {"title": "One", "actions": [_shot("start")]},
        {"title": "Two", "actions": [{"open": "/start"}, _shot("list")]},
    ]
    walk = tool.read_walk(_write_walk(tmp_path, "examiner", data))

    assert walk.image_names() == ["01-start.png", "02-list.png"]


def test_a_job_aid_names_its_walk(tool):
    assert tool.walk_of_job_aid(Path("Job Aid-Customer Service Rep.md")) == "customer-service-rep"


def _good_tree(root: Path) -> None:
    _write_walk(root, "loan-officer", _walk(_shot("start")))
    _write_image(root, "loan-officer", "01-start.png")
    _write_aid(root, "Loan Officer", "images/loan-officer/01-start.png")


def test_check_accepts_walks_job_aids_and_images_that_agree(tool, tmp_path):
    _good_tree(tmp_path)

    assert tool.check(tmp_path) == []


def test_check_reports_a_walk_file_that_is_not_valid(tool, tmp_path):
    _good_tree(tmp_path)
    _write_walk(tmp_path, "broken", "[")

    assert any("broken.json: cannot read" in problem for problem in tool.check(tmp_path))


def test_check_reports_an_image_that_no_walk_makes(tool, tmp_path):
    _good_tree(tmp_path)
    _write_aid(tmp_path, "Loan Officer", "images/loan-officer/01-start.png", "images/loan-officer/02-gone.png")

    assert tool.check(tmp_path) == ["Job Aid-Loan Officer.md: no walk makes the image images/loan-officer/02-gone.png"]


def test_check_reports_an_image_that_no_job_aid_names(tool, tmp_path):
    _good_tree(tmp_path)
    _write_walk(tmp_path, "loan-officer", _walk(_shot("start"), _shot("list")))
    _write_image(tmp_path, "loan-officer", "02-list.png")

    assert tool.check(tmp_path) == ["loan-officer.json: no job aid names the image images/loan-officer/02-list.png"]


def test_check_reports_an_image_file_that_does_not_exist(tool, tmp_path):
    _good_tree(tmp_path)
    (tmp_path / "docs" / "job-aids" / "images" / "loan-officer" / "01-start.png").unlink()

    assert tool.check(tmp_path) == ["loan-officer.json: the image images/loan-officer/01-start.png does not exist"]


def test_check_reports_a_job_aid_with_no_walk(tool, tmp_path):
    _write_aid(tmp_path, "Appraiser")

    assert tool.check(tmp_path) == ["Job Aid-Appraiser.md: the job aid has no walk walks/appraiser.json"]


def test_the_walk_sample_needs_no_job_aid(tool, tmp_path):
    _write_walk(tmp_path, "sample", _walk(_shot("start")))
    _write_image(tmp_path, "sample", "01-start.png")

    assert tool.check(tmp_path) == []


def test_new_images_replace_the_old_images_of_a_walk(tool, tmp_path):
    source, target = tmp_path / "new", tmp_path / "images" / "examiner"
    source.mkdir()
    (source / "01-start.png").write_bytes(b"new")
    target.mkdir(parents=True)
    (target / "01-old.png").write_bytes(b"old")

    tool.store_images(source, target, ["01-start.png"])

    assert sorted(path.name for path in target.iterdir()) == ["01-start.png"]


def test_each_walk_of_the_repository_is_valid(tool):
    for path in sorted(tool.walks_folder(ROOT).glob("*.json")):
        tool.read_walk(path)


def test_a_walk_that_does_not_exist_gives_exit_code_1(tool, capsys):
    assert tool.main(["--walk", "no-such-walk"]) == 1
    assert "there is no walk" in capsys.readouterr().out


def test_only_the_server_of_a_walk_gets_a_seed_for_its_ids(tool, tmp_path, monkeypatch):
    # The seed gives the same IDs to the records of each run of the walk. The portfolio has its own fixed IDs.
    seen = {}

    class Prepared:
        returncode = 0
        stdout = stderr = ""

    class Server:
        def terminate(self):
            pass

        def wait(self, timeout=None):
            return 0

    def prepare(command, **options):
        seen["prepare"] = options["env"]
        return Prepared()

    def serve(command, **options):
        seen["serve"] = options["env"]
        return Server()

    monkeypatch.setenv("LOS_ID_SEED", "a seed from before")
    monkeypatch.setattr(tool.subprocess, "run", prepare)
    monkeypatch.setattr(tool.subprocess, "Popen", serve)
    monkeypatch.setattr(tool, "_wait_for", lambda server, address: True)
    monkeypatch.setattr(tool, "run_walk", lambda walk, base, work, root: True)
    walk = tool.read_walk(_write_walk(tmp_path, "a-walk", _walk(_shot("page"))))
    assert tool.run_with_new_server(walk, tmp_path)
    assert seen["serve"]["LOS_ID_SEED"] == "walk-a-walk"
    assert "LOS_ID_SEED" not in seen["prepare"]
