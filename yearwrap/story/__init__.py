"""The story: a list of pages, each a dict of plain data with a "kind".

Python decides what each page says. assets/scenes.js decides how it looks and
moves, and escapes every string, so nothing here needs to be HTML.
"""

import unicodedata
from datetime import date

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


class Look:
    """What a source's pages may need to know about the report."""

    def __init__(self, period):
        self.year = period.year
        self.period = period
        self.colors = {}  # person id: position of their color, the same on every page


def num(value):
    return "{:,}".format(int(round(value)))


def plural(value, one, many=None):
    return "%s %s" % (num(value), one if round(value) == 1 else many or one + "s")


def short_day(iso):
    day = date.fromisoformat(iso)
    return "%s %d" % (MONTHS[day.month - 1], day.day)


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


def brief(value, limit):
    """Shortens a name to fit. Wide letters count for more."""
    value = " ".join(str(value).split())
    width, kept = 0, ""
    for ch in value:
        width += 2 if unicodedata.east_asian_width(ch) in "WF" else 1.6 if ch in "MW" else 1
        if width > limit:
            return kept.rstrip() + "\u2026"
        kept += ch
    return value


def first_name(person, limit=12):
    """A short name for tight spots. Numbers, titles and hidden names stay whole."""
    name = person["name"]
    first = name.split()[0] if name.split() else name
    whole = first.endswith(".") or not first.isalpha() or first in ("Friend", "Group", "The")
    return brief(name, max(limit, 15 if name[:1] in "(+" else limit)) if whole else brief(first, limit)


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


def compared(now, before, year, many="many"):
    """A sentence such as 'Up 12% on 2025.'"""
    result = change(now, before)
    if not result:
        return ""
    if result == "level":
        return "Level with %d." % year
    if result.endswith("times"):
        return "%s as %s as in %d." % (result, many, year)
    return "%s on %d." % (result.capitalize(), year)
