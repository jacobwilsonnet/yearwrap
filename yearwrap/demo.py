"""Made-up databases in the same shape as the real ones, for --demo and the tests."""

import random
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from yearwrap.period import APPLE_EPOCH

NEW = (4, 8)     # friends made this year
RETURNED = 7    # a friend who goes quiet for months, then writes
GREEN = (5, 6)  # friends without iMessage
# When each friend likes to write, and their usual seconds between messages.
HABITS = {0: (range(18, 23), 150), 1: ([23, 0, 0, 1, 2], 420), 2: ([7, 8, 8, 9], 1500), 3: ([12, 13, 13, 20], 260), 4: (range(19, 24), 80),
          5: ([12, 13, 17], 900), 7: (range(15, 21), 700), 8: ([12, 18, 19, 21], 200)}
ME = "+15550100000"
FRIENDS = [
    # name, phone, email, weight, share I send, quieter (-1) or louder (1) through the year
    ("Priya Raman", "+15550100001", "priya@example.com", 30, .52, 1),
    ("Mateo Silva", "+15550100002", None, 18, .45, 1),
    ("Mom", "+15550100003", None, 14, .38, 0),
    ("Jonah Beck", "+15550100004", None, 11, .60, -1),
    ("Aiko Tanaka", "+15550100005", "aiko@example.com", 9, .50, 1),
    ("Sam O\u2019Leary", "+15550100006", None, 6, .72, 0),
    ("Dr. Wen\u2019s Office", "+15550100007", None, 1, .30, 0),
    ("Lena Fischer", "+4915550100008", None, 5, .25, -1),
    ("Theo Park", "+15550100009", None, 4, .45, 1),
]
GROUPS = [("Sunday Soup Club", [0, 1, 4], 16), (None, [2, 5, 7], 7), ("Trivia \U0001F9E0", [1, 3, 4, 5], 9)]
LINES = [
    "on my way", "did you see that?", "ok sounds good", "haha no way \U0001F602", "love this \u2764\ufe0f",
    "running ten minutes late, sorry!", "what time are we meeting tomorrow night", "yes!!", "\U0001F44D\U0001F3FD",
    "I'll bring the soup if you bring bread \U0001F35E", "can you call me when you get a second", "\U0001F62D\U0001F62D",
    "that was the best movie I've seen in a long time, we should go again next week", "perfect", "home now",
    "\U0001F525\U0001F525", "thank you \U0001F64F", "wait really", "nope", "see you there \U0001F92A",
    "haha", "hahahaha stop", "LOL", "lmao ok", "love you", "thanks!", "heh", "haha true",
    "https://www.youtube.com/watch?v=demo", "look https://open.spotify.com/track/demo", "https://www.instagram.com/p/demo",
]
THIS_YEAR = [
    "honestly the sourdough is getting out of hand", "sourdough update: it rose", "pickleball at six?", "honestly yes",
    "I'm obsessed", "obsessed with this place", "unhinged behavior", "pickleball again tomorrow", "logistics for saturday?",
    "that's unhinged", "the logistics are a lot", "allegedly", "allegedly he's coming", "new ramen spot", "ramen?", "sourdough day",
]


def attributed_body(text):
    """The bytes Messages stores for a plain string."""
    raw = text.encode("utf-8")
    if len(raw) < 128:
        size = bytes([len(raw)])
    else:
        size = b"\x81" + len(raw).to_bytes(2, "little")
    return (
        b"\x04\x0bstreamtyped\x81\xe8\x03\x84\x01@\x84\x84\x84\x12NSAttributedString\x00\x84\x84\x08NSObject\x00"
        b"\x85\x92\x84\x84\x84\x08NSString\x01\x94\x84\x01+" + size + raw + b"\x86\x84\x02iI\x01" + size[-1:] + b"\x92")


def apple(when):
    return when.timestamp() - APPLE_EPOCH


class MessagesDb:
    """A small writer for a chat.db lookalike."""

    def __init__(self, path):
        self.db = sqlite3.connect(str(path))
        self.db.executescript("""
            CREATE TABLE handle (ROWID INTEGER PRIMARY KEY, id TEXT, service TEXT);
            CREATE TABLE chat (ROWID INTEGER PRIMARY KEY, chat_identifier TEXT, display_name TEXT, style INTEGER);
            CREATE TABLE message (ROWID INTEGER PRIMARY KEY, text TEXT, attributedBody BLOB, handle_id INTEGER,
                date INTEGER, is_from_me INTEGER, item_type INTEGER DEFAULT 0, associated_message_type INTEGER DEFAULT 0,
                associated_message_emoji TEXT, destination_caller_id TEXT, service TEXT DEFAULT 'iMessage',
                date_edited INTEGER DEFAULT 0, date_retracted INTEGER DEFAULT 0);
            CREATE TABLE attachment (ROWID INTEGER PRIMARY KEY, mime_type TEXT, is_sticker INTEGER DEFAULT 0);
            CREATE TABLE message_attachment_join (message_id INTEGER, attachment_id INTEGER);
            CREATE TABLE chat_handle_join (chat_id INTEGER, handle_id INTEGER);
            CREATE TABLE chat_message_join (chat_id INTEGER, message_id INTEGER);
        """)
        self.handles = {}

    def handle(self, address):
        if address not in self.handles:
            self.handles[address] = self.db.execute("INSERT INTO handle (id) VALUES (?)", (address,)).lastrowid
        return self.handles[address]

    def chat(self, addresses, name=None, group=False):
        chat = self.db.execute(
            "INSERT INTO chat (chat_identifier, display_name, style) VALUES (?, ?, ?)",
            ("chat%d" % random.getrandbits(40) if group else addresses[0], name, 43 if group else 45)).lastrowid
        for address in addresses:
            self.db.execute("INSERT INTO chat_handle_join VALUES (?, ?)", (chat, self.handle(address)))
        return chat

    def message(self, chat, when, mine, text="hi", sender=None, hidden=False, reaction=0, emoji=None, item=0,
                service="iMessage", edited=False, unsent=False, files=()):
        """hidden puts the text only in attributedBody, as newer macOS versions do."""
        row = self.db.execute(
            """INSERT INTO message (text, attributedBody, handle_id, date, is_from_me, item_type,
               associated_message_type, associated_message_emoji, destination_caller_id, service, date_edited, date_retracted)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (None if hidden else text, attributed_body(text) if hidden else None,
             self.handle(sender) if sender else 0, int(apple(when) * 1e9), int(mine), item, reaction, emoji, ME, service,
             int(edited), int(unsent))).lastrowid
        self.db.execute("INSERT INTO chat_message_join VALUES (?, ?)", (chat, row))
        for kind in files:
            file = self.db.execute("INSERT INTO attachment (mime_type) VALUES (?)", (kind,)).lastrowid
            self.db.execute("INSERT INTO message_attachment_join VALUES (?, ?)", (row, file))

    def close(self):
        self.db.commit()
        self.db.close()


class CallsDb:
    def __init__(self, path):
        self.db = sqlite3.connect(str(path))
        self.db.execute("""CREATE TABLE ZCALLRECORD (Z_PK INTEGER PRIMARY KEY, ZDATE REAL, ZDURATION REAL,
            ZADDRESS TEXT, ZORIGINATED INTEGER, ZANSWERED INTEGER, ZCALLTYPE INTEGER)""")

    def call(self, address, when, seconds, outgoing=True, kind=1):
        self.db.execute(
            "INSERT INTO ZCALLRECORD (ZDATE, ZDURATION, ZADDRESS, ZORIGINATED, ZANSWERED, ZCALLTYPE) VALUES (?, ?, ?, ?, ?, ?)",
            (apple(when), seconds, address, int(outgoing), int(not outgoing and seconds > 0), kind))

    def close(self):
        self.db.commit()
        self.db.close()


def contacts_db(path, people):
    """people is a list of (first, last, phone, email)."""
    db = sqlite3.connect(str(path))
    db.executescript("""
        CREATE TABLE ZABCDRECORD (Z_PK INTEGER PRIMARY KEY, ZFIRSTNAME TEXT, ZLASTNAME TEXT, ZORGANIZATION TEXT);
        CREATE TABLE ZABCDPHONENUMBER (ZOWNER INTEGER, ZFULLNUMBER TEXT);
        CREATE TABLE ZABCDEMAILADDRESS (ZOWNER INTEGER, ZADDRESS TEXT);
    """)
    for first, last, phone, email in people:
        row = db.execute("INSERT INTO ZABCDRECORD (ZFIRSTNAME, ZLASTNAME) VALUES (?, ?)", (first, last)).lastrowid
        if phone:
            db.execute("INSERT INTO ZABCDPHONENUMBER VALUES (?, ?)", (row, phone))
        if email:
            db.execute("INSERT INTO ZABCDEMAILADDRESS VALUES (?, ?)", (row, email))
    db.commit()
    db.close()


def build(folder, year, now=None):
    """Fills a folder with two and a bit years of invented life. Same result every time."""
    now = now or datetime.now()
    folder = Path(folder)
    rng = random.Random(7)
    contacts_db(folder / "AddressBook-v22.abcddb",
                [(name, None, phone, email) for name, phone, email, *_ in FRIENDS])
    messages, calls = MessagesDb(folder / "chat.db"), CallsDb(folder / "CallHistory.storedata")
    chats = [messages.chat([f[1]]) for f in FRIENDS]
    by_email = messages.chat([FRIENDS[0][2]])  # the same friend, writing from another address
    groups = [messages.chat([FRIENDS[i][1] for i in who], name, group=True) for name, who, _ in GROUPS]

    def talk(chat, senders, when, length, share, service="iMessage", pace=240):
        for _ in range(length):
            if when >= now:
                return
            mine = rng.random() < share
            sender = None if mine else rng.choice(senders)
            if rng.random() < .08:
                messages.message(chat, when, mine, "Liked \u201cok\u201d", sender, reaction=rng.choice([2000, 2000, 2001, 2003]))
            else:
                line = rng.choice(THIS_YEAR if when.year == year and rng.random() < .12 else LINES)
                files = [rng.choice(["image/jpeg", "image/heic", "image/heic", "video/quicktime"])] if rng.random() < .05 else ()
                change = rng.random()
                messages.message(chat, when, mine, line, sender, hidden=rng.random() < .7, service=service, files=files,
                                 edited=change < .012, unsent=change > .997)
            when += timedelta(seconds=rng.expovariate(1 / pace) + 5)

    day = datetime(year - 2, 1, 1)
    while day < min(now, datetime(year + 1, 1, 1)):
        progress = day.timetuple().tm_yday / 365
        season = 1 + .5 * rng.random() + (.6 if day.month in (5, 12) else 0)
        season *= {year - 2: .6, year - 1: .8}.get(day.year, 1)
        for index, (_, phone, email, weight, share, drift) in enumerate(FRIENDS):
            if index in NEW and (day.year < year or (index == 8 and day.month < 4)):
                continue
            if index == RETURNED and datetime(year - 1, 12, 20) < day < datetime(year, 6, 14):
                continue
            chance = min(.97, weight / 14 * (1 + drift * (progress - .5) * 1.6) * season * .75)
            if rng.random() < chance:
                hour = rng.choices(range(24), [2, 1, .5, 0, 0, 0, 1, 3, 5, 5, 5, 6, 8, 6, 5, 5, 6, 8, 10, 12, 13, 11, 7, 4])[0]
                hours, pace = HABITS.get(index, ([], 240))
                if hours and rng.random() < .6:
                    hour = rng.choice(hours)
                start = day + timedelta(hours=hour, minutes=rng.randrange(60))
                chat = by_email if email and index == 0 and rng.random() < .2 else chats[index]
                talk(chat, [email if chat == by_email else phone], start, 1 + int(rng.expovariate(1 / 7) * season), share,
                     "SMS" if index in GREEN else "iMessage", pace)
            if rng.random() < weight / 260:
                when = day + timedelta(hours=rng.randrange(9, 22), minutes=rng.randrange(60))
                if when < now:
                    answered = rng.random() < .8
                    calls.call(phone, when, rng.expovariate(1 / 1100) if answered else 0,
                               rng.random() < .55, rng.choice([1, 1, 8, 16]))
        for chat, (_, who, weight) in zip(groups, GROUPS):
            if rng.random() < weight / 40:
                talk(chat, [FRIENDS[i][1] for i in who], day + timedelta(hours=rng.randrange(10, 23)),
                     3 + int(rng.expovariate(1 / 16)), .24)
        day += timedelta(days=1)
    party = datetime(year, 5, 16, 11)
    if party < now:
        talk(groups[0], [FRIENDS[i][1] for i in (0, 1, 4)], party, 160, .3)
        talk(chats[0], [FRIENDS[0][1]], party + timedelta(hours=2), 120, .5)
    for number in range(7):  # phone tag
        when = datetime(year, 9, 9, 9) + timedelta(hours=number * 1.5)
        if when < now:
            calls.call(FRIENDS[1][1], when, 0, outgoing=number % 2 == 0)
    messages.close()
    calls.close()
    return folder
