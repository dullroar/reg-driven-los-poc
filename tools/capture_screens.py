#!/usr/bin/env python3
"""Run the walk of a job aid in a real browser and store the screen images.

Run me when: I wrote or changed a walk or a job aid, a screen changed, or a step gate names this tool.

Usage (from the repository root):
  python3 scripts/dev.py run -- python tools/capture_screens.py --walk NAME [--url ADDRESS]
  python3 scripts/dev.py run -- python tools/capture_screens.py --all [--url ADDRESS]
  python3 scripts/dev.py run -- python tools/capture_screens.py --check

The form of a walk file is in `docs/job-aids/README.md`.

For each walk, the tool makes a new demonstration database in a temporary folder, starts the server on a free
port of 127.0.0.1, runs the tasks in order in Chromium with no window, and stops the server. With `--url`, the
tool uses a server that runs and makes no database. `--check` starts no browser and no server.

Exit 0 when each walk or each check passes, else 1.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = "sample"  # the walk that proves the tool. No job aid names its images.
WIDTH, HEIGHT = 1280, 900
ACTION_SECONDS = 15
PREPARE_SECONDS = 600
SERVER_SECONDS = 60
PAGE_TEXT_LIMIT = 6000
NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
# The first key names the action. The other keys: (the keys that it needs, the keys that it can have).
ACTIONS = {
    "start_as": (set(), set()),
    "open": (set(), set()),
    "click": (set(), {"within", "number"}),
    "fill": ({"value"}, {"within", "number"}),
    "select": ({"value"}, {"within", "number"}),
    "check": (set(), {"within", "number"}),
    "expect": (set(), set()),
    "expect_not": (set(), set()),
    "shot": ({"caption"}, set()),
}
# The parts of a page that `within` can name.
CONTAINERS = "header, nav, main, footer, section, article, fieldset, form, details, table, tr, li, div"
IMAGE_LINK = re.compile(r"!\[[^\]]*\]\(\s*(?:<([^>]*)>|([^)\s]+))")


class WalkError(Exception):
    """A walk file is not valid, or an action of a walk failed."""


@dataclass(frozen=True)
class Action:
    verb: str
    data: dict

    @property
    def target(self):
        return self.data[self.verb]

    def __str__(self) -> str:
        return json.dumps(self.data, ensure_ascii=False)


@dataclass(frozen=True)
class Task:
    title: str
    actions: tuple[Action, ...]


@dataclass(frozen=True)
class Walk:
    name: str
    tasks: tuple[Task, ...]

    def image_names(self) -> list[str]:
        """The file names of the images, in the order of the `shot` actions."""
        shots = [action.target for task in self.tasks for action in task.actions if action.verb == "shot"]
        return [f"{number:02d}-{name}.png" for number, name in enumerate(shots, start=1)]


def walks_folder(root: Path) -> Path:
    return root / "docs" / "job-aids" / "walks"


def images_folder(root: Path, walk: str) -> Path:
    return root / "docs" / "job-aids" / "images" / walk


# --- the reader of a walk file ---------------------------------------------------------------------------


def _text(value, what: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise WalkError(f"{what} must be a text that is not empty")
    return value


def _action(data, where: str) -> Action:
    if not isinstance(data, dict):
        raise WalkError(f"{where}: an action must be an object")
    verbs = [key for key in data if key in ACTIONS]
    if len(verbs) != 1:
        raise WalkError(f"{where}: an action must name one of: {', '.join(ACTIONS)}")
    verb = verbs[0]
    needed, possible = ACTIONS[verb]
    other = set(data) - {verb}
    if missing := needed - other:
        raise WalkError(f"{where}: `{verb}` needs the key `{sorted(missing)[0]}`")
    if unknown := other - needed - possible:
        raise WalkError(f"{where}: `{verb}` does not have the key `{sorted(unknown)[0]}`")
    target = data[verb]
    if verb == "open":
        if isinstance(target, dict):
            if set(target) != {"application"}:
                raise WalkError(f"{where}: `open` takes an address or an object with the key `application`")
            _text(target["application"], f"{where}: the application number")
        elif not _text(target, f"{where}: the address").startswith("/"):
            raise WalkError(f"{where}: an address starts with `/`")
    else:
        _text(target, f"{where}: the value of `{verb}`")
    if verb == "shot":
        if not NAME.fullmatch(target):
            raise WalkError(f"{where}: the name of an image has small letters, digits and `-` only: {target!r}")
        _text(data["caption"], f"{where}: the caption")
    if "value" in data and not isinstance(data["value"], str):
        raise WalkError(f"{where}: `value` must be a text")
    if "within" in data:
        _text(data["within"], f"{where}: `within`")
    if "number" in data and (type(data["number"]) is not int or data["number"] < 1):
        raise WalkError(f"{where}: `number` must be a whole number of 1 or more")
    return Action(verb, data)


def read_walk(path: Path) -> Walk:
    """Read one walk file. Raise WalkError when it is not valid."""
    name = path.stem
    if not NAME.fullmatch(name):
        raise WalkError(f"{path.name}: the name of a walk has small letters, digits and `-` only")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise WalkError(f"{path.name}: cannot read the file: {error}") from error
    if not isinstance(data, list) or not data:
        raise WalkError(f"{path.name}: a walk is a list of tasks that is not empty")
    tasks = []
    shots: set[str] = set()
    for number, item in enumerate(data, start=1):
        where = f"{path.name}, task {number}"
        if not isinstance(item, dict) or set(item) != {"title", "actions"}:
            raise WalkError(f"{where}: a task has the keys `title` and `actions`")
        title = _text(item["title"], f"{where}: the title")
        if not isinstance(item["actions"], list) or not item["actions"]:
            raise WalkError(f"{where}: `actions` must be a list that is not empty")
        actions = tuple(_action(entry, f"{where}, action {i}") for i, entry in enumerate(item["actions"], start=1))
        for action in actions:
            if action.verb == "shot":
                if action.target in shots:
                    raise WalkError(f"{where}: two images have the name {action.target!r}")
                shots.add(action.target)
        tasks.append(Task(title, actions))
    return Walk(name, tuple(tasks))


# --- the rules of --check --------------------------------------------------------------------------------


def walk_of_job_aid(path: Path) -> str:
    """`Job Aid-Loan Officer.md` has the walk `loan-officer`."""
    return path.stem.removeprefix("Job Aid-").strip().lower().replace(" ", "-")


def images_of_job_aid(path: Path) -> list[str]:
    """The images that a job aid names, as paths below `docs/job-aids`."""
    links = IMAGE_LINK.findall(path.read_text(encoding="utf-8"))
    return [urllib.parse.unquote(first or second).removeprefix("./") for first, second in links]


def check(root: Path) -> list[str]:
    """Return one sentence for each fault of the walks, the job aids and the images."""
    problems: list[str] = []
    walk_files = sorted(walks_folder(root).glob("*.json"))
    made: dict[str, str] = {}  # image path below docs/job-aids -> walk
    for path in walk_files:
        try:
            walk = read_walk(path)
        except WalkError as error:
            problems.append(str(error))
            continue
        for image in walk.image_names():
            made[f"images/{walk.name}/{image}"] = walk.name
            if not (images_folder(root, walk.name) / image).is_file():
                problems.append(f"{path.name}: the image images/{walk.name}/{image} does not exist")
    named: set[str] = set()
    walk_names = {path.stem for path in walk_files}
    for aid in sorted((root / "docs" / "job-aids").glob("Job Aid-*.md")):
        if walk_of_job_aid(aid) not in walk_names:
            problems.append(f"{aid.name}: the job aid has no walk walks/{walk_of_job_aid(aid)}.json")
        for image in images_of_job_aid(aid):
            named.add(image)
            if image not in made:
                problems.append(f"{aid.name}: no walk makes the image {image}")
    for image, walk_name in made.items():
        if walk_name != SAMPLE and image not in named:
            problems.append(f"{walk_name}.json: no job aid names the image {image}")
    return problems


# --- the browser -----------------------------------------------------------------------------------------


def _plain(text: str) -> str:
    return " ".join(text.split())


class Browser:
    """The actions of a walk on one page. Each thing is found by the text that a person sees."""

    def __init__(self, page, base: str, images: Path, image_names: list[str]):
        self.page = page
        self.base = base
        self.images = images
        self.image_names = iter(image_names)
        self.pending: set = set()
        page.on("request", lambda request: self.pending.add(request))
        page.on("requestfinished", lambda request: self.pending.discard(request))
        page.on("requestfailed", lambda request: self.pending.discard(request))

    def settle(self) -> None:
        """Wait until the page that an act asked for is complete."""
        end = time.monotonic() + ACTION_SECONDS
        while True:
            self.page.wait_for_timeout(250)
            if not self.pending:
                break
            if time.monotonic() > end:
                raise WalkError("the page did not finish to load")
        self.page.wait_for_load_state("load")

    def goto(self, address: str) -> None:
        response = self.page.goto(self.base + address)
        if response is not None and response.status >= 400:
            raise WalkError(f"the server answered {response.status} for {address}")
        self.settle()

    def find(self, target, what: str, within: str | None = None, number: int | None = None):
        """Return the one visible element of `target`.

        `within` names a text of the smallest part of the page that holds the element. `number` takes one of
        several elements, from 1.
        """
        end = time.monotonic() + ACTION_SECONDS
        while True:
            found = self._inside(target, within) if within else [target.locator("visible=true")]
            count = sum(locator.count() for locator in found)
            if count >= (number or 1) or time.monotonic() > end:
                break
            self.page.wait_for_timeout(250)
        place = f" within {within!r}" if within else ""
        if count == 0:
            raise WalkError(f"the page has no {what}{place}")
        if number is None and count > 1:
            raise WalkError(f"the page has {count} of {what}{place}. Add `within` or `number`")
        position = (number or 1) - 1
        for locator in found:
            size = locator.count()
            if position < size:
                return locator.nth(position)
            position -= size
        raise WalkError(f"the page has only {count} of {what}{place}")

    def _inside(self, target, within: str) -> list:
        holds = self.page.locator(CONTAINERS).filter(has_text=within).filter(has=target)
        result = []
        for index in range(holds.count()):
            part = holds.nth(index)
            # Keep only the smallest parts: a part that holds no other part with the same two things.
            if part.locator(CONTAINERS).filter(has_text=within).filter(has=target).count() == 0:
                result.append(part.locator(target).locator("visible=true"))
        return result

    def run(self, action: Action) -> None:
        page, target = self.page, action.target
        within, number = action.data.get("within"), action.data.get("number")
        if action.verb == "start_as":
            self.start_as(target)
        elif action.verb == "open":
            if isinstance(target, dict):
                application = target["application"]
                self.goto("/applications?q=" + urllib.parse.quote(application))
                link = page.get_by_role("link", name=application, exact=True)
                self.find(link, f"application {application!r}").click()
                self.settle()
            else:
                self.goto(target)
        elif action.verb == "click":
            summary = page.locator("summary").filter(has_text=re.compile(rf"^\s*{re.escape(target)}\s*$"))
            things = (
                page.get_by_role("link", name=target, exact=True)
                .or_(page.get_by_role("button", name=target, exact=True))
                .or_(summary)
            )
            self.find(things, f"link or button {target!r}", within, number).click()
            self.settle()
        elif action.verb in ("fill", "select", "check"):
            field = self.find(page.get_by_label(target, exact=True), f"field {target!r}", within, number)
            if action.verb == "fill":
                field.fill(action.data["value"])
            elif action.verb == "select":
                field.select_option(label=action.data["value"])
            else:
                field.check()
            self.settle()
        elif action.verb == "expect":
            end = time.monotonic() + ACTION_SECONDS
            while _plain(target) not in self.visible_text():
                if time.monotonic() > end:
                    raise WalkError(f"the page does not hold the text {target!r}")
                page.wait_for_timeout(250)
        elif action.verb == "expect_not":
            if _plain(target) in self.visible_text():
                raise WalkError(f"the page holds the text {target!r}")
        elif action.verb == "shot":
            self.images.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=self.images / next(self.image_names), full_page=True)

    def start_as(self, who: str) -> None:
        """Sign in on the start page as a user (display name) or as the first user of a role (label)."""
        self.goto("/start")
        page = self.page
        button = page.get_by_role("button", name=f"Start as {who}", exact=True)
        if button.count() == 0:
            tile = page.locator("section").filter(has=page.get_by_role("heading", name=who, exact=True))
            button = tile.get_by_role("button")
        if button.count() == 0:
            button = page.get_by_role("listitem").filter(has_text=who).get_by_role("button")
        if button.count() == 0:
            raise WalkError(f"the start page has no role and no user {who!r}")
        button.first.click()
        self.settle()

    def visible_text(self) -> str:
        return _plain(self.page.locator("body").inner_text())


def run_walk(walk: Walk, base: str, work: Path, root: Path) -> bool:
    """Run the tasks of a walk on the server at `base`. Store the images only when each action passes."""
    from playwright.sync_api import Error, sync_playwright

    new_images = work / "images"
    with sync_playwright() as playwright:
        chromium = playwright.chromium.launch(headless=True)
        try:
            page = chromium.new_page(viewport={"width": WIDTH, "height": HEIGHT})
            page.set_default_timeout(ACTION_SECONDS * 1000)
            browser = Browser(page, base, new_images, walk.image_names())
            for task in walk.tasks:
                print(f"{walk.name}: {task.title}", flush=True)
                for action in task.actions:
                    try:
                        browser.run(action)
                    except (WalkError, Error) as error:
                        report_failure(walk, task, action, error, page, work)
                        return False
        finally:
            chromium.close()
    store_images(new_images, images_folder(root, walk.name), walk.image_names())
    return True


def report_failure(walk: Walk, task: Task, action: Action, error: Exception, page, work: Path) -> None:
    print(f"\n{walk.name}: the walk failed.")
    print(f"  Task:    {task.title}")
    print(f"  Action:  {action}")
    print(f"  Cause:   {error}")
    print(f"  Address: {page.url}")
    try:
        text = page.locator("body").inner_text()
        image = work / "failure.png"
        page.screenshot(path=image, full_page=True)
    except Exception as second:  # the report of the failure must not hide the failure
        print(f"  The tool cannot read the page: {second}")
        return
    print(f"  Image:   {image}")
    print("  Visible text of the page:")
    print(text[:PAGE_TEXT_LIMIT])


def store_images(source: Path, target: Path, names: list[str]) -> None:
    """Replace the images of a walk. An image that the walk no longer makes goes away."""
    if target.is_dir():
        for old in target.glob("*.png"):
            old.unlink()
    for name in names:
        target.mkdir(parents=True, exist_ok=True)
        shutil.move(source / name, target / name)
        print(f"  stored {target.name}/{name}")


# --- the demonstration server ----------------------------------------------------------------------------


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def _los(*args: str) -> list[str]:
    return [sys.executable, "-c", "import sys; from los.cli import main; sys.exit(main())", *args]


def _environment() -> dict[str, str]:
    env = dict(os.environ)
    env.pop("LOS_DB", None)
    env.pop("LOS_ID_SEED", None)
    env["LOS_DOCS_DIR"] = str(ROOT / "docs" / "job-aids")
    return env


def _wait_for(server: subprocess.Popen, address: str) -> bool:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    end = time.monotonic() + SERVER_SECONDS
    while time.monotonic() < end and server.poll() is None:
        try:
            with opener.open(address, timeout=5):
                return True
        except OSError:
            time.sleep(0.2)
    return False


def run_with_new_server(walk: Walk, work: Path) -> bool:
    """Make a demonstration database in `work`, serve it on a free port, run the walk, stop the server."""
    database = str(work / "demo.sqlite3")
    env = _environment()
    print(f"{walk.name}: making a new demonstration database. Wait.", flush=True)
    prepared = subprocess.run(
        _los("demo", "--db", database, "--prepare-only"),
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=PREPARE_SECONDS,
        check=False,
    )
    if prepared.returncode:
        print(f"{walk.name}: `los demo --prepare-only` failed:\n{prepared.stdout}{prepared.stderr}")
        return False
    port = free_port()
    base = f"http://127.0.0.1:{port}"
    log = work / "server.log"
    with log.open("w", encoding="utf-8") as output:
        server = subprocess.Popen(
            _los("demo", "--db", database, "--host", "127.0.0.1", "--port", str(port)),
            cwd=ROOT,
            # A fixed sequence of IDs for the records of the walk. Thus a second run gives the same images.
            env={**env, "LOS_ID_SEED": f"walk-{walk.name}"},
            stdout=output,
            stderr=subprocess.STDOUT,
        )
        try:
            if not _wait_for(server, base + "/start"):
                print(f"{walk.name}: the server did not start:\n{log.read_text(encoding='utf-8')}")
                return False
            return run_walk(walk, base, work, ROOT)
        finally:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()


def capture(walk: Walk, url: str | None) -> bool:
    """Run one walk. Keep the temporary folder only when the walk fails."""
    work = Path(tempfile.mkdtemp(prefix=f"walk-{walk.name}-"))
    passed = False
    try:
        passed = run_walk(walk, url.rstrip("/"), work, ROOT) if url else run_with_new_server(walk, work)
    finally:
        if passed:
            shutil.rmtree(work, ignore_errors=True)
        else:
            print(f"{walk.name}: the temporary folder stays: {work}")
    if passed:
        print(f"{walk.name}: the walk passed.")
    return passed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run job aid walks in a browser and store the screen images.")
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("--walk", metavar="NAME", help="run one walk of docs/job-aids/walks")
    what.add_argument("--all", action="store_true", help="run each walk")
    what.add_argument("--check", action="store_true", help="check walks, job aids and images. No browser")
    parser.add_argument("--url", metavar="ADDRESS", help="use a server that runs. The tool makes no database")
    args = parser.parse_args(argv)

    if args.check:
        if args.url:
            parser.error("--check does not use --url")
        problems = check(ROOT)
        for problem in problems:
            print(problem)
        print(f"capture_screens --check: {len(problems)} problems")
        return 1 if problems else 0

    folder = walks_folder(ROOT)
    if args.all:
        paths = sorted(folder.glob("*.json"))
    else:
        if not NAME.fullmatch(args.walk) or not (folder / f"{args.walk}.json").is_file():
            print(f"capture_screens: there is no walk {args.walk!r} in {folder.relative_to(ROOT)}")
            return 1
        paths = [folder / f"{args.walk}.json"]
    try:
        walks = [read_walk(path) for path in paths]  # find each fault of a file before the first browser
    except WalkError as error:
        print(f"capture_screens: {error}")
        return 1
    failed = [walk.name for walk in walks if not capture(walk, args.url)]
    if failed:
        print(f"capture_screens: {len(failed)} of {len(walks)} walks failed: {', '.join(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
