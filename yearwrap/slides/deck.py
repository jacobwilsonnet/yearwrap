"""Puts the whole deck together: cover, each source's slides, then the ending."""

from datetime import date, timedelta

from yearwrap.slides import (
    Slide, disc, duration, facts, note, num, plural, ring, short_day, spokes, svg, text, title,
)


def build(look, stats, past, sources):
    """stats is {source id: stats}. past is {year: {source id: stats}}."""
    slides = [_cover(look, stats)]
    for source in sources:
        if source.id in stats:
            older = {year: s[source.id] for year, s in past.items() if source.id in s}
            slides += source.slides(stats[source.id], older, look)
    slides += [_type(stats), _rings(look, stats, past), _summary(look, stats)]
    return [slide for slide in slides if slide]


def _daily(look, stats):
    source = stats.get("messages") or next(iter(stats.values()))
    first = date(look.year, 1, 1)
    days = (date(look.year + 1, 1, 1) - first).days
    return [source["daily"].get((first + timedelta(days=i)).isoformat(), 0) for i in range(days)]


def _cover(look, stats):
    values = _daily(look, stats)
    return Slide(
        "cover",
        '<h1>%d</h1><p class="lead">Your year in %s</p>' % (
            look.year, " and ".join(stats)),
        lambda c: svg(disc(330, 560, 86, c["pop"]) + spokes(330, 560, 104, 330, values, c["ink"], 2.1)),
        "cover",
    )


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
    return Slide(
        "type",
        title("Your texting type") + '<p class="poster">%s</p>' % name
        + '<div class="foot"><p class="lead">%s</p></div>' % why,
        lambda c: svg(disc(110, 440, 104, c["pop"]) + disc(290, 440, 104, c["soft"])),
    )


def _rings(look, stats, past):
    """Years as tree rings: the oldest in the middle, thicker for more messages."""
    if "messages" not in stats:
        return None
    years = {year: s["messages"]["total"] for year, s in past.items()
             if "messages" in s and not s["messages"]["since"]}
    if not years:
        return None
    years[look.year] = stats["messages"]["total"]
    ordered = sorted(years)[-5:]
    whole = sum(years[y] for y in ordered)

    def art(c):
        shapes, r = "", 16
        for index, year in enumerate(ordered):
            width = max(5, 140 * years[year] / whole)
            color = c["pop"] if year == look.year else (c["ink"] if (len(ordered) - index) % 2 else c["soft"])
            shapes += ring(200, 280, r + width / 2, max(3, width - 4), color)
            r += width
        return svg(disc(200, 280, 12, c["ink"]) + shapes)

    return Slide(
        "rings",
        title("Year on year")
        + '<div class="foot">%s%s</div>' % (
            facts([("%d%s" % (y, look.so_far if y == look.year else ""), num(years[y])) for y in reversed(ordered)]),
            note("Messages each year. The outer ring is %d." % look.year)),
        art,
    )


def _summary(look, stats):
    rows, m, c = [], stats.get("messages"), stats.get("calls")
    if m:
        rows.append(("Messages", num(m["total"])))
        rows.append(("Words", num(m["words"])))
        if m["people"]:
            rows.append(("Top person", text(m["people"][0]["name"], 18)))
        rows.append(("Busiest day", short_day(m["busiest"]["day"])))
        if m["streak"]:
            rows.append(("Longest streak", plural(m["streak"]["days"], "day")))
        if m["emoji"]:
            rows.append(("Top emoji", text(m["emoji"][0][0])))
    if c:
        rows.append(("Time on calls", duration(c["seconds"])))
    for key, other in stats.items():
        if key not in ("messages", "calls"):
            rows.append((key.capitalize(), num(other["total"])))
    values = _daily(look, stats)
    return Slide(
        "summary",
        '<p class="poster">%d</p><div class="foot">%s</div>' % (look.year, facts(rows)),
        lambda f: svg(disc(330, 120, 40, f["pop"]) + spokes(330, 120, 50, 160, values, f["ink"], 1)),
    )

