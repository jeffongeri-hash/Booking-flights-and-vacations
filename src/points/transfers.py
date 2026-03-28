"""Transfer partner logic — calculating conversions and finding transfer paths.

Helps users figure out how to convert their credit card points to airline miles,
including multi-hop paths and the best conversions for a given destination.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .credit_cards import CREDIT_CARD_PROGRAMS, CreditCardProgram, TransferPartner
from .programs import PROGRAMS, LoyaltyProgram


@dataclass
class TransferCalculation:
    """Result of a transfer calculation."""
    source_program_id: str
    source_program_name: str
    destination_program_id: str
    destination_program_name: str
    input_points: int          # credit card points you start with
    output_miles: int          # airline miles you receive
    transfer_ratio: str        # e.g. "1:1"
    transfer_time: str
    min_transfer: int
    is_sufficient: bool        # whether output_miles >= a typical award
    bonus_info: str = ""
    notes: str = ""


@dataclass
class TransferPath:
    """A complete conversion path from credit card points to an award flight."""
    card_program: str
    card_points_needed: int
    airline_program: str
    airline_miles_received: int
    transfer_time: str
    award_description: str
    cash_equivalent_usd: int
    cpp: float       # cents per credit card point
    notes: str = ""


def calculate_transfer(
    source_program_id: str,
    destination_program_id: str,
    points: int,
) -> TransferCalculation:
    """Calculate how many miles/points you receive from a transfer.

    Args:
        source_program_id: Credit card program ID (e.g., 'capital_one_venture_x')
        destination_program_id: Airline program ID (e.g., 'turkish')
        points: Number of credit card points to transfer

    Returns:
        TransferCalculation with all conversion details.

    Raises:
        ValueError: If the source or destination program is unknown, or if no
                    transfer relationship exists between them.
    """
    card = CREDIT_CARD_PROGRAMS.get(source_program_id.lower())
    if not card:
        # Try alternate spellings
        for k, v in CREDIT_CARD_PROGRAMS.items():
            if source_program_id.lower() in k:
                card = v
                break
        if not card:
            raise ValueError(
                f"Credit card program '{source_program_id}' not found. "
                f"Available: {', '.join(CREDIT_CARD_PROGRAMS.keys())}"
            )

    partner = card.get_partner(destination_program_id)
    if not partner:
        # Case-insensitive partial match
        for p in card.transfer_partners:
            if destination_program_id.lower() in p.program_id.lower():
                partner = p
                break
        if not partner:
            available = [p.program_id for p in card.transfer_partners]
            raise ValueError(
                f"'{card.name}' does not transfer to '{destination_program_id}'. "
                f"Available partners: {', '.join(available)}"
            )

    output_miles = partner.convert(points)

    return TransferCalculation(
        source_program_id=card.program_id,
        source_program_name=card.name,
        destination_program_id=partner.program_id,
        destination_program_name=partner.program_name,
        input_points=points,
        output_miles=output_miles,
        transfer_ratio=partner.transfer_ratio_label,
        transfer_time=partner.transfer_time,
        min_transfer=partner.min_transfer,
        is_sufficient=output_miles >= 5_000,  # rough threshold
        bonus_info=partner.bonus_promotions,
        notes=partner.notes,
    )


def get_transfer_partners(program_id: str) -> list[dict]:
    """Get all transfer partners for a credit card program.

    Returns a list of dicts with partner details, sorted by value (best first).
    """
    card = CREDIT_CARD_PROGRAMS.get(program_id.lower())
    if not card:
        return []

    partners = []
    for partner in card.transfer_partners:
        airline_prog = PROGRAMS.get(partner.program_id)
        alliance = airline_prog.alliance if airline_prog else "Unknown"
        partners.append({
            "program_id": partner.program_id,
            "program_name": partner.program_name,
            "airline": partner.airline_or_hotel,
            "alliance": alliance,
            "transfer_ratio": partner.transfer_ratio_label,
            "min_transfer": partner.min_transfer,
            "transfer_time": partner.transfer_time,
            "notes": partner.notes,
        })

    return partners


def find_cards_for_airline(airline_program_id: str) -> list[dict]:
    """Find all credit cards that can transfer to a given airline program.

    Returns a list of dicts sorted by transfer time (fastest first).
    """
    from .credit_cards import find_cards_that_transfer_to
    matches = find_cards_that_transfer_to(airline_program_id)
    results = []
    for card, partner in matches:
        results.append({
            "card_program_id": card.program_id,
            "card_name": card.name,
            "issuer": card.issuer,
            "annual_fee": card.annual_fee,
            "transfer_ratio": partner.transfer_ratio_label,
            "transfer_time": partner.transfer_time,
            "notes": partner.notes,
        })

    # Sort by transfer time: Instant first
    def time_sort(r):
        t = r["transfer_time"].lower()
        if "instant" in t:
            return 0
        if "1" in t:
            return 1
        if "2" in t or "3" in t:
            return 2
        return 3

    results.sort(key=time_sort)
    return results


def suggest_transfer_paths(
    airline_program_id: str,
    miles_needed: int,
    cabin: str = "economy",
) -> list[TransferPath]:
    """Suggest the best credit card → airline transfer paths for an award.

    Args:
        airline_program_id: Target airline program
        miles_needed: How many miles the award costs
        cabin: Cabin class for context

    Returns:
        List of TransferPath objects, best value first.
    """
    from .credit_cards import find_cards_that_transfer_to
    from .programs import get_program

    airline_prog = get_program(airline_program_id)
    if not airline_prog:
        return []

    matches = find_cards_that_transfer_to(airline_program_id)
    paths: list[TransferPath] = []

    for card, partner in matches:
        # How many card points needed to get enough miles
        card_points_needed = int(miles_needed / partner.ratio_out * partner.ratio_in)

        # Find a relevant sweet spot for the description
        desc = f"{card.name} → {partner.program_name} ({partner.transfer_ratio_label})"
        cash_equiv = 0
        cpp = 0.0

        # Try to find a sweet spot value to use as benchmark
        for sp in airline_prog.sweet_spots:
            if sp.example_cabin.lower() in cabin.lower() or cabin.lower() in sp.example_cabin.lower():
                cash_equiv = sp.typical_cash_value_usd
                cpp = round(cash_equiv * 100 / card_points_needed, 2) if card_points_needed > 0 else 0.0
                break

        paths.append(TransferPath(
            card_program=card.program_id,
            card_points_needed=card_points_needed,
            airline_program=airline_program_id,
            airline_miles_received=miles_needed,
            transfer_time=partner.transfer_time,
            award_description=desc,
            cash_equivalent_usd=cash_equiv,
            cpp=cpp,
            notes=partner.notes,
        ))

    # Sort by CPP descending (higher is better), then by transfer time
    paths.sort(key=lambda x: (-x.cpp, x.transfer_time))
    return paths


def get_best_transfer_for_route(
    origin_region: str,
    dest_region: str,
    cabin: str = "business",
    available_cards: Optional[list[str]] = None,
) -> list[dict]:
    """Find the best transfer paths for a region-to-region route.

    Args:
        origin_region: e.g., 'US', 'Europe', 'Asia'
        dest_region: e.g., 'Europe', 'Asia', 'Australia'
        cabin: 'economy', 'business', or 'first'
        available_cards: List of card program IDs the user has (None = all)

    Returns:
        List of recommendation dicts, best value first.
    """
    from .programs import get_sweet_spots_for_route

    relevant = get_sweet_spots_for_route(origin_region, dest_region)
    recommendations = []

    for prog, zone in relevant:
        if cabin == "economy":
            miles = zone.economy_miles
        elif cabin in ("business", "biz"):
            miles = zone.business_miles or zone.economy_miles * 2
        else:
            miles = zone.first_miles or (zone.business_miles * 2 if zone.business_miles else zone.economy_miles * 3)

        paths = suggest_transfer_paths(prog.program_id, miles, cabin)
        for path in paths:
            if available_cards and path.card_program not in available_cards:
                continue
            recommendations.append({
                "airline_program": prog.name,
                "airline": prog.airline,
                "alliance": prog.alliance,
                "miles_needed": miles,
                "cabin": cabin,
                "card_program": path.card_program,
                "card_points_needed": path.card_points_needed,
                "transfer_time": path.transfer_time,
                "cpp": path.cpp,
                "notes": path.notes or zone.notes,
            })

    recommendations.sort(key=lambda x: -x["cpp"])
    return recommendations[:10]
