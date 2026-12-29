"""Pages about messages."""

from datetime import date

from yearwrap.period import through_same_day
from yearwrap.story import MONTHS, brief, compared, duration, first_name, num, plural, short_day

WORDS_A_MINUTE = 40


def build(s, past, look):
    before = past.get(look.year - 1)
    if before and before["since"]:
        before = None  # that year's data starts partway through, so it isn't comparable
    pages = [
        _total(s, before, look), _days(s), _chapters(s), _times(s), _orbit(s), _race(s), _people(s),
        _newcomers(s), _groups(s), _colors(s), _unsent(s), _comeback(s), _typing(s), _double(s),
        _laughs(s), _worn(s, look), _phrases(s), _media(s), _emoji(s), _streak(s),
    ]
    return [page for page in pages if page]


def cast(s):
    """The people behind the dots, in the order of their colors."""
    rows = []
    for row in s["cast"]:
        name = first_name(row) if "name" in row else {"others": "Everyone else", "groups": "Group chats"}[row["role"]]
        rows.append({"name": name, "total": row["total"], "months": row["months"], "hours": row["hours"]})
    return rows


def _color(s, person):
    """Position among the people who have their own color, or 5 for everyone else."""
    ids = [row.get("id") for row in s["cast"][:5]]
    return ids.index(person["id"]) if person["id"] in ids else 5


def _total(s, before, look):
    then = through_same_day(before["daily"], date.fromisoformat(s["through"])) if before else 0
    if s["since"]:
        line = "Counted from %s, the oldest on this Mac." % short_day(s["since"])
    else:
        line = compared(s["total"], then, look.year - 1)
    return {"kind": "total", "total": s["total"], "sent": s["sent"], "received": s["received"], "line": line}


def _days(s):
    if s["active_days"] < 14:
        return None
    b, quiet = s["busiest"], s["days"] - s["active_days"]
    line = "%s was your busiest day, with %s." % (short_day(b["day"]), plural(b["total"], "message"))
    if b["usual"] and b["total"] >= 2 * b["usual"]:
        line += " A usual day has %s." % num(b["usual"])
    if s["since"]:
        more = ""
    elif quiet <= 0:
        more = "You didn't miss a single day."
    else:
        more = "%s went by without a message." % plural(quiet, "day").capitalize()
    return {"kind": "days", "daily": s["daily"], "line": line, "more": more}


def _chapters(s):
    chapters = s["chapters"]
    if len(chapters) < 2:
        return None
    longest = sorted(chapters, key=lambda c: (c["from"] - c["to"], c["from"]))[:4]
    rows = []
    for c in sorted(longest, key=lambda c: c["from"]):
        span = MONTHS[c["from"] - 1] + (" to " + MONTHS[c["to"] - 1] if c["to"] > c["from"] else "")
        rows.append({"span": span, "who": "the %s %s" % (first_name(c), "era" if c["to"] > c["from"] else "month"),
                     "color": _color(s, c)})
    title = "Your year had %d chapters" % len(chapters)
    return {"kind": "chapters", "title": title, "rows": rows}


def _times(s):
    if len(s["times"]) < 2:
        return None
    return {"kind": "times", "rows": [{"when": t["when"], "who": brief(t["name"], 14), "color": _color(s, t)}
                                      for t in s["times"]]}


def _orbit(s):
    people = [p for p in s["people"][:5] if p["reply"] is not None]
    if len(people) < 3:
        return None
    return {"kind": "orbit", "people": [
        {"color": _color(s, p), "name": first_name(p), "reply": p["reply"], "label": duration(max(60, p["reply"]))}
        for p in people]}


def _race(s):
    people = s["cast"][:5]
    if len([p for p in people if "id" in p and p["total"]]) < 3:
        return None
    people = [p for p in people if "id" in p]
    last = max(m for p in people for m in range(12) if p["months"][m])
    first = min(m for p in people for m in range(12) if p["months"][m])
    if last - first < 2:
        return None
    running = []
    for p in people:
        total, row = 0, []
        for n in p["months"][first:last + 1]:
            total += n
            row.append(total)
        running.append(row)
    # The month from which the winner stayed in front.
    lead = first
    for step in range(last - first + 1):
        if any(row[step] > running[0][step] for row in running[1:]):
            lead = first + step + 1
    name = first_name(people[0])
    line = "%s led from start to finish." % name if lead == first else "%s took the lead in %s and kept it." % (name, MONTHS[lead])
    return {"kind": "race", "names": [brief(p["name"], 14) for p in people], "running": running,
            "months": MONTHS[first:last + 1], "line": line}


def _people(s):
    if len(s["people"]) < 3:
        return None
    return {"kind": "bubbles", "title": "Who filled your phone", "line": "Bigger bubble, more messages. Throw one.",
            "bubbles": [{"label": first_name(p, 14), "n": p["total"], "color": _color(s, p)} for p in s["people"][:8]]}


def _newcomers(s):
    fresh = s["newcomers"]
    if not fresh or not fresh["count"]:
        return None
    people = fresh["people"]
    title = "One new face" if fresh["count"] == 1 else "%s new faces" % num(fresh["count"])
    line = "You'd never texted %s before this year." % ("them" if fresh["count"] > 1 else first_name(people[0]))
    return {"kind": "bubbles", "title": title, "line": line, "share": .5,
            "bubbles": [{"label": first_name(p, 14), "n": p["total"], "note": "since " + short_day(p["day"]),
                         "color": _color(s, p) if _color(s, p) < 5 else i} for i, p in enumerate(people)]}


def _groups(s):
    if len(s["groups"]) < 2:
        return None
    return {"kind": "bubbles", "title": "Your group chats",
            "line": "%s, with %d%% of all your messages." % (
                plural(s["group_count"], "group"), round(100 * s["in_groups"] / s["total"])),
            "bubbles": [{"label": brief(g["name"], 22), "n": g["total"], "color": i} for i, g in enumerate(s["groups"][:6])]}


def _colors(s):
    if not s["green"] or s["green"] == s["total"]:
        return None
    return {"kind": "colors", "blue": s["total"] - s["green"], "green": s["green"]}


def _unsent(s):
    if s["unsent"] + s["edited"] < 3:
        return None
    parts = []
    if s["unsent"]:
        parts.append("unsent %s" % plural(s["unsent"], "message"))
    if s["edited"]:
        parts.append("edited %s" % (num(s["edited"]) + (" more" if s["unsent"] else "")))
    return {"kind": "unsent", "unsent": s["unsent"], "edited": s["edited"], "line": "You %s." % " and ".join(parts)}


def _comeback(s):
    c = s["comeback"]
    if not c:
        return None
    name = first_name(c, 16)
    return {"kind": "comeback", "days": c["days"], "line": "You and %s went quiet." % name, "mine": c["mine"],
            "end": "Then %s texted on %s. That led to %s." % (
                "you" if c["mine"] else name, short_day(c["day"]), plural(c["after"], "message"))}


def _typing(s):
    minutes = s["words"] / WORDS_A_MINUTE
    if minutes < 10:
        return None
    hours = minutes >= 90
    return {"kind": "typing", "value": round(minutes / 60 if hours else minutes), "unit": "hrs" if hours else "min",
            "laps": min(24, minutes / 60), "line": "%s words at %d a minute." % (num(s["words"]), WORDS_A_MINUTE)}


def _double(s):
    d = s["double"]
    if d["count"] < 3 or not d["record"]:
        return None
    run = d["record"]["run"]
    return {"kind": "double", "count": d["count"], "run": run,
            "line": "Your record was %s in a row to %s. No reply." % (num(run), first_name(d["record"], 16)),
            "note": "Counted when you wrote again after ten quiet minutes."}


def _laughs(s):
    laughs = s["laughs"]
    if laughs["total"] < 10:
        return None
    line = plural(laughs["total"], "laugh") + "."
    if laughs["most"]:
        line += " %s got the most of them." % first_name(laughs["most"], 16)
    return {"kind": "laughs", "kinds": laughs["kinds"], "line": line}


def _worn(s, look):
    worn = s.get("worn")
    if not worn or len(worn["words"]) < 4:
        return None
    line = "You used these far more than you did in %d." % (look.year - 1) if worn["compared"] else "Your most used, without the everyday ones."
    return {"kind": "bubbles", "title": "Words you wore out", "line": line, "share": .46,
            "bubbles": [{"label": word, "n": n, "color": i} for i, (word, n) in enumerate(worn["words"])]}


def _phrases(s):
    if sum(p["count"] for p in s["phrases"]) < 10:
        return None
    label = {"love": "love you", "sorry": "sorry", "thanks": "thanks"}
    return {"kind": "phrases", "rows": [
        {"word": label[p["phrase"]], "count": p["count"], "to": "mostly to %s" % first_name(p["to"], 16) if p["to"] else ""}
        for p in s["phrases"]]}


def _media(s):
    if s["photos"] + s["videos"] < 5 and s["links"] < 5:
        return None
    counts = [(s["photos"], "photo"), (s["videos"], "video"), (s["links"], "link")]
    value, unit = counts[0] if s["photos"] else max(counts)
    others = [plural(n, word) for n, word in counts if n and word != unit]
    return {"kind": "media", "value": value, "unit": unit + ("" if value == 1 else "s"),
            "line": "Plus %s." % " and ".join(others) if others else "",
            "sites": [[brief(site, 22), n] for site, n in s.get("sites", [])[:3]]}


def _emoji(s):
    if not s["emoji"]:
        return None
    mark, count = s["emoji"][0]
    given = s["reactions"]
    return {"kind": "emoji", "emoji": mark, "line": "You sent this one %s." % plural(count, "time"),
            "rest": [e for e, _ in s["emoji"][1:5]],
            "more": "You also left %s and got %s back." % (plural(given["sent"], "reaction"), num(given["received"])) if given["sent"] else ""}


def _streak(s):
    streak, marathon = s["streak"], s["marathon"]
    if not streak or streak["days"] < 3:
        return None
    return {"kind": "streak", "days": streak["days"], "who": "days in a row with %s" % first_name(streak),
            "span": "%s to %s" % (short_day(streak["start"]), short_day(streak["end"])),
            "line": "Biggest day: %s with %s on %s." % (
                plural(marathon["total"], "message"), brief(marathon["name"], 20), short_day(marathon["day"]))}
