"""Work out the year for sites that only show day and month."""
import datetime

MONTHS = "jan feb mar apr maj jun jul aug sep okt nov dec".split()
WEEKDAYS = "mån tis ons tor fre lör sön".split()


def today():  # replaced in the fixture tests by the day the page was saved
    return datetime.date.today()


def month_number(name):
    """Swedish or English, full or abbreviated."""
    short = name.casefold()[:3]
    return MONTHS.index({"may": "maj", "oct": "okt"}.get(short, short)) + 1


def _in_years(day, month, years):
    for year in years:
        try:
            yield datetime.date(year, month, day)
        except ValueError:  # 29 February
            pass


def by_weekday(day, month, weekday):
    """The weekday settles the year: a date falls on the same one again after 5 years at the earliest."""
    year, wanted = today().year, WEEKDAYS.index(weekday.casefold()[:3])
    for date in _in_years(day, month, range(year - 1, year + 3)):
        if date.weekday() == wanted:
            return date
    raise ValueError(f"no year near {year} where {day}/{month} is a {weekday}")


def following(day, month, previous):
    """For lists in date order: the first such date after the previous entry.

    A month of slack allows for past gigs still listed and small ordering mistakes.
    """
    earliest = previous - datetime.timedelta(days=31)
    return next(d for d in _in_years(day, month, range(earliest.year, earliest.year + 9)) if d >= earliest)
