"""Message text: finding it, counting words and spotting emoji."""

import re


def decode_attributed_body(blob):
    """Pulls the plain text out of a message's attributedBody.

    Newer macOS versions often leave the text column empty and keep the text
    only here, in Apple's old "typedstream" format. The string follows the
    NSString class name: a '+' marker, a length, then UTF-8 bytes.
    """
    if not blob:
        return ""
    start = blob.find(b"NSString")
    if start < 0:
        return ""
    marker = blob.find(b"+", start + 8, start + 24)
    if marker < 0:
        return ""
    position = marker + 1
    size = blob[position:position + 1]
    if size == b"\x81":
        length, position = int.from_bytes(blob[position + 1:position + 3], "little"), position + 3
    elif size == b"\x82":
        length, position = int.from_bytes(blob[position + 1:position + 5], "little"), position + 5
    elif size:
        length, position = size[0], position + 1
    else:
        return ""
    return blob[position:position + length].decode("utf-8", "replace")


def clean(text):
    """Drops the placeholder characters that stand for attachments."""
    return (text or "").replace("\ufffc", "").replace("\ufffd", "").strip()


def count_words(text):
    return sum(1 for word in text.split() if any(ch.isalnum() for ch in word))


_TONES = "\U0001F3FB-\U0001F3FF"
_BASE = "(?:[\u231a\u231b\u23e9-\u23f3\u2600-\u27bf\u2b50\u2b55\U0001F300-\U0001FAFF\U0001F004\U0001F0CF])"
_ONE = _BASE + "\ufe0f?[" + _TONES + "]?"
_EMOJI = re.compile("[\U0001F1E6-\U0001F1FF]{2}|" + _ONE + "(?:\u200d(?:" + _ONE + "|[\u2640\u2642]\ufe0f?))*")


def find_emoji(text):
    """Emoji in the text, ignoring skin tone so that variants count together."""
    found = []
    for match in _EMOJI.findall(text):
        plain = re.sub("[\ufe0f" + _TONES + "]", "", match)
        if not plain:
            continue
        # Older symbols such as the red heart need this to show in colour.
        found.append(plain + "\ufe0f" if len(plain) == 1 and ord(plain) < 0x3000 else plain)
    return found


_TEXT_TAPBACK = re.compile(
    "^(?:(Loved|Liked|Disliked|Laughed at|Emphasized|Questioned) (?:[\u201c\"].*[\u201d\"]|an? \\w+.*)"
    "|Reacted (\\S+) to .+)$",
    re.S,
)
_TAPBACK_WORDS = {
    "Loved": "\u2764\ufe0f", "Liked": "\U0001F44D", "Disliked": "\U0001F44E",
    "Laughed at": "\U0001F602", "Emphasized": "\u203c\ufe0f", "Questioned": "\u2753\ufe0f",
}


def text_tapback(text):
    """The reaction, when a phone sent it as words: Liked "see you there"."""
    match = _TEXT_TAPBACK.match(text)
    if not match:
        return None
    return _TAPBACK_WORDS.get(match.group(1)) or match.group(2)


# What you say. Everything here runs on this Mac, and only counts are kept.

_LAUGHS = [
    ("hahahaha", re.compile(r"\b(?:a?ha){3,}h?\b", re.I)),
    ("haha", re.compile(r"\b(?:a?ha){2}h?\b", re.I)),
    ("LOL", re.compile(r"\blo+l(?:ol)*(?:z|s)?\b", re.I)),
    ("LMAO", re.compile(r"\blmf?a+o+\b", re.I)),
    ("hehe", re.compile(r"\b(?:he){2,}h?\b", re.I)),
    ("heh", re.compile(r"\bheh\b", re.I)),
    ("jaja", re.compile(r"\b(?:ja){2,}\b", re.I)),
    ("\U0001F602", re.compile("[\U0001F602\U0001F923]")),
]
_PHRASES = {
    "love": re.compile(r"\b(?:love|luv) (?:you|u|ya|y[\u2019']?all)\b|\bily\b", re.I),
    "sorry": re.compile(r"\bsorry\b|\bmy bad\b|\bapologi[sz]e\b|\bapologies\b", re.I),
    "thanks": re.compile(r"\bthanks?\b|\bthx\b|\bty\b", re.I),
}
_LINK = re.compile(r"https?://([^/\s?#:]+)\S*", re.I)
_WORD = re.compile(r"[^\W\d_]+(?:[\u2019'][^\W\d_]+)*")
_SITES = {"youtu.be": "youtube.com", "vm.tiktok.com": "tiktok.com", "twitter.com": "x.com",
          "maps.app.goo.gl": "maps.google.com", "open.spotify.com": "spotify.com"}

STOPWORDS = frozenset("""
a about after again all also always am an and any are aren't around as at back be because been before being but by
can can't could couldn't did didn't do does doesn't doing don't done down each even ever every few for from get
gets getting give go goes going gonna good got gotta had has hasn't have haven't having he he's her here him his
how i i'd i'll i'm i've if im in into is isn't it it's its just know last let let's like little look lot made make
maybe me mean more most much my need never new next no not now of off oh ok okay on one only or other our out over
people please put really right said same say see she she's should so some someone something still stuff sure take
tell than that that's the their them then there there's these they they're thing things think this those though
time to today tomorrow tonight too try two u up us use very wait want was wasn't way we we'll we're we've well went
were what what's when where which while who why will with won't work would yeah year years yep yes yesterday yet
you you'd you'll you're you've your yours ur dont cant thats didnt lol haha hahaha lmao
""".split())


def laugh(text):
    """The kind of laugh in a message, if there is one."""
    return next((name for name, pattern in _LAUGHS if pattern.search(text)), None)


def phrases(text):
    return [name for name, pattern in _PHRASES.items() if pattern.search(text)]


def sites(text):
    """The sites linked to, without www."""
    found = []
    for host in _LINK.findall(text):
        host = re.sub(r"^(?:www|m|mobile)\.", "", host.lower())
        found.append(_SITES.get(host, host))
    return found


def vocabulary(text):
    """The distinct words in a message, lower case, without links."""
    words = (w.lower().replace("\u2019", "'") for w in _WORD.findall(_LINK.sub(" ", text)))
    return {w for w in words if len(w) > 2 and w not in STOPWORDS}
