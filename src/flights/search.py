"""Flight search wrapper using the fli library (Google Flights without scraping).

Wraps the fli library to provide a clean interface for flight search with
one-way/round-trip detection, layover details, and structured results.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional

logger = logging.getLogger(__name__)


# ─── Result models ───────────────────────────────────────────────────────────

@dataclass
class FlightLegInfo:
    """A single flight segment (one aircraft, one takeoff/landing)."""
    airline_code: str
    airline_name: str
    flight_number: str
    departure_airport: str
    arrival_airport: str
    departure_time: str   # ISO format
    arrival_time: str     # ISO format
    duration_minutes: int


@dataclass
class FlightOption:
    """Complete flight option returned from a search."""
    price: float
    currency: str = "USD"
    legs: list[FlightLegInfo] = field(default_factory=list)
    total_duration_minutes: int = 0
    stops: int = 0
    layover_airports: list[str] = field(default_factory=list)
    is_one_way: bool = True
    return_flight: Optional["FlightOption"] = None  # Populated for round-trips

    @property
    def stop_label(self) -> str:
        if self.stops == 0:
            return "Nonstop"
        via = " → ".join(self.layover_airports)
        label = "1 stop" if self.stops == 1 else f"{self.stops} stops"
        return f"{label} via {via}" if via else label

    @property
    def duration_label(self) -> str:
        h, m = divmod(self.total_duration_minutes, 60)
        return f"{h}h {m:02d}m"

    @property
    def departure_airport(self) -> str:
        return self.legs[0].departure_airport if self.legs else ""

    @property
    def arrival_airport(self) -> str:
        return self.legs[-1].arrival_airport if self.legs else ""

    @property
    def departure_time(self) -> str:
        return self.legs[0].departure_time if self.legs else ""

    @property
    def arrival_time(self) -> str:
        return self.legs[-1].arrival_time if self.legs else ""

    @property
    def main_airline(self) -> str:
        """Primary operating airline."""
        return self.legs[0].airline_name if self.legs else "Unknown"


# ─── fli integration ─────────────────────────────────────────────────────────

def _import_fli():
    """Lazy-import fli to give a clear error if not installed."""
    try:
        from fli.models import (
            Airport,
            FlightResult,
            FlightSearchFilters,
            FlightSegment,
            MaxStops,
            PassengerInfo,
            SeatType,
            SortBy,
            TripType,
        )
        from fli.search import SearchFlights
        return Airport, FlightResult, FlightSearchFilters, FlightSegment, MaxStops, PassengerInfo, SeatType, SortBy, TripType, SearchFlights
    except ImportError:
        raise ImportError(
            "The 'fli' library is required. Install it with:\n"
            "  pip install 'fli @ git+https://github.com/punitarani/fli.git'"
        )


def _resolve_airport_enum(code: str, Airport):
    """Resolve an IATA code string to the fli Airport enum member."""
    code = code.strip().upper()
    try:
        return Airport[code]
    except KeyError:
        raise ValueError(
            f"Airport code '{code}' not found in fli's Airport enum. "
            "Use a valid IATA airport code."
        )


def _seat_type_enum(cabin: str, SeatType):
    mapping = {
        "economy": SeatType.ECONOMY,
        "premium_economy": SeatType.PREMIUM_ECONOMY,
        "business": SeatType.BUSINESS,
        "first": SeatType.FIRST,
    }
    return mapping.get(cabin.lower(), SeatType.ECONOMY)


def _max_stops_enum(max_stops_val: int, MaxStops):
    if max_stops_val == 0:
        return MaxStops.NONSTOP
    if max_stops_val == 1:
        return MaxStops.ONE_OR_FEWER_STOPS
    return MaxStops.ANY


def _sort_by_enum(sort_by: str, SortBy):
    mapping = {
        "cheapest": SortBy.CHEAPEST,
        "fastest": SortBy.DURATION,
        "duration": SortBy.DURATION,
        "departure": SortBy.DEPARTURE_TIME,
        "arrival": SortBy.ARRIVAL_TIME,
        "top": SortBy.TOP_FLIGHTS,
    }
    return mapping.get(sort_by.lower(), SortBy.CHEAPEST)


def _convert_flight_result(result, is_one_way: bool = True) -> FlightOption:
    """Convert a fli FlightResult to our FlightOption dataclass."""
    legs = []
    layover_airports = []

    for i, leg in enumerate(result.legs):
        dep_time = leg.departure_datetime.isoformat() if isinstance(leg.departure_datetime, datetime) else str(leg.departure_datetime)
        arr_time = leg.arrival_datetime.isoformat() if isinstance(leg.arrival_datetime, datetime) else str(leg.arrival_datetime)

        airline_code = leg.airline.value if hasattr(leg.airline, "value") else str(leg.airline)
        dep_airport = leg.departure_airport.name if hasattr(leg.departure_airport, "name") else str(leg.departure_airport)
        arr_airport = leg.arrival_airport.name if hasattr(leg.arrival_airport, "name") else str(leg.arrival_airport)

        legs.append(FlightLegInfo(
            airline_code=airline_code,
            airline_name=airline_code,  # fli provides the IATA code; name lookup can be added
            flight_number=leg.flight_number,
            departure_airport=dep_airport,
            arrival_airport=arr_airport,
            departure_time=dep_time,
            arrival_time=arr_time,
            duration_minutes=leg.duration,
        ))

        # Collect layover airports (intermediate stops)
        if i < len(result.legs) - 1:
            layover_airports.append(arr_airport)

    return FlightOption(
        price=result.price,
        currency="USD",
        legs=legs,
        total_duration_minutes=result.duration,
        stops=result.stops,
        layover_airports=layover_airports,
        is_one_way=is_one_way,
    )


# ─── Public API ──────────────────────────────────────────────────────────────

def search_flights(
    origin: str,
    destination: str,
    departure_date: str,
    return_date: Optional[str] = None,
    cabin: str = "economy",
    adults: int = 1,
    children: int = 0,
    max_stops: int = -1,
    sort_by: str = "cheapest",
    top_n: int = 10,
) -> list[FlightOption]:
    """Search for flights between two airports on a specific date.

    Args:
        origin: Departure airport IATA code (e.g. 'JFK')
        destination: Arrival airport IATA code (e.g. 'LAX')
        departure_date: Date string YYYY-MM-DD
        return_date: Return date YYYY-MM-DD for round-trips (omit for one-way)
        cabin: 'economy', 'premium_economy', 'business', or 'first'
        adults: Number of adult passengers
        children: Number of child passengers
        max_stops: -1=any, 0=nonstop, 1=max 1 stop
        sort_by: 'cheapest', 'fastest', 'departure', 'arrival'
        top_n: Max results to return

    Returns:
        List of FlightOption objects sorted by the requested criteria.
        Returns empty list if no results found.
    """
    (Airport, FlightResult, FlightSearchFilters, FlightSegment,
     MaxStops, PassengerInfo, SeatType, SortBy, TripType, SearchFlights) = _import_fli()

    is_round_trip = return_date is not None
    trip_type = TripType.ROUND_TRIP if is_round_trip else TripType.ONE_WAY

    origin_enum = _resolve_airport_enum(origin, Airport)
    dest_enum = _resolve_airport_enum(destination, Airport)

    segments = [
        FlightSegment(
            departure_airport=origin_enum,
            arrival_airport=dest_enum,
            travel_date=departure_date,
        )
    ]
    if is_round_trip and return_date:
        segments.append(FlightSegment(
            departure_airport=dest_enum,
            arrival_airport=origin_enum,
            travel_date=return_date,
        ))

    filters = FlightSearchFilters(
        trip_type=trip_type,
        passenger_info=PassengerInfo(adults=adults, children=children),
        flight_segments=segments,
        seat_type=_seat_type_enum(cabin, SeatType),
        stops=_max_stops_enum(max_stops, MaxStops) if max_stops >= 0 else None,
        sort_by=_sort_by_enum(sort_by, SortBy),
    )

    try:
        searcher = SearchFlights()
        raw_results = searcher.search(filters, top_n=top_n)
    except Exception as e:
        logger.error("fli search failed: %s", e)
        raise RuntimeError(f"Flight search failed: {e}") from e

    if not raw_results:
        return []

    options: list[FlightOption] = []
    for item in raw_results:
        if is_round_trip and isinstance(item, tuple):
            # Round-trip: item = (outbound FlightResult, return FlightResult)
            outbound, ret = item
            opt = _convert_flight_result(outbound, is_one_way=False)
            opt.return_flight = _convert_flight_result(ret, is_one_way=False)
            opt.price = outbound.price + ret.price
            options.append(opt)
        else:
            options.append(_convert_flight_result(item, is_one_way=True))

    return options
