# Flight Booking Agent ✈️

An AI-powered flight booking agent that combines real-time Google Flights data with comprehensive points maximization expertise. Like Skyscanner, but smarter — it also tells you when to use miles instead of cash and exactly how to book that business class seat for 45,000 points.

## Features

### ✈️ Flight Search
- **30-day cheapest fare finder** — scan an entire month to find the best travel days
- **Specific date search** — search any origin/destination/date combination
- **Layover details** — see every stop, layover airport, and connection time
- **One-way & round-trip** — both modes supported
- **Cabin class** — Economy, Premium Economy, Business, First
- **Google Flights data** — via [fli](https://github.com/punitarani/fli) (no scraping, direct API)

### 💳 Points Maximization
- **Capital One Miles** (Venture / Venture X) — 15+ transfer partners
  - Best use: Turkish Miles&Smiles for Star Alliance business/first class
  - 45,000 C1 miles → Business Class to Europe (~$3,500 value)
  - 67,500 C1 miles → First Class to Asia via ANA (~$10,000 value)
- **Chase Ultimate Rewards** (Sapphire Reserve/Preferred)
  - Best uses: World of Hyatt (4¢+/pt), United Business Class
  - Transfer 1:1 to 14 airline and hotel partners
- **Amex Membership Rewards** (Platinum / Gold)
  - 15+ airline partners
  - Sweet spot: 55,000 Amex → Virgin Atlantic → ANA First Class (NYC-Tokyo)
- **Citi ThankYou Points** — Turkish transfer access

### 🎯 Smart Recommendations
- Cents-per-point (CPP) calculation for every option
- Sweet spot alerts (Turkish, Aeroplan, Alaska, Flying Blue Promo)
- Fuel surcharge warnings (British Airways, some Lufthansa)
- Cash vs. points comparison
- Step-by-step booking instructions

## Installation

```bash
# Clone the repo
git clone https://github.com/jeffongeri-hash/booking-flights-and-vacations.git
cd booking-flights-and-vacations

# Install dependencies
pip install -r requirements.txt

# Set up your API key
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY
```

## Usage

```bash
# Interactive chat mode (recommended)
python main.py

# Single query
python main.py --query "Find cheapest flights from JFK to LAX in April"

# Points strategy
python main.py --query "Best use of 100k Capital One miles for business class to Europe"

# Demo mode
python main.py --demo
```

## Example Conversations

```
You: Find the cheapest flights from Chicago to Miami for the next 30 days

Agent: [Displays price calendar — cheapest days highlighted]
       Cheapest: March 31 at $89 (Monday)
       💡 At $89 cash, or 7,500 Turkish miles via Capital One transfer...

You: I have 80,000 Chase Sapphire Reserve points. Best use for Tokyo?

Agent: [Displays redemption options ranked by CPP]
       Top Pick: United MileagePlus
         80k miles → Business Class (≈$4,000 value, 5¢/pt)
         Transfer: Chase → United instantly

You: Convert 50,000 Capital One miles to Turkish miles

Agent: 50,000 Capital One Miles → 50,000 Turkish Miles (1:1, Instant)
       Use these for: Business class to Europe (45k) with 5k leftover!
```

## Project Structure

```
├── main.py                    # CLI entry point
├── src/
│   ├── agent.py               # Claude Opus 4.6 AI agent with tool use
│   ├── flights/
│   │   ├── airports.py        # Airport database (200+ airports, search by city)
│   │   ├── search.py          # Flight search via fli/Google Flights
│   │   └── cheapest.py        # 30-day cheapest fare scanner
│   ├── points/
│   │   ├── programs.py        # Airline loyalty program data + award charts
│   │   ├── credit_cards.py    # Credit card programs + transfer partners
│   │   ├── transfers.py       # Transfer calculation and path finding
│   │   └── optimizer.py       # Points optimization engine (CPP ranking)
│   └── ui/
│       └── display.py         # Rich terminal UI (tables, panels, colors)
├── requirements.txt
└── .env.example
```

## Key Sweet Spots the Agent Knows

| Transfer Path | Miles | Cabin | Cash Value | CPP |
|---|---|---|---|---|
| Capital One → Turkish → Star Alliance | 45,000 | Business to Europe | ~$3,500 | 7.8¢ |
| Capital One → Turkish → ANA First | 67,500 | First to Asia | ~$10,000 | 14.8¢ |
| Amex → Virgin Atlantic → ANA First | 55,000 | First NYC-Tokyo | ~$12,000 | 21.8¢ |
| Chase → Hyatt → Park Hyatt | 15,000 | Hotel night | ~$600 | 4.0¢ |
| Alaska Mileage Plan → Cathay Pacific First | 70,000 | First to Asia | ~$10,000 | 14.3¢ |
| Aeroplan → Lufthansa First | 105,000 | First US-Europe | ~$10,000 | 9.5¢ |

## Tech Stack

- **AI**: Claude Opus 4.6 with adaptive thinking and tool use
- **Flight Data**: [fli](https://github.com/punitarani/fli) — Google Flights API (no scraping)
- **UI**: [Rich](https://github.com/Textualize/rich) — beautiful terminal tables and panels
- **Language**: Python 3.10+
