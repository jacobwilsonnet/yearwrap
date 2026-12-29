"""Builds the live demo: python docs/site.py FOLDER"""

import shutil
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from yearwrap import cli  # noqa: E402

URL = "https://jacobwilsonnet.github.io/yearwrap/"
ABOUT = "Your year in messages and calls, as an animated story made on your own Mac. This demo uses invented data."
HEAD = """<title>yearwrap demo</title>
<meta name="description" content="%(about)s">
<meta property="og:title" content="yearwrap">
<meta property="og:description" content="%(about)s">
<meta property="og:type" content="website">
<meta property="og:url" content="%(url)s">
<meta property="og:image" content="%(url)ssocial.png">
<meta name="twitter:card" content="summary_large_image">
""" % {"about": ABOUT, "url": URL}

folder = Path(sys.argv[1])
folder.mkdir(parents=True, exist_ok=True)
year = 2026
code = cli.main(["--demo", "--year", str(year), "--no-open", "-o", str(folder / "index.html")], datetime(year, 12, 29, 12))
page = (folder / "index.html").read_text("utf-8")
title = "<title>Yearwrap %d</title>" % year
if code or page.count(title) != 1:
    sys.exit("The demo report didn't come out as expected")
(folder / "index.html").write_text(page.replace(title, HEAD), "utf-8")
(folder / "index.html").chmod(0o644)  # reports are private by default; this one is public
shutil.copy(HERE / "social.png", folder)
