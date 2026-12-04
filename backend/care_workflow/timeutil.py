"""Time-zone helpers for care-workflow evaluation.

Stored instants are timezone-aware UTC. Calendar-only values use ``YYYY-MM-DD``.
Every scheduled record carries an IANA time-zone name, and schedule clock times
are interpreted in that zone before being compared in UTC.
"""

from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def parse_datetime(value):
    """Return an aware UTC datetime from a datetime or ISO 8601 string.

    Naive values are treated as UTC because the API contract stores instants in
    UTC. An explicit offset in the input is honoured and converted.
    """
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str):
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    else:
        raise TypeError("expected datetime or ISO 8601 string")
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def utc_iso(value):
    """Serialize an instant as an ISO 8601 UTC string ending in ``Z``."""
    return parse_datetime(value).isoformat().replace("+00:00", "Z")


def get_zone(name):
    """Return an IANA zone, raising ``ValueError`` for a missing/unknown name."""
    if not name:
        raise ValueError("time zone is required")
    if name in ("UTC", "Etc/UTC"):
        return timezone.utc
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError(f"unknown time zone: {name}") from exc


def parse_date(value):
    """Parse a calendar-only ``YYYY-MM-DD`` value."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(value)


def local_instant(day, clock, zone_name):
    """Combine a calendar day and ``HH:MM`` clock time in an IANA zone.

    A local time that falls in a daylight-saving spring-forward gap does not
    exist. It is shifted forward by one hour, matching the usual calendar
    behaviour, so a 02:30 reminder becomes 03:30 on that day.
    """
    zone = get_zone(zone_name)
    hour, minute = (int(part) for part in clock.split(":"))
    local = datetime.combine(day, time(hour, minute), tzinfo=zone)
    round_trip = local.astimezone(timezone.utc).astimezone(zone)
    if round_trip.replace(tzinfo=None) != local.replace(tzinfo=None):
        local = local + timedelta(hours=1)
    return local
