"""Shared fli import utilities for flight modules.

Provides memoized lazy-import of fli library classes and common enum-mapping
helpers used by both search.py and cheapest.py.
"""
from __future__ import annotations

from functools import lru_cache


@lru_cache(maxsize=None)
def _import_fli_common():
    """Lazy-import fli models shared across all flight modules (cached)."""
    try:
        from fli.models import (
            Airport,
            FlightSegment,
            MaxStops,
            PassengerInfo,
            SeatType,
            TripType,
        )
        return Airport, FlightSegment, MaxStops, PassengerInfo, SeatType, TripType
    except ImportError:
        raise ImportError(
            "The 'fli' library is required. Install it with:\n"
            "  pip install 'fli @ git+https://github.com/punitarani/fli.git'"
        )


def resolve_airport_enum(code: str, Airport):
    """Resolve an IATA code string to the fli Airport enum member."""
    code = code.strip().upper()
    try:
        return Airport[code]
    except KeyError:
        raise ValueError(
            f"Airport code '{code}' not found in fli's Airport enum. "
            "Use a valid IATA airport code."
        )


def seat_type_enum(cabin: str, SeatType):
    """Map a cabin string to the fli SeatType enum member."""
    return {
        "economy": SeatType.ECONOMY,
        "premium_economy": SeatType.PREMIUM_ECONOMY,
        "business": SeatType.BUSINESS,
        "first": SeatType.FIRST,
    }.get(cabin.lower(), SeatType.ECONOMY)
