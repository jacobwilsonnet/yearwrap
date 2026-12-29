"""Where a year's data comes from.

A source is a class with:

  id, title      a short key and a readable name
  default_path   where macOS keeps the data
  __init__(path) opens it; raises SourceMissing or AccessDenied
  collect(period, contacts)
                 stats for one year as plain JSON data, or None if there are none.
                 Must include "total", "daily" ({iso date: n}) and "since"
                 (iso date when the data starts late in the year, else None).
                 Give people as {"id", "name"} so that --hide-names can find them.
  slides(stats, past, look)
                 that source's slides, built with yearwrap.slides
  close()

To add one, write the class and list it here. Nothing else needs to change.
"""

from yearwrap.sources.calls import Calls
from yearwrap.sources.messages import Messages

ALL = [Messages, Calls]
