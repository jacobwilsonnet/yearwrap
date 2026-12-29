"""The command line."""

import argparse
import sqlite3
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from yearwrap import __version__, demo, render
from yearwrap.contacts import Contacts
from yearwrap.database import AccessDenied, SourceMissing
from yearwrap.history import History, write_private
from yearwrap.period import Period, default_year
from yearwrap.privacy import hide_names
from yearwrap.story import Look, deck, plural
from yearwrap.sources import ALL
from yearwrap.themes import THEMES, theme_for

CONTACTS = "~/Library/Application Support/AddressBook"
YEARS_BACK = 4
ISSUES = "https://github.com/jacobwilsonnet/yearwrap/issues"
FULL_DISK_ACCESS = "x-apple.systempreferences:com.apple.preference.security?Privacy_AllFiles"


def parser():
    p = argparse.ArgumentParser(
        prog="yearwrap", description="Your year in messages and calls, made on your own Mac.")
    p.add_argument("--year", type=int, help="the year to show (default: this year, or last year in January)")
    p.add_argument("-o", "--output", type=Path, help="where to write the report (default: yearwrap-YEAR.html)")
    p.add_argument("--hide-names", action="store_true", help="replace people and groups with 'Friend 1', 'Group 1'")
    p.add_argument("--skip", action="append", default=[], choices=[s.id for s in ALL], help="leave a source out")
    p.add_argument("--theme", choices=list(THEMES), help="pick the colors (default: a different set each year)")
    p.add_argument("--no-save", action="store_true", help="don't save this year's totals for future comparisons")
    p.add_argument("--no-open", action="store_true", help="don't open the report when it's done")
    p.add_argument("--demo", action="store_true", help="make a report from invented data")
    p.add_argument("--version", action="version", version="yearwrap " + __version__)
    paths = p.add_argument_group("using copies or backups")
    for source in ALL:
        paths.add_argument("--%s-db" % source.id, metavar="FILE", help="read %s from this file" % source.title)
    paths.add_argument("--contacts-dir", metavar="FOLDER", help="read Contacts from this folder")
    paths.add_argument("--history-dir", metavar="FOLDER", help="keep yearly totals in this folder")
    return p


def main(argv=None, now=None):
    options = parser().parse_args(argv)
    try:
        return start(options, now)
    except KeyboardInterrupt:
        print("\nStopped.")
        return 130
    except OSError as error:
        where = " (%s)" % error.filename if error.filename else ""
        print("\nCouldn't finish: %s%s" % (error.strerror or error, where))
        return 1


def start(options, now=None):
    now = now or datetime.now()
    year = options.year or default_year(now)
    if not 2001 <= year <= now.year:
        print("There's nothing to show for %d yet." % year if year > now.year else "Choose a year from 2001 on.")
        return 2
    if options.demo:
        with tempfile.TemporaryDirectory(prefix="yearwrap-demo-") as folder:
            print("Making up two years of messages and calls...")
            demo.build(folder, year, now)
            options.messages_db = folder + "/chat.db"
            options.calls_db = folder + "/CallHistory.storedata"
            options.contacts_dir = folder
            options.history_dir = folder + "/history"
            options.output = options.output or Path("yearwrap-demo.html")
            return run(options, year, now)
    return run(options, year, now)


def open_sources(options):
    sources, denied = [], False
    for source in ALL:
        if source.id in options.skip:
            continue
        chosen = getattr(options, source.id + "_db")
        try:
            sources.append(source(Path(chosen or source.default_path).expanduser()))
        except SourceMissing as error:
            print("  %s: not found at %s" % (source.title, error))
        except AccessDenied:
            print("  %s: macOS blocked access" % source.title)
            denied = True
        except sqlite3.Error as error:
            unreadable(source, error)
    return sources, denied


def unreadable(source, error):
    print("  %s: couldn't be read, so it's left out (%s)" % (source.title, error))
    print("    If this keeps happening, please report it: %s" % ISSUES)


def explain_access():
    print("""
Your terminal app needs permission to read this data:

  1. Open System Settings > Privacy & Security > Full Disk Access.
  2. Turn on the app you're using, such as Terminal or iTerm.
  3. Quit that app completely, open it again and rerun this command.

You can turn it off again afterwards.""")
    if sys.platform == "darwin":
        subprocess.run(["open", FULL_DISK_ACCESS], check=False)


def run(options, year, now):
    print("Yearwrap %d" % year)
    sources, denied = open_sources(options)
    try:
        if denied:
            explain_access()
            return 1
        if not sources:
            print("\nNo messages or calls to read. Yearwrap needs a Mac that uses Messages, or try --demo.")
            return 1
        contacts = Contacts.load(Path(options.contacts_dir or CONTACTS).expanduser())
        if len(contacts):
            print("  Contacts: %s" % plural(len(contacts), "name"))
        else:
            print("  Contacts: none found, so people will show as phone numbers")
        return report(options, year, now, sources, contacts)
    finally:
        for source in sources:
            source.close()


def progress(text=""):
    """A line that the next one replaces. Only shown to a person at a terminal."""
    if sys.stdout.isatty():
        print("\r\033[K" + (text and "  " + text), end="", flush=True)


def report(options, year, now, sources, contacts):
    history = History(options.history_dir)

    def read(which):
        period = Period(which, now)
        progress("Reading %d..." % which)
        found = {}
        for source in list(sources):
            try:
                found[source.id] = source.collect(period, contacts)
            except sqlite3.Error as error:  # Apple changes these databases now and then
                progress()
                unreadable(source, error)
                sources.remove(source)
                source.close()
        progress()
        return {key: stats for key, stats in found.items() if stats}

    live = read(year)
    if not sources:
        return 1
    # Data deleted since an earlier run is still in that run's saved totals.
    wanted = {source.id for source in sources}
    stats = {key: s for key, s in history.merge(year, live).items() if key in wanted}
    stats = {source.id: stats[source.id] for source in sources if source.id in stats}
    if not stats:
        print("\nNothing found for %d." % year)
        return 1
    for source in sources:
        if source.id in stats:
            found = stats[source.id]
            print("  %s: %s%s" % (source.title, "{:,}".format(found["total"]),
                                  ", starting %s" % found["since"] if found["since"] else ""))

    past = {}
    for older in range(year - 1, year - 1 - YEARS_BACK, -1):
        earlier = read(older)
        merged = {key: s for key, s in history.merge(older, earlier).items() if key in wanted}
        if merged:
            past[older] = merged
        if earlier and not options.no_save:
            history.save(older, earlier)
    if live and not options.no_save:
        history.save(year, live)

    look = Look(Period(year, now))
    if options.hide_names:
        stats, past = hide_names(stats, past)
    story = deck.build(look, stats, past, sources)
    output = (options.output or Path("yearwrap-%d.html" % year)).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    write_private(output, render.page(story, theme_for(year, options.theme)))
    print("\nSaved %s to %s" % (plural(len(story["pages"]), "page"), output))
    if not options.hide_names and not options.demo:
        print("It shows real names. Use --hide-names for a version to share.")
    if not options.no_open and sys.platform == "darwin":
        subprocess.run(["open", str(output)], check=False)
    return 0
