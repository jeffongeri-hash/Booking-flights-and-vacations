"""Airline loyalty program data — award charts, sweet spots, and program details.

Covers the major programs used for points maximization, with real award pricing
data to help the agent calculate redemption values.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class AwardZone:
    """Region-to-region award pricing."""
    origin_region: str
    destination_region: str
    economy_miles: int
    business_miles: Optional[int]
    first_miles: Optional[int]
    notes: str = ""


@dataclass
class SweetSpot:
    """An exceptionally valuable award redemption."""
    title: str
    program: str
    description: str
    example_miles: int
    example_cabin: str
    typical_cash_value_usd: int
    cpp: float   # Cents per point
    how_to_book: str
    tips: str = ""


@dataclass
class LoyaltyProgram:
    name: str
    program_id: str
    airline: str
    alliance: str        # Star Alliance / Oneworld / SkyTeam / Independent
    currency_name: str   # Miles / Points / Avios
    base_earn_rate: float  # Miles per $ on the airline
    award_zones: list[AwardZone] = field(default_factory=list)
    sweet_spots: list[SweetSpot] = field(default_factory=list)
    transfer_from_cards: list[str] = field(default_factory=list)  # card program IDs
    partner_airlines: list[str] = field(default_factory=list)
    fuel_surcharges: bool = False
    notes: str = ""


# ─── Award Zone Helpers ───────────────────────────────────────────────────────

def _zone(o, d, econ, biz, first, notes=""):
    return AwardZone(o, d, econ, biz, first, notes)


# ─── Program Definitions ─────────────────────────────────────────────────────

PROGRAMS: dict[str, LoyaltyProgram] = {

    # ── United MileagePlus ────────────────────────────────────────────────────
    "united": LoyaltyProgram(
        name="MileagePlus",
        program_id="united",
        airline="United Airlines",
        alliance="Star Alliance",
        currency_name="Miles",
        base_earn_rate=1.0,
        transfer_from_cards=["chase_sapphire_reserve", "chase_sapphire_preferred", "chase_ink_preferred"],
        partner_airlines=["Lufthansa", "ANA", "Singapore Airlines", "Air Canada", "Turkish Airlines",
                          "Swiss", "Austrian", "Copa", "Avianca", "THAI"],
        fuel_surcharges=False,  # United doesn't add fuel surcharges
        award_zones=[
            _zone("US", "US", 5_000, 20_000, None, "Domestic saver"),
            _zone("US", "Caribbean", 17_500, 35_000, None),
            _zone("US", "Europe", 30_000, 60_000, 80_000, "Saver level"),
            _zone("US", "Asia", 35_000, 70_000, 110_000, "Saver level"),
            _zone("US", "Middle East", 40_000, 80_000, 110_000),
            _zone("US", "South America", 30_000, 68_000, None),
            _zone("US", "Africa", 45_000, 85_000, None),
            _zone("US", "Australia", 40_000, 80_000, 110_000),
        ],
        sweet_spots=[
            SweetSpot(
                title="US Domestic Saver",
                program="united",
                description="Short-haul domestic flights for as low as 5,000 miles one-way",
                example_miles=5_000,
                example_cabin="Economy",
                typical_cash_value_usd=100,
                cpp=2.0,
                how_to_book="united.com → Saver awards → Sort by miles",
                tips="Best for expensive short hops like LAX-SFO or NYC area flights",
            ),
            SweetSpot(
                title="US to Europe Business (Lufthansa/Swiss)",
                program="united",
                description="Business class to Europe on Star Alliance partners",
                example_miles=70_000,
                example_cabin="Business",
                typical_cash_value_usd=4_000,
                cpp=5.7,
                how_to_book="Call United at 1-800-UNITED-1 for partner space",
                tips="Lufthansa First Class is a legendary product but charges fuel surcharges",
            ),
        ],
        notes="Dynamic pricing on United metal; partner awards still have saver charts",
    ),

    # ── Delta SkyMiles ────────────────────────────────────────────────────────
    "delta": LoyaltyProgram(
        name="SkyMiles",
        program_id="delta",
        airline="Delta Air Lines",
        alliance="SkyTeam",
        currency_name="Miles",
        base_earn_rate=1.0,
        transfer_from_cards=["amex_platinum", "amex_gold", "amex_green"],
        partner_airlines=["Air France", "KLM", "Korean Air", "Virgin Atlantic", "Aeromexico", "WestJet"],
        fuel_surcharges=False,
        award_zones=[
            _zone("US", "US", 5_000, 25_000, None, "Highly dynamic"),
            _zone("US", "Europe", 30_000, 50_000, None, "Dynamic; no chart"),
            _zone("US", "Asia", 35_000, 70_000, None, "Dynamic"),
        ],
        sweet_spots=[
            SweetSpot(
                title="Virgin Atlantic Upper Class to London",
                program="delta",
                description="Virgin Atlantic awards routed via Delta SkyMiles — occasional sweet spot",
                example_miles=50_000,
                example_cabin="Business",
                typical_cash_value_usd=3_000,
                cpp=6.0,
                how_to_book="delta.com — search Virgin Atlantic routes",
                tips="Delta has fully dynamic pricing; value varies widely. Transfer Amex MR instead.",
            ),
        ],
        notes="Fully dynamic pricing — no published award chart. Value is inconsistent.",
    ),

    # ── American AAdvantage ───────────────────────────────────────────────────
    "american": LoyaltyProgram(
        name="AAdvantage",
        program_id="american",
        airline="American Airlines",
        alliance="Oneworld",
        currency_name="Miles",
        base_earn_rate=1.0,
        transfer_from_cards=["citi_thankyou_premier", "barclay_aa"],
        partner_airlines=["British Airways", "Iberia", "Cathay Pacific", "Japan Airlines",
                          "Finnair", "Qatar Airways", "Royal Jordanian", "Alaska Airlines"],
        fuel_surcharges=True,  # on some partners
        award_zones=[
            _zone("US", "Europe", 30_000, 57_500, 85_000, "Web specials can be lower"),
            _zone("US", "Asia", 35_000, 67_500, 110_000),
            _zone("US", "Australia", 40_000, 72_500, 110_000),
            _zone("US", "Caribbean", 17_500, 35_000, None),
        ],
        sweet_spots=[
            SweetSpot(
                title="Japan Airlines First Class via Alaska",
                program="american",
                description="JAL First Class from US to Japan — one of the best first-class products in the world",
                example_miles=110_000,
                example_cabin="First",
                typical_cash_value_usd=10_000,
                cpp=9.1,
                how_to_book="ba.com partner search, or call AA",
                tips="Book as far in advance as possible — JAL releases space ~355 days out",
            ),
            SweetSpot(
                title="Cathay Pacific Business Class to Asia",
                program="american",
                description="Cathay Pacific Business Class from US West Coast to Hong Kong/Asia",
                example_miles=67_500,
                example_cabin="Business",
                typical_cash_value_usd=4_500,
                cpp=6.7,
                how_to_book="aa.com partner awards",
                tips="Watch for reduced mileage partner awards",
            ),
        ],
        notes="Partner awards still use a chart; AA flights are partially dynamic",
    ),

    # ── Alaska Atmos Rewards (formerly Mileage Plan) ───────────────────────────
    "alaska": LoyaltyProgram(
        name="Atmos Rewards",
        program_id="alaska",
        airline="Alaska Airlines",
        alliance="Oneworld",
        currency_name="Miles",
        base_earn_rate=1.0,
        transfer_from_cards=["bilt_rewards", "marriott_bonvoy"],
        partner_airlines=["Japan Airlines", "Cathay Pacific", "British Airways", "Finnair",
                          "Singapore Airlines", "Qantas", "Emirates", "Korean Air",
                          "Starlux Airlines", "Condor", "Fiji Airways"],
        fuel_surcharges=False,
        award_zones=[
            _zone("US", "Asia", 40_000, 70_000, None, "JAL / Cathay sweet spot"),
            _zone("US", "Europe", 27_500, 57_500, None),
            _zone("US", "Australia", 45_000, 100_000, None),
            _zone("US", "South America", 30_000, 65_000, None),
        ],
        sweet_spots=[
            SweetSpot(
                title="Japan Airlines Business Class",
                program="alaska",
                description="JAL Biz Class from US to Asia — phenomenal value on one of the best business products",
                example_miles=70_000,
                example_cabin="Business",
                typical_cash_value_usd=4_000,
                cpp=5.7,
                how_to_book="alaskaair.com partner awards",
                tips="Alaska charges NO fuel surcharges on JAL — huge advantage over AA",
            ),
            SweetSpot(
                title="Cathay Pacific First Class",
                program="alaska",
                description="Cathay Pacific First Class from US to Asia — Champagne and caviar at 30,000 feet",
                example_miles=70_000,
                example_cabin="First",
                typical_cash_value_usd=10_000,
                cpp=14.3,
                how_to_book="alaskaair.com partner search — incredibly rare availability",
                tips="One of the highest CPP redemptions in travel. Alaska is the ONLY major program to book Starlux Airlines.",
            ),
        ],
        notes=(
            "Renamed from Mileage Plan to Atmos Rewards in 2025. "
            "No fuel surcharges on any partner — best partner award chart in the industry. "
            "Unique partner: only program that can book Starlux Airlines (new ultra-premium Taiwanese carrier)."
        ),
    ),

    # ── Air Canada Aeroplan ───────────────────────────────────────────────────
    "aeroplan": LoyaltyProgram(
        name="Aeroplan",
        program_id="aeroplan",
        airline="Air Canada",
        alliance="Star Alliance",
        currency_name="Points",
        base_earn_rate=1.0,
        transfer_from_cards=["chase_sapphire_reserve", "chase_sapphire_preferred",
                              "amex_platinum", "capital_one_venture_x", "capital_one_venture",
                              "td_first_class"],
        partner_airlines=["Lufthansa", "United", "Singapore Airlines", "ANA", "Ethiopian",
                          "Turkish Airlines", "SWISS", "Austrian", "Avianca", "Copa"],
        fuel_surcharges=False,  # No fuel surcharges on non-AC metal
        award_zones=[
            _zone("US", "Europe", 30_000, 65_000, None, "Near/Short Haul Europe cheaper"),
            _zone("US", "Asia", 35_000, 75_000, 100_000),
            _zone("US", "Middle East", 45_000, 85_000, None),
            _zone("North America", "Australia", 45_000, 90_000, None),
        ],
        sweet_spots=[
            SweetSpot(
                title="Lufthansa First Class via Aeroplan",
                program="aeroplan",
                description="Lufthansa First Class from US to Europe — seats ICE A380 first class suite",
                example_miles=105_000,
                example_cabin="First",
                typical_cash_value_usd=10_000,
                cpp=9.5,
                how_to_book="aeroplan.com — book 181+ days out, or call Air Canada",
                tips="Aeroplan doesn't add fuel surcharges on LH First. Book way in advance.",
            ),
            SweetSpot(
                title="Singapore Suites (First Class) to Asia",
                program="aeroplan",
                description="Singapore Airlines First Class Suites — the benchmark for luxury travel",
                example_miles=92_000,
                example_cabin="First",
                typical_cash_value_usd=12_000,
                cpp=13.0,
                how_to_book="aeroplan.com — find partner space then transfer",
                tips="Transfer from Chase UR or Capital One. Extremely limited availability.",
            ),
        ],
        notes="Strong partner network, no fuel surcharges, distance-based pricing = great value",
    ),

    # ── Turkish Miles&Smiles ──────────────────────────────────────────────────
    "turkish": LoyaltyProgram(
        name="Miles&Smiles",
        program_id="turkish",
        airline="Turkish Airlines",
        alliance="Star Alliance",
        currency_name="Miles",
        base_earn_rate=1.0,
        transfer_from_cards=["capital_one_venture_x", "capital_one_venture",
                              "citi_thankyou_premier"],
        partner_airlines=["United", "Lufthansa", "ANA", "Singapore Airlines", "Air Canada",
                          "SWISS", "Austrian", "Air New Zealand", "Thai", "LOT", "Avianca"],
        fuel_surcharges=False,
        award_zones=[
            _zone("US", "Europe", 17_500, 45_000, None, "Incredible value — no fuel surcharges!"),
            _zone("US", "Asia", 27_500, 50_000, 67_500),
            _zone("US", "Middle East", 17_500, 45_000, None),
            _zone("US", "Africa", 17_500, 45_000, None),
            _zone("US", "South America", 17_500, 45_000, None),
            _zone("Europe", "Asia", 22_500, 45_000, 67_500),
        ],
        sweet_spots=[
            SweetSpot(
                title="Business Class to Europe — Direct Flights",
                program="turkish",
                description="Star Alliance Business Class on DIRECT flights to Europe — no connection surcharge",
                example_miles=45_000,
                example_cabin="Business",
                typical_cash_value_usd=3_500,
                cpp=7.8,
                how_to_book="Turkish Airlines website or app — partner search (non-stop only)",
                tips=(
                    "Devaluation Feb 15, 2025: connections now priced separately per segment. "
                    "Book non-stop flights to get the full 45k rate. Capital One, Citi, Bilt all transfer 1:1."
                ),
            ),
            SweetSpot(
                title="United Transcon Polaris Business",
                program="turkish",
                description="United Polaris Business Class on transcontinental routes (NYC-LAX/SFO) for 22,500 miles",
                example_miles=22_500,
                example_cabin="Business",
                typical_cash_value_usd=600,
                cpp=2.7,
                how_to_book="turkish.com → partner awards → United transcon routes",
                tips="Great post-devaluation sweet spot for domestic premium travel. Transfer Capital One instantly.",
            ),
            SweetSpot(
                title="First Class to Japan / Asia (ANA)",
                program="turkish",
                description="ANA First Class to Asia — still available despite devaluation",
                example_miles=67_500,
                example_cabin="First",
                typical_cash_value_usd=10_000,
                cpp=14.8,
                how_to_book="turkish.com → miles&smiles → partner awards → ANA",
                tips="THE best use of Capital One or Bilt miles. Transfer instantly, search first then book.",
            ),
        ],
        notes=(
            "Devalued Feb 15, 2025: connecting flights now priced per-segment — book non-stop routes for best value. "
            "Direct flights to Europe and Asia still excellent. Capital One, Citi, Bilt all transfer 1:1 instantly."
        ),
    ),

    # ── British Airways Avios ─────────────────────────────────────────────────
    "british_airways": LoyaltyProgram(
        name="Executive Club (Avios)",
        program_id="british_airways",
        airline="British Airways",
        alliance="Oneworld",
        currency_name="Avios",
        base_earn_rate=1.5,
        transfer_from_cards=["chase_sapphire_reserve", "chase_sapphire_preferred",
                              "amex_platinum", "capital_one_venture_x", "capital_one_venture"],
        partner_airlines=["American Airlines", "Iberia", "Finnair", "Cathay Pacific",
                          "Japan Airlines", "Qatar Airways", "Royal Air Maroc", "SriLankan"],
        fuel_surcharges=True,  # Infamous fuel surcharges on BA and partners
        award_zones=[
            _zone("US", "UK", 13_000, 50_000, None, "Zone 5 — beware fuel surcharges"),
            _zone("US East", "Europe", 13_000, 50_000, None, "Zone 4-5"),
            _zone("US West", "Asia", 21_750, 87_000, None),
        ],
        sweet_spots=[
            SweetSpot(
                title="Short-Haul AA Flights (No Fuel Surcharge!)",
                program="british_airways",
                description="American Airlines flights under 1,151 miles for as low as 7,500 Avios",
                example_miles=7_500,
                example_cabin="Economy",
                typical_cash_value_usd=150,
                cpp=2.0,
                how_to_book="ba.com → use Avios → search AA flights in US",
                tips="Best for: ORD-DTW, NYC-BOS/PHL, LAX-SAN. Distance-based pricing means short = cheap.",
            ),
            SweetSpot(
                title="Japan Airlines First (No BA Fuel Surcharge)",
                program="british_airways",
                description="JAL First Class from US West Coast to Japan — no BA fuel surcharge",
                example_miles=80_000,
                example_cabin="First",
                typical_cash_value_usd=10_000,
                cpp=12.5,
                how_to_book="ba.com — book JAL as partner",
                tips="Must credit to BA Avios, not AA. Search ba.com or call. Very limited space.",
            ),
        ],
        notes="Fuel surcharges are very high on BA metal. Best used on AA short hops or JAL.",
    ),

    # ── Singapore KrisFlyer ───────────────────────────────────────────────────
    "singapore": LoyaltyProgram(
        name="KrisFlyer",
        program_id="singapore",
        airline="Singapore Airlines",
        alliance="Star Alliance",
        currency_name="Miles",
        base_earn_rate=1.0,
        transfer_from_cards=["amex_platinum", "capital_one_venture_x", "chase_sapphire_reserve",
                              "capital_one_venture"],
        partner_airlines=["Lufthansa", "United", "Air Canada", "ANA", "Cathay Pacific",
                          "Turkish Airlines", "Virgin Australia", "Air China"],
        fuel_surcharges=True,  # On SQ metal and some partners
        award_zones=[
            _zone("US", "Singapore", 67_500, 137_500, 225_000, "Zone 15 — expensive in miles"),
            _zone("US", "Japan/Korea", 17_000, 43_000, 57_500),
        ],
        sweet_spots=[
            SweetSpot(
                title="Singapore Suites First Class",
                program="singapore",
                description="The most iconic first-class product in aviation — private suite with closing door",
                example_miles=225_000,
                example_cabin="First (Suites)",
                typical_cash_value_usd=25_000,
                cpp=11.1,
                how_to_book="singaporeair.com — only 1-2 seats per flight, book early",
                tips="Transfer Amex MR. Look for Award Saver availability. Only on A380/A350 routes.",
            ),
        ],
        notes="Suites are spectacular but pricey in miles. Better to book via Aeroplan.",
    ),

    # ── Air France/KLM Flying Blue ────────────────────────────────────────────
    "flying_blue": LoyaltyProgram(
        name="Flying Blue",
        program_id="flying_blue",
        airline="Air France / KLM",
        alliance="SkyTeam",
        currency_name="Miles",
        base_earn_rate=1.0,
        transfer_from_cards=["amex_platinum", "amex_gold", "capital_one_venture_x",
                              "capital_one_venture", "chase_sapphire_reserve", "chase_sapphire_preferred"],
        partner_airlines=["Delta", "Korean Air", "Kenya Airways", "Air Austral"],
        fuel_surcharges=True,
        award_zones=[
            _zone("US", "Europe", 20_000, 50_000, None, "Monthly Promo Awards can halve this"),
            _zone("US", "Africa", 27_500, 80_000, None),
        ],
        sweet_spots=[
            SweetSpot(
                title="Monthly Promo Awards (US–Europe Business)",
                program="flying_blue",
                description="Flying Blue releases half-price 'Promo' awards monthly — often 25k biz to Europe",
                example_miles=25_000,
                example_cabin="Business",
                typical_cash_value_usd=3_000,
                cpp=12.0,
                how_to_book="flyingblue.com — check first of each month for Promo awards",
                tips="Set alerts. Transfer Amex MR 1:1 or Chase UR 1:1. Act fast — sells out in hours.",
            ),
        ],
        notes="Promo awards are the main reason to use Flying Blue. Normal pricing is mediocre.",
    ),

    # ── Emirates Skywards ─────────────────────────────────────────────────────
    "emirates": LoyaltyProgram(
        name="Skywards",
        program_id="emirates",
        airline="Emirates",
        alliance="Independent",
        currency_name="Miles",
        base_earn_rate=1.0,
        transfer_from_cards=["amex_platinum", "chase_sapphire_reserve", "chase_sapphire_preferred",
                              "capital_one_venture_x"],
        partner_airlines=["Qantas", "flydubai"],
        fuel_surcharges=True,
        award_zones=[
            _zone("US", "Dubai/UAE", 72_500, 147_500, None),
            _zone("US", "Europe via DXB", 90_000, 165_000, None),
        ],
        sweet_spots=[
            SweetSpot(
                title="Emirates First Class (Bucket List)",
                program="emirates",
                description="Emirates A380 First Class with shower spa and bar — the world's most famous first class product",
                example_miles=125_000,
                example_cabin="First",
                typical_cash_value_usd=15_000,
                cpp=12.0,
                how_to_book="emirates.com — book awards directly; Amex/C1/Citi all transfer (verify current ratio)",
                tips=(
                    "New partner award chart released March 4, 2026 — partner rates dropped up to 76%. "
                    "Amex MR now transfers at 1:0.8. Fuel surcharges are high but the experience is unmatched."
                ),
            ),
            SweetSpot(
                title="Emirates Partner Awards (New Chart Mar 2026)",
                program="emirates",
                description="New distance-based partner award chart — rates dropped dramatically March 4, 2026",
                example_miles=40_000,
                example_cabin="Business",
                typical_cash_value_usd=3_000,
                cpp=7.5,
                how_to_book="emirates.com → Book with Miles → partner airlines",
                tips="Rates for partner airlines (JAL, qantas, etc.) dropped up to 76% in March 2026. Now very competitive.",
            ),
        ],
        notes=(
            "New partner award chart released March 4, 2026 — partner redemption rates dropped up to 76%, "
            "making Emirates Skywards significantly more valuable for partner awards. "
            "Note: Amex MR now transfers at 1:0.8 (not 1:1). Fuel surcharges on Emirates metal."
        ),
    ),

    # ── Avianca LifeMiles ─────────────────────────────────────────────────────
    "avianca": LoyaltyProgram(
        name="LifeMiles",
        program_id="avianca",
        airline="Avianca",
        alliance="Star Alliance",
        currency_name="Miles",
        base_earn_rate=1.0,
        transfer_from_cards=["amex_platinum", "amex_gold", "citi_thankyou_premier",
                              "capital_one_venture_x", "bilt_rewards"],
        partner_airlines=["United", "Lufthansa", "ANA", "Singapore Airlines", "Air Canada",
                          "SWISS", "Austrian", "Copa", "Turkish Airlines", "Aegean"],
        fuel_surcharges=False,
        award_zones=[
            _zone("US", "Europe", 30_000, 63_000, None, "No fuel surcharges — great value"),
            _zone("US", "Asia", 35_000, 80_000, 110_000),
            _zone("US", "South America", 17_500, 42_000, None, "Home region"),
            _zone("US", "Middle East", 40_000, 80_000, None),
            _zone("US", "Australia", 42_000, 88_000, None),
        ],
        sweet_spots=[
            SweetSpot(
                title="Lufthansa Business to Europe (No Fuel Surcharges)",
                program="avianca",
                description="Star Alliance Business Class to Europe — no fuel surcharges on Avianca awards",
                example_miles=63_000,
                example_cabin="Business",
                typical_cash_value_usd=4_000,
                cpp=6.3,
                how_to_book="lifemiles.com — search partner awards, then transfer from Amex/Citi/Capital One",
                tips="No fuel surcharges even on Lufthansa — huge vs. booking directly through LH",
            ),
            SweetSpot(
                title="United Polaris Business to Europe",
                program="avianca",
                description="United Business (Polaris) to Europe — often better availability than via Chase",
                example_miles=63_000,
                example_cabin="Business",
                typical_cash_value_usd=4_000,
                cpp=6.3,
                how_to_book="lifemiles.com partner search",
                tips="Search availability first, then transfer. Amex, Citi, Capital One all transfer 1:1.",
            ),
        ],
        notes="No fuel surcharges on any partner. Transfer from Amex MR, Citi TYP, Capital One, Bilt. Great for Star Alliance.",
    ),

    # ── Virgin Atlantic Flying Club ────────────────────────────────────────────
    "virgin_atlantic": LoyaltyProgram(
        name="Flying Club",
        program_id="virgin_atlantic",
        airline="Virgin Atlantic",
        alliance="SkyTeam (partner)",
        currency_name="Miles",
        base_earn_rate=1.0,
        transfer_from_cards=["amex_platinum", "amex_gold", "chase_sapphire_reserve",
                              "chase_sapphire_preferred", "citi_thankyou_premier", "bilt_rewards"],
        partner_airlines=["Delta Air Lines", "ANA", "Air New Zealand", "Korean Air",
                          "Singapore Airlines", "Aeromexico"],
        fuel_surcharges=False,
        award_zones=[
            _zone("US", "Europe", 20_000, 50_000, None, "Upper Class to London from 50k"),
            _zone("US", "Asia", 30_000, 60_000, 110_000, "ANA First: 55k NYC-Tokyo"),
            _zone("US", "Caribbean", 7_500, 30_000, None),
        ],
        sweet_spots=[
            SweetSpot(
                title="ANA First Class NYC to Tokyo (Legendary)",
                program="virgin_atlantic",
                description="ANA First Class one-way from US East to Tokyo — greatest sweet spot in all of travel",
                example_miles=57_500,
                example_cabin="First",
                typical_cash_value_usd=12_000,
                cpp=20.9,
                how_to_book="Transfer Amex/Chase/Citi/Bilt → Virgin Atlantic → book on ana.com partner search",
                tips=(
                    "57,500 miles NYC→TYO (US East), 85,000 from US West. "
                    "ANA releases First Class space ~355 days out — set calendar reminders. "
                    "Only mild fuel surcharges ($150–250). The single best CPP redemption in points travel."
                ),
            ),
            SweetSpot(
                title="Delta One Business Class to Europe",
                program="virgin_atlantic",
                description="Delta One (business class) from US to Europe — Virgin miles often cheaper than SkyMiles",
                example_miles=50_000,
                example_cabin="Business",
                typical_cash_value_usd=3_500,
                cpp=7.0,
                how_to_book="virginatlantic.com Flying Club — search Delta awards",
                tips="Often 50k one-way when Delta prices the same route at 80k+ SkyMiles. Amex, Chase, Citi all transfer.",
            ),
        ],
        notes="Best use: ANA First Class (55k) and Delta One (50k). Transfer from Amex, Chase, Citi, Bilt all at 1:1.",
    ),

    # ── Cathay Pacific Asia Miles ──────────────────────────────────────────────
    "cathay_asia_miles": LoyaltyProgram(
        name="Asia Miles",
        program_id="cathay_asia_miles",
        airline="Cathay Pacific",
        alliance="Oneworld",
        currency_name="Miles",
        base_earn_rate=1.0,
        transfer_from_cards=["citi_thankyou_premier", "capital_one_venture_x", "bilt_rewards",
                              "amex_platinum"],  # AmEx now 1:0.8 effective 2026-03-01
        partner_airlines=["American Airlines", "British Airways", "Japan Airlines", "Finnair",
                          "Qatar Airways", "Iberia", "Alaska Airlines", "Royal Jordanian"],
        fuel_surcharges=True,
        award_zones=[
            _zone("US", "Asia", 35_000, 75_000, 110_000, "Oneworld partners"),
            _zone("US", "Europe", 30_000, 67_500, 100_000),
            _zone("US", "Australia", 40_000, 85_000, 120_000),
        ],
        sweet_spots=[
            SweetSpot(
                title="Cathay Pacific First Class to Asia",
                program="cathay_asia_miles",
                description="Cathay Pacific First Class from US to Hong Kong — one of the best first-class products",
                example_miles=110_000,
                example_cabin="First",
                typical_cash_value_usd=10_000,
                cpp=9.1,
                how_to_book="cathaypacific.com Asia Miles → search First Class awards",
                tips="Transfer Citi TYP or Capital One 1:1 (note: AmEx now 1:0.8). Limited availability — search widely.",
            ),
            SweetSpot(
                title="Cathay Pacific Business to Asia",
                program="cathay_asia_miles",
                description="Cathay Pacific Business (Aria Suite) from US West Coast to Asia",
                example_miles=75_000,
                example_cabin="Business",
                typical_cash_value_usd=5_000,
                cpp=6.7,
                how_to_book="cathaypacific.com → Book with Asia Miles",
                tips="Outstanding product. Prefer Citi/Capital One/Bilt transfer over AmEx (now 0.8:1).",
            ),
        ],
        notes="AmEx → Asia Miles downgraded to 1:0.8 effective 2026-03-01. Citi, Capital One, Bilt remain 1:1.",
    ),

    # ── Qatar Privilege Club ──────────────────────────────────────────────────
    "qatar_privilege_club": LoyaltyProgram(
        name="Privilege Club",
        program_id="qatar_privilege_club",
        airline="Qatar Airways",
        alliance="Oneworld",
        currency_name="Avios",
        base_earn_rate=1.0,
        transfer_from_cards=["amex_platinum", "citi_thankyou_premier",
                              "capital_one_venture_x", "bilt_rewards"],
        partner_airlines=["American Airlines", "British Airways", "Cathay Pacific", "Japan Airlines",
                          "Iberia", "Finnair", "Alaska Airlines", "Royal Jordanian"],
        fuel_surcharges=False,
        award_zones=[
            _zone("US", "Middle East", 50_000, 70_000, None, "Saver level"),
            _zone("US", "Europe", 30_000, 70_000, 100_000),
            _zone("US", "Asia", 35_000, 75_000, 110_000),
        ],
        sweet_spots=[
            SweetSpot(
                title="Qatar Qsuites Business Class (Best Business Product)",
                program="qatar_privilege_club",
                description="Qatar Qsuites — the only double-bed business class in aviation, winner of Skytrax 5 years running",
                example_miles=70_000,
                example_cabin="Business",
                typical_cash_value_usd=5_000,
                cpp=7.1,
                how_to_book="qatarairways.com → Use Avios → search Qsuites routes",
                tips=(
                    "70,000 Avios one-way saver. Amex, Citi, Capital One, Bilt all transfer 1:1. "
                    "Qatar releases award space 361 days out — one of the most generous booking windows. "
                    "No fuel surcharges on Oneworld partners."
                ),
            ),
            SweetSpot(
                title="Qatar First Class (Al Safwa) to Doha",
                program="qatar_privilege_club",
                description="Qatar First Class on the A380/A350 — exclusive Al Safwa lounge in Doha included",
                example_miles=100_000,
                example_cabin="First",
                typical_cash_value_usd=10_000,
                cpp=10.0,
                how_to_book="qatarairways.com → Privilege Club → search First Class awards",
                tips="Rare availability but worth the search. Connect through Doha for the Al Safwa lounge experience.",
            ),
        ],
        notes=(
            "Qatar Qsuites is widely considered the best business class product in the world. "
            "Avios are shared with British Airways and Iberia — same currency, book where availability is found. "
            "No fuel surcharges on Oneworld partner awards."
        ),
    ),

    # ── Korean Air SKYPASS ────────────────────────────────────────────────────
    "korean_air": LoyaltyProgram(
        name="SKYPASS",
        program_id="korean_air",
        airline="Korean Air",
        alliance="SkyTeam",
        currency_name="Miles",
        base_earn_rate=1.0,
        transfer_from_cards=[],   # No major US card transfer partners
        partner_airlines=["Delta Air Lines", "Air France", "KLM", "Aeromexico",
                          "Czech Airlines", "Alaska Airlines", "Xiamen Airlines"],
        fuel_surcharges=True,
        award_zones=[
            _zone("US", "Korea/Japan", 40_000, 80_000, 110_000),
            _zone("US", "Europe", 45_000, 80_000, 120_000, "RT pricing available"),
        ],
        sweet_spots=[
            SweetSpot(
                title="Round-Trip Business Class to Europe",
                program="korean_air",
                description="Korean Air Business Class round-trip to Europe for 80,000 miles — fixed chart still available",
                example_miles=80_000,
                example_cabin="Business",
                typical_cash_value_usd=6_000,
                cpp=7.5,
                how_to_book="koreanair.com → SkyPass Miles → search Business awards",
                tips=(
                    "One of the few programs with a published round-trip award chart to Europe. "
                    "Korean Air Prestige Suites is an excellent business product. "
                    "No major US credit card transfers — must earn through Korean Air flights or co-brand card."
                ),
            ),
        ],
        notes=(
            "No major US credit card transfer partnerships. "
            "Earn miles via Korean Air flights, the SKYPASS Visa, or Marriott Bonvoy transfers. "
            "Published award chart — rare and valuable in the era of dynamic pricing."
        ),
    ),

    # ── JetBlue TrueBlue ──────────────────────────────────────────────────────
    "jetblue": LoyaltyProgram(
        name="TrueBlue",
        program_id="jetblue",
        airline="JetBlue",
        alliance="Independent",
        currency_name="Points",
        base_earn_rate=3.0,
        transfer_from_cards=["chase_sapphire_reserve", "chase_sapphire_preferred",
                              "citi_thankyou_premier"],
        partner_airlines=["Hawaiian Airlines", "Cape Air"],
        fuel_surcharges=False,
        award_zones=[
            _zone("US", "US", 5_000, None, None, "Dynamic pricing — roughly 0.9-1.4¢/pt"),
            _zone("US", "Caribbean", 6_000, None, None),
            _zone("US", "Europe", 20_000, 55_000, None, "Mint business class to London"),
        ],
        sweet_spots=[
            SweetSpot(
                title="Mint Business Class to London",
                program="jetblue",
                description="JetBlue Mint (lie-flat business class) from NYC/BOS to London — excellent product",
                example_miles=55_000,
                example_cabin="Business",
                typical_cash_value_usd=3_000,
                cpp=5.5,
                how_to_book="jetblue.com → Use TrueBlue Points → transatlantic routes",
                tips="Mint is one of the best US transatlantic business class products. No fuel surcharges.",
            ),
        ],
        notes="Dynamic pricing. Chase and Citi transfer 1:1; AmEx transfers at 1:0.8. Best for transatlantic Mint.",
    ),

    # ── Japan Airlines Mileage Bank ───────────────────────────────────────────
    "jal": LoyaltyProgram(
        name="JAL Mileage Bank",
        program_id="jal",
        airline="Japan Airlines",
        alliance="Oneworld",
        currency_name="Miles",
        base_earn_rate=1.0,
        transfer_from_cards=["bilt_rewards", "capital_one_venture_x"],  # C1 at 0.75:1
        partner_airlines=["American Airlines", "British Airways", "Finnair", "Cathay Pacific",
                          "Alaska Airlines", "Qatar Airways", "Iberia"],
        fuel_surcharges=True,
        award_zones=[
            _zone("US", "Japan", 25_000, 45_000, 65_000, "JAL metal"),
            _zone("US", "Asia", 25_000, 45_000, 65_000),
            _zone("US", "Europe", 30_000, 55_000, 80_000),
        ],
        sweet_spots=[
            SweetSpot(
                title="JAL First Class to Japan",
                program="jal",
                description="JAL First Class (First Suite) — legendary service and food, top 5 worldwide",
                example_miles=65_000,
                example_cabin="First",
                typical_cash_value_usd=10_000,
                cpp=15.4,
                how_to_book="jal.co.jp → JAL Mileage Bank → Award Booking",
                tips="JAL releases First Class awards ~355 days out. Also bookable via Alaska miles (no fuel surcharge).",
            ),
        ],
        notes="Best booked via Alaska Mileage Plan (no fuel surcharges). Capital One transfers at 0.75:1.",
    ),

    # ── Hyatt World of Hyatt ──────────────────────────────────────────────────
    "hyatt": LoyaltyProgram(
        name="World of Hyatt",
        program_id="hyatt",
        airline="N/A (Hotel Program)",
        alliance="N/A",
        currency_name="Points",
        base_earn_rate=5.0,
        transfer_from_cards=["chase_sapphire_reserve", "chase_sapphire_preferred"],
        partner_airlines=[],
        fuel_surcharges=False,
        sweet_spots=[
            SweetSpot(
                title="Park Hyatt Hotels (Category 1-7)",
                program="hyatt",
                description="Park Hyatt properties from 3,500–45,000 points/night. Cash rates $300-$2,000+",
                example_miles=15_000,
                example_cabin="Hotel Room",
                typical_cash_value_usd=600,
                cpp=4.0,
                how_to_book="world.hyatt.com",
                tips="Transfer 1:1 from Chase UR. Category 7 Park Hyatts like NYC or Tokyo = amazing value.",
            ),
        ],
        notes="Best hotel program for transfer value. Chase UR 1:1 transfer.",
    ),
}


# ─── Convenience functions ────────────────────────────────────────────────────

def get_program(program_id: str) -> Optional[LoyaltyProgram]:
    return PROGRAMS.get(program_id.lower())


def get_all_programs() -> list[LoyaltyProgram]:
    return list(PROGRAMS.values())


def get_programs_in_alliance(alliance: str) -> list[LoyaltyProgram]:
    return [p for p in PROGRAMS.values() if alliance.lower() in p.alliance.lower()]


def get_sweet_spots_for_route(origin_region: str, dest_region: str) -> list[tuple[LoyaltyProgram, AwardZone]]:
    """Find programs/zones relevant to a region pair."""
    results = []
    for prog in PROGRAMS.values():
        for zone in prog.award_zones:
            if (origin_region.lower() in zone.origin_region.lower() and
                    dest_region.lower() in zone.destination_region.lower()):
                results.append((prog, zone))
    return results
