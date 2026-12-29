"""Turns slides into one HTML file that needs nothing from the network."""

import base64
import pkgutil

from yearwrap import __version__

FONTS = [
    ("gabarito-latin.woff2", "U+0-FF,U+131,U+152-153,U+2002-2044,U+20AC,U+2122,U+2212"),
    ("gabarito-latin-ext.woff2", "U+100-130,U+132-151,U+154-17E,U+218-21B,U+1E80-1EF3"),
]


def asset(name):
    # pkgutil also works when running from the single-file .pyz.
    return pkgutil.get_data("yearwrap", "assets/" + name)


def _fonts():
    return "".join(
        "@font-face{font-family:Gabarito;font-weight:400 900;src:url(data:font/woff2;base64,%s) format('woff2');unicode-range:%s}"
        % (base64.b64encode(asset(name)).decode(), characters)
        for name, characters in FONTS)


def _section(slide, field, year):
    colors = ";".join("--%s:%s" % pair for pair in field.items())
    art = '<div class="art">%s</div>' % slide.art(field) if slide.art else ""
    return (
        '<section class="slide %s" data-name="%s" data-bg="%s" style="%s" hidden>%s'
        '<div class="body">%s</div><p class="mark">yearwrap %d</p></section>' % (
            slide.layout, slide.name, field["bg"], colors, art, slide.body, year))


def page(slides, theme, year):
    sections = "\n".join(_section(s, theme[i % len(theme)], year) for i, s in enumerate(slides))
    values = {
        "YEAR": str(year), "VERSION": __version__, "BG": theme[0]["bg"],
        "FONTS": _fonts(), "STYLE": asset("style.css").decode(),
        "SCRIPT": asset("script.js").decode(), "SLIDES": sections,
    }
    html = asset("page.html").decode()
    # Slides go last, so that nothing in someone's name is ever treated as a marker.
    for key in ("YEAR", "VERSION", "BG", "FONTS", "STYLE", "SCRIPT", "SLIDES"):
        html = html.replace("{{%s}}" % key, values[key])
    return html
