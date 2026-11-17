"""Location codes: ZONE-AA-BB. See docs/stock.md."""

import re
from dataclasses import dataclass

from .errors import ValidationError

ZONES = ("PF", "RS", "QA")
PICK_FACE, RESERVE, QUARANTINE = ZONES
_PATTERN = re.compile(r"^([A-Z]{2})-(\d{2})-(\d{2})$")


@dataclass(frozen=True)
class Location:
    zone: str
    aisle: int
    bay: int

    @property
    def code(self):
        return f"{self.zone}-{self.aisle:02d}-{self.bay:02d}"


def parse_location(code):
    """Parse and check a location code."""
    if not isinstance(code, str):
        raise ValidationError(f"location must be text, got {code!r}")
    match = _PATTERN.match(code.strip().upper())
    if not match:
        raise ValidationError(f"bad location code {code!r}")
    zone, aisle, bay = match.group(1), int(match.group(2)), int(match.group(3))
    if zone not in ZONES:
        raise ValidationError(f"unknown zone in {code!r}")
    if not (1 <= aisle <= 99 and 1 <= bay <= 99):
        raise ValidationError(f"aisle and bay run from 01 to 99: {code!r}")
    return Location(zone, aisle, bay)


def normalise(code):
    return parse_location(code).code


def zone_of(code):
    return parse_location(code).zone


def is_quarantine(code):
    return zone_of(code) == QUARANTINE
