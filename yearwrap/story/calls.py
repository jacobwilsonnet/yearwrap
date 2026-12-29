"""Pages about calls."""

from datetime import date

from yearwrap.period import through_same_day
from yearwrap.story import compared, duration, first_name, hour_name, num, plural, short_day

DAYS = ["Mondays", "Tuesdays", "Wednesdays", "Thursdays", "Fridays", "Saturdays", "Sundays"]


def build(s, past, look):
    before = past.get(look.year - 1)
    if before and before["since"]:
        before = None
    return [page for page in (_time(s, before, look), _when(s), _tag(s)) if page]


def _time(s, before, look):
    if s["seconds"] < 600:
        return None
    minutes = s["seconds"] / 60
    if s["since"]:
        line = "This Mac's call history only goes back to %s." % short_day(s["since"])
    else:
        then = through_same_day(before["daily_minutes"], date.fromisoformat(s["through"])) if before else 0
        line = compared(minutes, then, look.year - 1, "long")
    hours, longest = minutes >= 120, s["longest"]
    who = " with %s" % first_name(longest, 16) if longest["name"] else ""
    video = s["kinds"]["video"] + s["kinds"]["audio"]
    rows = [["Calls", num(s["total"])]]
    if video >= 60:
        rows.append(["On FaceTime", duration(video)])
    if s["missed"]:
        rows.append(["Missed", num(s["missed"])])
    return {"kind": "calls", "value": round(minutes / 60 if hours else minutes), "unit": "hours on calls" if hours else "minutes on calls",
            "line": line, "longest": longest["seconds"] / 3600,
            "note": "Your longest was %s%s." % (duration(longest["seconds"]), who), "rows": rows}


def _when(s):
    if s["total"] < 20:
        return None
    count, day, hour = max((n, -d, -h) for d, row in enumerate(s["grid"]) for h, n in enumerate(row))
    if count < 3:
        return None
    return {"kind": "when", "grid": s["grid"], "day": -day, "hour": -hour,
            "line": "%s at %s are your calling hour." % (DAYS[-day], hour_name(-hour))}


def _tag(s):
    if not s["tag"]:
        return None
    return {"kind": "tag", "calls": s["tag"]["calls"], "name": first_name(s["tag"]),
            "line": "calls in a row where you and %s missed each other." % first_name(s["tag"], 16)}
