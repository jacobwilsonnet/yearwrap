"""Building blocks for slides.

Each slide is drawn on a 400 by 711 stage (9:16) that the browser scales to fit.
Image export redraws the stage from the page, and it understands text, solid
backgrounds with rounded corners, and SVG shapes. Keep to those: put words in
HTML, never inside an SVG, and avoid shadows, gradients,
letter spacing and special number styles.
"""

import math
import unicodedata
from datetime import date
from html import escape


class Slide:
    def __init__(self, name, body, art=None, layout=""):
        self.name = name      # used for the image's filename
        self.body = body      # HTML
        self.art = art        # function of a theme field, returning SVG
        self.layout = layout  # extra CSS classes


class Look:
    """What a source's slides may need to know about the report."""

    def __init__(self, period):
        self.year = period.year
        self.period = period
        self.so_far = "" if period.complete else " so far"


# Words and numbers

def num(value):
    return "{:,}".format(int(round(value)))


def plural(value, one, many=None):
    return "%s %s" % (num(value), one if round(value) == 1 else many or one + "s")


def short_day(iso):
    day = date.fromisoformat(iso)
    return "%s %d" % (day.strftime("%b"), day.day)


def long_day(iso):
    day = date.fromisoformat(iso)
    return "%s,<br>%s %d" % (day.strftime("%A"), day.strftime("%B"), day.day)


def hour_name(hour):
    return "%d %s" % (hour % 12 or 12, "am" if hour < 12 else "pm")


def duration(seconds):
    minutes = int(round(seconds / 60))
    if minutes < 1:
        return plural(seconds, "second")
    if minutes < 60:
        return plural(minutes, "minute")
    hours, minutes = divmod(minutes, 60)
    return "%sh %dm" % (num(hours), minutes)


def text(value, limit=None):
    """Escapes text for HTML, shortening it to fit. Wide letters count double."""
    value = " ".join(str(value).split())
    if limit:
        width, kept = 0, ""
        for ch in value:
            width += 2 if unicodedata.east_asian_width(ch) in "WF" else 1.6 if ch in "MW" else 1
            if width > limit:
                value = kept.rstrip() + "\u2026"
                break
            kept += ch
    return escape(value)


def change(now, before):
    """'up 12%' or 'down 3%', or None without a fair comparison."""
    if not before or before < 20:
        return None
    percent = round((now - before) * 100 / before)
    if percent == 0:
        return "level"
    if percent >= 200:
        return "%.1f times" % (now / before)
    return "%s %d%%" % ("up" if percent > 0 else "down", abs(percent))


def compared(now, before, year):
    """A sentence such as 'Up 12% on 2025.'"""
    result = change(now, before)
    if not result:
        return ""
    if result == "level":
        return "Level with %d." % year
    if result.endswith("times"):
        return "%s as many as in %d." % (result, year)
    return "%s on %d." % (result.capitalize(), year)


# HTML pieces

def title(value):
    return "<h2>%s</h2>" % value


def big(value, unit=""):
    """A number as large as fits the width."""
    value = str(value)
    units = sum(0.3 if ch in ",.: " else 0.62 for ch in value)
    size = min(150, int(332 / max(units, 0.6)))
    return '<p class="big" style="font-size:%dpx">%s</p>%s' % (
        size, value, '<p class="unit">%s</p>' % unit if unit else "")


def note(value):
    return '<p class="note">%s</p>' % value if value else ""


def bars(rows, numbered=False):
    """Rows of (label, value, shown value, tag) as horizontal bars."""
    top = max([row[1] for row in rows] + [1])
    out = []
    for index, (label, value, shown, tag) in enumerate(rows):
        out.append(
            '<li><span class="who">%s%s%s</span><span class="n">%s</span>'
            '<span class="track"><i style="width:%.1f%%"></i></span></li>' % (
                "<b>%d</b> " % (index + 1) if numbered else "", label,
                ' <em>%s</em>' % tag if tag else "", shown, max(2, 100 * value / top)))
    return '<ol class="bars">%s</ol>' % "".join(out)


def facts(rows):
    """Rows of (label, value)."""
    return '<dl class="facts">%s</dl>' % "".join(
        "<div><dt>%s</dt><dd>%s</dd></div>" % row for row in rows)


# SVG pieces

STAGE = (400, 711)


def svg(shapes):
    return '<svg xmlns="http://www.w3.org/2000/svg" width="400" height="711" viewBox="0 0 400 711" aria-hidden="true">%s</svg>' % shapes


def disc(x, y, r, color):
    return '<circle cx="%g" cy="%g" r="%g" fill="%s"/>' % (x, y, r, color)


def ring(x, y, r, width, color):
    return '<circle cx="%g" cy="%g" r="%g" fill="none" stroke="%s" stroke-width="%g"/>' % (x, y, r, color, width)


def _point(x, y, r, turn):
    angle = 2 * math.pi * turn - math.pi / 2
    return x + r * math.cos(angle), y + r * math.sin(angle)


def arc(x, y, r, width, start, end, color):
    """Part of a ring. Turns run from 0 to 1, clockwise from the top."""
    if end - start >= 0.9999:
        return ring(x, y, r, width, color)
    if end - start <= 0:
        return ""
    x1, y1 = _point(x, y, r, start)
    x2, y2 = _point(x, y, r, end)
    return '<path d="M%.2f %.2fA%g %g 0 %d 1 %.2f %.2f" fill="none" stroke="%s" stroke-width="%g"/>' % (
        x1, y1, r, r, end - start > 0.5, x2, y2, color, width)


def spokes(x, y, inner, outer, values, color, width, highlight=None, strong=None, emphasis=2.2):
    """One line per value around a circle, longer for larger values."""
    top = max(list(values) + [1])
    paths = {color: [], strong: []}
    for index, value in enumerate(values):
        if not value:
            continue
        turn = (index + 0.5) / len(values)
        length = (outer - inner) * math.sqrt(value / top)
        a, b = _point(x, y, inner, turn), _point(x, y, inner + max(2, length), turn)
        key = strong if strong and index == highlight else color
        paths[key].append("M%.1f %.1fL%.1f %.1f" % (a + b))
    return "".join(
        '<path d="%s" stroke="%s" stroke-width="%g" stroke-linecap="round"/>' % (
            "".join(d), c, width * (emphasis if c == strong else 1))
        for c, d in paths.items() if d)
