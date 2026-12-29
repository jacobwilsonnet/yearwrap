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
