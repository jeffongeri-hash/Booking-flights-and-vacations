"""Find cheapest flights over a configurable date range (up to 30 days).

Uses fli's DateSearchFilters / SearchDates to scan a date window and return
a sorted calendar of prices, making it easy to find the cheapest travel days.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class DayPrice:
    """Cheapest price found for a single departure day."""
    travel_date: str        # YYYY-MM-DD
    price: float
    currency: str = "USD"
    trip_type: str = "one_way"   # 'one_way' or 'round_trip'
    return_date: Optional[str] = None

    @property
    def price_label(self) -> str:
        return f"${self.price:,.0f}"


@dataclass
class CheapestResult:
    """Aggregated result from a 30-day cheapest search."""
    origin: str
    destination: str          # Empty string means "flexible / any"
    cabin: str
    day_prices: list[DayPrice]   # All dates with prices, sorted cheapest first
    search_start: str
    search_end: str

    @property
    def cheapest(self) -> Optional[DayPrice]:
        return self.day_prices[0] if self.day_prices else None

    @property
    def most_expensive(self) -> Optional[DayPrice]:
        return self.day_prices[-1] if self.day_prices else None

    @property
    def average_price(self) -> Optional[float]:
        if not self.day_prices:
            return None
        return sum(d.price for d in self.day_prices) / len(self.day_prices)

    def top_n_cheapest(self, n: int = 5) -> list[DayPrice]:
        return self.day_prices[:n]


# ─── fli integration ─────────────────────────────────────────────────────────

def _import_fli():
    try:
        from fli.models import (
            Airport,
            DateSearchFilters,
            FlightSegment,
            MaxStops,
            PassengerInfo,
            SeatType,
            TripType,
        )
        from fli.search import SearchDates, DatePrice
        return Airport, DateSearchFilters, FlightSegment, MaxStops, PassengerInfo, SeatType, TripType, SearchDates, DatePrice
    except ImportError:
        raise ImportError(
            "The 'fli' library is required. Install it with:\n"
            "  pip install 'fli @ git+https://github.com/punitarani/fli.git'"
        )


def _resolve_airport(code: str, Airport):
    code = code.strip().upper()
    try:
        return Airport[code]
    except KeyError:
        raise ValueError(f"Airport code '{code}' not found. Use a valid IATA code.")


def _seat_type(cabin: str, SeatType):
    return {
        "economy": SeatType.ECONOMY,
        "premium_economy": SeatType.PREMIUM_ECONOMY,
        "business": SeatType.BUSINESS,
        "first": SeatType.FIRST,
    }.get(cabin.lower(), SeatType.ECONOMY)


# ─── Public API ──────────────────────────────────────────────────────────────

def find_cheapest_flights(
    origin: str,
    destination: str,
    start_date: Optional[str] = None,
    days: int = 30,
    cabin: str = "economy",
    adults: int = 1,
    trip_type: str = "one_way",
    return_days: int = 7,
) -> CheapestResult:
    """Find cheapest flights from origin over a date window.

    Args:
        origin: Departure airport IATA code (e.g. 'JFK')
        destination: Arrival airport IATA code (e.g. 'LAX')
        start_date: First departure date YYYY-MM-DD (default: tomorrow)
        days: How many days to scan (1-305, capped by fli at 305)
        cabin: 'economy', 'premium_economy', 'business', 'first'
        adults: Number of adult passengers
        trip_type: 'one_way' or 'round_trip'
        return_days: For round-trips: fixed length of stay in days

    Returns:
        CheapestResult with day_prices sorted cheapest first.
    """
    (Airport, DateSearchFilters, FlightSegment, MaxStops,
     PassengerInfo, SeatType, TripType, SearchDates, DatePrice) = _import_fli()

    # Default start date = tomorrow
    if start_date is None:
        start_dt = date.today() + timedelta(days=1)
    else:
        start_dt = date.fromisoformat(start_date)

    end_dt = start_dt + timedelta(days=min(days, 304))  # fli caps at 305 days ahead

    from_str = start_dt.strftime("%Y-%m-%d")
    to_str = end_dt.strftime("%Y-%m-%d")

    origin_enum = _resolve_airport(origin, Airport)
    dest_enum = _resolve_airport(destination, Airport)

    fli_trip_type = TripType.ROUND_TRIP if trip_type == "round_trip" else TripType.ONE_WAY

    filters = DateSearchFilters(
        trip_type=fli_trip_type,
        passenger_info=PassengerInfo(adults=adults),
        flight_segments=[
            FlightSegment(
                departure_airport=origin_enum,
                arrival_airport=dest_enum,
                travel_date=from_str,
            )
        ],
        from_date=from_str,
        to_date=to_str,
        seat_type=_seat_type(cabin, SeatType),
        duration=return_days if fli_trip_type == TripType.ROUND_TRIP else None,
    )

    try:
        searcher = SearchDates()
        raw_results = searcher.search(filters)
    except Exception as e:
        logger.error("fli date search failed: %s", e)
        raise RuntimeError(f"Date search failed: {e}") from e

    day_prices: list[DayPrice] = []
    if raw_results:
        for dp in raw_results:
            if dp.price is None or dp.price <= 0:
                continue

            # dp.date is tuple[datetime] or tuple[datetime, datetime]
            dep_date = dp.date[0] if isinstance(dp.date, (list, tuple)) else dp.date
            dep_str = dep_date.strftime("%Y-%m-%d") if hasattr(dep_date, "strftime") else str(dep_date)

            ret_str = None
            if trip_type == "round_trip" and isinstance(dp.date, (list, tuple)) and len(dp.date) > 1:
                ret_date = dp.date[1]
                ret_str = ret_date.strftime("%Y-%m-%d") if hasattr(ret_date, "strftime") else str(ret_date)

            day_prices.append(DayPrice(
                travel_date=dep_str,
                price=dp.price,
                currency="USD",
                trip_type=trip_type,
                return_date=ret_str,
            ))

    # Sort cheapest first
    day_prices.sort(key=lambda x: x.price)

    return CheapestResult(
        origin=origin.upper(),
        destination=destination.upper(),
        cabin=cabin,
        day_prices=day_prices,
        search_start=from_str,
        search_end=to_str,
    )


def find_cheapest_any_destination(
    origin: str,
    start_date: Optional[str] = None,
    days: int = 30,
    cabin: str = "economy",
    adults: int = 1,
) -> list[dict]:
    """Find cheapest flights to a curated set of popular destinations.

    Since fli requires a specific destination, this searches ~20 popular
    airports and returns sorted results across all destinations.

    Returns:
        List of dicts with keys: origin, destination, date, price, currency
    """
    popular_destinations = [
        "LAX", "JFK", "ORD", "MIA", "LAS", "DFW", "DEN", "SEA",
        "LHR", "CDG", "AMS", "FRA", "MAD", "FCO",
        "CUN", "MBJ", "PUJ", "NAS",
        "DXB", "SIN", "NRT", "HKG",
        "GRU", "BOG", "LIM",
    ]

    # Remove the origin itself
    origin_upper = origin.strip().upper()
    destinations = [d for d in popular_destinations if d != origin_upper]

    all_results: list[dict] = []
    errors: list[str] = []

    for dest in destinations:
        try:
            result = find_cheapest_flights(
                origin=origin,
                destination=dest,
                start_date=start_date,
                days=days,
                cabin=cabin,
                adults=adults,
            )
            if result.cheapest:
                all_results.append({
                    "origin": origin_upper,
                    "destination": dest,
                    "date": result.cheapest.travel_date,
                    "price": result.cheapest.price,
                    "currency": result.cheapest.currency,
                })
        except Exception as e:
            errors.append(f"{dest}: {e}")
            continue

    if errors:
        logger.warning("Some destination searches failed: %s", "; ".join(errors))

    all_results.sort(key=lambda x: x["price"])
    return all_results
