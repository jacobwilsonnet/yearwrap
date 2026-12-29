"""Color themes. Each year picks one in turn; --theme overrides it.

A theme is four fields that the slides rotate through. Each field has:
  bg    the full-screen color
  ink   text
  pop   the shape or number that matters most
  soft  quiet shapes behind it
"""


def _field(bg, ink, pop, soft):
    return {"bg": bg, "ink": ink, "pop": pop, "soft": soft}


THEMES = {
    "harbor": [
        _field("#0f4c5c", "#f3f7ee", "#ffb38a", "#1d6374"),
        _field("#ffb38a", "#2b1420", "#a3243b", "#ffc9aa"),
        _field("#d8ecec", "#0d3440", "#c4391d", "#bcdcdd"),
        _field("#a3243b", "#ffeee3", "#ffc64d", "#b83c50"),
    ],
    "meadow": [
        _field("#f4d03e", "#23301a", "#1c6b45", "#f8df75"),
        _field("#1c6b45", "#f7f6df", "#f9b4d0", "#2e7d56"),
        _field("#f9b4d0", "#3a1230", "#a81f4e", "#fccbdf"),
        _field("#2c3a8c", "#f2f1ff", "#f4d03e", "#41509f"),
    ],
    "persimmon": [
        _field("#f0532d", "#2a0a10", "#ffe7c2", "#f56f4c"),
        _field("#ffc6d3", "#3b0a1e", "#c8261b", "#ffd8e1"),
        _field("#1d4532", "#fdf0d2", "#ffb52e", "#2c5944"),
        _field("#ffb52e", "#35130a", "#a3231c", "#ffc75e"),
    ],
    "lagoon": [
        _field("#17a398", "#04211f", "#fff3c9", "#37b3a9"),
        _field("#fff0c2", "#12343b", "#d1401f", "#f7e2a1"),
        _field("#33205c", "#f6edff", "#5fe0c5", "#463270"),
        _field("#ff8a70", "#2f0f1f", "#33205c", "#ffa28c"),
    ],
}


def theme_for(year, name=None):
    names = list(THEMES)
    return THEMES[name or names[year % len(names)]]
