"""Puts the story together: cover, each source's pages, then the ending."""

from yearwrap.story import brief, duration, first_name, num, plural, short_day
from yearwrap.story.messages import cast


def build(look, stats, past, sources):
    """stats is {source id: stats}. past is {year: {source id: stats}}."""
    if "messages" in stats:
        look.colors = {row["id"]: i for i, row in enumerate(stats["messages"]["cast"]) if "id" in row}
    pages = [{"kind": "cover", "line": "Your year in " + " and ".join(stats)}]
    for source in sources:
        if source.id in stats:
            older = {year: s[source.id] for year, s in past.items() if source.id in s}
            pages += source.scenes(stats[source.id], older, look)
    pages += [_reach(stats), _years(look, stats, past), _type(stats), _summary(stats)]
    return {
        "year": look.year,
        "cast": cast(stats["messages"]) if "messages" in stats else [],
        "pages": [page for page in pages if page],
    }


def _reach(stats):
    """People placed between texting and calling, by their share of each."""
    if "messages" not in stats or "calls" not in stats:
        return None
    texts = {p["id"]: p for p in stats["messages"]["people"]}
    calls = {p["id"]: p for p in stats["calls"]["people"]}
    all_texts = sum(p["total"] for p in texts.values())
    all_calls = sum(p["seconds"] for p in calls.values())
    if not all_calls or not all_texts:
        return None
    rows = []
    for key in set(texts) | set(calls):
        written = texts[key]["total"] / all_texts if key in texts else 0
        spoken = calls[key]["seconds"] / all_calls if key in calls else 0
        rows.append((written + spoken, key, spoken / (written + spoken)))
    rows = sorted(sorted(rows, reverse=True)[:6], key=lambda row: row[2])
    if len(rows) < 3:
        return None
    return {"kind": "reach", "rows": [
        {"name": first_name(texts.get(key) or calls[key]), "at": round(at, 3)} for _, key, at in rows]}


def _years(look, stats, past):
    if "messages" not in stats:
        return None
    years = {year: s["messages"]["total"] for year, s in past.items()
             if "messages" in s and not s["messages"]["since"]}
    if not years:
        return None
    years[look.year] = stats["messages"]["total"]
    return {"kind": "years", "so_far": not look.period.complete, "years": [[y, years[y]] for y in sorted(years)[-5:]]}


def _type(stats):
    s = stats.get("messages")
    if not s or s["sent"] < 50:
        return None
    started = s["started"] / max(1, s["conversations"])
    length = s["words"] / max(1, s["sent"])
    reply = s["my_reply"]
    options = [
        (s["late_share"] >= 0.12, "Night owl", "%d%% of what you send goes out after midnight." % round(100 * s["late_share"])),
        (length >= 14, "Letter writer", "Your messages average %s." % plural(length, "word")),
        (started >= 0.6, "Instigator", "You start %d%% of your conversations." % round(100 * started)),
        (reply is not None and reply < 120, "Quick draw", "You usually reply within %s." % duration(max(60, reply or 0))),
        (s["in_groups"] > s["direct"], "Group regular", "Most of your messages are in group chats."),
        (reply is not None and reply > 3600, "Slow burn", "You usually take %s to reply." % duration(reply or 0)),
        (started <= 0.4, "Good listener", "Others start %d%% of your conversations." % round(100 - 100 * started)),
        (0 < length <= 5, "Few words", "Your messages average %s." % plural(length, "word")),
    ]
    name, why = next(((n, w) for fits, n, w in options if fits),
                     ("Steady hand", "You reply, start and share in about equal measure."))
    return {"kind": "type", "name": name, "why": why}


def _summary(stats):
    rows, m, c = [], stats.get("messages"), stats.get("calls")
    if m:
        rows += [["Messages", num(m["total"])], ["Words", num(m["words"])]]
        if m["people"]:
            rows.append(["Top person", brief(m["people"][0]["name"], 16)])
        rows.append(["Busiest day", short_day(m["busiest"]["day"])])
        if m["streak"]:
            rows.append(["Longest streak", plural(m["streak"]["days"], "day")])
        if m["double"]["count"]:
            rows.append(["Double texts", num(m["double"]["count"])])
        if m["laughs"]["total"]:
            rows.append(["Laughs", num(m["laughs"]["total"])])
    if c:
        rows.append(["Time on calls", duration(c["seconds"])])
        if c["people"]:
            rows.append(["Top on calls", brief(c["people"][0]["name"], 16)])
    for key, other in stats.items():
        if key not in ("messages", "calls"):
            rows.append([key.capitalize(), num(other["total"])])
    return {"kind": "summary", "rows": rows}
