"""Reading and writing times of whole seconds."""

from .errors import ValidationError


def _two_digits(part, text):
    if len(part) != 2 or not part.isdigit() or int(part) >= 60:
        raise ValidationError(f"not a time: {text!r}")
    return int(part)


def parse_time(text):
    """'1:02:03' -> 3723, '19:58' -> 1198."""
    if not isinstance(text, str):
        raise ValidationError(f"not a time: {text!r}")
    parts = text.strip().split(":")
    if len(parts) == 3:
        hours, minutes, seconds = parts
        if not hours.isdigit():
            raise ValidationError(f"not a time: {text!r}")
        return int(hours) * 3600 + _two_digits(minutes, text) * 60 + _two_digits(seconds, text)
    if len(parts) == 2:
        minutes, seconds = parts
        if not minutes.isdigit():
            raise ValidationError(f"not a time: {text!r}")
        return int(minutes) * 60 + _two_digits(seconds, text)
    raise ValidationError(f"not a time: {text!r}")


def format_time(seconds):
    """1198 -> '0:19:58'."""
    if isinstance(seconds, bool) or not isinstance(seconds, int) or seconds < 0:
        raise ValidationError(f"not a number of seconds: {seconds!r}")
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}"
