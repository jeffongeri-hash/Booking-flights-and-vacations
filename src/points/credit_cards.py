"""Credit card rewards programs with transfer partners.

Covers the major transferable points currencies:
  - Capital One Miles (Venture / Venture X)
  - Chase Ultimate Rewards (Sapphire Preferred / Reserve, Ink)
  - American Express Membership Rewards (Platinum / Gold / Green)
  - Citi ThankYou Points (Premier / Prestige)

Includes transfer ratios, transfer times, minimum amounts, and the key
conversion paths the agent uses for points maximization advice.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class TransferPartner:
    """A single transfer partner relationship."""
    program_id: str           # key in programs.PROGRAMS
    program_name: str
    airline_or_hotel: str
    ratio_in: float           # credit card points per 1 partner point
    ratio_out: float          # partner points per 1 credit card point  (usually 1.0)
    min_transfer: int         # minimum points to transfer
    transfer_time: str        # "Instant", "1-3 days", "3-5 days", etc.
    bonus_promotions: str = ""  # any periodic transfer bonuses
    notes: str = ""

    @property
    def transfer_ratio_label(self) -> str:
        if self.ratio_out == 1.0:
            return "1:1"
        return f"1:{self.ratio_out:.2g}"

    def convert(self, cc_points: int) -> int:
        """How many partner miles/points from cc_points."""
        return int((cc_points / self.ratio_in) * self.ratio_out)


@dataclass
class EarnCategory:
    category: str
    multiplier: float   # points per $1 spent
    notes: str = ""


@dataclass
class CreditCardProgram:
    """A transferable credit card rewards program."""
    program_id: str
    name: str
    issuer: str
    currency_name: str       # "Miles", "Points", "Thank You Points"
    base_cpp: float          # Cents per point at minimum (e.g., 1.0¢ booking through portal)
    portal_cpp: float        # CPP when booking travel through issuer's portal
    earn_categories: list[EarnCategory] = field(default_factory=list)
    transfer_partners: list[TransferPartner] = field(default_factory=list)
    annual_fee: int = 0
    credits_value: int = 0   # Annual credits that offset the fee (travel, dining, etc.)
    card_variants: list[str] = field(default_factory=list)  # specific card names
    best_for: list[str] = field(default_factory=list)
    notes: str = ""

    @property
    def effective_annual_fee(self) -> int:
        return max(0, self.annual_fee - self.credits_value)

    def get_partner(self, program_id: str) -> Optional[TransferPartner]:
        for p in self.transfer_partners:
            if p.program_id.lower() == program_id.lower():
                return p
        return None


# ─── Program Definitions ─────────────────────────────────────────────────────

CREDIT_CARD_PROGRAMS: dict[str, CreditCardProgram] = {

    # ── Capital One Miles ─────────────────────────────────────────────────────
    "capital_one_venture_x": CreditCardProgram(
        program_id="capital_one_venture_x",
        name="Capital One Miles",
        issuer="Capital One",
        currency_name="Miles",
        base_cpp=1.0,    # 1¢ per mile as statement credit; up to 1.85¢ via transfers
        portal_cpp=1.0,  # Capital One Travel portal
        annual_fee=395,
        credits_value=400,  # $300 travel credit + $100 Global Entry/TSA
        card_variants=["Venture X", "Venture", "Venture One"],
        earn_categories=[
            EarnCategory("Flights & Hotels via Capital One Travel", 10.0, "10x on hotels/rentals, 5x on flights"),
            EarnCategory("All Other Purchases", 2.0, "Venture X earns 2x on everything"),
        ],
        best_for=["International business/first class via Turkish transfer", "Simple 2x on everything"],
        transfer_partners=[
            TransferPartner("turkish", "Miles&Smiles", "Turkish Airlines", 1.0, 1.0, 1_000, "Instant",
                            notes="BEST TRANSFER: Turkish miles for Star Alliance first class at steep discount"),
            TransferPartner("aeroplan", "Aeroplan", "Air Canada", 1.0, 1.0, 1_000, "Instant",
                            notes="Great for Star Alliance and Lufthansa first class"),
            TransferPartner("flying_blue", "Flying Blue", "Air France / KLM", 1.0, 1.0, 1_000, "Instant",
                            notes="Useful for Promo Award months"),
            TransferPartner("british_airways", "Executive Club", "British Airways", 1.0, 1.0, 1_000, "1-2 days",
                            notes="Good for AA short-haul and JAL first class via BA"),
            TransferPartner("singapore", "KrisFlyer", "Singapore Airlines", 1.0, 1.0, 1_000, "1-2 days",
                            notes="For Singapore Suites — transfer, then book quickly"),
            TransferPartner("emirates", "Skywards", "Emirates", 1.0, 1.0, 1_000, "1-3 days",
                            notes="Emirates First Class with shower suite"),
            TransferPartner("etihad", "Guest", "Etihad Airways", 1.0, 1.0, 1_000, "1-3 days"),
            TransferPartner("finnair", "Plus", "Finnair", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("qatar_privilege_club", "Privilege Club", "Qatar Airways", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("cathay_asia_miles", "Asia Miles", "Cathay Pacific", 1.0, 1.0, 1_000, "1-3 days"),
            TransferPartner("eva_air", "Infinity MileageLands", "EVA Air", 1.0, 0.75, 1_000, "1-3 days",
                            notes="1:0.75 ratio — EVA Royal Laurel Business Class is outstanding"),
            TransferPartner("tap_air", "Miles&Go", "TAP Air Portugal", 1.0, 1.0, 1_000, "1-3 days"),
            TransferPartner("avianca", "LifeMiles", "Avianca", 1.0, 1.0, 1_000, "1-3 days",
                            notes="Good for Star Alliance awards; no fuel surcharges"),
            TransferPartner("qantas", "Frequent Flyer", "Qantas", 1.0, 1.0, 1_000, "1-3 days"),
            TransferPartner("jetblue", "TrueBlue", "JetBlue", 1.0, 0.6, 1_000, "Instant",
                            notes="1:0.6 ratio — poor value, only use if no better option"),
            TransferPartner("jal", "JAL Mileage Bank", "Japan Airlines", 1.0, 0.75, 1_000, "1-3 days",
                            notes="1:0.75 ratio — better to book JAL via Alaska or BA Avios"),
            TransferPartner("aeromexico", "Club Premier", "Aeroméxico", 1.0, 1.0, 1_000, "1-3 days"),
            TransferPartner("wyndham", "Rewards", "Wyndham Hotels", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("choice_privileges", "Choice Privileges", "Choice Hotels", 1.0, 1.0, 1_000, "Instant"),
        ],
        notes=(
            "Venture X is arguably the best mid-tier travel card. "
            "The Turkish Miles&Smiles transfer is the top redemption: "
            "45,000 Capital One miles → 45,000 Turkish miles → business class to Europe. "
            "No fuel surcharges on Turkish awards."
        ),
    ),

    # ── Chase Ultimate Rewards ────────────────────────────────────────────────
    "chase_sapphire_reserve": CreditCardProgram(
        program_id="chase_sapphire_reserve",
        name="Chase Ultimate Rewards",
        issuer="Chase",
        currency_name="Points",
        base_cpp=1.5,    # 1.5¢ per point through Chase Travel portal (Reserve)
        portal_cpp=1.5,
        annual_fee=550,
        credits_value=300,  # $300 annual travel credit
        card_variants=["Sapphire Reserve", "Sapphire Preferred (1.25¢)", "Ink Preferred", "Ink Cash"],
        earn_categories=[
            EarnCategory("Travel", 3.0, "3x on all travel (10x on Chase portal)"),
            EarnCategory("Dining", 3.0, "3x on dining worldwide"),
            EarnCategory("Other Purchases", 1.0),
        ],
        best_for=["Hotel redemptions via Hyatt", "United business class", "Pay yourself back"],
        transfer_partners=[
            TransferPartner("united", "MileagePlus", "United Airlines", 1.0, 1.0, 1_000, "Instant",
                            notes="Top transfer: United business class to Europe ~70k miles"),
            TransferPartner("hyatt", "World of Hyatt", "Hyatt Hotels", 1.0, 1.0, 1_000, "Instant",
                            notes="Best hotel transfer: Park Hyatt properties at up to 4¢/pt value"),
            TransferPartner("aeroplan", "Aeroplan", "Air Canada", 1.0, 1.0, 1_000, "Instant",
                            notes="Great for Lufthansa First and Singapore Suites via Aeroplan"),
            TransferPartner("flying_blue", "Flying Blue", "Air France / KLM", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("british_airways", "Executive Club", "British Airways", 1.0, 1.0, 1_000, "1-2 days"),
            TransferPartner("singapore", "KrisFlyer", "Singapore Airlines", 1.0, 1.0, 1_000, "1-3 days"),
            TransferPartner("emirates", "Skywards", "Emirates", 1.0, 1.0, 1_000, "1-3 days"),
            TransferPartner("southwest", "Rapid Rewards", "Southwest Airlines", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("jetblue", "TrueBlue", "JetBlue", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("ihg", "One Rewards", "IHG Hotels", 1.0, 1.0, 1_000, "1-3 days"),
            TransferPartner("marriott", "Bonvoy", "Marriott Hotels", 1.0, 1.0, 1_000, "1-5 days"),
            TransferPartner("turkish", "Miles&Smiles", "Turkish Airlines", 1.0, 1.0, 1_000, "Instant",
                            notes="NEW partner — same Turkish sweet spots as Capital One"),
            TransferPartner("cathay_asia_miles", "Asia Miles", "Cathay Pacific", 1.0, 1.0, 1_000, "1-3 days"),
        ],
        notes=(
            "Chase UR is the most flexible points currency. "
            "Best use: Hyatt transfers for hotels (4¢+/pt), United for biz, Aeroplan for intl. "
            "CSR gives 1.5¢/pt on Chase Travel portal — great for cash-equivalent redemptions."
        ),
    ),

    "chase_sapphire_preferred": CreditCardProgram(
        program_id="chase_sapphire_preferred",
        name="Chase Ultimate Rewards",
        issuer="Chase",
        currency_name="Points",
        base_cpp=1.25,
        portal_cpp=1.25,
        annual_fee=95,
        credits_value=50,  # $50 hotel credit
        card_variants=["Sapphire Preferred"],
        earn_categories=[
            EarnCategory("Travel", 2.0),
            EarnCategory("Dining", 3.0),
            EarnCategory("Online Groceries & Streaming", 3.0),
            EarnCategory("Other", 1.0),
        ],
        best_for=["Entry-level transferable points", "Low annual fee"],
        transfer_partners=[
            # Same partners as CSR — UR points are interchangeable
            TransferPartner("united", "MileagePlus", "United Airlines", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("hyatt", "World of Hyatt", "Hyatt Hotels", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("aeroplan", "Aeroplan", "Air Canada", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("flying_blue", "Flying Blue", "Air France / KLM", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("british_airways", "Executive Club", "British Airways", 1.0, 1.0, 1_000, "1-2 days"),
            TransferPartner("singapore", "KrisFlyer", "Singapore Airlines", 1.0, 1.0, 1_000, "1-3 days"),
            TransferPartner("southwest", "Rapid Rewards", "Southwest Airlines", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("turkish", "Miles&Smiles", "Turkish Airlines", 1.0, 1.0, 1_000, "Instant"),
        ],
        notes="Same transfer partners as CSR. Combine with CSR to pool points and redeem at 1.5¢.",
    ),

    # ── American Express Membership Rewards ───────────────────────────────────
    "amex_platinum": CreditCardProgram(
        program_id="amex_platinum",
        name="Amex Membership Rewards",
        issuer="American Express",
        currency_name="Points",
        base_cpp=1.0,
        portal_cpp=1.0,
        annual_fee=695,
        credits_value=595,  # $200 airline fee, $200 hotel, $155 Walmart+, $100 Saks, etc.
        card_variants=["Platinum Card", "Gold Card (4x dining/groceries)", "Green Card"],
        earn_categories=[
            EarnCategory("Flights booked directly with airlines or Amex Travel", 5.0),
            EarnCategory("Hotels booked through Amex Travel", 5.0),
            EarnCategory("All Other Purchases", 1.0),
        ],
        best_for=["Frequent international flyers", "Lounge access (Centurion, Priority Pass)", "ANA First Class"],
        transfer_partners=[
            TransferPartner("delta", "SkyMiles", "Delta Air Lines", 1.0, 1.0, 1_000, "Instant",
                            notes="Dynamic pricing — use for specific discount awards"),
            TransferPartner("flying_blue", "Flying Blue", "Air France / KLM", 1.0, 1.0, 1_000, "Instant",
                            notes="Great for monthly Promo Awards"),
            TransferPartner("british_airways", "Executive Club", "British Airways", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("singapore", "KrisFlyer", "Singapore Airlines", 1.0, 1.0, 1_000, "1-2 days",
                            notes="For Singapore Suites — transfer and book quickly"),
            TransferPartner("aeroplan", "Aeroplan", "Air Canada", 1.0, 1.0, 1_000, "Instant",
                            notes="Great for Lufthansa First via Aeroplan"),
            TransferPartner("ana", "Mileage Club", "ANA (All Nippon Airways)", 1.0, 1.0, 1_000, "2-3 days",
                            notes="SWEET SPOT: ANA round-the-world in First Class"),
            TransferPartner("avianca", "LifeMiles", "Avianca", 1.0, 1.0, 1_000, "1-3 days",
                            notes="No fuel surcharges; good for Star Alliance"),
            TransferPartner("cathay_asia_miles", "Asia Miles", "Cathay Pacific", 1.0, 0.8, 1_000, "1-3 days",
                            notes="Ratio downgraded to 1:0.8 effective 2026-03-01 (was 1:1)"),
            TransferPartner("emirates", "Skywards", "Emirates", 1.0, 0.8, 1_000, "1-3 days",
                            notes="1:0.8 ratio — prefer Capital One or Citi for Emirates transfers"),
            TransferPartner("etihad", "Guest", "Etihad Airways", 1.0, 1.0, 1_000, "1-3 days"),
            TransferPartner("finnair", "Plus", "Finnair", 1.0, 1.0, 1_000, "1-3 days"),
            TransferPartner("iberia", "Plus", "Iberia", 1.0, 1.0, 1_000, "1-3 days"),
            TransferPartner("qantas", "Frequent Flyer", "Qantas", 1.0, 1.0, 1_000, "1-3 days"),
            TransferPartner("turkish", "Miles&Smiles", "Turkish Airlines", 1.0, 1.0, 1_000, "1-3 days"),
            TransferPartner("virgin_atlantic", "Flying Club", "Virgin Atlantic", 1.0, 1.0, 1_000, "Instant",
                            notes="Great for Delta One and ANA First via Virgin Atlantic"),
            TransferPartner("hilton", "Honors", "Hilton Hotels", 1.0, 2.0, 1_000, "Instant",
                            notes="2:1 transfer to Hilton — decent for premium Hilton properties"),
        ],
        notes=(
            "Amex MR has the most airline transfer partners. "
            "Key sweet spots: ANA First Class via Virgin Atlantic (50k/way!), "
            "Singapore Suites via KrisFlyer, Lufthansa First via Aeroplan or Flying Blue Promo. "
            "Transfers to Delta are generally poor value due to dynamic pricing."
        ),
    ),

    "amex_gold": CreditCardProgram(
        program_id="amex_gold",
        name="Amex Membership Rewards",
        issuer="American Express",
        currency_name="Points",
        base_cpp=1.0,
        portal_cpp=1.0,
        annual_fee=250,
        credits_value=220,  # $120 dining + $100 Resy credits
        card_variants=["Gold Card"],
        earn_categories=[
            EarnCategory("Restaurants Worldwide", 4.0),
            EarnCategory("U.S. Supermarkets (up to $25k/yr)", 4.0),
            EarnCategory("Flights (direct or Amex Travel)", 3.0),
            EarnCategory("All Other", 1.0),
        ],
        best_for=["Heavy dining/grocery spenders who want MR points"],
        transfer_partners=[
            # Same as Platinum — MR points pool together
            TransferPartner("delta", "SkyMiles", "Delta Air Lines", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("flying_blue", "Flying Blue", "Air France / KLM", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("british_airways", "Executive Club", "British Airways", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("singapore", "KrisFlyer", "Singapore Airlines", 1.0, 1.0, 1_000, "1-2 days"),
            TransferPartner("aeroplan", "Aeroplan", "Air Canada", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("ana", "Mileage Club", "ANA", 1.0, 1.0, 1_000, "2-3 days"),
            TransferPartner("virgin_atlantic", "Flying Club", "Virgin Atlantic", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("turkish", "Miles&Smiles", "Turkish Airlines", 1.0, 1.0, 1_000, "1-3 days"),
            TransferPartner("aeromexico", "Club Premier", "Aeroméxico", 1.0, 1.6, 1_000, "1-3 days",
                            notes="1:1.6 bonus ratio — unusual but good if you fly Aeromexico/SkyTeam"),
        ],
        notes="Great for earning MR points if you spend heavily on dining and groceries.",
    ),

    # ── Citi ThankYou Points ──────────────────────────────────────────────────
    "citi_thankyou_premier": CreditCardProgram(
        program_id="citi_thankyou_premier",
        name="Citi ThankYou Points",
        issuer="Citi",
        currency_name="ThankYou Points",
        base_cpp=1.0,
        portal_cpp=1.0,
        annual_fee=95,
        card_variants=["Citi Strata Premier", "Citi Prestige (discontinued)"],
        earn_categories=[
            EarnCategory("Hotels, Flights, Air BNB, Transit", 3.0),
            EarnCategory("Restaurants & Grocery", 3.0),
            EarnCategory("Gas", 3.0),
            EarnCategory("All Other", 1.0),
        ],
        best_for=["Earning points on everyday spending", "Turkish transfer sweet spot"],
        transfer_partners=[
            TransferPartner("turkish", "Miles&Smiles", "Turkish Airlines", 1.0, 1.0, 1_000, "Instant",
                            notes="Same Turkish sweet spots — great for Star Alliance awards"),
            TransferPartner("flying_blue", "Flying Blue", "Air France / KLM", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("avianca", "LifeMiles", "Avianca", 1.0, 1.0, 1_000, "1-3 days"),
            TransferPartner("cathay_asia_miles", "Asia Miles", "Cathay Pacific", 1.0, 1.0, 1_000, "1-3 days"),
            TransferPartner("singapore", "KrisFlyer", "Singapore Airlines", 1.0, 1.0, 1_000, "1-3 days"),
            TransferPartner("jetblue", "TrueBlue", "JetBlue", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("thai", "Royal Orchid Plus", "Thai Airways", 1.0, 1.0, 1_000, "1-3 days"),
            TransferPartner("qantas", "Frequent Flyer", "Qantas", 1.0, 1.0, 1_000, "1-3 days"),
            TransferPartner("virgin_atlantic", "Flying Club", "Virgin Atlantic", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("emirates", "Skywards", "Emirates", 1.0, 0.8, 1_000, "1-3 days",
                            notes="5:4 ratio (1:0.8) — prefer Capital One for Emirates transfers"),
            TransferPartner("qatar_privilege_club", "Privilege Club", "Qatar Airways", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("eva_air", "Infinity MileageLands", "EVA Air", 1.0, 1.0, 1_000, "1-3 days"),
            TransferPartner("american", "AAdvantage", "American Airlines", 1.0, 1.0, 1_000, "Instant",
                            notes="New partner added 2025-07-27"),
        ],
        notes="Underrated program. Turkish transfer access is a major advantage for Star Alliance awards.",
    ),

    # ── Bilt Rewards ──────────────────────────────────────────────────────────
    "bilt_rewards": CreditCardProgram(
        program_id="bilt_rewards",
        name="Bilt Rewards",
        issuer="Bilt / Wells Fargo",
        currency_name="Points",
        base_cpp=1.0,
        portal_cpp=1.25,   # 1.25¢ booking via Bilt Travel
        annual_fee=0,
        credits_value=0,
        card_variants=["Bilt Mastercard (no annual fee)"],
        earn_categories=[
            EarnCategory("Rent", 1.0, "1x on rent — NO transaction fee (major benefit for renters)"),
            EarnCategory("Dining", 3.0, "3x at restaurants worldwide"),
            EarnCategory("Travel", 2.0, "2x on travel"),
            EarnCategory("All Other", 1.0, "Must make 5+ transactions/month to earn points"),
        ],
        best_for=["Renters who want to earn transferable points on rent", "No-annual-fee transferable currency"],
        transfer_partners=[
            TransferPartner("united", "MileagePlus", "United Airlines", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("alaska", "Mileage Plan", "Alaska Airlines", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("avianca", "LifeMiles", "Avianca", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("flying_blue", "Flying Blue", "Air France / KLM", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("virgin_atlantic", "Flying Club", "Virgin Atlantic", 1.0, 1.0, 1_000, "Instant",
                            notes="Excellent for Delta One and ANA First Class"),
            TransferPartner("emirates", "Skywards", "Emirates", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("british_airways", "Executive Club", "British Airways", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("cathay_asia_miles", "Asia Miles", "Cathay Pacific", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("turkish", "Miles&Smiles", "Turkish Airlines", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("aeroplan", "Aeroplan", "Air Canada", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("iberia", "Plus", "Iberia", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("tap_air", "Miles&Go", "TAP Air Portugal", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("southwest", "Rapid Rewards", "Southwest Airlines", 1.0, 1.0, 1_000, "Instant"),
            TransferPartner("jal", "JAL Mileage Bank", "Japan Airlines", 1.0, 1.0, 1_000, "Instant",
                            notes="Added 2025-05-13"),
            TransferPartner("qatar_privilege_club", "Privilege Club", "Qatar Airways", 1.0, 1.0, 1_000, "Instant",
                            notes="Added 2025-05-22"),
            TransferPartner("etihad", "Guest", "Etihad Airways", 1.0, 1.0, 1_000, "Instant",
                            notes="Added 2025-10-08"),
            TransferPartner("hyatt", "World of Hyatt", "Hyatt Hotels", 1.0, 1.0, 1_000, "Instant"),
        ],
        notes=(
            "Only card that earns transferable points on rent (no transaction fee). "
            "No annual fee. Must make 5 transactions/month to earn points on purchases. "
            "Best for: renters who want to build points on their biggest monthly expense."
        ),
    ),

    # ── Marriott Bonvoy ───────────────────────────────────────────────────────
    "marriott_bonvoy": CreditCardProgram(
        program_id="marriott_bonvoy",
        name="Marriott Bonvoy",
        issuer="Marriott / Chase / Amex",
        currency_name="Points",
        base_cpp=0.7,   # ~0.7¢/pt for hotel stays; transfers to airlines are poor
        portal_cpp=0.7,
        annual_fee=95,   # Bonvoy Boundless base card
        credits_value=85,  # Free night certificate worth ~$85+
        card_variants=["Bonvoy Boundless", "Bonvoy Bold (no fee)", "Bonvoy Brilliant (Amex, $650)"],
        earn_categories=[
            EarnCategory("Marriott Hotels", 6.0, "6x at Marriott properties"),
            EarnCategory("Travel & Dining", 3.0),
            EarnCategory("All Other", 2.0),
        ],
        best_for=["Marriott hotel stays", "Converting to airline miles (3:1.25 for most airlines)"],
        transfer_partners=[
            # Standard ratio: 3 Bonvoy points → 1.25 airline miles (bonus miles for every 60k)
            # Exceptions: AA/Delta/Avianca at 3:1, United at 3:1.5
            TransferPartner("united", "MileagePlus", "United Airlines", 3.0, 1.5, 3_000, "3-7 days",
                            notes="Best ratio: 3:1.5 (10k bonus miles per 60k). Increased 2025-05-12"),
            TransferPartner("aeroplan", "Aeroplan", "Air Canada", 3.0, 1.25, 3_000, "3-7 days"),
            TransferPartner("flying_blue", "Flying Blue", "Air France / KLM", 3.0, 1.25, 3_000, "3-7 days"),
            TransferPartner("ana", "Mileage Club", "ANA", 3.0, 1.25, 3_000, "3-7 days"),
            TransferPartner("british_airways", "Executive Club", "British Airways", 3.0, 1.25, 3_000, "3-7 days"),
            TransferPartner("singapore", "KrisFlyer", "Singapore Airlines", 3.0, 1.25, 3_000, "3-7 days"),
            TransferPartner("emirates", "Skywards", "Emirates", 3.0, 1.25, 3_000, "3-7 days"),
            TransferPartner("etihad", "Guest", "Etihad Airways", 3.0, 1.25, 3_000, "3-7 days"),
            TransferPartner("cathay_asia_miles", "Asia Miles", "Cathay Pacific", 3.0, 1.25, 3_000, "3-7 days"),
            TransferPartner("qantas", "Frequent Flyer", "Qantas", 3.0, 1.25, 3_000, "3-7 days"),
            TransferPartner("jal", "JAL Mileage Bank", "Japan Airlines", 3.0, 1.25, 3_000, "3-7 days"),
            TransferPartner("turkish", "Miles&Smiles", "Turkish Airlines", 3.0, 1.25, 3_000, "3-7 days"),
            TransferPartner("american", "AAdvantage", "American Airlines", 3.0, 1.0, 3_000, "3-7 days",
                            notes="3:1 ratio (reduced from 3:1.25 in 2022)"),
            TransferPartner("delta", "SkyMiles", "Delta Air Lines", 3.0, 1.0, 3_000, "3-7 days",
                            notes="3:1 ratio (reduced from 3:1.25 in 2022)"),
            TransferPartner("alaska", "Mileage Plan", "Alaska Airlines", 3.0, 1.25, 3_000, "3-7 days"),
            TransferPartner("avianca", "LifeMiles", "Avianca", 3.0, 1.0, 3_000, "3-7 days",
                            notes="3:1 ratio (reduced from 3:1.25 in 2022)"),
            TransferPartner("southwest", "Rapid Rewards", "Southwest Airlines", 3.0, 1.25, 3_000, "3-7 days"),
        ],
        notes=(
            "Marriott Bonvoy points are worth ~0.7¢ each. Transfers to airlines generally poor value "
            "vs earning airline miles directly. Best airline transfer: United at 3:1.5 (effective). "
            "The 5th night free on award stays is where Bonvoy really shines for hotel value."
        ),
    ),
}


# ─── Convenience functions ────────────────────────────────────────────────────

def get_card_program(program_id: str) -> Optional[CreditCardProgram]:
    return CREDIT_CARD_PROGRAMS.get(program_id.lower())


def get_all_card_programs() -> list[CreditCardProgram]:
    return list(CREDIT_CARD_PROGRAMS.values())


def find_cards_that_transfer_to(airline_program_id: str) -> list[tuple[CreditCardProgram, TransferPartner]]:
    """Find all credit card programs that can transfer to a given airline."""
    results = []
    for card in CREDIT_CARD_PROGRAMS.values():
        partner = card.get_partner(airline_program_id)
        if partner:
            results.append((card, partner))
    return results
