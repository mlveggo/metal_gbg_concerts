"""Shared helpers for turning page text into event fields."""
import html, re

_SEPARATOR = re.compile(r"\s+\+\s*|\s*\+\s+|\s+(?:[|/x×]|feat\.?)\s+", re.I)
_SUPPORT = re.compile(r"^(?:special guests?|support)\b\s*:?\s*", re.I)


def clean(markup):
    """Markup to plain text on one line."""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", markup)).split())


def split_artists(title):
    """'A (UK) + Support: B - Slutsålt' -> ['A', 'B']"""
    title = re.sub(r"\s+[-–]\s+slutsålt\W*$", "", title, flags=re.I)
    names = (_SUPPORT.sub("", re.sub(r"\s*\([^)]*\)$", "", part.strip())) for part in _SEPARATOR.split(title))
    return [n for n in names if n] or [title]
