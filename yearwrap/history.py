"""Yearly summaries kept on this Mac, so that later reports can look back.

Databases lose old data: messages get deleted and call history is trimmed.
A saved summary keeps the totals. It holds counts and names, never any text.
"""

import json
import os
from pathlib import Path

DEFAULT_FOLDER = "~/Library/Application Support/yearwrap"

# Raise this when a change to the counting makes old summaries incomparable.
FORMAT = 2

# Taken from what people wrote, so it goes in the report but is never saved.
NOT_SAVED = ("worn", "sites")


class History:
    def __init__(self, folder=None):
        self.folder = Path(folder or DEFAULT_FOLDER).expanduser()

    def _path(self, year):
        return self.folder / ("%d.json" % year)

    def load(self, year):
        """{source id: stats} for a year, or {} when nothing usable is saved."""
        try:
            saved = json.loads(self._path(year).read_text("utf-8"))
        except (OSError, ValueError):
            return {}
        if not isinstance(saved, dict) or saved.get("format") != FORMAT:
            return {}
        return saved.get("sources") or {}

    def merge(self, year, live):
        """Saved and freshly read stats together, keeping the fuller one of each source."""
        merged = dict(self.load(year))
        for source, stats in live.items():
            if source not in merged or stats["total"] >= merged[source]["total"]:
                merged[source] = stats
        return merged

    def save(self, year, live):
        self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        live = {source: {key: value for key, value in stats.items() if key not in NOT_SAVED}
                for source, stats in live.items()}
        body = {"format": FORMAT, "year": year, "sources": self.merge(year, live)}
        write_private(self._path(year), json.dumps(body, ensure_ascii=False, indent=1))
        return self._path(year)


def write_private(path, text):
    """Writes a file only this user can read, replacing any old one in one step."""
    path = Path(path)
    temporary = path.with_name(path.name + ".tmp")
    if temporary.exists():
        temporary.unlink()
    descriptor = os.open(str(temporary), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        handle.write(text)
    os.replace(str(temporary), str(path))
