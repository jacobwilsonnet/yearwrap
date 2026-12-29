"""Read-only access to the SQLite databases macOS keeps."""

import os
import shutil
import sqlite3
import tempfile
from pathlib import Path


class SourceMissing(Exception):
    """The database isn't on this computer."""


class AccessDenied(Exception):
    """macOS refused to let this program read the database."""


class Database:
    """Opens a database read-only. Never writes to the original."""

    def __init__(self, path):
        self.path = Path(path)
        self._copy = None
        try:
            with open(self.path, "rb") as handle:
                handle.read(16)
        except FileNotFoundError:
            raise SourceMissing(str(self.path))
        except PermissionError:
            raise AccessDenied(str(self.path))
        try:
            self.connection = self._connect(self.path)
        except sqlite3.OperationalError:
            # A database in write-ahead mode can refuse a read-only connection
            # when no other program has it open. Read a private copy instead.
            self.connection = self._connect(self._make_copy())

    @staticmethod
    def _connect(path):
        connection = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)
        connection.text_factory = lambda raw: raw.decode("utf-8", "replace")
        try:
            connection.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchall()
        except sqlite3.Error:
            connection.close()
            raise
        return connection

    def _make_copy(self):
        self._copy = tempfile.mkdtemp(prefix="yearwrap-")  # readable only by this user
        for suffix in ("", "-wal"):
            source = str(self.path) + suffix
            if os.path.exists(source):
                shutil.copy(source, os.path.join(self._copy, self.path.name + suffix))
        return os.path.join(self._copy, self.path.name)

    def columns(self, table):
        return {row[1] for row in self.connection.execute("PRAGMA table_info(%s)" % table)}

    def query(self, sql, parameters=()):
        return self.connection.execute(sql, parameters)

    def close(self):
        self.connection.close()
        if self._copy:
            shutil.rmtree(self._copy, ignore_errors=True)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
