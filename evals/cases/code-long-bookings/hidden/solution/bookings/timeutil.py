"""Time helpers. Instants are timezone-aware datetimes, stored in UTC.

The venue works in local time, described by a fixed UTC offset in minutes.
"""

from datetime import datetime, timedelta, timezone

from .errors import ValidationError

UTC = timezone.utc


def ensure_aware(moment, name="datetime"):
    """Return moment converted to UTC, or raise if it has no timezone."""
    if not isinstance(moment, datetime):
        raise ValidationError(f"{name} must be a datetime")
    if moment.tzinfo is None or moment.utcoffset() is None:
        raise ValidationError(f"{name} must be timezone-aware")
    return moment.astimezone(UTC)


def local_zone(offset_minutes):
    return timezone(timedelta(minutes=offset_minutes))


def to_local(moment, offset_minutes):
    """Convert an instant to venue local time."""
    return moment.astimezone(local_zone(offset_minutes))


def local_date(moment, offset_minutes):
    """The calendar date of an instant in venue local time."""
    return to_local(moment, offset_minutes).date()


def local_minutes(moment, offset_minutes):
    """Minutes since local midnight for an instant."""
    local = to_local(moment, offset_minutes)
    return local.hour * 60 + local.minute


def local_to_utc(day, minutes, offset_minutes):
    """The UTC instant at `minutes` after local midnight on local date `day`."""
    midnight = datetime(day.year, day.month, day.day, tzinfo=local_zone(offset_minutes))
    return (midnight + timedelta(minutes=minutes)).astimezone(UTC)


def parse_iso(text, offset_minutes=0):
    """Parse an ISO 8601 timestamp into a UTC instant.

    A trailing Z means UTC. A timestamp without an offset is read as
    venue local time for the given offset.
    """
    try:
        moment = datetime.fromisoformat(text.strip().replace("Z", "+00:00"))
    except ValueError:
        raise ValidationError(f"not an ISO timestamp: {text!r}")
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=local_zone(offset_minutes))
    return moment.astimezone(UTC)


def minutes_between(start, end):
    """Whole minutes from start to end (truncated toward zero)."""
    return int((end - start).total_seconds() // 60)


def day_bounds(day, offset_minutes):
    """The UTC instants at which local date `day` starts and ends."""
    return local_to_utc(day, 0, offset_minutes), local_to_utc(day, 24 * 60, offset_minutes)


def daterange(first, last):
    """Yield every date from `first` to `last`, both inclusive."""
    current = first
    while current <= last:
        yield current
        current += timedelta(days=1)


def format_local(moment, offset_minutes, pattern="%Y-%m-%d %H:%M"):
    """Format an instant in venue local time."""
    return to_local(moment, offset_minutes).strftime(pattern)


def weekday_name(day):
    """English weekday name for a date."""
    return ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")[day.weekday()]


def overlaps(first_start, first_end, second_start, second_end):
    """True when two half-open spans share any time."""
    return first_start < second_end and second_start < first_end


def week_start(day):
    """The Monday of the week containing `day`."""
    return day - timedelta(days=day.weekday())


def month_bounds(year, month):
    """First and last date of a month."""
    first = datetime(year, month, 1).date()
    if month == 12:
        following = datetime(year + 1, 1, 1).date()
    else:
        following = datetime(year, month + 1, 1).date()
    return first, following - timedelta(days=1)


def hours_text(minutes):
    """Format a number of minutes as 'H:MM'."""
    sign = "-" if minutes < 0 else ""
    whole, rest = divmod(abs(minutes), 60)
    return f"{sign}{whole}:{rest:02d}"
