"""Turns a story into one HTML file that needs nothing from the network."""

import base64
import json
import pkgutil

from yearwrap import __version__

FONTS = [
    ("gabarito-latin.woff2", "U+0-FF,U+131,U+152-153,U+2002-2044,U+20AC,U+2122,U+2212"),
    ("gabarito-latin-ext.woff2", "U+100-130,U+132-151,U+154-17E,U+218-21B,U+1E80-1EF3"),
]
SCRIPTS = ["base.js", "dots.js", "bubbles.js", "scenes.js", "cuts.js", "export.js", "player.js"]


def asset(name):
    # pkgutil also works when running from the single-file .pyz.
    return pkgutil.get_data("yearwrap", "assets/" + name)


def _fonts():
    return "".join(
        "@font-face{font-family:Gabarito;font-weight:400 900;src:url(data:font/woff2;base64,%s) format('woff2');unicode-range:%s}"
        % (base64.b64encode(asset(name)).decode(), characters)
        for name, characters in FONTS)


def page(story, theme):
    data = json.dumps({"story": story, "theme": theme}, ensure_ascii=False)
    # A name could contain "</script>". Escaped like this it stays plain data.
    data = data.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    values = {
        "YEAR": str(story["year"]), "VERSION": __version__, "NIGHT": theme["night"], "LIGHT": theme["light"],
        "FONTS": _fonts(), "STYLE": asset("style.css").decode(),
        "SCRIPT": "\n".join(asset(name).decode() for name in SCRIPTS), "DATA": data,
    }
    html = asset("page.html").decode()
    # The data goes last, so that nothing in someone's name is ever treated as a marker.
    for key in ("YEAR", "VERSION", "NIGHT", "LIGHT", "FONTS", "STYLE", "SCRIPT", "DATA"):
        html = html.replace("{{%s}}" % key, values[key])
    return html
