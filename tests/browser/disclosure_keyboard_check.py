from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

from tools import capture_screens as capture


def keyboard_follow(page, text):
    target = page.get_by_role("link", name=text, exact=True)
    assert target.count() == 1, text
    for _ in range(300):
        page.keyboard.press("Tab")
        if target.evaluate("el => el === document.activeElement"):
            page.keyboard.press("Enter")
            page.wait_for_load_state("load")
            return
    raise AssertionError(f"Keyboard cannot reach {text}")


def run_walk(walk, base, work, root):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            agent = capture.Browser(page, base, work, [])
            agent.start_as("Examiner")
            agent.run(capture._action({"open": {"application": "A-2027-0014"}}, "setup"))
            agent.run(capture._action({"click": "Notices"}, "setup"))
            page.get_by_role("row").filter(has_text="Loan Estimate").filter(has_text="Open").get_by_role(
                "link", name="Open", exact=True
            ).first.click()
            page.wait_for_load_state("load")
            assert "Projected Payments" in page.locator("body").inner_text()
            keyboard_follow(page, "Disclosures and tolerance for this credit request")
            assert "Closing-cost tolerance" in page.locator("body").inner_text()
            request_id = page.url.rsplit("/", 1)[-1]
            keyboard_follow(page, "Open sent Closing Disclosure")
            body = page.locator("body").inner_text()
            assert "Summaries of Transactions" in body and "Cash to Close" in body
            assert "Disclosures and tolerance for this credit request" in body
            assert (
                page.get_by_role("link", name="Disclosures and tolerance for this credit request")
                .get_attribute("href")
                .endswith(request_id)
            )
            print(
                "PASS: 1280px keyboard navigation from sent complete Loan Estimate "
                "through tolerance to sent complete Closing Disclosure"
            )
            return True
        finally:
            browser.close()


capture.run_walk = run_walk
walk = capture.Walk("booked-keyboard", ())
with TemporaryDirectory(prefix="t13-booked-") as folder:
    if not capture.run_with_new_server(walk, Path(folder)):
        raise SystemExit(1)
