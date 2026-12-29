"""Phone and FaceTime calls from the Mac's call history."""

from collections import Counter, defaultdict
from datetime import datetime, timedelta

from yearwrap.contacts import is_automated
from yearwrap.database import Database
from yearwrap.period import APPLE_EPOCH

KINDS = {1: "phone", 8: "video", 16: "audio"}  # 8 and 16 are FaceTime


class Calls:
    id = "calls"
    title = "Calls and FaceTime"
    default_path = "~/Library/Application Support/CallHistoryDB/CallHistory.storedata"

    def __init__(self, path):
        self.db = Database(path)

    def close(self):
        self.db.close()

    def earliest(self):
        row = self.db.query("SELECT MIN(ZDATE) FROM ZCALLRECORD WHERE ZDATE > 0").fetchone()
        return datetime.fromtimestamp(row[0] + APPLE_EPOCH).date() if row and row[0] else None

    def collect(self, period, contacts):
        records = self.db.query(
            """SELECT ZDATE, ZDURATION, ZADDRESS, ZORIGINATED, ZANSWERED, ZCALLTYPE
               FROM ZCALLRECORD WHERE ZDATE >= ? AND ZDATE < ? ORDER BY ZDATE""",
            (period.start_ts - APPLE_EPOCH, period.end_ts - APPLE_EPOCH),
        ).fetchall()
        calls = []
        for when, seconds, address, outgoing, answered, kind in records:
            if isinstance(address, bytes):
                address = address.decode("utf-8", "replace")
            address = (address or "").strip()
            if address and is_automated(address):
                continue
            seconds = seconds or 0
            calls.append({
                "when": datetime.fromtimestamp(when + APPLE_EPOCH),
                "seconds": seconds,
                "person": contacts.person(address) if address else None,
                "outgoing": bool(outgoing),
                # Outgoing calls don't reliably set the answered flag.
                "connected": seconds > 0,
                "missed": not outgoing and not answered and not seconds,
                "kind": KINDS.get(kind, "other"),
            })
        # Unknown numbers that never led to a conversation are mostly spam.
        real = {c["person"]["id"] for c in calls
                if c["person"] and (c["person"]["known"] or c["connected"])}
        calls = [c for c in calls if not c["person"] or c["person"]["id"] in real]
        if not calls:
            return None

        people = defaultdict(lambda: {"calls": 0, "seconds": 0})
        for call in calls:
            if call["person"] and call["connected"]:
                entry = people[call["person"]["id"]]
                entry.update(id=call["person"]["id"], name=call["person"]["name"])
                entry["calls"] += 1
                entry["seconds"] += call["seconds"]
        ranked = sorted(people.values(), key=lambda p: (-p["seconds"], p["name"]))

        daily, minutes = Counter(), defaultdict(float)
        for call in calls:
            day = call["when"].date().isoformat()
            daily[day] += 1
            minutes[day] += call["seconds"] / 60
        longest = max(calls, key=lambda c: c["seconds"])
        missed = Counter(c["person"]["id"] for c in calls if c["missed"] and c["person"])
        names = {c["person"]["id"]: c["person"]["name"] for c in calls if c["person"]}
        grid = [[0] * 24 for _ in range(7)]
        for call in calls:
            grid[call["when"].weekday()][call["when"].hour] += 1
        earliest = self.earliest()
        late_start = earliest and earliest > period.first_day + timedelta(days=7)
        return {
            "total": len(calls),
            "connected": sum(c["connected"] for c in calls),
            "seconds": sum(c["seconds"] for c in calls),
            "outgoing": sum(c["outgoing"] for c in calls),
            "missed": sum(c["missed"] for c in calls),
            "through": period.last_day.isoformat(), "complete": period.complete,
            "since": earliest.isoformat() if late_start else None,
            "daily": dict(sorted(daily.items())),
            "daily_minutes": {day: round(n, 1) for day, n in sorted(minutes.items())},
            "kinds": {kind: sum(c["seconds"] for c in calls if c["kind"] == kind)
                      for kind in ("phone", "video", "audio", "other")},
            "people": ranked[:25],
            "grid": grid,
            "tag": _phone_tag(calls),
            "longest": {
                "id": longest["person"]["id"] if longest["person"] else None,
                "name": longest["person"]["name"] if longest["person"] else None,
                "seconds": longest["seconds"], "day": longest["when"].date().isoformat(),
            } if longest["seconds"] else None,
            "most_missed": [{"id": i, "name": names[i], "calls": n} for i, n in missed.most_common(1) if n > 2],
        }

    @staticmethod
    def scenes(stats, past, look):
        from yearwrap.story import calls
        return calls.build(stats, past, look)


def _phone_tag(calls):
    """The longest run of calls between two people in which nobody got through."""
    runs, best = {}, None
    for call in calls:
        if not call["person"]:
            continue
        key = call["person"]["id"]
        if call["connected"]:
            runs.pop(key, None)
            continue
        run = runs.setdefault(key, [])
        run.append(call["outgoing"])
        # It takes two to play: both sides have to have tried.
        if len(run) >= 3 and len(set(run)) == 2 and (best is None or len(run) > best["calls"]):
            best = {"id": key, "name": call["person"]["name"], "calls": len(run)}
    return best
