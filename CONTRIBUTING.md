# Contributing

Bug reports are welcome, especially from macOS versions and message histories unlike mine. **Never attach a report, a database or a screenshot with real names.** Use `--demo` or `--hide-names`.

## Set up

There's nothing to install. Clone the repo, then:

```bash
python3 -m yearwrap --demo
```

```bash
python3 -m unittest
```

The browser test opens the demo in Chromium and WebKit, the engine in Safari:

```bash
pip install playwright && playwright install chromium webkit
```

```bash
python tests/browser.py
```

## How it fits together

| Step | Where |
| --- | --- |
| Read a database and count things | `yearwrap/sources/` |
| Decide which pages to show and what they say | `yearwrap/story/` |
| Draw and animate each kind of page | `yearwrap/assets/scenes.js` |
| Move between pages | `yearwrap/assets/cuts.js` |
| Invent data for the demo and the tests | `yearwrap/demo.py` |

Python writes the pages as plain data. The browser draws them, and escapes every string.

## Add a source

1. Write a class like the ones in `yearwrap/sources/`. `yearwrap/sources/__init__.py` lists what it needs. Then add it to `ALL` there.
2. Write its pages in `yearwrap/story/`. Each one is a dict with a `kind`. You can reuse kinds; this one is a page of bubbles:

   ```python
   {"kind": "bubbles", "title": "Your top artists", "line": "By hours played.",
    "bubbles": [{"label": "Nina Simone", "n": 41, "color": 0}]}
   ```

3. For a new look, add a scene to `scenes.js`. The comment at the top explains what it returns.
4. Make the demo invent some data for it, and add tests.

## Ground rules

- No network requests, in Python or in the report.
- Only the standard library.
- Open Apple's data read-only.
- Never save what people wrote. If a stat holds words from messages, add its key to `NOT_SAVED` in `history.py` and `LEFT_OUT` in `privacy.py`.

## Release

1. Change the version in `yearwrap/__init__.py` and add its notes to `CHANGELOG.md`.
2. If pages changed, run `python docs/images.py` to remake the README pictures.
3. Push to `main` and wait for the tests. This also updates the live demo.
4. Push a tag such as `v1.1.0`. GitHub tests it, builds `yearwrap.pyz` and publishes the release.
