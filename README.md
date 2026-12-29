# yearwrap

**Your year in messages and calls, as an animated story made on your own Mac.**

[![Tests](https://github.com/jacobwilsonnet/yearwrap/actions/workflows/test.yml/badge.svg)](https://github.com/jacobwilsonnet/yearwrap/actions/workflows/test.yml)
[![Latest release](https://img.shields.io/github/v/release/jacobwilsonnet/yearwrap)](https://github.com/jacobwilsonnet/yearwrap/releases/latest)

![Three pages of a yearwrap report playing side by side: dots rearranging into charts, a clock wiping the screen, and a race between friends that ends in a pile of bubbles](docs/demo.gif)

### [Try the live demo](https://jacobwilsonnet.github.io/yearwrap/)

Yearwrap reads the Messages app, your call and FaceTime history and your contacts, then writes one HTML file to tap through. It works for any year you still have data for. Nothing leaves your Mac.

*Everyone in these pictures is invented.*

## Make yours

You need a Mac and Python 3.9 or later. If you don't have Python, macOS offers to install it the first time you run `python3`.

**1. Let your terminal read your messages.** Open **System Settings > Privacy & Security > Full Disk Access** and turn on your terminal app. Quit and reopen it. You can turn this off again afterwards.

**2. Download yearwrap.**

```bash
curl -LO https://github.com/jacobwilsonnet/yearwrap/releases/latest/download/yearwrap.pyz
```

**3. Run it.**

```bash
python3 yearwrap.pyz
```

The report opens in your browser. In January it shows the year that just ended.

Want to look first? This uses invented data and needs no permissions:

```bash
python3 yearwrap.pyz --demo
```

<details>
<summary>Other ways to install</summary>

With [pipx](https://pipx.pypa.io), which gives you a `yearwrap` command:

```bash
pipx install git+https://github.com/jacobwilsonnet/yearwrap.git
```

From source:

```bash
git clone https://github.com/jacobwilsonnet/yearwrap.git && cd yearwrap && python3 -m yearwrap
```

</details>

## What's inside

![Ten pages of a report, including reply speed as an orbit, a favorite emoji made of dots, double texts, phone tag and a summary](docs/pages.png)

- **People:** your top people, who led each stretch of the year, the race for number one, new faces, and the friend who went quiet and came back
- **Habits:** every day of the year, who you text at each time of day, how fast you reply, double texts and your longest streak
- **Words:** how you laugh, the words you wore out, love, sorry and thanks, and your top emoji
- **Calls:** hours talked, your top people on calls, when you call, phone tag, and who you text more than you call
- **Years:** how this year compares with up to four before it

Pages with nothing worth showing are left out, so yours may be shorter.

Tap, swipe or use the arrow keys, or press **Play** to let it run. Drag the bubbles to throw them. **Save image** downloads the page as a 1080 by 1920 PNG.

## Options

| Option | What it does |
| --- | --- |
| `--year 2025` | Shows a different year |
| `--hide-names` | Makes a version to share, with "Friend 1" and "Group 1" for names |
| `--skip calls` | Leaves out a source (`messages` or `calls`) |
| `--theme meadow` | Picks the colors: `harbor`, `meadow`, `persimmon` or `lagoon` |
| `--no-save` | Doesn't save totals for future comparisons |
| `-o FILE` | Chooses where the report goes |

`--help` lists the rest.

## Privacy

- Yearwrap makes no network requests, and the report blocks them too.
- It opens Apple's databases read-only.
- Message text is read on your Mac to count things like laughs and favorite words. Your most-used words and the sites you link to appear in the report, and nowhere else.
- Yearly totals, including the names of your top contacts, are saved in `~/Library/Application Support/yearwrap` so that later years can compare. Delete that folder at any time.
- The report shows real names. `--hide-names` replaces them, and leaves out your most-used words and the sites you share. Your totals and dates still show.

## How it counts

- Only what's on this Mac counts. To keep old messages, set **Messages > Settings > General > Keep Messages** to **Forever**.
- macOS may trim call history. When it starts partway through the year, the page says so.
- Reactions are counted separately from messages.
- Short codes, business chats, notes to yourself and unknown numbers you never answered are left out.
- A new conversation starts after four quiet hours. Reply time is the median, ignoring gaps over 12 hours.
- A double text is a message sent at least ten minutes after your last one, with no answer in between.
- Time spent typing assumes 40 words a minute.
- New faces and comebacks need messages from before the year began. Counting edited and unsent messages needs macOS Ventura or later.

## If something goes wrong

- **"macOS blocked access":** Full Disk Access is off for the app you're using, or the app hasn't been restarted since you turned it on.
- **People show as phone numbers:** they aren't in the Contacts app on this Mac.
- **A year looks too small:** older messages may never have synced to this Mac. Check that **Messages in iCloud** has finished syncing.
- **Anything else:** [open an issue](https://github.com/jacobwilsonnet/yearwrap/issues/new/choose). Issues are public, so leave out names, numbers and messages.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for how it works and how to add a source.

## Credits

Inspired by [wrap2025](https://github.com/kothari-nikunj/wrap2025) by Nikunj Kothari. The code is under the [MIT License](LICENSE). The typeface is [Gabarito](https://github.com/naipefoundry/gabarito), under the [SIL Open Font License](yearwrap/assets/GABARITO-LICENSE.txt).

Not affiliated with Apple.
