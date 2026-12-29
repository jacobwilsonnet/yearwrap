"""Slides about messages."""

from datetime import date, timedelta

from yearwrap.period import through_same_day
from yearwrap.slides import (
    Slide, arc, bars, big, compared, disc, duration, facts, hour_name, long_day, note,
    num, plural, ring, short_day, spokes, svg, text, title,
)

DAYS = ["Mondays", "Tuesdays", "Wednesdays", "Thursdays", "Fridays", "Saturdays", "Sundays"]


def build(s, past, look):
    before = past.get(look.year - 1)
    if before and before["since"]:
        before = None  # that year's data starts partway through, so it isn't comparable
    slides = [
        _total(s, before, look), _words(s, look), _year(s, look), _busiest(s),
        _people(s, before, look), _groups(s), _clock(s), _starts(s), _replies(s),
        _streak(s), _late(s), _balance(s), _shifts(s), _emoji(s),
    ]
    return [slide for slide in slides if slide]


def _total(s, before, look):
    then = through_same_day(before["daily"], date.fromisoformat(s["through"])) if before else 0
    since = "Counted from %s, the oldest on this Mac." % short_day(s["since"]) if s["since"] else ""
    share = s["sent"] / s["total"]
    return Slide(
        "messages",
        title("Messages%s" % look.so_far) + big(num(s["total"]))
        + note(since or compared(s["total"], then, look.year - 1))
        + '<div class="foot">%s</div>' % facts([
            ("Sent", num(s["sent"])), ("Received", num(s["received"])),
            ("A day, on average", num(s["total"] / s["days"]))]),
        lambda c: svg(ring(200, 700, 300, 90, c["soft"]) + arc(200, 700, 300, 90, -0.25, -0.25 + share / 2, c["pop"])),
        "over-art",
    )


def _words(s, look):
    if s["words"] < 100:
        return None
    pages = s["words"] / 250
    return Slide(
        "words",
        title("Words you typed") + big(num(s["words"]))
        + note("That fills about %s of a paperback." % plural(pages, "page"))
        + '<div class="foot"><p class="note">Your average message ran to %s.</p></div>' % plural(
            s["words"] / max(1, s["sent"]), "word"),
        lambda c: svg("".join(
            '<rect x="%g" y="%g" width="%g" height="16" rx="8" fill="%s"/>' % (
                32, 390 + i * 30, w, c["pop"] if i < 1 else c["soft"])
            for i, w in enumerate([336, 300, 322, 250, 336, 170]))),
    )


def _year(s, look):
    first = date(look.year, 1, 1)
    length = (date(look.year + 1, 1, 1) - first).days
    values = [s["daily"].get((first + timedelta(days=i)).isoformat(), 0) for i in range(length)]
    peak = values.index(max(values))
    months = {}
    for day, n in s["daily"].items():
        months[day[:7]] = months.get(day[:7], 0) + n
    month = max(months, key=months.get)
    name = date.fromisoformat(month + "-01").strftime("%B")
    quiet = s["days"] - s["active_days"]
    if quiet <= 0:
        rest = "You didn't miss a single day."
    else:
        rest = "%s went by without a message." % plural(quiet, "day").capitalize()
    return Slide(
        "year",
        title("Your year, day by day") + note("One line for each day, with January at the top.")
        + '<div class="foot"><p class="lead">%s was your loudest month, with %s.</p>%s</div>' % (
            name, plural(months[month], "message"), note(rest)),
        lambda c: svg(disc(200, 335, 58, c["soft"]) + spokes(200, 335, 66, 164, values, c["ink"], 1.3, peak, c["pop"])),
    )


def _busiest(s):
    b = s["busiest"]
    if b["total"] < 20:
        return None
    times = b["total"] / max(1, b["usual"])
    usual = "Your usual day is %s, so this was %.1f times that." % (num(b["usual"]), times) if times >= 1.5 else ""
    return Slide(
        "busiest-day",
        title("Your busiest day") + '<p class="headline">%s</p>' % long_day(b["day"])
        + '<p class="lead">%s</p>' % plural(b["total"], "message") + note(usual)
        + '<div class="foot">%s</div>' % bars(
            [(text(p["name"], 22), p["total"], num(p["total"]), "") for p in b["with"]]),
    )


def _people(s, before, look):
    if not s["people"]:
        return None
    # An older top five can only show who is new when that year is on record.
    old = {p["id"] for p in before["people"][:5]} if before else None
    top = s["people"][:5]
    first = top[0]
    rows = [(text(p["name"], 20), p["total"], num(p["total"]),
             "new" if old is not None and p["id"] not in old else "") for p in top]
    return Slide(
        "people",
        title("Your top people") + '<p class="headline">%s</p>' % text(first["name"], 24)
        + note("came first out of %s." % plural(s["people_count"], "person", "people") if s["people_count"] > 1 else "")
        + '<div class="foot">%s%s</div>' % (
            bars(rows, numbered=True),
            note("New means new to your top five since %d." % (look.year - 1)) if any(r[3] for r in rows) else ""),
    )


def _groups(s):
    if not s["groups"]:
        return None
    return Slide(
        "groups",
        title("Group chats") + big(num(s["group_count"]))
        + note("groups, and %s of all your messages." % _percent(s["in_groups"] / s["total"]))
        + '<div class="foot">%s</div>' % bars(
            [(text(g["name"], 24), g["total"], num(g["total"]), "") for g in s["groups"][:4]]),
        lambda c: svg("".join(disc(250 + 46 * i, 92 + 30 * (i % 2), 44, c["pop"] if i == 1 else c["soft"]) for i in range(4))),
        "low-title",
    )


def _clock(s):
    peak = max(range(24), key=lambda h: s["hours"][h])
    day = max(range(7), key=lambda d: s["weekdays"][d])
    return Slide(
        "clock",
        title("Your day in messages")
        + '<span class="tick" style="left:180px;top:92px">12 am</span>'
          '<span class="tick" style="left:180px;top:462px">12 pm</span>'
        + '<div class="foot"><p class="lead">%s is when you text the most, and %s are your chattiest days.</p></div>' % (
            hour_name(peak), DAYS[day]),
        lambda c: svg(ring(200, 312, 56, 2, c["soft"]) + spokes(200, 312, 68, 168, s["hours"], c["ink"], 14, peak, c["pop"], 1)),
    )


def _starts(s):
    if s["conversations"] < 20:
        return None
    share = s["started"] / s["conversations"]
    if share >= 0.6:
        line = "You usually text first."
    elif share <= 0.4:
        line = "They usually text first."
    else:
        line = "It's an even split."
    return Slide(
        "who-starts",
        title("Who starts it")
        + '<p class="center" style="top:252px">%s</p>' % _percent(share)
        + '<div class="foot"><p class="lead">%s</p>%s</div>' % (
            line, note("You opened %s of %s conversations. A new one begins after four quiet hours." % (
                num(s["started"]), num(s["conversations"])))),
        lambda c: svg(ring(200, 312, 132, 52, c["soft"]) + arc(200, 312, 132, 52, 0, share, c["pop"])),
    )


def _replies(s):
    mine, theirs = s["my_reply"], s["their_reply"]
    if mine is None or theirs is None:
        return None
    if mine < theirs * 0.85:
        line = "You're the quicker one."
    elif theirs < mine * 0.85:
        line = "They're quicker than you."
    else:
        line = "You're evenly matched."
    top = max(mine, theirs, 1)
    small = 40 + 90 * (mine / top) ** 0.5, 40 + 90 * (theirs / top) ** 0.5
    return Slide(
        "replies",
        title("Reply time") + '<p class="headline">%s</p>' % line
        + '<div class="foot">%s%s</div>' % (
            facts([("You", duration(mine)), ("Them", duration(theirs))]),
            note("Half of replies are faster than this. Gaps over 12 hours don't count.")),
        lambda c: svg(disc(120, 345, small[0], c["pop"]) + disc(290, 345, small[1], c["soft"])),
    )


def _streak(s):
    streak, marathon = s["streak"], s["marathon"]
    if not streak or streak["days"] < 3:
        return None
    return Slide(
        "streak",
        title("Longest streak") + big(num(streak["days"]))
        + '<p class="lead">days in a row with %s</p>' % text(streak["name"], 24)
        + note("%s to %s" % (short_day(streak["start"]), short_day(streak["end"])))
        + '<div class="foot"><p class="lead">Biggest day: %s with %s on %s.</p></div>' % (
            plural(marathon["total"], "message"), text(marathon["name"], 24), short_day(marathon["day"])),
        lambda c: svg("".join(disc(44 + 39 * (i % 9), 420 + 39 * (i // 9), 13, c["pop"] if i < min(27, streak["days"]) else c["soft"])
                              for i in range(27))),
    )


def _late(s):
    if not s["late"]:
        return None
    first = s["late"][0]
    return Slide(
        "late-night",
        title("After midnight") + '<p class="headline">%s</p>' % text(first["name"], 24)
        + note("is who you're up with between midnight and 5 am.")
        + '<div class="foot">%s</div>' % bars(
            [(text(p["name"], 22), p["total"], num(p["total"]), "") for p in s["late"]]),
        lambda c: svg(disc(300, 350, 92, c["pop"]) + disc(262, 326, 84, c["bg"])),
    )


def _balance(s):
    people = [p for p in s["people"] if p["total"] >= 100]
    if len(people) < 2:
        return None
    they = max(people, key=lambda p: p["received"] / (p["sent"] + 1))
    you = max(people, key=lambda p: p["sent"] / (p["received"] + 1))
    blocks = []
    if they["received"] > they["sent"] * 1.2:
        blocks.append(("Texts you more than you text them", they, they["received"], they["sent"]))
    if you["sent"] > you["received"] * 1.2:
        blocks.append(("Hears more from you than you hear back", you, you["sent"], you["received"]))
    if not blocks:
        return None
    return Slide(
        "balance",
        title("Give and take") + "".join(
            '<div class="block"><p class="headline">%s</p><p class="lead">%s</p>%s</div>' % (
                text(p["name"], 24), label, note("%s to %s" % (num(high), num(low))))
            for label, p, high, low in blocks),
        lambda c: svg('<path d="M400 480L400 711L0 711L0 650Z" fill="%s"/>' % c["soft"] + disc(300, 566, 62, c["pop"])),
    )


def _shifts(s):
    rows = []
    for label, people in (("Talking more", s["louder"]), ("Talking less", s["quieter"])):
        if people:
            rows.append('<div class="block"><p class="lead">%s</p>%s</div>' % (label, facts(
                [(text(p["name"], 16), "%s to %s" % (num(p["before"]), num(p["after"]))) for p in people])))
    if not rows:
        return None
    return Slide(
        "shifts",
        title("What changed") + note("Messages in the first half and the second half.") + "".join(rows),
        lambda c: svg(disc(120, 711, 150, c["soft"]) + disc(312, 711, 96, c["pop"])),
    )


def _emoji(s):
    if not s["emoji"] and not s["reactions"]["top"]:
        return None
    spots = [(200, 235, 128), (92, 345, 72), (308, 350, 64), (150, 425, 52), (252, 432, 46)]
    marks = "".join(
        '<span class="emoji" style="left:%dpx;top:%dpx;font-size:%dpx">%s</span>' % (x, y, size, text(e))
        for (x, y, size), (e, _) in zip(spots, s["emoji"]))
    lines = ""
    if s["emoji"]:
        lines += '<p class="lead">You sent %s %s.</p>' % (text(s["emoji"][0][0]), plural(s["emoji"][0][1], "time"))
    if s["reactions"]["top"]:
        lines += note("You also left %s, mostly %s, and got %s back." % (
            plural(s["reactions"]["sent"], "reaction"), text(s["reactions"]["top"][0][0]), num(s["reactions"]["received"])))
    return Slide("emoji", title("Your emoji") + marks + '<div class="foot">%s</div>' % lines,
                 lambda c: svg(disc(200, 310, 178, c["soft"])))


def _percent(share):
    return "%d%%" % round(100 * share)
