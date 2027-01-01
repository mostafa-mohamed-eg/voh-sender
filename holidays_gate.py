#!/usr/bin/env python3
"""Public-holiday gate for the Virgin One Herbs sender.

Rule (Darsh, Jan 1 2027): a company is skipped while it is an official public
holiday in its own country; it stays eligible and goes out on the next working
day instead of being sent on the holiday.

Calendars come from the free `holidays` package (no API, no key, ships its own
data). Countries are resolved through data/country_meta.json, which already
carries the ISO-2 code and timezone for every country in the sheet.
"""

import datetime as dt
import json
import os
from pathlib import Path
from zoneinfo import ZoneInfo

try:
    import holidays as H
except Exception:                                   # pragma: no cover
    H = None

DATA = Path(__file__).resolve().parent / "data"
META = json.loads((DATA / "country_meta.json").read_text())
HOLIDAY_GATE = os.getenv("HOLIDAY_GATE", "1") == "1"

_cache = {}


def meta(country):
    c = (country or "").strip()
    if c in META:
        return META[c]
    low = c.lower()
    for k, v in META.items():
        if k.lower() == low:
            return v
    return None


def iso2(country):
    return (meta(country) or {}).get("iso2")


def local_day(country, at_utc):
    """The company's own calendar date right now."""
    m = meta(country)
    if not m or not m.get("tz"):
        return None
    try:
        return at_utc.astimezone(ZoneInfo(m["tz"])).date()
    except Exception:
        return None


def calendar(code, year):
    key = (code, year)
    if key not in _cache:
        try:
            _cache[key] = H.country_holidays(code, years=[year]) if H else {}
        except Exception:
            _cache[key] = {}
    return _cache[key]


def has_calendar(country, year=None):
    """False when the library ships no holiday data for that country."""
    code = iso2(country)
    if not code or H is None:
        return False
    return len(calendar(code, year or dt.date.today().year)) > 0


def holiday(country, at_utc):
    """The holiday's name when that country is on a public holiday right now."""
    code = iso2(country)
    day = local_day(country, at_utc)
    if not code or day is None or H is None:
        return None
    return calendar(code, day.year).get(day)


def is_holiday(country, at_utc):
    """True / False, or None when there is no calendar to check."""
    if not has_calendar(country, (local_day(country, at_utc) or dt.date.today()).year):
        return None
    return holiday(country, at_utc) is not None


def coverage(countries, year=None):
    """Which of these countries can and cannot be checked, for the report."""
    year = year or dt.date.today().year
    ok, unknown = [], []
    for c in countries:
        code = iso2(c)
        (ok if has_calendar(c, year) else unknown).append({"country": c, "iso2": code})
    return {"year": year, "covered": ok, "uncovered": unknown,
            "library": getattr(H, "__version__", "missing") if H else "missing"}


if __name__ == "__main__":
    import sys
    now = dt.datetime.now(dt.timezone.utc)
    if len(sys.argv) > 1 and sys.argv[1] == "--coverage":
        names = sorted(META)
        print(json.dumps(coverage(names), ensure_ascii=False, indent=1)[:4000])
    else:
        for c in (sys.argv[1:] or ["India", "Germany", "United Arab Emirates", "Egypt"]):
            print(f"{c:24} iso2={iso2(c)} local={local_day(c, now)} holiday={holiday(c, now)}")
