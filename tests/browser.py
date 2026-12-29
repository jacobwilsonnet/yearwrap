"""Opens the demo report in real browsers and walks through every page.

    pip install playwright && playwright install chromium webkit
    python tests/browser.py chromium webkit

WebKit is the engine inside Safari. Set CHROMIUM to use a Chromium you already have.
"""

import os
import struct
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from playwright.sync_api import TimeoutError, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from yearwrap import cli  # noqa: E402

OUTSIDE = """() => {
  const stage = document.getElementById('stage').getBoundingClientRect(), page = document.querySelector('.page.show'), found = [];
  const walker = document.createTreeWalker(page, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const range = document.createRange(); range.selectNodeContents(walker.currentNode);
    for (const box of range.getClientRects())
      if (walker.currentNode.data.trim() && (box.left < stage.left || box.right > stage.right + 1 || box.bottom > stage.bottom + 1)) found.push(walker.currentNode.data);
  }
  const box = selector => page.querySelector(selector)?.getBoundingClientRect(), title = box('.title'), next = box('.title + p, .title + .stack');
  if (title && next && next.top < title.bottom - 1 && next.bottom > title.top) found.push('under the title');
  return found;
}"""


def check(browser, report, problems):
    def opened(motion):
        page = browser.new_page(viewport={"width": 390, "height": 780}, reduced_motion=motion)
        page.on("pageerror", lambda error: problems.append("error: %s" % error))
        page.on("console", lambda message: message.type == "error" and problems.append("console: " + message.text))
        page.on("request", lambda request: request.url.startswith("http") and problems.append("request: " + request.url))
        page.goto(report.as_uri())
        page.wait_for_selector(".page.show")
        return page

    # Without animation: every page is complete at once, its text fits, and it saves.
    page = opened("reduce")
    count = page.locator(".page").count()
    for number in range(1, count + 1):
        where = "page %d: " % number
        if page.evaluate("location.hash") != "#%d" % number:
            problems.append(where + "didn't open")
        problems += [where + "text out of place: " + text for text in page.evaluate(OUTSIDE)]
        page.evaluate("document.getElementById('save').disabled = false")  # no need to wait for "Saved" to clear
        try:
            with page.expect_download() as download:
                page.click("#save")
            size = struct.unpack(">II", Path(download.value.path()).read_bytes()[16:24])
            if size != (1080, 1920):
                problems.append(where + "saved as %d by %d" % size)
        except TimeoutError:
            problems.append(where + "no image; the button says '%s'" % page.inner_text("#save"))
            break
        page.wait_for_timeout(200)  # Chromium drops downloads after ten in a second
        page.keyboard.press("ArrowRight")
    page.close()

    # With animation: every transition runs, and only one page is left showing.
    page = opened("no-preference")
    for number in range(2, count + 1):
        page.keyboard.press("ArrowRight")
        page.wait_for_timeout(1500)
        if page.locator(".page.show").count() != 1 or page.locator(".cover").count():
            problems.append("page %d: the transition didn't finish" % number)
    page.keyboard.press("Home")
    for _ in range(count):  # skipping ahead faster than the transitions
        page.keyboard.press("ArrowRight")
    page.wait_for_timeout(1500)
    if page.evaluate("location.hash") != "#%d" % count or page.locator(".page.show").count() != 1:
        problems.append("skipping ahead got stuck")
    page.close()
    return count


def main(names):
    failed = False
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as playwright:
        report = Path(folder) / "report.html"
        cli.main(["--demo", "--year", "2026", "--no-open", "-o", str(report)], datetime(2026, 12, 29, 12))
        for name in names:
            path = os.environ.get("CHROMIUM") if name == "chromium" else None
            browser, problems = getattr(playwright, name).launch(executable_path=path), []
            count = check(browser, report, problems)
            browser.close()
            print("%s: %d pages, %s" % (name, count, "%d problems" % len(problems) if problems else "all fine"))
            print("".join("  %s\n" % problem for problem in problems), end="")
            failed = failed or bool(problems)
    return failed


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or ["chromium", "webkit"]))
