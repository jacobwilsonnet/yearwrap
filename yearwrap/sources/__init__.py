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
  scenes(stats, past, look)
                 that source's pages, as a list of dicts. "kind" names a page
                 drawn in assets/scenes.js; the rest is the data it shows
  close()

To add one, write the class and list it here. Its pages can reuse any
kind in assets/scenes.js, or add one there.
"""

from yearwrap.sources.calls import Calls
from yearwrap.sources.messages import Messages

ALL = [Messages, Calls]
