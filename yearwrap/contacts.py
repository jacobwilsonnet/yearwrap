"""Turns phone numbers and emails into people, using the Mac's Contacts."""

import re
import sqlite3
from pathlib import Path

from yearwrap.database import AccessDenied, Database, SourceMissing


def phone_key(number):
    """Last ten digits, so +1 (555) 010-1234 and 555-010-1234 match."""
    digits = re.sub(r"\D", "", number).lstrip("0")
    return digits[-10:]


def pretty_phone(handle):
    digits = re.sub(r"\D", "", handle)
    if len(digits) == 11 and digits[0] == "1":
        digits = digits[1:]
    if len(digits) == 10 and not handle.startswith("+") or handle.startswith("+1"):
        return "(%s) %s-%s" % (digits[:3], digits[3:6], digits[6:])
    return handle


def is_automated(handle):
    """Short codes, business chats and named senders such as 'MyBank'."""
    if "@" in handle:
        return False
    if handle.lower().startswith("urn:"):
        return True
    return len(re.sub(r"\D", "", handle)) <= 6


class Contacts:
    def __init__(self):
        self._names = {}

    @classmethod
    def load(cls, folder):
        """Reads every account's address book. Returns an empty one if none can be read."""
        book = cls()
        folder = Path(folder)
        try:
            paths = [folder / "AddressBook-v22.abcddb"]
            paths += sorted(folder.glob("Sources/*/AddressBook-v22.abcddb"))
        except OSError:
            return book
        for path in paths:
            try:
                with Database(path) as db:
                    book._read(db)
            except (SourceMissing, AccessDenied, sqlite3.Error, OSError):
                continue
        return book

    def _read(self, db):
        people = {}
        for row, first, last, company in db.query(
            "SELECT Z_PK, ZFIRSTNAME, ZLASTNAME, ZORGANIZATION FROM ZABCDRECORD"
        ):
            name = " ".join(part.strip() for part in (first, last) if part and part.strip())
            name = name or (company or "").strip()
            if name:
                people[row] = name
        for owner, number in db.query("SELECT ZOWNER, ZFULLNUMBER FROM ZABCDPHONENUMBER"):
            if owner in people and number:
                self.add(people[owner], number)
        for owner, email in db.query("SELECT ZOWNER, ZADDRESS FROM ZABCDEMAILADDRESS"):
            if owner in people and email:
                self.add(people[owner], email)

    def add(self, name, handle):
        self._names.setdefault(self._key(handle), name)

    @staticmethod
    def _key(handle):
        handle = handle.strip().lower()
        return handle if "@" in handle else phone_key(handle)

    def __len__(self):
        return len(set(self._names.values()))

    def name_parts(self):
        """Every word in anyone's name, lower case."""
        return {part for name in self._names.values() for part in re.findall(r"[^\W\d_]+", name.lower())}

    def person(self, handle):
        """{'id', 'name', 'known'}. One person's numbers and emails share an id."""
        key = self._key(handle)
        name = self._names.get(key) if key else None
        if name:
            return {"id": "name:" + name.casefold(), "name": name, "known": True}
        label = handle if "@" in handle else pretty_phone(handle)
        return {"id": "handle:" + (key or handle), "name": label, "known": False}
