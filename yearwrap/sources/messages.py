"""iMessage, SMS and RCS from the Messages app."""

import statistics
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta

from yearwrap import text as texts
from yearwrap.contacts import is_automated
from yearwrap.database import Database
from yearwrap.period import APPLE_EPOCH

NEW_CONVERSATION = 4 * 3600   # a quiet gap this long starts a new conversation
REPLY_LIMIT = 12 * 3600       # slower than this isn't counted as a reply
LATE_HOURS = range(0, 5)
GROUP_STYLE = 43

TAPBACKS = {
    2000: "\u2764\ufe0f", 2001: "\U0001F44D", 2002: "\U0001F44E",
    2003: "\U0001F602", 2004: "\u203c\ufe0f", 2005: "\u2753\ufe0f",
}


class Message:
    __slots__ = ("ts", "when", "mine", "person", "group", "words", "emoji")

    def __init__(self, ts, mine, person, group, body):
        self.ts = ts
        self.when = datetime.fromtimestamp(ts)
        self.mine = mine
        self.person = person  # id of the other person, in a one-to-one chat
        self.group = group    # id of the group, in a group chat
        self.words = texts.count_words(body) if mine else 0
        self.emoji = texts.find_emoji(body) if mine else ()


class Messages:
    id = "messages"
    title = "Messages"
    default_path = "~/Library/Messages/chat.db"

    def __init__(self, path):
        self.db = Database(path)

    def close(self):
        self.db.close()

    # Reading

    def earliest(self):
        row = self.db.query("SELECT MIN(date) FROM message WHERE date > 0").fetchone()
        return datetime.fromtimestamp(_seconds(row[0])).date() if row and row[0] else None

    def _chats(self, contacts):
        """{chat row: (person or None, group or None)}"""
        members = defaultdict(list)
        for chat, handle in self.db.query(
            "SELECT j.chat_id, h.id FROM chat_handle_join j JOIN handle h ON h.ROWID = j.handle_id"
        ):
            members[chat].append(handle)
        chats = {}
        for chat, identifier, name, style in self.db.query(
            "SELECT ROWID, chat_identifier, display_name, style FROM chat"
        ):
            handles = members.get(chat, [])
            if style == GROUP_STYLE or len(handles) > 1:
                people = {}
                for handle in handles:
                    person = contacts.person(handle)
                    people[person["id"]] = person["name"]
                chats[chat] = (None, _group(name, people, chat))
            else:
                handle = handles[0] if handles else (identifier or "")
                if handle and not is_automated(handle):
                    chats[chat] = (dict(contacts.person(handle), handle=handle), None)
        return chats

    def _rows(self, period):
        columns = self.db.columns("message")

        def optional(name):
            return "m." + name if name in columns else "NULL"

        start, end = period.start_ts - APPLE_EPOCH, period.end_ts - APPLE_EPOCH
        # Dates are nanoseconds, except in rows written before macOS High Sierra.
        return self.db.query(
            """
            SELECT m.ROWID, m.date, m.is_from_me, m.text,
                   CASE WHEN COALESCE(m.text, '') = '' THEN %s END,
                   %s, %s, %s, %s, j.chat_id
            FROM message m JOIN chat_message_join j ON j.message_id = m.ROWID
            WHERE (m.date >= ? AND m.date < ?) OR (m.date >= ? AND m.date < ?)
            ORDER BY m.date, m.ROWID
            """ % tuple(optional(name) for name in (
                "attributedBody", "associated_message_type", "associated_message_emoji",
                "item_type", "destination_caller_id")),
            (int(start * 1e9), int(end * 1e9), start, end),
        )

    def _read(self, period, contacts):
        chats = self._chats(contacts)
        messages, reactions, seen, own = [], [], set(), set()
        names = {}
        for row, when, mine, plain, blob, kind, emoji, item, me, chat in self._rows(period):
            if row in seen or chat not in chats:
                continue
            seen.add(row)
            if me:
                own.add(contacts.person(me)["id"])
            if item:  # someone joined, left or renamed the group
                continue
            person, group = chats[chat]
            for entry in (person, group):
                if entry:
                    names[entry["id"]] = entry
            person_id, group_id = person and person["id"], group and group["id"]
            kind = kind or 0
            if 2000 <= kind < 4000:
                if kind < 3000:  # 3000 and up take a reaction back
                    reactions.append((bool(mine), TAPBACKS.get(kind) or emoji, person_id, group_id))
                continue
            body = texts.clean(plain or texts.decode_attributed_body(blob))
            reaction = texts.text_tapback(body)
            if reaction:
                reactions.append((bool(mine), reaction, person_id, group_id))
                continue
            messages.append(Message(_seconds(when), bool(mine), person_id, group_id, body))

        # Leave out notes to yourself, and unknown senders you never answered.
        answered = {m.person for m in messages if m.mine}

        def real(person_id):
            return person_id not in own and (names[person_id]["known"] or person_id in answered)

        messages = [m for m in messages if m.group or real(m.person)]
        reactions = [r for r in reactions if r[3] or real(r[2])]
        return messages, reactions, names

    # Counting

    def collect(self, period, contacts):
        messages, reactions, names = self._read(period, contacts)
        if not messages:
            return None

        def who(identifier, **extra):
            return dict({"id": identifier, "name": names[identifier]["name"]}, **extra)

        direct = defaultdict(list)
        groups = defaultdict(list)
        for m in messages:
            (groups[m.group] if m.group else direct[m.person]).append(m)

        sent = sum(m.mine for m in messages)
        daily = Counter(m.when.date().isoformat() for m in messages)
        words = sum(m.words for m in messages)
        emoji = Counter(e for m in messages for e in m.emoji)
        given = Counter(r[1] for r in reactions if r[0] and r[1])

        people = [
            who(p, total=len(ms), sent=sum(m.mine for m in ms),
                received=sum(not m.mine for m in ms))
            for p, ms in direct.items()
        ]
        people.sort(key=lambda p: (-p["total"], p["name"]))
        group_list = [
            who(g, total=len(ms), sent=sum(m.mine for m in ms), size=names[g]["size"])
            for g, ms in groups.items()
        ]
        group_list.sort(key=lambda g: (-g["total"], g["name"]))

        hours, weekdays = [0] * 24, [0] * 7
        for m in messages:
            hours[m.when.hour] += 1
            weekdays[m.when.weekday()] += 1

        earliest = self.earliest()
        first = max(period.first_day, earliest) if earliest else period.first_day
        stats = {
            "total": len(messages), "sent": sent, "received": len(messages) - sent,
            "direct": sum(len(ms) for ms in direct.values()),
            "in_groups": sum(len(ms) for ms in groups.values()),
            "days": period.days, "active_days": len(daily),
            "through": period.last_day.isoformat(), "complete": period.complete,
            "since": first.isoformat() if first > period.first_day + timedelta(days=7) else None,
            "daily": dict(sorted(daily.items())),
            "hours": hours, "weekdays": weekdays,
            "words": words,
            "people_count": len(people), "people": people[:25],
            "group_count": len(group_list), "groups": group_list[:10],
            "emoji": emoji.most_common(5),
            "reactions": {
                "sent": sum(r[0] for r in reactions),
                "received": sum(not r[0] for r in reactions),
                "top": given.most_common(3),
            },
            "late_share": sum(m.mine and m.when.hour in LATE_HOURS for m in messages) / max(1, sent),
        }

        # The busiest day, and who was in it
        day, count = max(daily.items(), key=lambda item: (item[1], item[0]))
        that_day = Counter(m.person or m.group for m in messages if m.when.date().isoformat() == day)
        stats["busiest"] = {
            "day": day, "total": count,
            "usual": round(statistics.median(daily.values())),
            "with": [who(i, total=n) for i, n in that_day.most_common(4)],
        }

        # Late nights
        late = Counter(m.person for ms in direct.values() for m in ms if m.when.hour in LATE_HOURS)
        stats["late"] = [who(p, total=n) for p, n in late.most_common(3) if n >= 5]

        stats.update(self._rhythm(direct))
        stats["streak"], stats["marathon"] = _runs(direct, who)
        stats["louder"], stats["quieter"] = _shifts(direct, period, first, who)
        return stats

    @staticmethod
    def _rhythm(direct):
        """Who starts conversations, and how fast each side answers."""
        started, conversations, my_replies, their_replies = 0, 0, [], []
        for ms in direct.values():
            previous = None
            for m in ms:
                gap = m.ts - previous.ts if previous else None
                if gap is None or gap >= NEW_CONVERSATION:
                    conversations += 1
                    started += m.mine
                if previous and m.mine != previous.mine and gap < REPLY_LIMIT:
                    (my_replies if m.mine else their_replies).append(gap)
                previous = m
        return {
            "conversations": conversations, "started": started,
            "my_reply": statistics.median(my_replies) if my_replies else None,
            "their_reply": statistics.median(their_replies) if their_replies else None,
        }

    # Showing

    @staticmethod
    def slides(stats, past, look):
        from yearwrap.slides import messages
        return messages.build(stats, past, look)


def _seconds(value):
    """An Apple date, in nanoseconds or seconds, as a Unix timestamp."""
    return (value / 1e9 if value > 1e11 else value) + APPLE_EPOCH


def _group(name, people, chat):
    """Rows for the same group merge: by name, or by who is in it."""
    size = len(people) + 1
    name = (name or "").strip()
    if name:
        return {"id": "group:" + name.casefold(), "name": name, "size": size, "known": True}
    if not people:
        return {"id": "group:#%d" % chat, "name": "Unnamed group", "size": size, "known": True}
    first = sorted(n if n.startswith("(") or n.startswith("+") else n.split()[0] for n in people.values())
    label = ", ".join(first[:2]) + (" +%d" % (len(first) - 2) if len(first) > 2 else "")
    return {"id": "group:" + "|".join(sorted(people)), "name": label, "size": size, "known": True}


def _runs(direct, who):
    """The longest run of days in a row, and the most messages in a day, with one person."""
    streak = marathon = None
    for person, ms in direct.items():
        days = Counter(m.when.date() for m in ms)
        day, count = max(days.items(), key=lambda item: (item[1], item[0]))
        if marathon is None or count > marathon["total"]:
            marathon = who(person, total=count, day=day.isoformat())
        length, before = 0, None
        for day in sorted(days):
            length = length + 1 if before and day - before == timedelta(days=1) else 1
            before = day
            if streak is None or length > streak["days"]:
                streak = who(person, days=length, end=day.isoformat(),
                             start=(day - timedelta(days=length - 1)).isoformat())
    return streak, marathon


def _shifts(direct, period, first, who):
    """People who got louder or quieter between the two halves of the data."""
    middle = first + timedelta(days=((period.last_day - first).days + 1) // 2)
    changes = []
    for person, ms in direct.items():
        before = sum(m.when.date() < middle for m in ms)
        after = len(ms) - before
        if max(before, after) >= 40:
            changes.append((person, before, after))
    louder = [c for c in changes if c[2] > c[1] * 1.5]
    quieter = [c for c in changes if c[2] * 1.5 < c[1]]
    louder.sort(key=lambda c: c[1] - c[2])
    quieter.sort(key=lambda c: c[2] - c[1])
    return tuple([who(p, before=b, after=a) for p, b, a in side[:3]] for side in (louder, quieter))
