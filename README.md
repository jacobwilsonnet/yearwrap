# yearwrap

Your year in messages and calls, as a slideshow made on your own Mac.

Yearwrap reads the Messages app, your call and FaceTime history and your contacts, then writes one HTML file you can tap through. It works for any year you still have data for.

It's early: tested with invented data, not yet widely run on real Macs.

## Try it with invented data

```bash
git clone https://github.com/jacobwilsonnet/yearwrap.git
cd yearwrap
python3 -m yearwrap --demo
```

## Make your own

1. Open **System Settings > Privacy & Security > Full Disk Access** and turn on your terminal app. Quit and reopen it.
2. Run:

```bash
python3 -m yearwrap
```

It needs macOS and Python 3.9 or later, and nothing else. In January it shows the year that just ended. For another year, use `--year 2025`.

| Option | What it does |
| --- | --- |
| `--year 2025` | Shows a different year |
| `--hide-names` | Replaces people and groups with "Friend 1" and "Group 1", for sharing |
| `--skip calls` | Leaves out a source (`messages` or `calls`) |
| `--theme meadow` | Picks the colors: `harbor`, `meadow`, `persimmon` or `lagoon` |
| `--no-save` | Doesn't save totals for future comparisons |
| `-o FILE` | Chooses where the report goes |

In the report, use the arrow keys, tap, or the buttons. **Save image** downloads the current slide as a 1080 by 1920 PNG.

## Privacy

- Yearwrap makes no network requests, and the report blocks them too.
- It opens Apple's databases read-only.
- It saves yearly totals, including the names of your top contacts, in `~/Library/Application Support/yearwrap` so that later years can compare. It never saves message text. Delete that folder at any time.
- The report shows real names unless you use `--hide-names`. Your totals and dates still show.

## What it can and can't count

- Only what's on this Mac counts. To keep old messages, set **Messages > Settings > General > Keep Messages** to **Forever**.
- macOS may trim call history. When it starts partway through the year, the slide says so.
- Reactions are counted separately from messages.
- Short codes, business chats, notes to yourself and unknown numbers you never answered are left out.
- A new conversation starts after four quiet hours. Reply time is the median, ignoring gaps over 12 hours.

## Development

```bash
python3 -m unittest
```

`python3 build.py` packs everything into one file, `dist/yearwrap.pyz`. To add a source, see `yearwrap/sources/__init__.py`.

## Credits

Inspired by [wrap2025](https://github.com/kothari-nikunj/wrap2025) by Nikunj Kothari. The typeface is [Gabarito](https://github.com/naipefoundry/gabarito), under the [SIL Open Font License](yearwrap/assets/GABARITO-LICENSE.txt).

Not affiliated with Apple.
