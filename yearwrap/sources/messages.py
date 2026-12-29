"""iMessage, SMS and RCS from the Messages app."""

import math
import statistics
from collections import Counter, defaultdict
from datetime import datetime, timedelta

from yearwrap import text as texts
from yearwrap.contacts import is_automated
from yearwrap.database import Database
from yearwrap.period import APPLE_EPOCH, Period

NEW_CONVERSATION = 4 * 3600     # a quiet gap this long starts a new conversation
REPLY_LIMIT = 12 * 3600         # slower than this isn't counted as a reply
DOUBLE_TEXT = (600, 3 * 86400)  # writing again after ten minutes, but within three days
COMEBACK_DAYS = 45
CAST = 5                        # people who get their own color
GROUP_STYLE = 43
TIMES = [("Over breakfast", 6, 10), ("At lunch", 11, 14), ("In the evening", 17, 22), ("After midnight", 0, 4)]

TAPBACKS = {
    2000: "\u2764\ufe0f", 2001: "\U0001F44D", 2002: "\U0001F44E",
    2003: "\U0001F602", 2004: "\u203c\ufe0f", 2005: "\u2753\ufe0f",
}


class Message:
    __slots__ = ("ts", "when", "mine", "person", "group", "words", "emoji", "laugh",
                 "phrases", "sites", "green", "edited", "unsent", "photos", "videos")

    def __init__(self, ts, mine, person, group, body):
        self.ts = ts
        self.when = datetime.fromtimestamp(ts)
        self.mine = mine
        self.person = person  # id of the other person, in a one-to-one chat
        self.group = group    # id of the group, in a group chat
        self.words = texts.count_words(body) if mine else 0
        self.emoji = texts.find_emoji(body) if mine else ()
        self.laugh = texts.laugh(body) if mine else None
        self.phrases = texts.phrases(body) if mine else ()
        self.sites = texts.sites(body) if mine else ()
        self.green = self.edited = self.unsent = False
        self.photos = self.videos = 0


class Messages:
    id = "messages"
    title = "Messages"
    default_path = "~/Library/Messages/chat.db"

    def __init__(self, path):
        self.db = Database(path)
        self._years = {}
        self._media = None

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
                    chats[chat] = (contacts.person(handle), None)
        return chats

    def _attachments(self):
        """{message row: [photos, videos]}, leaving out stickers."""
        if self._media is None:
            self._media = {}
            columns = self.db.columns("attachment")
            if "mime_type" in columns and self.db.columns("message_attachment_join"):
                sticker = "AND COALESCE(a.is_sticker, 0) = 0" if "is_sticker" in columns else ""
                for message, kind in self.db.query(
                    """SELECT j.message_id, a.mime_type FROM message_attachment_join j
                       JOIN attachment a ON a.ROWID = j.attachment_id
                       WHERE (a.mime_type LIKE 'image/%%' OR a.mime_type LIKE 'video/%%') %s""" % sticker
                ):
                    self._media.setdefault(message, [0, 0])[kind.startswith("video")] += 1
        return self._media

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
                   %s, %s, %s, %s, %s, %s, %s, j.chat_id
            FROM message m JOIN chat_message_join j ON j.message_id = m.ROWID
            WHERE (m.date >= ? AND m.date < ?) OR (m.date >= ? AND m.date < ?)
            ORDER BY m.date, m.ROWID
            """ % tuple(optional(name) for name in (
                "attributedBody", "associated_message_type", "associated_message_emoji", "item_type",
                "destination_caller_id", "service", "date_edited", "date_retracted")),
            (int(start * 1e9), int(end * 1e9), start, end),
        )

    def _last_before(self, period, contacts):
        """{person: when you last talked before this year}"""
        start = period.start_ts - APPLE_EPOCH
        chats, last = self._chats(contacts), {}
        for chat, when in self.db.query(
            """SELECT j.chat_id, MAX(CASE WHEN m.date > 100000000000 THEN m.date / 1e9 ELSE m.date END)
               FROM message m JOIN chat_message_join j ON j.message_id = m.ROWID
               WHERE m.date > 0 AND ((m.date > 100000000000 AND m.date < ?) OR m.date < ?)
               GROUP BY j.chat_id""", (int(start * 1e9), min(start, 1e11))
        ):
            person = chats.get(chat, (None, None))[0]
            if person:
                last[person["id"]] = max(last.get(person["id"], 0), when + APPLE_EPOCH)
        return last

    def _read(self, period, contacts):
        if period.year in self._years:
            return self._years.pop(period.year)
        chats, media = self._chats(contacts), self._attachments()
        messages, reactions, seen, addresses = [], [], set(), set()
        names, vocabulary = {}, Counter()
        for (row, when, mine, plain, blob, kind, emoji, item, me, service, edited, retracted,
             chat) in self._rows(period):
            if row in seen or chat not in chats:
                continue
            seen.add(row)
            if me:
                addresses.add(me)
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
            message = Message(_seconds(when), bool(mine), person_id, group_id, body)
            message.green = (service or "iMessage") != "iMessage"
            message.photos, message.videos = media.get(row, (0, 0))
            if mine:
                # Unsending can show up as an edit that leaves nothing behind.
                message.unsent = bool(retracted or (edited and not body and row not in media))
                message.edited = bool(edited) and not message.unsent
                vocabulary.update(texts.vocabulary(body))
            messages.append(message)

        # Leave out notes to yourself, and unknown senders you never answered.
        own = {contacts.person(address)["id"] for address in addresses}
        answered = {m.person for m in messages if m.mine}

        def real(person_id):
            return person_id not in own and (names[person_id]["known"] or person_id in answered)

        messages = [m for m in messages if m.group or real(m.person)]
        reactions = [r for r in reactions if r[3] or real(r[2])]
        return messages, reactions, names, vocabulary

    # Counting

    def collect(self, period, contacts):
        messages, reactions, names, vocabulary = self._read(period, contacts)
        if not messages:
            return None

        def who(identifier, **extra):
            return dict({"id": identifier, "name": names[identifier]["name"]}, **extra)

        direct, groups = defaultdict(list), defaultdict(list)
        for m in messages:
            (groups[m.group] if m.group else direct[m.person]).append(m)
        mine = [m for m in messages if m.mine]
        daily = Counter(m.when.date().isoformat() for m in messages)
        emoji = Counter(e for m in mine for e in m.emoji)

        people = [who(p, total=len(ms), sent=sum(m.mine for m in ms), reply=_reply_time(ms))
                  for p, ms in direct.items()]
        people.sort(key=lambda p: (-p["total"], p["name"]))
        group_list = [who(g, total=len(ms), size=names[g]["size"]) for g, ms in groups.items()]
        group_list.sort(key=lambda g: (-g["total"], g["name"]))

        earliest = self.earliest()
        first = max(period.first_day, earliest)
        busiest = max(daily.items(), key=lambda item: (item[1], item[0]))
        streak, marathon = _runs(direct, who)
        opened = [starts for ms in direct.values() for starts in _openings(ms)]
        replies = [gap for ms in direct.values() for gap in _replies(ms) if gap is not None]
        laughs = Counter(m.laugh for m in mine if m.laugh)
        amused = Counter(m.person for m in mine if m.laugh and m.person)
        return {
            "total": len(messages), "sent": len(mine), "received": len(messages) - len(mine),
            "direct": sum(len(ms) for ms in direct.values()),
            "in_groups": sum(len(ms) for ms in groups.values()),
            "days": period.days, "active_days": len(daily),
            "through": period.last_day.isoformat(), "complete": period.complete,
            "since": first.isoformat() if first > period.first_day + timedelta(days=7) else None,
            "daily": dict(sorted(daily.items())),
            "busiest": {"day": busiest[0], "total": busiest[1], "usual": round(statistics.median(daily.values()))},
            "words": sum(m.words for m in mine),
            "people_count": len(people), "people": people[:25],
            "group_count": len(group_list), "groups": group_list[:8],
            "cast": _cast(people, direct, groups, who),
            "chapters": _chapters(direct, who),
            "times": _times(direct, who),
            "newcomers": self._newcomers(period, contacts, earliest, direct, who),
            "comeback": self._comeback(period, contacts, direct, who),
            "double": _double_texts(direct, who),
            "unsent": sum(m.unsent for m in mine), "edited": sum(m.edited for m in mine),
            "green": sum(m.green for m in messages),
            "laughs": {"kinds": laughs.most_common(5), "total": sum(laughs.values()),
                       "most": who(amused.most_common(1)[0][0]) if amused else None},
            "phrases": _phrases(mine, who),
            "photos": sum(m.photos for m in mine), "videos": sum(m.videos for m in mine),
            "links": sum(len(m.sites) for m in mine),
            "sites": Counter(site for m in mine for site in m.sites).most_common(4),
            "worn": self._worn(period, contacts, vocabulary, len(mine)),
            "emoji": emoji.most_common(5),
            "reactions": {"sent": sum(r[0] for r in reactions), "received": sum(not r[0] for r in reactions)},
            "conversations": len(opened), "started": sum(opened),
            "my_reply": statistics.median(replies) if replies else None,
            "late_share": sum(m.when.hour < 5 for m in mine) / max(1, len(mine)),
            "streak": streak, "marathon": marathon,
        }

    def _newcomers(self, period, contacts, earliest, direct, who):
        """People you hadn't messaged before this year, or None if this Mac can't tell."""
        if earliest > period.first_day - timedelta(days=60):
            return None
        before = self._last_before(period, contacts)
        fresh = [who(p, total=len(ms), day=ms[0].when.date().isoformat())
                 for p, ms in direct.items() if p not in before and len(ms) >= 10]
        fresh.sort(key=lambda p: (-p["total"], p["name"]))
        return {"count": len(fresh), "people": fresh[:8]}

    def _comeback(self, period, contacts, direct, who):
        """The longest silence that ended this year and led somewhere."""
        before, best = self._last_before(period, contacts), None
        for person, ms in direct.items():
            last = before.get(person)
            for index, m in enumerate(ms):
                quiet = (m.when.date() - datetime.fromtimestamp(last).date()).days if last else 0
                last = m.ts
                after = len(ms) - index
                if quiet >= COMEBACK_DAYS and after >= 20 and (best is None or quiet > best["days"]):
                    best = who(person, days=quiet, day=m.when.date().isoformat(), mine=m.mine, after=after)
        return best

    def _worn(self, period, contacts, words, sent):
        """Words you used much more than last year, or simply a lot if there's no last year."""
        last_year = Period(period.year - 1, period.start)
        earlier = self._read(last_year, contacts)
        self._years = {last_year.year: earlier}  # collect() is about to ask for it
        old, old_sent = earlier[3], sum(m.mine for m in earlier[0])
        compared = old_sent >= 200
        private = contacts.name_parts()  # names aren't favorite words, and they identify people
        scores = []
        for word, n in words.items():
            if n < 8 or word in private or word.split("'")[0] in private:
                continue
            if texts.laugh(word):
                continue
            ratio = (n / sent) / ((old[word] + 1) / old_sent) if compared else math.e
            if ratio > 1.5:
                scores.append((n * math.log(ratio), word, n))
        scores.sort(reverse=True)
        return {"compared": compared, "words": [[word, n] for _, word, n in scores[:8]]}

    # Showing

    @staticmethod
    def scenes(stats, past, look):
        from yearwrap.story import messages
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


def _openings(ms):
    """For each conversation, whether you started it."""
    previous = None
    for m in ms:
        if previous is None or m.ts - previous.ts >= NEW_CONVERSATION:
            yield m.mine
        previous = m


def _replies(ms, both=False):
    """Seconds you took for each reply, or that either of you took."""
    for previous, m in zip(ms, ms[1:]):
        if m.mine != previous.mine and (m.mine or both) and m.ts - previous.ts < REPLY_LIMIT:
            yield m.ts - previous.ts


def _reply_time(ms):
    gaps = list(_replies(ms, both=True))
    return statistics.median(gaps) if len(gaps) >= 5 else None


def _cast(people, direct, groups, who):
    """Counts by month and hour for your top people, then everyone else, then groups."""
    top = {p["id"] for p in people[:CAST]}

    def shape(entry, ms):
        months, hours = [0] * 12, [0] * 24
        for m in ms:
            months[m.when.month - 1] += 1
            hours[m.when.hour] += 1
        return dict(entry, total=len(ms), months=months, hours=hours)

    rows = [shape(who(p["id"]), direct[p["id"]]) for p in people[:CAST]]
    rows.append(shape({"role": "others"}, [m for p, ms in direct.items() if p not in top for m in ms]))
    rows.append(shape({"role": "groups"}, [m for ms in groups.values() for m in ms]))
    return rows


def _most(counts):
    return max(counts.items(), key=lambda item: (item[1], item[0]))[0]


def _chapters(direct, who):
    """Stretches of months with the same person on top."""
    months = defaultdict(Counter)
    for person, ms in direct.items():
        for m in ms:
            months[m.when.month][person] += 1
    chapters = []
    for month in sorted(months):
        person = _most(months[month])
        if chapters and chapters[-1]["id"] == person and chapters[-1]["to"] == month - 1:
            chapters[-1]["to"] = month
        else:
            chapters.append(who(person, **{"from": month, "to": month}))
    return chapters


def _times(direct, who):
    """Who you talk to most at each time of day."""
    found = []
    for label, start, end in TIMES:
        counts = {p: sum(start <= m.when.hour < end for m in ms) for p, ms in direct.items()}
        if counts and max(counts.values()) >= 5:
            found.append(who(_most(counts), when=label))
    return found


def _double_texts(direct, who):
    """Times you wrote again without an answer, and the most in a row."""
    count, record = 0, None
    for person, ms in direct.items():
        run, previous = 1, None
        for m in ms:
            if not m.mine or previous is None or not previous.mine or m.ts - previous.ts > DOUBLE_TEXT[1]:
                run = 1
            elif m.ts - previous.ts >= DOUBLE_TEXT[0]:
                run += 1
                count += 1
                if record is None or run > record["run"]:
                    record = who(person, run=run)
            previous = m
    return {"count": count, "record": record}


def _phrases(mine, who):
    rows = []
    for phrase in ("love", "sorry", "thanks"):
        said = [m for m in mine if phrase in m.phrases]
        to = Counter(m.person for m in said if m.person)
        rows.append({"phrase": phrase, "count": len(said), "to": who(_most(to)) if to else None})
    return rows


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
