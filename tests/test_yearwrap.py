import contextlib
import io
import json
import os
import re
import sqlite3
import tempfile
import time
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest import mock

from yearwrap import cli, demo, text
from yearwrap.contacts import Contacts
from yearwrap.database import AccessDenied, Database, SourceMissing
from yearwrap.history import History
from yearwrap.period import Period, default_year, through_same_day
from yearwrap.story import change
from yearwrap.sources.calls import Calls
from yearwrap.sources.messages import Messages
from yearwrap.themes import GROUPS, LIGHT, OTHERS, PEOPLE, THEMES

ANA, BEN, CAT = "+15550100001", "+15550100002", "+15550100003"
NOW = datetime(2026, 12, 29, 12)


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        old = os.environ.get("TZ")
        os.environ["TZ"] = "America/Chicago"
        time.tzset()

        def restore():
            os.environ.pop("TZ") if old is None else os.environ.update(TZ=old)
            time.tzset()
        self.addCleanup(restore)
        self.contacts = Contacts()
        self.contacts.add("Ana Diaz", ANA)
        self.contacts.add("Ana Diaz", "ana@example.com")
        self.contacts.add("Ben Okafor", "(555) 010-0002")

    def messages(self, fill, year=2026, now=NOW):
        path = self.folder / "chat.db"
        path.unlink(missing_ok=True)
        db = demo.MessagesDb(path)
        fill(db)
        db.close()
        source = Messages(path)
        self.addCleanup(source.close)
        return source.collect(Period(year, now), self.contacts)

    def calls(self, fill):
        db = demo.CallsDb(self.folder / "calls.db")
        fill(db)
        db.close()
        source = Calls(self.folder / "calls.db")
        self.addCleanup(source.close)
        return source.collect(Period(2026, NOW), self.contacts)


class Years(Case):
    def test_january_means_last_year(self):
        self.assertEqual(default_year(datetime(2027, 1, 31)), 2026)
        self.assertEqual(default_year(datetime(2027, 2, 1)), 2027)

    def test_year_has_local_start_and_end(self):
        def fill(db):
            chat = db.chat([ANA])
            db.message(chat, datetime(2025, 12, 31, 23, 59, 59), True)
            db.message(chat, datetime(2026, 1, 1, 0, 0, 0), True)
            db.message(chat, datetime(2026, 12, 31, 23, 59, 59), True)
            db.message(chat, datetime(2027, 1, 1, 0, 0, 0), True)
        stats = self.messages(fill, now=datetime(2027, 3, 1))
        self.assertEqual(list(stats["daily"]), ["2026-01-01", "2026-12-31"])
        self.assertTrue(stats["complete"])
        self.assertEqual(stats["days"], 365)

    def test_unfinished_year_compares_with_same_stretch(self):
        daily = {"2025-01-01": 5, "2025-06-01": 7, "2025-12-30": 100}
        self.assertEqual(through_same_day(daily, date(2026, 6, 1)), 12)

    def test_change(self):
        self.assertEqual(change(112, 100), "up 12%")
        self.assertEqual(change(60, 100), "down 40%")
        self.assertEqual(change(350, 100), "3.5 times")
        self.assertIsNone(change(50, 0))


class Text(unittest.TestCase):
    def test_attributed_body(self):
        for sample in ("hi", "x" * 127, "x" * 128, "long + \u00e9 \U0001F602 " * 90):
            self.assertEqual(text.decode_attributed_body(demo.attributed_body(sample)), sample)
        for broken in (None, b"", b"NSString", b"NSString\x01\x94\x84\x01+", b"junk"):
            self.assertEqual(text.decode_attributed_body(broken), "")

    def test_words(self):
        self.assertEqual(text.count_words("ok, see you \U0001F602 - soon"), 4)

    def test_emoji(self):
        self.assertEqual(text.find_emoji("a \U0001F44D\U0001F3FD b \U0001F44D"), ["\U0001F44D"] * 2)
        family = "\U0001F468\u200d\U0001F469\u200d\U0001F467"
        self.assertEqual(text.find_emoji(family), [family])
        self.assertEqual(text.find_emoji("\u2764 \u2764\ufe0f"), ["\u2764\ufe0f"] * 2)
        self.assertEqual(text.find_emoji("\U0001F1FA\U0001F1F8\U0001F1E8\U0001F1E6"),
                         ["\U0001F1FA\U0001F1F8", "\U0001F1E8\U0001F1E6"])
        self.assertEqual(text.find_emoji("10 # plain \u2122"), [])

    def test_reactions_sent_as_words(self):
        self.assertEqual(text.text_tapback("Liked \u201cok\u201d"), "\U0001F44D")
        self.assertEqual(text.text_tapback("Reacted \U0001F525 to \u201cok\u201d"), "\U0001F525")
        self.assertIsNone(text.text_tapback("Loved the movie"))


    def test_what_you_say(self):
        for sample, expected in (("haha ok", "haha"), ("hahahahaha", "hahahaha"), ("LOOOL", "LOL"), ("lmfao", "LMAO"),
                                 ("\U0001F602", "\U0001F602"), ("hah", None), ("lollipop", None)):
            self.assertEqual(text.laugh(sample), expected, sample)
        self.assertEqual(text.phrases("Love you! Sorry, thank you"), ["love", "sorry", "thanks"])
        self.assertEqual(text.phrases("lovely, thankless"), [])
        self.assertEqual(text.sites("see https://www.example.com/a?b and http://youtu.be/x"), ["example.com", "youtube.com"])
        self.assertEqual(text.vocabulary("The sourdough https://a.com/bread is Sourdough"), {"sourdough"})


class MessageStats(Case):
    def test_hidden_text_and_reactions(self):
        def fill(db):
            chat = db.chat([ANA])
            when = datetime(2026, 3, 1, 9)
            db.message(chat, when, True, "three little words", hidden=True)
            db.message(chat, when, True, "two words", hidden=False)
            db.message(chat, when, True, "Loved \u201ctwo words\u201d", reaction=2000)
            db.message(chat, when, True, "Removed", reaction=3000)
            db.message(chat, when, True, "Liked \u201ctwo words\u201d")
            db.message(chat, when, False, "x", ANA, reaction=2006, emoji="\U0001F525")
        stats = self.messages(fill)
        self.assertEqual((stats["total"], stats["words"]), (2, 5))
        self.assertEqual((stats["reactions"]["sent"], stats["reactions"]["received"]), (2, 1))

    def test_phone_and_email_are_one_person(self):
        def fill(db):
            db.message(db.chat([ANA]), datetime(2026, 3, 1), True)
            db.message(db.chat(["ana@example.com"]), datetime(2026, 3, 2), False, sender="ana@example.com")
        stats = self.messages(fill)
        self.assertEqual([(p["name"], p["total"]) for p in stats["people"]], [("Ana Diaz", 2)])

    def test_leaves_out_noise(self):
        def fill(db):
            when = datetime(2026, 3, 1)
            db.message(db.chat(["262966"]), when, False, sender="262966")   # short code
            db.message(db.chat(["+15559990000"]), when, False)              # stranger, never answered
            db.message(db.chat([demo.ME]), when, True)                      # note to self
            answered = db.chat(["+15558880000"])
            db.message(answered, when, False)
            db.message(answered, when, True)
        stats = self.messages(fill)
        self.assertEqual([p["name"] for p in stats["people"]], ["(555) 888-0000"])
        self.assertEqual(stats["total"], 2)

    def test_groups(self):
        def fill(db):
            when = datetime(2026, 3, 1)
            for _ in range(2):  # Messages can split one group into several chats
                chat = db.chat([ANA, BEN], group=True)
                db.message(chat, when, False, sender=ANA)
                db.message(chat, when, False, item=2)
            db.message(db.chat([ANA, BEN], "Soup", group=True), when, True)
        stats = self.messages(fill)
        self.assertEqual([(g["name"], g["total"]) for g in stats["groups"]], [("Ana, Ben", 2), ("Soup", 1)])
        self.assertEqual((stats["in_groups"], stats["direct"], stats["people"]), (3, 0, []))

    def test_streak_crosses_daylight_saving(self):
        def fill(db):
            chat = db.chat([ANA])
            for day in range(5, 12):  # clocks change on March 8
                db.message(chat, datetime(2026, 3, day, 23, 30), True)
            db.message(chat, datetime(2026, 3, 20), True)
        streak = self.messages(fill)["streak"]
        self.assertEqual((streak["days"], streak["start"], streak["end"]), (7, "2026-03-05", "2026-03-11"))

    def test_replies_and_starts(self):
        def fill(db):
            chat, when = db.chat([ANA]), datetime(2026, 3, 1, 9)
            db.message(chat, when, True)
            db.message(chat, when + timedelta(minutes=10), False)
            db.message(chat, when + timedelta(minutes=12), True)
            db.message(chat, when + timedelta(hours=6), False)
        stats = self.messages(fill)
        self.assertEqual((stats["my_reply"], stats["conversations"], stats["started"]), (120, 2, 1))

    def test_late_start_is_flagged(self):
        stats = self.messages(lambda db: db.message(db.chat([ANA]), datetime(2026, 5, 4), True))
        self.assertEqual(stats["since"], "2026-05-04")

    def test_empty_year(self):
        self.assertIsNone(self.messages(lambda db: db.message(db.chat([ANA]), datetime(2024, 5, 4), True)))


    def test_unsent_edited_photos_and_colors(self):
        def fill(db):
            chat, when = db.chat([ANA]), datetime(2026, 3, 1, 9)
            db.message(chat, when, True, "", unsent=True, edited=True)
            db.message(chat, when, True, "", edited=True)
            db.message(chat, when, True, "fixed", edited=True)
            db.message(chat, when, True, "", files=["image/heic", "video/quicktime"])
            db.message(chat, when, False, "ok", service="SMS", edited=True)
        s = self.messages(fill)
        self.assertEqual((s["unsent"], s["edited"], s["photos"], s["videos"], s["green"]), (2, 1, 1, 1, 1))

    def test_newcomers_and_comeback(self):
        def fill(db):
            ana, ben = db.chat([ANA]), db.chat([BEN])
            db.message(ana, datetime(2024, 1, 1), True)
            db.message(ana, datetime(2025, 12, 1), True)
            for n in range(25):
                db.message(ana, datetime(2026, 3, 1, 9) + timedelta(minutes=n), n % 2 == 0)
                db.message(ben, datetime(2026, 5, 1, 9) + timedelta(minutes=n), n % 2 == 0)
        s = self.messages(fill)
        self.assertEqual([p["name"] for p in s["newcomers"]["people"]], ["Ben Okafor"])
        self.assertEqual((s["comeback"]["name"], s["comeback"]["days"], s["comeback"]["after"], s["comeback"]["mine"]),
                         ("Ana Diaz", 90, 25, True))

    def test_newcomers_need_older_messages(self):
        stats = self.messages(lambda db: db.message(db.chat([ANA]), datetime(2026, 1, 2), True))
        self.assertIsNone(stats["newcomers"])

    def test_double_texts(self):
        def fill(db):
            chat, when = db.chat([ANA]), datetime(2026, 3, 1, 9)
            for minutes, mine in ((0, True), (2, True), (30, True), (60, True), (70, False), (90, True), (10000, True)):
                db.message(chat, when + timedelta(minutes=minutes), mine)
        double = self.messages(fill)["double"]
        self.assertEqual((double["count"], double["record"]["run"]), (2, 3))

    def test_chapters_and_cast_add_up(self):
        def fill(db):
            ana, ben, group = db.chat([ANA]), db.chat([BEN]), db.chat([ANA, BEN], group=True)
            for month, chat in ((1, ana), (2, ana), (3, ben), (4, group), (5, ana)):
                db.message(chat, datetime(2026, month, 3), True)
        s = self.messages(fill)
        self.assertEqual([(c["name"], c["from"], c["to"]) for c in s["chapters"]],
                         [("Ana Diaz", 1, 2), ("Ben Okafor", 3, 3), ("Ana Diaz", 5, 5)])
        self.assertEqual(sum(sum(row["months"]) for row in s["cast"]), s["total"])
        self.assertEqual(sum(sum(row["hours"]) for row in s["cast"]), s["total"])

    def test_words_you_wore_out(self):
        def fill(db):
            chat = db.chat([ANA])
            for n in range(250):
                db.message(chat, datetime(2025, 2, 1) + timedelta(hours=n), True, "coffee")
                db.message(chat, datetime(2026, 2, 1) + timedelta(hours=n), True, "coffee sourdough Diaz")
        worn = self.messages(fill)["worn"]
        self.assertTrue(worn["compared"])
        self.assertEqual(worn["words"], [["sourdough", 250]])


class CallStats(Case):
    def test_phone_tag_takes_two(self):
        def fill(db):
            for n in range(9):
                db.call(BEN, datetime(2026, 1, 4, n), 0, outgoing=True)
            for n, seconds in enumerate((0, 0, 0, 60, 0)):
                db.call(ANA, datetime(2026, 1, 5, n), seconds, outgoing=n % 2 == 0)
        tag = self.calls(fill)["tag"]
        self.assertEqual((tag["name"], tag["calls"]), ("Ana Diaz", 3))

    def test_calls(self):
        def fill(db):
            db.call(ANA, datetime(2026, 1, 2), 600)
            db.call("ana@example.com", datetime(2026, 1, 3), 1200, outgoing=False, kind=8)
            db.call(BEN, datetime(2026, 1, 4), 0, outgoing=False)
            db.call("+15557770000", datetime(2026, 1, 5), 0, outgoing=False)  # spam
            db.call(ANA, datetime(2025, 12, 31, 23), 9999)
        stats = self.calls(fill)
        self.assertEqual((stats["total"], stats["seconds"], stats["missed"]), (3, 1800, 1))
        self.assertEqual([(p["name"], p["calls"]) for p in stats["people"]], [("Ana Diaz", 2)])
        self.assertEqual(stats["kinds"]["video"], 1200)
        self.assertIsNone(stats["since"])


class Storage(Case):
    def test_keeps_the_fuller_summary(self):
        history = History(self.folder / "history")
        path = history.save(2025, {"messages": {"total": 100}, "calls": {"total": 5}})
        history.save(2025, {"messages": {"total": 40}, "calls": {"total": 9}})
        self.assertEqual(history.load(2025), {"messages": {"total": 100}, "calls": {"total": 9}})
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_ignores_damaged_summaries(self):
        for content in ("not json", "[]", json.dumps({"format": 0, "sources": {"messages": 1}})):
            (self.folder / "2025.json").write_text(content)
            self.assertEqual(History(self.folder).load(2025), {})

    def test_missing_and_denied(self):
        with self.assertRaises(SourceMissing):
            Database(self.folder / "nope.db")
        with mock.patch("builtins.open", side_effect=PermissionError), self.assertRaises(AccessDenied):
            Database(self.folder / "locked.db")

    def test_database_is_read_only(self):
        demo.CallsDb(self.folder / "calls.db").close()
        with Database(self.folder / "calls.db") as db, self.assertRaises(Exception):
            db.query("DELETE FROM ZCALLRECORD")


class Report(Case):
    def make(self, *extra, year=2026, now=NOW):
        demo.build(self.folder, year, now)
        out = self.folder / "out.html"
        arguments = ["--year", str(year), "--no-open", "-o", str(out), "--messages-db", str(self.folder / "chat.db"),
                     "--calls-db", str(self.folder / "CallHistory.storedata"), "--contacts-dir", str(self.folder),
                     "--history-dir", str(self.folder / "history"), *extra]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(arguments, now), 0)
        self.assertEqual(out.stat().st_mode & 0o777, 0o600)
        return out.read_text("utf-8")

    def story(self, html):
        return json.loads(re.search(r'id="data">(.*?)</script>', html, re.S).group(1))["story"]

    def test_full_report(self):
        html = self.make()
        kinds = {page["kind"] for page in self.story(html)["pages"]}
        scenes = Path(cli.__file__).with_name("assets").joinpath("scenes.js").read_text("utf-8")
        drawn = set(re.findall(r"^  (\w+)(?:\(|: \(?page)", scenes, re.M))
        pages = {page.get("title"): page for page in self.story(html)["pages"]}
        color = {b["label"]: b["color"] for b in pages["Who filled your phone"]["bubbles"]}
        called = pages["Your top people on calls"]["bubbles"]
        self.assertEqual({b["label"]: b["color"] for b in called}, {b["label"]: color[b["label"]] for b in called})
        self.assertEqual(kinds, drawn)  # the demo shows every kind of page there is
        self.assertIn("Priya Raman", html)
        self.assertNotIn("{{", html)
        self.assertEqual(set(re.findall(r"https?://[^\"' )]+", html)), {"http://www.w3.org/2000/svg"})
        self.assertEqual(sorted(p.name for p in (self.folder / "history").iterdir()),
                         ["2024.json", "2025.json", "2026.json"])
        saved = (self.folder / "history" / "2026.json").read_text("utf-8")
        for word in ("sourdough", "youtube", '"worn"', '"sites"'):
            self.assertNotIn(word, saved)

    def test_hidden_names_never_reach_the_file(self):
        html = self.make("--hide-names", "--no-save")
        for name, phone, email, *_ in demo.FRIENDS:
            for secret in (name, name.split()[0], phone[-4:], email):
                if secret:
                    self.assertNotRegex(html.split('id="data">')[1].split("</script>")[0], r"\b%s\b" % re.escape(secret))
        for private in ("Soup Club", "sourdough", "spotify"):
            self.assertNotIn(private, html)
        self.assertIn("Friend 1", html)
        self.assertFalse((self.folder / "history").exists())

    def test_names_are_escaped(self):
        with mock.patch.object(demo, "FRIENDS", [("</script><img src=x>{{SCRIPT}}", *demo.FRIENDS[0][1:])] + demo.FRIENDS[1:]):
            html = self.make()
        self.assertNotIn("<img", html)

    def test_other_years(self):
        for year, now in ((2027, datetime(2028, 1, 10)), (2028, datetime(2028, 3, 1)), (2030, datetime(2030, 1, 3))):
            for file in self.folder.glob("*.*"):
                if file.is_file():
                    file.unlink()
            html = self.make("--no-save", year=year, now=now)
            story = self.story(html)
            self.assertEqual(story["year"], year)
            self.assertEqual([p["so_far"] for p in story["pages"] if p["kind"] == "years"], [year == now.year])

    def test_one_unreadable_source_is_left_out(self):
        demo.build(self.folder, 2026, NOW)
        db = sqlite3.connect(str(self.folder / "CallHistory.storedata"))
        db.execute("ALTER TABLE ZCALLRECORD RENAME TO ZSOMETHINGNEW")
        db.commit()
        db.close()
        code, said, html = self.run_cli()
        self.assertEqual(code, 0)
        self.assertIn("Calls and FaceTime: couldn't be read", said)
        kinds = {page["kind"] for page in self.story(html)["pages"]}
        self.assertIn("total", kinds)
        self.assertNotIn("calls", kinds)

    def test_nothing_readable(self):
        for name in ("chat.db", "CallHistory.storedata"):
            (self.folder / name).write_text("this is not a database, just some text")
        code, said, _ = self.run_cli()
        self.assertEqual(code, 1)
        self.assertIn("couldn't be read", said)

    def test_unwritable_output(self):
        demo.build(self.folder, 2026, NOW)
        (self.folder / "file").write_text("")
        code, said, _ = self.run_cli("-o", str(self.folder / "file" / "report.html"))
        self.assertEqual(code, 1)
        self.assertIn("Couldn't finish", said)

    def run_cli(self, *extra):
        out, said = self.folder / "out.html", io.StringIO()
        with contextlib.redirect_stdout(said):
            code = cli.main(["--year", "2026", "--no-open", "-o", str(out), "--messages-db", str(self.folder / "chat.db"),
                             "--calls-db", str(self.folder / "CallHistory.storedata"), "--contacts-dir", str(self.folder),
                             "--history-dir", str(self.folder / "history"), *extra], NOW)
        return code, said.getvalue(), out.read_text("utf-8") if out.exists() else ""

    def test_future_year(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(["--year", "2030"], NOW), 2)


class Colors(unittest.TestCase):
    def test_contrast(self):
        def light(color):
            parts = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
            r, g, b = [p / 12.92 if p <= .04045 else ((p + .055) / 1.055) ** 2.4 for p in parts]
            return .2126 * r + .7152 * g + .0722 * b

        def ratio(a, b):
            high, low = sorted((light(a), light(b)), reverse=True)
            return (high + .05) / (low + .05)

        for color in [*PEOPLE, OTHERS, GROUPS]:
            self.assertGreaterEqual(ratio("#1c0d22", color), 4.5)
        for name, theme in THEMES.items():
            with self.subTest(theme=name):
                self.assertGreaterEqual(ratio(LIGHT, theme["night"]), 7)
                self.assertGreaterEqual(ratio(theme["ink"], theme["paper"]), 7)
                for color in PEOPLE + [OTHERS]:
                    self.assertGreaterEqual(ratio(color, theme["night"]), 3)
            for field in theme["fields"]:
                with self.subTest(theme=name, bg=field["bg"]):
                    self.assertGreaterEqual(ratio(field["ink"], field["bg"]), 4.5)
                    self.assertGreaterEqual(ratio(field["ink"], field["soft"]), 4.5)
                    self.assertGreaterEqual(ratio(field["pop"], field["bg"]), 2.5)


if __name__ == "__main__":
    unittest.main()
