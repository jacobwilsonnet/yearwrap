"""Color themes. Each year picks one in turn; --theme overrides it.

  night   behind the dots, the planets and the race
  paper   behind the message bubbles, with ink for text on it
  fields  backgrounds the poster pages take turns with. Each has bg, ink for
          text, pop for the shape that matters most and soft for quiet shapes.

The people keep the same colors in every theme and on every page.
"""

PEOPLE = ["#ff7a5c", "#ffd35c", "#7cc9ff", "#ff9ccb", "#8ee6b8"]
OTHERS = "#b99be0"
GROUPS = "#fff3f8"
LIGHT = "#fff3f8"  # text on night


def _field(bg, ink, pop, soft):
    return {"bg": bg, "ink": ink, "pop": pop, "soft": soft}


THEMES = {
    "harbor": {
        "night": "#0c3140", "paper": "#eef6f3", "ink": "#0d2a35",
        "fields": [
            _field("#ffb38a", "#2b1420", "#a3243b", "#ffc9aa"),
            _field("#0f5a6b", "#f3f7ee", "#ffb38a", "#237082"),
            _field("#d8ecec", "#0d3440", "#c4391d", "#bcdcdd"),
            _field("#a3243b", "#ffeee3", "#ffc64d", "#b83c50"),
        ],
    },
    "meadow": {
        "night": "#1e2560", "paper": "#fdf6dc", "ink": "#23301a",
        "fields": [
            _field("#f4d03e", "#23301a", "#1c6b45", "#f8df75"),
            _field("#1c6b45", "#f7f6df", "#f9b4d0", "#2e7d56"),
            _field("#f9b4d0", "#3a1230", "#a81f4e", "#fccbdf"),
            _field("#3445a8", "#f2f1ff", "#f4d03e", "#4a5ab5"),
        ],
    },
    "persimmon": {
        "night": "#32123a", "paper": "#f3f7ff", "ink": "#2a0a2e",
        "fields": [
            _field("#f0532d", "#2a0a10", "#ffe7c2", "#f56f4c"),
            _field("#ffc6d3", "#3b0a1e", "#c8261b", "#ffd8e1"),
            _field("#1d4532", "#fdf0d2", "#ffb52e", "#2c5944"),
            _field("#ffb52e", "#35130a", "#a3231c", "#ffc75e"),
        ],
    },
    "lagoon": {
        "night": "#2a1a4f", "paper": "#fff3ee", "ink": "#2a1a4f",
        "fields": [
            _field("#17a398", "#04211f", "#fff3c9", "#37b3a9"),
            _field("#fff0c2", "#12343b", "#d1401f", "#f7e2a1"),
            _field("#6a2c8f", "#f6edff", "#5fe0c5", "#7c43a0"),
            _field("#ff8a70", "#2f0f1f", "#33205c", "#ffa28c"),
        ],
    },
}


def theme_for(year, name=None):
    names = list(THEMES)
    return dict(THEMES[name or names[year % len(names)]], people=PEOPLE, others=OTHERS, groups=GROUPS, light=LIGHT)
