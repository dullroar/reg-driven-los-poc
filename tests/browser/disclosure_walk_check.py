from pathlib import Path
from tempfile import TemporaryDirectory

from tools import capture_screens as capture

capture.store_images = lambda *args: None
original = capture.Browser.run


def run(self, action):
    if action.verb == "click" and action.target == "Disclosures and tolerance for this credit request":
        target = self.page.get_by_role("link", name=action.target, exact=True)
        self.page.locator("body").click(position={"x": 1, "y": 1})
        for _ in range(160):
            self.page.keyboard.press("Tab")
            if target.evaluate("el => el === document.activeElement"):
                self.page.keyboard.press("Enter")
                self.settle()
                request_id = self.page.url.rsplit("/", 1)[-1]
                closing = self.page.get_by_role("link", name="Preview the Closing Disclosure", exact=True)
                self.page.locator("body").click(position={"x": 1, "y": 1})
                for _ in range(160):
                    self.page.keyboard.press("Tab")
                    if closing.evaluate("el => el === document.activeElement"):
                        self.page.keyboard.press("Enter")
                        self.settle()
                        assert "N-08-CD/preview" in self.page.url and request_id in self.page.url
                        self.page.go_back()
                        self.settle()
                        break
                else:
                    raise capture.WalkError("Keyboard could not reach the Closing Disclosure")
                return
        raise capture.WalkError("Keyboard could not reach the disclosure link")
    return original(self, action)


capture.Browser.run = run
for name in ("customer-service-rep", "loan-officer", "other-roles", "credit-analyst"):
    walk = capture.read_walk(Path("docs/job-aids/walks") / (name + ".json"))
    with TemporaryDirectory(prefix="t13-walk-") as folder:
        if not capture.run_with_new_server(walk, Path(folder)):
            raise SystemExit(1)
