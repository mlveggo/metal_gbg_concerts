"""Shared helpers for turning page text into event fields."""
import html, re

_SEPARATOR = re.compile(r"\s+\+\s*|\s*\+\s+|\s+(?:[|/x×]|feat\.?)\s+", re.I)
_SUPPORT = re.compile(r"^(?:special guests?|support)\b\s*:?\s*", re.I)
# Tour name, venue, "slutsålt", country, date or "@ venue". Musicals keep theirs: "Viking" is also a band.
_SUFFIX = re.compile(r"\s+[-–]\s(?!.*\bmusical\b).*|(?:\s*\([^)]*\)|\s+\d+/\d+)*(?:(?<=\S)\s*@.*|$)", re.I)


def clean(markup):
    """Markup to plain text on one line."""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", markup)).split())


def split_artists(title):
    """'A (UK) + Support: B - Slutsålt' -> ['A', 'B']"""
    names = (_SUPPORT.sub("", _SUFFIX.sub("", part.strip())) for part in _SEPARATOR.split(title))
    return [n for n in names if n] or [title]


def split_bill(title):
    """Also splits 'A, B & C' and 'Rock & Roll Party med A & B', but not 'Prince Daddy & the Hyena'."""
    title = re.sub(r"^.*\smed\s+", "", title)
    return split_artists(re.sub(r",\s+|\s+&\s+(?!the\b)", " + ", title))
