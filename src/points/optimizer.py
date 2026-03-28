"""Points optimization engine — find the best way to use your points/miles.

The core engine for points maximization. Given a route, cabin, and available
points, it computes the best redemption options ranked by cents-per-point (CPP)
and explains the value to the user.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from .programs import PROGRAMS, get_sweet_spots_for_route
from .credit_cards import CREDIT_CARD_PROGRAMS, find_cards_that_transfer_to
from .transfers import suggest_transfer_paths, calculate_transfer


# ─── Region mapping ───────────────────────────────────────────────────────────

# Maps IATA airport codes to world regions for award zone lookups
AIRPORT_REGION: dict[str, str] = {
    # North America
    **{c: "North America" for c in [
        "JFK","LGA","EWR","BOS","PHL","BWI","DCA","IAD","MIA","FLL","MCO","TPA",
        "ATL","CLT","RDU","IAH","HOU","DFW","DAL","MSY","ORD","MDW","DTW","MSP",
        "MKE","IND","CMH","CLE","PIT","STL","MCI","LAX","SFO","SJC","OAK","SEA",
        "PDX","LAS","PHX","DEN","SLC","SAN","SMF","RNO","ABQ","HNL","OGG","ANC",
        "YYZ","YUL","YVR","YYC","MEX","CUN","SJD",
    ]},
    # Caribbean
    **{c: "Caribbean" for c in ["MBJ","NAS","PUJ","SDQ","SJU"]},
    # Europe
    **{c: "Europe" for c in [
        "LHR","LGW","LCY","STN","MAN","BHX","EDI","GLA","DUB",
        "CDG","ORY","AMS","FRA","MUC","BER","TXL","ZRH","GVA","VIE","BRU",
        "CPH","OSL","ARN","HEL","LIS","OPO","MAD","BCN","FCO","MXP","VCE","NAP",
        "ATH","WAW","PRG","BUD","OTP","SVO","DME","LED",
    ]},
    # Middle East
    **{c: "Middle East" for c in [
        "DXB","AUH","DOH","IST","SAW","TLV","AMM","KWI","BAH","RUH","JED","MCT",
    ]},
    # Asia
    **{c: "Asia" for c in [
        "PEK","PKX","PVG","SHA","CAN","SZX","HKG","TPE","NRT","HND","KIX","NGO",
        "ICN","GMP","SIN","BKK","DMK","KUL","CGK","DPS","MNL","SGN","HAN",
        "BOM","DEL","BLR","MAA","CMB","KTM","ALA","TAS",
    ]},
    # Africa
    **{c: "Africa" for c in ["JNB","CPT","DUR","NBO","ADD","LOS","ACC","CAI","CMN","TUN"]},
    # South America
    **{c: "South America" for c in [
        "GRU","CGH","GIG","BSB","EZE","AEP","SCL","BOG","MDE","LIM","UIO","GYE","MVD",
    ]},
    # Australia & Oceania
    **{c: "Australia" for c in ["SYD","MEL","BNE","PER","ADL","AKL","CHC","WLG"]},
}


def get_region(airport_code: str) -> str:
    """Get world region for an airport code."""
    return AIRPORT_REGION.get(airport_code.upper(), "Unknown")


# ─── Result models ────────────────────────────────────────────────────────────

@dataclass
class PointsRedemption:
    """A single points redemption option."""
    rank: int
    program_name: str
    program_id: str
    alliance: str
    airline: str
    miles_required: int
    cabin: str
    cash_equivalent_usd: int
    cpp: float              # cents per point
    transfer_from: list[str] = field(default_factory=list)  # card program IDs
    transfer_time: str = "Varies"
    fuel_surcharges: bool = False
    sweet_spot: bool = False   # Is this a known sweet spot?
    how_to_book: str = ""
    tips: str = ""
    notes: str = ""

    @property
    def value_label(self) -> str:
        if self.cpp >= 10:
            return "EXCEPTIONAL"
        if self.cpp >= 6:
            return "Excellent"
        if self.cpp >= 3:
            return "Good"
        if self.cpp >= 1.5:
            return "Fair"
        return "Poor"

    @property
    def cash_equivalent_label(self) -> str:
        return f"≈ ${self.cash_equivalent_usd:,} cash value"


@dataclass
class CashVsPointsComparison:
    """Comparison between paying cash and using points."""
    cash_price_usd: float
    award_miles: int
    program_name: str
    cpp: float
    is_good_value: bool       # True if CPP >= 1.5¢
    recommendation: str
    breakeven_cpp: float = 1.5  # Our minimum threshold for "good value"


# ─── Core optimization functions ──────────────────────────────────────────────

def find_best_redemptions(
    origin: str,
    destination: str,
    cabin: str = "economy",
    cash_price: Optional[float] = None,
    available_points: Optional[dict[str, int]] = None,
) -> list[PointsRedemption]:
    """Find the best points redemption options for a route.

    Args:
        origin: Departure airport IATA code
        destination: Arrival airport IATA code
        cabin: 'economy', 'business', or 'first'
        cash_price: Cash price of the ticket (if known) — used for CPP calculation
        available_points: Dict of {program_id: amount} for filtering to what user has

    Returns:
        List of PointsRedemption options, ranked best CPP first.
    """
    origin_region = get_region(origin)
    dest_region = get_region(destination)

    options: list[PointsRedemption] = []

    # ── Check all programs for matching award zones ──────────────────────────
    for prog_id, prog in PROGRAMS.items():
        # Find applicable zone
        matching_miles = None
        for zone in prog.award_zones:
            orig_match = (
                origin_region.lower() in zone.origin_region.lower() or
                zone.origin_region.lower() in origin_region.lower()
            )
            dest_match = (
                dest_region.lower() in zone.destination_region.lower() or
                zone.destination_region.lower() in dest_region.lower()
            )
            if orig_match and dest_match:
                if cabin == "economy":
                    matching_miles = zone.economy_miles
                elif cabin in ("business", "biz"):
                    matching_miles = zone.business_miles
                else:  # first
                    matching_miles = zone.first_miles or zone.business_miles
                break

        if matching_miles is None:
            continue

        # Calculate cash equivalent and CPP
        cash_equiv = _estimate_cash_value(origin, destination, cabin)
        if cash_price and cash_price > 0:
            cash_equiv = int(cash_price)

        cpp = round((cash_equiv * 100) / matching_miles, 2) if matching_miles > 0 else 0.0

        # Find which credit cards can transfer here
        card_matches = find_cards_that_transfer_to(prog_id)
        transfer_cards = [c.program_id for c, _ in card_matches]

        # Filter by available_points if provided
        if available_points:
            # Check if user has enough in any transferable card or directly
            has_enough = any(
                available_points.get(card_id, 0) >= matching_miles
                for card_id in transfer_cards
            ) or available_points.get(prog_id, 0) >= matching_miles
            if not has_enough:
                continue

        # Check for sweet spot match
        is_sweet = any(
            sp.example_cabin.lower() in cabin.lower() or cabin.lower() in sp.example_cabin.lower()
            for sp in prog.sweet_spots
        )

        # Get best sweet spot details
        how_to = ""
        tips = ""
        for sp in prog.sweet_spots:
            if cabin.lower() in sp.example_cabin.lower() or sp.example_cabin.lower() in cabin.lower():
                how_to = sp.how_to_book
                tips = sp.tips
                cpp = max(cpp, sp.cpp)  # Use known sweet spot CPP if better
                cash_equiv = max(cash_equiv, sp.typical_cash_value_usd)
                break

        fastest_transfer = "Varies"
        for _, partner in card_matches:
            if "instant" in partner.transfer_time.lower():
                fastest_transfer = "Instant"
                break
            fastest_transfer = partner.transfer_time

        options.append(PointsRedemption(
            rank=0,
            program_name=prog.name,
            program_id=prog_id,
            alliance=prog.alliance,
            airline=prog.airline,
            miles_required=matching_miles,
            cabin=cabin,
            cash_equivalent_usd=cash_equiv,
            cpp=cpp,
            transfer_from=transfer_cards,
            transfer_time=fastest_transfer,
            fuel_surcharges=prog.fuel_surcharges,
            sweet_spot=is_sweet,
            how_to_book=how_to,
            tips=tips,
            notes=prog.notes,
        ))

    # ── Add known sweet spots not covered by zone matching ───────────────────
    for prog_id, prog in PROGRAMS.items():
        already_included = any(o.program_id == prog_id for o in options)
        if not already_included:
            for sp in prog.sweet_spots:
                if cabin.lower() in sp.example_cabin.lower():
                    card_matches = find_cards_that_transfer_to(prog_id)
                    options.append(PointsRedemption(
                        rank=0,
                        program_name=prog.name,
                        program_id=prog_id,
                        alliance=prog.alliance,
                        airline=prog.airline,
                        miles_required=sp.example_miles,
                        cabin=sp.example_cabin,
                        cash_equivalent_usd=sp.typical_cash_value_usd,
                        cpp=sp.cpp,
                        transfer_from=[c.program_id for c, _ in card_matches],
                        sweet_spot=True,
                        how_to_book=sp.how_to_book,
                        tips=sp.tips,
                    ))

    # Sort by CPP descending
    options.sort(key=lambda x: (-x.cpp, -x.sweet_spot))

    # Assign ranks
    for i, opt in enumerate(options, 1):
        opt.rank = i

    return options[:15]  # Top 15


def compare_cash_vs_points(
    cash_price: float,
    award_miles: int,
    program_id: str,
) -> CashVsPointsComparison:
    """Compare the value of using points vs paying cash.

    Args:
        cash_price: Cash ticket price in USD
        award_miles: Miles required for the award
        program_id: Airline or hotel program ID

    Returns:
        CashVsPointsComparison with recommendation.
    """
    prog = PROGRAMS.get(program_id)
    prog_name = prog.name if prog else program_id

    cpp = round((cash_price * 100) / award_miles, 2) if award_miles > 0 else 0.0
    is_good = cpp >= 1.5

    if cpp >= 10:
        rec = (
            f"🔥 EXCEPTIONAL value at {cpp:.1f}¢/point! "
            f"This is one of the best award redemptions available. Use your miles!"
        )
    elif cpp >= 6:
        rec = (
            f"✈️ Excellent value at {cpp:.1f}¢/point. "
            f"This beats the typical 1-2¢/point cash-back equivalent significantly. Use your miles."
        )
    elif cpp >= 3:
        rec = (
            f"👍 Good value at {cpp:.1f}¢/point. "
            f"Miles are being used well here. Worth redeeming."
        )
    elif cpp >= 1.5:
        rec = (
            f"🆗 Fair value at {cpp:.1f}¢/point. "
            f"Above the break-even threshold but not exceptional. Consider if you have excess miles."
        )
    elif cpp >= 1.0:
        rec = (
            f"⚠️ Marginal value at {cpp:.1f}¢/point. "
            f"You might do better booking cash and saving miles for a premium redemption."
        )
    else:
        rec = (
            f"❌ Poor value at {cpp:.1f}¢/point. "
            f"Pay cash and save your miles for a better redemption."
        )

    return CashVsPointsComparison(
        cash_price_usd=cash_price,
        award_miles=award_miles,
        program_name=prog_name,
        cpp=cpp,
        is_good_value=is_good,
        recommendation=rec,
    )


def calculate_points_value(
    program_id: str,
    points: int,
    redemption_type: str = "travel_portal",
) -> dict:
    """Calculate the estimated dollar value of a points balance.

    Args:
        program_id: Airline or credit card program ID
        points: Number of points/miles
        redemption_type: 'travel_portal', 'business_class', 'first_class', 'domestic'

    Returns:
        Dict with value estimates at different CPP levels.
    """
    # Approximate CPP by program and redemption type
    cpp_table: dict[str, dict[str, float]] = {
        "capital_one_venture_x":   {"travel_portal": 1.0, "business_class": 7.8, "first_class": 14.8},
        "capital_one_venture":     {"travel_portal": 1.0, "business_class": 7.8, "first_class": 14.8},
        "chase_sapphire_reserve":  {"travel_portal": 1.5, "business_class": 5.7, "first_class": 9.1},
        "chase_sapphire_preferred":{"travel_portal": 1.25,"business_class": 5.7, "first_class": 9.1},
        "amex_platinum":           {"travel_portal": 1.0, "business_class": 6.0, "first_class": 11.1},
        "amex_gold":               {"travel_portal": 1.0, "business_class": 6.0, "first_class": 11.1},
        "citi_thankyou_premier":   {"travel_portal": 1.0, "business_class": 7.8, "first_class": 14.8},
        "united":    {"domestic": 2.0, "business_class": 5.7, "first_class": 8.0},
        "turkish":   {"domestic": 2.0, "business_class": 7.8, "first_class": 14.8},
        "aeroplan":  {"domestic": 1.8, "business_class": 6.5, "first_class": 9.5},
        "alaska":    {"domestic": 2.0, "business_class": 5.7, "first_class": 14.3},
        "american":  {"domestic": 1.5, "business_class": 6.7, "first_class": 9.1},
        "hyatt":     {"hotel_standard": 1.5, "hotel_premium": 4.0, "travel_portal": 1.5},
    }

    prog_rates = cpp_table.get(program_id.lower(), {"travel_portal": 1.0, "business_class": 2.0, "first_class": 3.0})
    cpp = prog_rates.get(redemption_type, prog_rates.get("travel_portal", 1.0))

    conservative_value = round(points * 0.01, 2)   # 1¢/pt (portal/cash-back)
    selected_value = round(points * cpp / 100, 2)
    max_value = round(points * max(prog_rates.values()) / 100, 2)

    prog_name = (PROGRAMS.get(program_id) or CREDIT_CARD_PROGRAMS.get(program_id))
    prog_label = prog_name.name if prog_name else program_id

    return {
        "program": prog_label,
        "points": points,
        "redemption_type": redemption_type,
        "cpp_used": cpp,
        "estimated_value_usd": selected_value,
        "conservative_value_usd": conservative_value,
        "maximum_potential_usd": max_value,
        "summary": (
            f"{points:,} {prog_label} points are worth approximately "
            f"${selected_value:,.0f} for {redemption_type.replace('_', ' ')} "
            f"(at {cpp}¢/pt). Maximum potential value: ${max_value:,.0f}."
        ),
    }


# ─── Internal helpers ─────────────────────────────────────────────────────────

def _estimate_cash_value(origin: str, destination: str, cabin: str) -> int:
    """Rough cash value estimate for an award seat when no cash price is given."""
    origin_region = get_region(origin)
    dest_region = get_region(destination)

    # Rough estimates by route type and cabin
    is_international = origin_region != dest_region

    if not is_international:
        base = {"economy": 250, "business": 800, "first": 1500}
    elif dest_region in ("Caribbean", "Central America"):
        base = {"economy": 400, "business": 1800, "first": 4000}
    elif dest_region in ("Europe", "Middle East"):
        base = {"economy": 800, "business": 3500, "first": 10000}
    elif dest_region in ("Asia",):
        base = {"economy": 900, "business": 4000, "first": 12000}
    elif dest_region in ("South America",):
        base = {"economy": 600, "business": 3000, "first": 8000}
    elif dest_region in ("Africa",):
        base = {"economy": 1200, "business": 5000, "first": 12000}
    elif dest_region in ("Australia",):
        base = {"economy": 1200, "business": 5000, "first": 15000}
    else:
        base = {"economy": 700, "business": 3000, "first": 8000}

    cabin_key = "economy" if "economy" in cabin.lower() else ("business" if "business" in cabin.lower() or "biz" in cabin.lower() else "first")
    return base.get(cabin_key, base["economy"])
