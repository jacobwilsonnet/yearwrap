"""Slides about calls."""

from datetime import date

from yearwrap.period import through_same_day
from yearwrap.slides import (
    Slide, arc, bars, big, compared, duration, facts, note, num, plural, ring, short_day, svg, text, title,
)

NAMES = {"phone": "Phone", "video": "FaceTime video", "audio": "FaceTime audio", "other": "Other apps"}


def build(s, past, look):
    before = past.get(look.year - 1)
    if before and before["since"]:
        before = None
    return [slide for slide in (_time(s, before, look), _people(s), _longest(s)) if slide]


def _time(s, before, look):
    if s["seconds"] < 60:
        return None
    minutes = s["seconds"] / 60
    then = through_same_day(before["daily_minutes"], date.fromisoformat(s["through"])) if before else 0
    if s["since"]:
        line = "This Mac's call history only goes back to %s." % short_day(s["since"])
    else:
        line = compared(minutes, then, look.year - 1).replace("as many as", "as long as")
    kinds = [(NAMES[k], n) for k, n in sorted(s["kinds"].items(), key=lambda kv: -kv[1]) if n >= 60]

    def art(c):
        shapes, start = ring(200, 700, 300, 90, c["soft"]), -0.25
        shapes += arc(200, 700, 300, 90, start, start + 0.5 * kinds[0][1] / s["seconds"], c["pop"])
        return svg(shapes)

    hours, calls = minutes / 60, plural(s["total"], "call")
    return Slide(
        "calls",
        title("Time on calls%s" % look.so_far)
        + (big(num(hours), "hours over " + calls) if hours >= 2 else big(num(minutes), "minutes over " + calls)) + note(line)
        + '<div class="foot">%s</div>' % facts(
            [(name, duration(n)) for name, n in kinds[:3]]),
        art if kinds else None, "over-art",
    )


def _people(s):
    if not s["people"]:
        return None
    first = s["people"][0]
    return Slide(
        "call-people",
        title("Who you talked to most") + '<p class="headline">%s</p>' % text(first["name"], 24)
        + note("%s over %s." % (duration(first["seconds"]), plural(first["calls"], "call")))
        + '<div class="foot">%s</div>' % bars(
            [(text(p["name"], 20), p["seconds"], duration(p["seconds"]), "") for p in s["people"][:5]], numbered=True),
    )


def _longest(s):
    longest = s["longest"]
    if not longest or longest["seconds"] < 300:
        return None
    turns = longest["seconds"] / 3600
    who = "with %s" % text(longest["name"], 24) if longest["name"] else "with someone"
    missed = ""
    if s["missed"]:
        missed = "You missed %s" % plural(s["missed"], "call")
        if s["most_missed"]:
            missed += ", most often from %s" % text(s["most_missed"][0]["name"], 24)
        missed += "."

    def art(c):
        # One lap of the clock is an hour. Longer calls wind inward.
        shapes = ""
        for lap in range(4):
            r = 150 - lap * 34
            shapes += ring(200, 312, r, 24, c["soft"]) + arc(200, 312, r, 24, 0, min(1, max(0, turns - lap)), c["pop"])
        return svg(shapes)

    return Slide(
        "longest-call",
        title("Longest call")
        + '<div class="foot"><p class="headline">%s</p><p class="lead">%s on %s</p>%s</div>' % (
            duration(longest["seconds"]), who, short_day(longest["day"]),
            note(missed)),
        art,
    )
