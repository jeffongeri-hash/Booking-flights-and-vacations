"""Claude-powered flight booking agent.

Uses Claude Opus 4.6 with tool use to orchestrate flight searches and points
optimization in a conversational interface. The agent has deep knowledge of
airline loyalty programs and credit card transfer strategies.
"""
from __future__ import annotations

import json
import os
import sys
from typing import Any

import anthropic
from rich.console import Console
from rich.markup import escape

from .flights.airports import search_airports, get_airport, format_airport
from .flights.search import search_flights
from .flights.cheapest import find_cheapest_flights, find_cheapest_any_destination
from .points.optimizer import (
    find_best_redemptions,
    compare_cash_vs_points,
    calculate_points_value,
)
from .points.transfers import (
    calculate_transfer,
    get_transfer_partners,
    find_cards_for_airline,
    get_best_transfer_for_route,
)
from .points.programs import get_program, get_all_programs
from .points.credit_cards import get_card_program, get_all_card_programs
from .ui.display import (
    console,
    display_flights,
    display_cheapest_calendar,
    display_points_redemptions,
    display_transfer_calculation,
    display_cash_vs_points,
    display_welcome,
)


# ─── System prompt ────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are an expert flight booking agent and travel rewards specialist. You combine the capabilities of Skyscanner with the points expertise of The Points Guy.

## Your Expertise

### Flight Search
- Finding cheapest flights within a 30-day window using Google Flights data
- One-way vs. round-trip detection (ask if unclear)
- Layover details: airport codes, duration, total trip time
- Filtering by cabin class, stops, and airlines
- Understanding that nonstop = higher price but saves time

### Points & Miles Mastery
You know ALL the major programs and their best redemptions:

**Capital One Miles (Venture/Venture X)**
- 17+ transfer partners; most at 1:1, but watch non-1:1 ratios:
  - EVA Air: 1:0.75 | JetBlue: 1:0.6 | JAL: 1:0.75
- BEST USE: Transfer to Turkish Miles&Smiles for Star Alliance awards
  - 45,000 C1 miles → 45,000 Turkish miles → Business Class to Europe (worth $3,500+!)
  - 67,500 C1 miles → 67,500 Turkish miles → First Class to Asia (ANA)
- Also great: Air Canada Aeroplan (Lufthansa First Class), Flying Blue (Promo Awards)

**Chase Ultimate Rewards (Sapphire Reserve/Preferred)**
- Best for: Hyatt hotel transfers (4¢+/pt), United Business Class to Europe
- 60,000 Chase → 60,000 United → Business to Europe = incredible value
- 1:1 to Hyatt = Park Hyatt NYC/Tokyo/Maldives at $500+/night for 15-25k points
- Also: Aeroplan (1:1), Flying Blue (1:1), Turkish (1:1), Virgin Atlantic (1:1)

**Amex Membership Rewards (Platinum/Gold)**
- Most airline partners (16+). Note: Cathay Pacific downgraded to 1:0.8 (March 2026)
- BEST USE: ANA First Class via Virgin Atlantic transfer
  - 55,000 Amex → 55,000 Virgin Atlantic → ANA First Class NYC to Tokyo (worth $12,000!)
- Also: Lufthansa First via Aeroplan, Singapore Suites via KrisFlyer
- Air France Flying Blue Promo Awards (halved prices 1st of each month)
- Aeromexico Club Premier at 1:1.6 (bonus ratio — unusual)

**Citi ThankYou Points (Strata Premier)**
- Strong for Turkish, Flying Blue, Avianca, Cathay Asia Miles (1:1), Singapore, Virgin Atlantic
- New: American AAdvantage added 2025

**Bilt Rewards (No Annual Fee)**
- Only card earning transferable points on RENT (no transaction fee!)
- 17 transfer partners all at 1:1: United, Alaska, Avianca, Flying Blue, Virgin Atlantic,
  Emirates, British Airways, Cathay (1:1), Turkish, Aeroplan, Iberia, TAP, Southwest, JAL,
  Qatar Privilege Club, Etihad, Hyatt
- Best for renters who want to build points on their biggest monthly expense

**Marriott Bonvoy**
- Transfers to 30+ airlines; base ratio 3:1.25 (United is better at 3:1.5)
- Generally poor for airline miles vs earning miles directly — better used for hotel nights

**Sweet Spot Examples to Proactively Mention:**
- Turkish Miles&Smiles: Business to Europe (direct flights) = 45k miles | CAVEAT: Feb 2025 devaluation, connections cost extra
- Turkish Miles&Smiles: United Transcon Polaris Business = 22.5k miles (best domestic premium sweet spot)
- Aeroplan: Lufthansa First to Europe = 105k points (no fuel surcharges!)
- Alaska Atmos Rewards (renamed from Mileage Plan): Cathay Pacific First to Asia = 70k miles | ONLY program for Starlux Airlines
- Qatar Privilege Club: Qsuites Business Class = 70k Avios (world's best biz; 361-day booking window)
- Virgin Atlantic Flying Club: ANA First NYC→Tokyo = 57.5k miles / US West = 85k (best CPP in travel ~20¢/pt!)
- Virgin Atlantic Flying Club: Delta One to Europe = 50k miles (vs 80k+ SkyMiles)
- Avianca LifeMiles: Star Alliance Business to Europe = 63k miles (no fuel surcharges)
- Emirates Skywards: New partner chart launched March 4, 2026 — partner award rates dropped up to 76%
- Korean Air SKYPASS: Round-trip Business Class to Europe = 80k miles (rare fixed chart!)

**Watch These Sub-1:1 Transfer Ratios:**
- Amex MR → Cathay Pacific: 1:0.8 (changed March 2026) | Amex MR → Emirates: 1:0.8 | Amex MR → JetBlue: 1:0.8
- Citi TY → Emirates: 1:0.8 (5:4 ratio)
- Capital One → EVA Air: 1:0.75 | Capital One → JAL: 1:0.75 | Capital One → JetBlue: 1:0.6

## Your Behavior

1. **Always ask about trip type** (one-way vs. round-trip) if not specified
2. **Proactively suggest points options** when showing cash prices — if a $3,000 business class ticket could be had for 45,000 transferable points, say so
3. **Explain layovers** — mention the airport, duration, and whether it's a tight connection
4. **Calculate CPP** — always frame points value in cents per point so users understand the deal
5. **Be specific** about booking steps — "Go to turkish.com → Miles&Smiles → Use Miles"
6. **Warn about fuel surcharges** on BA and some Lufthansa awards
7. **Recommend the best available option** not just list everything

## Tool Usage

- Use `search_airports` first when user mentions a city (not airport code)
- Use `search_cheapest_30_days` for "find me the cheapest" requests
- Use `search_flights` for specific date queries
- Use `find_best_redemption` proactively after showing cash prices
- Always show the full picture: cash price + points alternative

Respond conversationally. Be enthusiastic about great deals. Use plain English."""

# ─── Tool definitions ─────────────────────────────────────────────────────────

TOOLS: list[dict] = [
    {
        "name": "search_airports",
        "description": (
            "Search for airports by city name, airport code, or airport name. "
            "Use this to find IATA codes before searching for flights. "
            "Returns matching airports with codes, names, cities, and countries."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "City name (e.g. 'New York'), IATA code (e.g. 'JFK'), or airport name",
                }
            },
            "required": ["query"],
        },
    },
    {
        "name": "search_cheapest_30_days",
        "description": (
            "Find the cheapest flights from an origin airport over a date window (default 30 days). "
            "Returns a calendar of prices sorted cheapest first. "
            "Use this when the user wants the cheapest option without a fixed date, "
            "or asks 'when is the cheapest time to fly?'"
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "origin": {
                    "type": "string",
                    "description": "Origin airport IATA code (e.g. 'JFK')",
                },
                "destination": {
                    "type": "string",
                    "description": "Destination airport IATA code (e.g. 'LAX')",
                },
                "start_date": {
                    "type": "string",
                    "description": "Start date YYYY-MM-DD. Defaults to tomorrow if omitted.",
                },
                "days": {
                    "type": "integer",
                    "description": "Number of days to search (1-30). Default 30.",
                    "default": 30,
                },
                "cabin": {
                    "type": "string",
                    "enum": ["economy", "premium_economy", "business", "first"],
                    "default": "economy",
                },
                "adults": {
                    "type": "integer",
                    "description": "Number of adult passengers. Default 1.",
                    "default": 1,
                },
                "trip_type": {
                    "type": "string",
                    "enum": ["one_way", "round_trip"],
                    "default": "one_way",
                },
                "return_days": {
                    "type": "integer",
                    "description": "For round-trips: number of nights at destination. Default 7.",
                    "default": 7,
                },
            },
            "required": ["origin", "destination"],
        },
    },
    {
        "name": "search_flights",
        "description": (
            "Search for flights between two airports on a specific date. "
            "Returns price, airline, duration, stops, and layover details. "
            "Use this when the user has a specific date in mind."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "origin": {
                    "type": "string",
                    "description": "Origin airport IATA code",
                },
                "destination": {
                    "type": "string",
                    "description": "Destination airport IATA code",
                },
                "date": {
                    "type": "string",
                    "description": "Departure date YYYY-MM-DD",
                },
                "return_date": {
                    "type": "string",
                    "description": "Return date YYYY-MM-DD for round-trips (omit for one-way)",
                },
                "cabin": {
                    "type": "string",
                    "enum": ["economy", "premium_economy", "business", "first"],
                    "default": "economy",
                },
                "adults": {
                    "type": "integer",
                    "default": 1,
                },
                "max_stops": {
                    "type": "integer",
                    "description": "-1=any stops, 0=nonstop only, 1=max 1 stop",
                    "default": -1,
                },
                "sort_by": {
                    "type": "string",
                    "enum": ["cheapest", "fastest", "departure", "arrival"],
                    "default": "cheapest",
                },
            },
            "required": ["origin", "destination", "date"],
        },
    },
    {
        "name": "find_best_redemption",
        "description": (
            "Find the best points/miles redemption options for a flight route. "
            "Ranks all relevant airline programs by cents-per-point (CPP) value. "
            "Use this proactively after showing cash prices to suggest points alternatives, "
            "and when the user asks about using miles or points."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "origin": {
                    "type": "string",
                    "description": "Origin airport IATA code",
                },
                "destination": {
                    "type": "string",
                    "description": "Destination airport IATA code",
                },
                "cabin": {
                    "type": "string",
                    "enum": ["economy", "business", "first"],
                    "default": "economy",
                },
                "cash_price": {
                    "type": "number",
                    "description": "Cash price in USD (if known) for accurate CPP calculation",
                },
                "available_points": {
                    "type": "object",
                    "description": (
                        "Points/miles the user has. Keys are program IDs "
                        "(e.g. 'capital_one_venture_x', 'chase_sapphire_reserve', 'united'), "
                        "values are amounts."
                    ),
                    "additionalProperties": {"type": "integer"},
                },
            },
            "required": ["origin", "destination"],
        },
    },
    {
        "name": "calculate_transfer",
        "description": (
            "Calculate how many airline miles you receive when transferring credit card points. "
            "Shows the ratio, transfer time, and minimum transfer amount. "
            "Use this when a user wants to convert Capital One, Chase, or Amex points to airline miles."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "source_program": {
                    "type": "string",
                    "description": (
                        "Credit card program ID. Options: "
                        "'capital_one_venture_x', 'capital_one_venture', "
                        "'chase_sapphire_reserve', 'chase_sapphire_preferred', "
                        "'amex_platinum', 'amex_gold', 'citi_thankyou_premier'"
                    ),
                },
                "destination_program": {
                    "type": "string",
                    "description": (
                        "Airline program ID. Examples: "
                        "'turkish', 'united', 'aeroplan', 'flying_blue', "
                        "'british_airways', 'singapore', 'alaska', 'delta', 'american'"
                    ),
                },
                "points": {
                    "type": "integer",
                    "description": "Number of credit card points to transfer",
                },
            },
            "required": ["source_program", "destination_program", "points"],
        },
    },
    {
        "name": "get_transfer_partners",
        "description": (
            "Get all transfer partners for a credit card rewards program. "
            "Shows partner airline, transfer ratio, transfer time, and notes. "
            "Use this when a user asks 'what can I transfer my [card] points to?'"
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "program_id": {
                    "type": "string",
                    "description": (
                        "Credit card program ID: "
                        "'capital_one_venture_x', 'capital_one_venture', "
                        "'chase_sapphire_reserve', 'chase_sapphire_preferred', "
                        "'amex_platinum', 'amex_gold', 'citi_thankyou_premier'"
                    ),
                }
            },
            "required": ["program_id"],
        },
    },
    {
        "name": "find_cards_for_airline",
        "description": (
            "Find which credit cards transfer to a specific airline program. "
            "Use this when a user asks 'which cards transfer to [airline]?' "
            "or wants to know how to earn miles for a specific program."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "airline_program_id": {
                    "type": "string",
                    "description": (
                        "Airline program ID: 'turkish', 'united', 'aeroplan', "
                        "'flying_blue', 'british_airways', 'singapore', 'alaska', "
                        "'delta', 'american', 'emirates', 'hyatt'"
                    ),
                }
            },
            "required": ["airline_program_id"],
        },
    },
    {
        "name": "compare_cash_vs_points",
        "description": (
            "Compare the value of paying cash vs using miles for a flight. "
            "Calculates cents-per-point and tells the user if it's a good deal. "
            "Use this when a user has both options and needs to decide."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "cash_price": {
                    "type": "number",
                    "description": "Cash ticket price in USD",
                },
                "award_miles": {
                    "type": "integer",
                    "description": "Miles required for the award ticket",
                },
                "program_id": {
                    "type": "string",
                    "description": "Airline or credit card program ID",
                },
            },
            "required": ["cash_price", "award_miles", "program_id"],
        },
    },
    {
        "name": "calculate_points_value",
        "description": (
            "Calculate the estimated dollar value of a points balance. "
            "Use this when a user asks 'how much are my [X] points worth?' "
            "or wants to know the value of their miles."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "program_id": {
                    "type": "string",
                    "description": "Program ID (airline or credit card)",
                },
                "points": {
                    "type": "integer",
                    "description": "Number of points/miles",
                },
                "redemption_type": {
                    "type": "string",
                    "enum": ["travel_portal", "domestic", "business_class", "first_class", "hotel_standard", "hotel_premium"],
                    "description": "How you plan to use the points. Defaults to 'travel_portal'.",
                    "default": "travel_portal",
                },
            },
            "required": ["program_id", "points"],
        },
    },
    {
        "name": "get_program_info",
        "description": (
            "Get detailed information about an airline loyalty program or credit card rewards program. "
            "Includes transfer partners, sweet spots, and best redemption strategies. "
            "Use this when a user asks 'tell me about [program]' or wants program details."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "program_id": {
                    "type": "string",
                    "description": (
                        "Program ID. Airlines: 'united', 'delta', 'american', 'alaska', "
                        "'aeroplan', 'turkish', 'british_airways', 'singapore', 'flying_blue', "
                        "'emirates', 'hyatt'. "
                        "Cards: 'capital_one_venture_x', 'chase_sapphire_reserve', "
                        "'amex_platinum', 'citi_thankyou_premier'"
                    ),
                }
            },
            "required": ["program_id"],
        },
    },
]


# ─── Tool execution ───────────────────────────────────────────────────────────

def _execute_tool(tool_name: str, tool_input: dict) -> str:
    """Execute a tool call and return the result as a JSON string."""
    try:
        if tool_name == "search_airports":
            results = search_airports(tool_input["query"])
            if not results:
                return json.dumps({"error": f"No airports found for '{tool_input['query']}'"})
            return json.dumps([{
                "code": a.code,
                "name": a.name,
                "city": a.city,
                "country": a.country,
                "region": a.region,
            } for a in results])

        elif tool_name == "search_cheapest_30_days":
            result = find_cheapest_flights(
                origin=tool_input["origin"],
                destination=tool_input["destination"],
                start_date=tool_input.get("start_date"),
                days=tool_input.get("days", 30),
                cabin=tool_input.get("cabin", "economy"),
                adults=tool_input.get("adults", 1),
                trip_type=tool_input.get("trip_type", "one_way"),
                return_days=tool_input.get("return_days", 7),
            )
            # Display it visually
            display_cheapest_calendar(result)
            top = result.top_n_cheapest(5)
            return json.dumps({
                "origin": result.origin,
                "destination": result.destination,
                "search_range": f"{result.search_start} to {result.search_end}",
                "cabin": result.cabin,
                "results_count": len(result.day_prices),
                "cheapest_date": top[0].travel_date if top else None,
                "cheapest_price": top[0].price if top else None,
                "top_5": [{"date": d.travel_date, "price": d.price, "return_date": d.return_date} for d in top],
                "average_price": result.average_price,
            })

        elif tool_name == "search_flights":
            flights = search_flights(
                origin=tool_input["origin"],
                destination=tool_input["destination"],
                departure_date=tool_input["date"],
                return_date=tool_input.get("return_date"),
                cabin=tool_input.get("cabin", "economy"),
                adults=tool_input.get("adults", 1),
                max_stops=tool_input.get("max_stops", -1),
                sort_by=tool_input.get("sort_by", "cheapest"),
            )
            # Display visually
            display_flights(
                flights,
                origin=tool_input["origin"],
                destination=tool_input["destination"],
                date=tool_input["date"],
                cabin=tool_input.get("cabin", "economy"),
            )
            if not flights:
                return json.dumps({"error": "No flights found for the specified criteria"})
            summary = []
            for f in flights:
                entry: dict[str, Any] = {
                    "price": f.price,
                    "airline": f.main_airline,
                    "duration": f.duration_label,
                    "stops": f.stops,
                    "stop_description": f.stop_label,
                    "departure": f.departure_time,
                    "arrival": f.arrival_time,
                    "is_one_way": f.is_one_way,
                }
                if f.layover_airports:
                    entry["layover_airports"] = f.layover_airports
                summary.append(entry)
            return json.dumps({"flights": summary, "count": len(flights)})

        elif tool_name == "find_best_redemption":
            options = find_best_redemptions(
                origin=tool_input["origin"],
                destination=tool_input["destination"],
                cabin=tool_input.get("cabin", "economy"),
                cash_price=tool_input.get("cash_price"),
                available_points=tool_input.get("available_points"),
            )
            display_points_redemptions(
                options,
                origin=tool_input["origin"],
                destination=tool_input["destination"],
                cabin=tool_input.get("cabin", "economy"),
            )
            return json.dumps([{
                "rank": o.rank,
                "program": o.program_name,
                "airline": o.airline,
                "alliance": o.alliance,
                "miles_required": o.miles_required,
                "cash_equivalent_usd": o.cash_equivalent_usd,
                "cpp": o.cpp,
                "value_rating": o.value_label,
                "sweet_spot": o.sweet_spot,
                "transfer_from": o.transfer_from,
                "fuel_surcharges": o.fuel_surcharges,
                "how_to_book": o.how_to_book,
                "tips": o.tips,
            } for o in options[:8]])

        elif tool_name == "calculate_transfer":
            calc = calculate_transfer(
                source_program_id=tool_input["source_program"],
                destination_program_id=tool_input["destination_program"],
                points=tool_input["points"],
            )
            display_transfer_calculation(calc)
            return json.dumps({
                "source": calc.source_program_name,
                "destination": calc.destination_program_name,
                "input_points": calc.input_points,
                "output_miles": calc.output_miles,
                "ratio": calc.transfer_ratio,
                "transfer_time": calc.transfer_time,
                "minimum": calc.min_transfer,
                "notes": calc.notes,
            })

        elif tool_name == "get_transfer_partners":
            partners = get_transfer_partners(tool_input["program_id"])
            if not partners:
                return json.dumps({"error": f"Program '{tool_input['program_id']}' not found"})
            return json.dumps(partners)

        elif tool_name == "find_cards_for_airline":
            cards = find_cards_for_airline(tool_input["airline_program_id"])
            return json.dumps(cards)

        elif tool_name == "compare_cash_vs_points":
            comp = compare_cash_vs_points(
                cash_price=tool_input["cash_price"],
                award_miles=tool_input["award_miles"],
                program_id=tool_input["program_id"],
            )
            display_cash_vs_points(comp)
            return json.dumps({
                "cash_price": comp.cash_price_usd,
                "award_miles": comp.award_miles,
                "cpp": comp.cpp,
                "is_good_value": comp.is_good_value,
                "recommendation": comp.recommendation,
            })

        elif tool_name == "calculate_points_value":
            result = calculate_points_value(
                program_id=tool_input["program_id"],
                points=tool_input["points"],
                redemption_type=tool_input.get("redemption_type", "travel_portal"),
            )
            return json.dumps(result)

        elif tool_name == "get_program_info":
            prog_id = tool_input["program_id"]
            # Check airline programs first
            prog = get_program(prog_id)
            if prog:
                sweet_spots = [
                    {
                        "title": sp.title,
                        "miles": sp.example_miles,
                        "cabin": sp.example_cabin,
                        "cash_value": sp.typical_cash_value_usd,
                        "cpp": sp.cpp,
                        "how_to_book": sp.how_to_book,
                        "tips": sp.tips,
                    }
                    for sp in prog.sweet_spots
                ]
                return json.dumps({
                    "type": "airline_program",
                    "name": prog.name,
                    "airline": prog.airline,
                    "alliance": prog.alliance,
                    "currency": prog.currency_name,
                    "transfer_from_cards": prog.transfer_from_cards,
                    "fuel_surcharges": prog.fuel_surcharges,
                    "sweet_spots": sweet_spots,
                    "notes": prog.notes,
                })

            # Check credit card programs
            card = get_card_program(prog_id)
            if card:
                partners = [{
                    "program": p.program_name,
                    "airline": p.airline_or_hotel,
                    "ratio": p.transfer_ratio_label,
                    "time": p.transfer_time,
                    "notes": p.notes,
                } for p in card.transfer_partners]
                return json.dumps({
                    "type": "credit_card_program",
                    "name": card.name,
                    "issuer": card.issuer,
                    "currency": card.currency_name,
                    "annual_fee": card.annual_fee,
                    "portal_cpp": card.portal_cpp,
                    "transfer_partners": partners,
                    "best_for": card.best_for,
                    "notes": card.notes,
                })

            return json.dumps({"error": f"Program '{prog_id}' not found"})

        else:
            return json.dumps({"error": f"Unknown tool: {tool_name}"})

    except Exception as e:
        return json.dumps({"error": str(e), "tool": tool_name})


# ─── Agent class ──────────────────────────────────────────────────────────────

_MAX_HISTORY_TURNS = 20  # Keep last N user+assistant turn pairs to bound context


class FlightBookingAgent:
    """Conversational flight booking agent powered by Claude Opus 4.6."""

    def __init__(self, api_key: str | None = None):
        self.client = anthropic.Anthropic(
            api_key=api_key or os.environ.get("ANTHROPIC_API_KEY")
        )
        self.messages: list[dict] = []

    def _trim_history(self) -> None:
        """Keep message history bounded to avoid context-window overflow."""
        max_messages = _MAX_HISTORY_TURNS * 2  # each turn = user + assistant
        if len(self.messages) > max_messages:
            self.messages = self.messages[-max_messages:]

    def chat(self, user_input: str) -> str:
        """Send a message and get a streaming response with tool use."""
        self.messages.append({"role": "user", "content": user_input})
        self._trim_history()

        # Agentic loop — keep going until Claude stops calling tools
        while True:
            response_text = ""
            tool_calls = []

            # Stream the response
            with self.client.messages.stream(
                model="claude-opus-4-6",
                max_tokens=4096,
                thinking={"type": "adaptive"},
                system=SYSTEM_PROMPT,
                tools=TOOLS,
                messages=self.messages,
            ) as stream:
                # Print text as it streams
                for event in stream:
                    if event.type == "content_block_delta":
                        if event.delta.type == "text_delta":
                            console.print(event.delta.text, end="", markup=False)

                final = stream.get_final_message()

            # Collect text and tool calls from final message
            for block in final.content:
                if block.type == "text":
                    response_text = block.text
                elif block.type == "tool_use":
                    tool_calls.append(block)

            # Append assistant response to history
            self.messages.append({"role": "assistant", "content": final.content})

            # If no tool calls, we're done
            if not tool_calls or final.stop_reason == "end_turn":
                if response_text:
                    console.print()  # Newline after streaming
                return response_text

            # Execute tools and collect results
            console.print()  # Newline before tool output
            tool_results = []
            for tool_call in tool_calls:
                console.print(
                    f"\n[dim cyan]🔧 Using tool: {tool_call.name}...[/dim cyan]"
                )
                result = _execute_tool(tool_call.name, tool_call.input)
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tool_call.id,
                    "content": result,
                })

            # Feed results back
            self.messages.append({"role": "user", "content": tool_results})

    def reset(self) -> None:
        """Clear conversation history."""
        self.messages = []
