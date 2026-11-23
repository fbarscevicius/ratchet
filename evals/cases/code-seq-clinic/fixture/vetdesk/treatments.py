"""The treatment price list."""

from .errors import ValidationError
from .models import SPECIES

# code: (name, net price in pence, species it may be given to)
CATALOGUE = {
    "VAC-DHP": ("Distemper, hepatitis and parvovirus vaccine", 2395, ("dog",)),
    "VAC-L4": ("Leptospirosis vaccine", 2142, ("dog",)),
    "VAC-KC": ("Kennel cough vaccine", 2663, ("dog",)),
    "VAC-FLU": ("Cat flu and enteritis vaccine", 2710, ("cat",)),
    "VAC-RHD": ("Myxomatosis and RHD vaccine", 3104, ("rabbit",)),
    "VAC-RAB": ("Rabies vaccine", 5221, ("dog", "cat")),
    "MICROCHIP": ("Microchip", 1893, SPECIES),
    "CLAW": ("Claw clip", 948, SPECIES),
    "BLOOD": ("Blood panel", 8640, ("dog", "cat")),
    "XRAY": ("X-ray, per view", 7422, SPECIES),
    "SCALE": ("Scale and polish", 6543, ("dog", "cat")),
}


def lookup(code):
    """(name, price_pence, species) for a catalogue code."""
    try:
        return CATALOGUE[code]
    except KeyError:
        raise ValidationError(f"unknown treatment: {code!r}") from None
