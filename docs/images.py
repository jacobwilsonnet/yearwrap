"""Remakes the pictures in the README from the demo report.

    pip install playwright && playwright install chromium    (also needs ffmpeg)
    python docs/images.py
"""

import os
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from yearwrap import cli  # noqa: E402

BACK = "#1c0f22"
FPS, SECONDS, WIDE, TALL, GAP = 20, 11, 240, 427, 20
# For each phone in the animation: the first page, then when to press Next.
PHONES = [("cover", [.6, 4.0, 6.4, 8.4]), ("typing", [3.4, 6.6]), ("race", [6.9])]
STILLS = ["orbit", "emoji", "comeback", "double", "colors", "media", "tag", "when", "phrases", "summary"]
# Moves the CSS animations along with the pretend clock.
TICK = """ms => { for (const a of document.getAnimations()) { a.pause(); a.at = (a.at || 0) + ms; a.currentTime = a.at; } }"""


def open_page(browser, report, wide, tall, scale=1, motion="no-preference", at=0):
    page = browser.new_page(viewport={"width": wide, "height": tall + 76}, device_scale_factor=scale,
                            reduced_motion=motion, bypass_csp=True)
    if motion != "reduce":
        page.clock.install(time=0)
    page.goto("%s#%d" % (report.as_uri(), at))
    page.add_style_tag(content="body{background:%s!important}#stage{border-radius:26px!important}" % BACK)
    return page


def main():
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as playwright:
        folder = Path(folder)
        report = folder / "report.html"
        cli.main(["--demo", "--year", "2026", "--theme", "persimmon", "--no-open", "-o", str(report)],
                 datetime(2026, 12, 29, 12))
        browser = playwright.chromium.launch(executable_path=os.environ.get("CHROMIUM"))
        probe = open_page(browser, report, WIDE, TALL, motion="reduce")
        kinds = probe.evaluate("story.pages.map(page => page.kind)")
        probe.close()

        for number, (kind, turns) in enumerate(PHONES):
            page = open_page(browser, report, WIDE, TALL, at=kinds.index(kind) + 1 + bool(number))
            page.wait_for_selector(".page.show")
            page.clock.pause_at(page.evaluate("Date.now()") / 1000 + 1)
            if number:  # coming back from the next page plays this one from its start
                page.evaluate("document.getElementById('back').click()")
            clip = {"x": 0, "y": 22, "width": WIDE, "height": TALL}
            turns = [round(t * FPS) for t in turns]
            for frame in range(FPS * SECONDS):
                if frame in turns:
                    page.evaluate("document.getElementById('next').click()")
                page.clock.run_for(1000 // FPS)
                page.evaluate(TICK, 1000 // FPS)
                page.screenshot(path=folder / ("%d-%03d.png" % (number, frame)), clip=clip, animations="allow")
            page.close()
        inputs = [part for i in range(len(PHONES)) for part in ("-framerate", str(FPS), "-i", str(folder / ("%d-%%03d.png" % i)))]
        pad = "pad=%d:%d:%d:%d:color=%s" % (WIDE + GAP, TALL + 2 * GAP, GAP // 2, GAP, BACK.replace("#", "0x"))
        graph = "".join("[%d]%s[p%d];" % (i, pad, i) for i in range(len(PHONES)))
        graph += "".join("[p%d]" % i for i in range(len(PHONES))) + "hstack=%d,split[a][b];" % len(PHONES)
        graph += "[a]palettegen=max_colors=96:stats_mode=full[c];[b][c]paletteuse=dither=none:diff_mode=rectangle"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", graph, str(HERE / "demo.gif")], check=True)

        shots = []
        for kind in STILLS:
            page = open_page(browser, report, WIDE, TALL, scale=1.5, motion="reduce", at=kinds.index(kind) + 1)
            page.wait_for_timeout(300)
            shots.append(folder / (kind + ".png"))
            page.screenshot(path=shots[-1], clip={"x": 0, "y": 22, "width": WIDE, "height": TALL})
            page.close()
        sheet = browser.new_page(viewport={"width": 5 * (WIDE + GAP) + GAP, "height": 2 * (TALL + GAP) + GAP}, device_scale_factor=1.5)
        (folder / "sheet.html").write_text(
            "<body style='margin:0;padding:%dpx;background:%s;display:grid;gap:%dpx;grid-template-columns:repeat(5,%dpx)'>%s"
            % (GAP, BACK, GAP, WIDE, "".join("<img width=%d height=%d src=%s>" % (WIDE, TALL, shot.name) for shot in shots)))
        sheet.goto((folder / "sheet.html").as_uri())
        sheet.screenshot(path=HERE / "pages.png")

        # The picture that shows when someone shares a link to the repo.
        card = browser.new_page(viewport={"width": 1280, "height": 640})
        phones = []
        for number, kind in enumerate(["total", "bubbles", "typing"]):
            page = open_page(browser, report, WIDE, TALL, scale=1.5, motion="reduce", at=kinds.index(kind) + 1)
            page.wait_for_timeout(300)
            page.screenshot(path=folder / ("card-%d.png" % number), clip={"x": 0, "y": 22, "width": WIDE, "height": TALL})
            page.close()
            phones.append("<img src=card-%d.png style='position:absolute;width:%dpx;left:%dpx;top:%dpx'>"
                          % (number, WIDE, 500 + number * 256, 62 + (number % 2) * 88))
        (folder / "gabarito.woff2").write_bytes((HERE.parent / "yearwrap/assets/gabarito-latin.woff2").read_bytes())
        (folder / "card.html").write_text(
            "<style>@font-face{font-family:G;src:url(gabarito.woff2);font-weight:400 900}</style>"
            "<body style='margin:0;overflow:hidden;background:%s;color:#fff3f8;font-family:G'>%s"
            "<div style='position:absolute;left:64px;top:186px;width:400px'>"
            "<div style='font-size:92px;font-weight:900;line-height:1;margin-left:-4px'>yearwrap</div>"
            "<div style='font-size:35px;font-weight:600;line-height:1.22;margin-top:22px'>Your year in messages and calls, made on your own Mac</div>"
            "</div>" % (BACK, "".join(phones)))
        card.goto((folder / "card.html").as_uri())
        card.evaluate("document.fonts.ready.then(() => true)")
        card.screenshot(path=HERE / "social.png")
        browser.close()


if __name__ == "__main__":
    main()
