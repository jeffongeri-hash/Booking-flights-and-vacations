"""Rich terminal UI for the flight booking agent.

Provides beautiful tables, panels, and formatted output for:
  - Flight search results (price, duration, layovers, airline)
  - 30-day cheapest flight calendars
  - Points optimization recommendations
  - Transfer calculation results
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich import box

if TYPE_CHECKING:
    from ..flights.search import FlightOption
    from ..flights.cheapest import CheapestResult, DayPrice
    from ..points.optimizer import PointsRedemption, CashVsPointsComparison
    from ..points.transfers import TransferCalculation

console = Console()


# ─── Color/style helpers ──────────────────────────────────────────────────────

def _price_style(price: float) -> str:
    if price < 150:
        return "bold green"
    if price < 400:
        return "green"
    if price < 800:
        return "yellow"
    return "red"


def _cpp_style(cpp: float) -> str:
    if cpp >= 8:
        return "bold magenta"
    if cpp >= 5:
        return "bold green"
    if cpp >= 3:
        return "green"
    if cpp >= 1.5:
        return "yellow"
    return "red"


def _stops_style(stops: int) -> str:
    if stops == 0:
        return "bold green"
    if stops == 1:
        return "yellow"
    return "red"


# ─── Flight display ───────────────────────────────────────────────────────────

def display_flights(
    flights: list["FlightOption"],
    origin: str,
    destination: str,
    date: str,
    cabin: str = "Economy",
    title: str | None = None,
) -> None:
    """Display flight search results in a rich table."""
    if not flights:
        console.print(Panel(
            "[yellow]No flights found for the selected criteria.[/yellow]\n"
            "Try adjusting dates, cabin class, or allowing more stops.",
            title="✈️ Flight Search Results",
            border_style="yellow",
        ))
        return

    display_title = title or f"✈️  {origin} → {destination}  |  {date}  |  {cabin.title()}"

    table = Table(
        title=display_title,
        box=box.ROUNDED,
        show_header=True,
        header_style="bold cyan",
        border_style="blue",
        expand=True,
    )

    table.add_column("#", style="dim", width=3)
    table.add_column("Price", style="bold", width=10)
    table.add_column("Airline", width=18)
    table.add_column("Departs", width=8)
    table.add_column("Arrives", width=8)
    table.add_column("Duration", width=10)
    table.add_column("Stops", width=22)

    for i, flight in enumerate(flights, 1):
        price_text = Text(f"${flight.price:,.0f}", style=_price_style(flight.price))
        stops_text = Text(flight.stop_label, style=_stops_style(flight.stops))

        dep_time = _format_time(flight.departure_time)
        arr_time = _format_time(flight.arrival_time)

        table.add_row(
            str(i),
            price_text,
            flight.main_airline[:17],
            dep_time,
            arr_time,
            flight.duration_label,
            stops_text,
        )

        # Show layover details if any
        if flight.layover_airports:
            for j, (leg, layover) in enumerate(zip(flight.legs[:-1], flight.layover_airports)):
                layover_duration = _calc_layover(leg.arrival_time, flight.legs[j+1].departure_time)
                table.add_row(
                    "", "", "",
                    Text(f"  └ Layover: {layover}", style="dim"),
                    Text(layover_duration, style="dim"),
                    "", "",
                )

    console.print(table)

    # Show return flight if round-trip
    if flights and flights[0].return_flight:
        console.print()
        rt = flights[0].return_flight
        console.print(Panel(
            f"Return flight: {rt.departure_airport} → {rt.arrival_airport}  |  "
            f"{_format_time(rt.departure_time)} → {_format_time(rt.arrival_time)}  |  "
            f"{rt.duration_label}  |  {rt.stop_label}",
            title="↩️  Return Flight",
            border_style="dim blue",
        ))


def display_cheapest_calendar(result: "CheapestResult", top_n: int = 10) -> None:
    """Display a calendar of cheapest fares over a date range."""
    if not result.day_prices:
        console.print(Panel(
            "[yellow]No price data found for the date range.[/yellow]",
            title="📅 Price Calendar",
            border_style="yellow",
        ))
        return

    dest_label = result.destination if result.destination else "Any Destination"
    title = (
        f"📅  Cheapest Fares: {result.origin} → {dest_label}  |  "
        f"{result.search_start} to {result.search_end}  |  {result.cabin.title()}"
    )

    table = Table(
        title=title,
        box=box.ROUNDED,
        header_style="bold cyan",
        border_style="blue",
    )
    table.add_column("Rank", style="dim", width=5)
    table.add_column("Date", width=12)
    table.add_column("Day", width=10)
    table.add_column("Price", width=10)
    table.add_column("Trip Type", width=12)
    table.add_column("Return Date", width=12)

    from datetime import date as date_cls
    cheapest = result.day_prices[0].price

    for i, dp in enumerate(result.top_n_cheapest(top_n), 1):
        try:
            d = date_cls.fromisoformat(dp.travel_date)
            day_name = d.strftime("%a")
        except ValueError:
            day_name = ""

        # Highlight the cheapest
        rank_style = "bold green" if i == 1 else ("green" if i <= 3 else "")
        price_style = _price_style(dp.price)

        # Show savings vs most expensive
        savings_pct = round((1 - dp.price / cheapest) * 100) if i > 1 else 0
        price_display = dp.price_label
        if i == 1:
            price_display = f"{dp.price_label} ⭐ CHEAPEST"

        table.add_row(
            Text(str(i), style=rank_style),
            dp.travel_date,
            day_name,
            Text(price_display, style=price_style),
            dp.trip_type.replace("_", " ").title(),
            dp.return_date or "—",
        )

    console.print(table)

    if result.average_price:
        avg = result.average_price
        cheapest_price = result.cheapest.price if result.cheapest else 0
        savings = avg - cheapest_price
        console.print(
            f"  [dim]Average: ${avg:,.0f} · "
            f"Potential savings vs. average: [green bold]${savings:,.0f}[/green bold][/dim]"
        )


# ─── Points display ───────────────────────────────────────────────────────────

def display_points_redemptions(
    options: list["PointsRedemption"],
    origin: str,
    destination: str,
    cabin: str,
    top_n: int = 8,
) -> None:
    """Display points redemption options ranked by cents-per-point."""
    if not options:
        console.print(Panel(
            "[yellow]No redemption options found for this route.[/yellow]",
            title="💳 Points Optimization",
            border_style="yellow",
        ))
        return

    title = f"💳  Points Optimization: {origin} → {destination}  |  {cabin.title()}"

    table = Table(
        title=title,
        box=box.ROUNDED,
        header_style="bold cyan",
        border_style="blue",
        expand=True,
    )

    table.add_column("#", style="dim", width=3)
    table.add_column("Program", width=20)
    table.add_column("Alliance", width=14)
    table.add_column("Miles Req.", width=12, justify="right")
    table.add_column("Cash Value", width=12, justify="right")
    table.add_column("CPP", width=8, justify="right")
    table.add_column("Rating", width=12)
    table.add_column("Transfer Cards", width=20)

    for opt in options[:top_n]:
        cpp_text = Text(f"{opt.cpp:.1f}¢", style=_cpp_style(opt.cpp))
        value_text = Text(opt.value_label, style=_cpp_style(opt.cpp))
        sweet_marker = " ⭐" if opt.sweet_spot else ""
        fuel_marker = " ⚠️ YQ" if opt.fuel_surcharges else ""
        prog_name = f"{opt.program_name}{sweet_marker}{fuel_marker}"

        cards = ", ".join(
            _short_card_name(c) for c in opt.transfer_from[:2]
        )
        if len(opt.transfer_from) > 2:
            cards += f" +{len(opt.transfer_from) - 2}"

        table.add_row(
            str(opt.rank),
            prog_name[:19],
            opt.alliance[:13],
            f"{opt.miles_required:,}",
            f"≈${opt.cash_equivalent_usd:,}",
            cpp_text,
            value_text,
            cards,
        )

    console.print(table)
    console.print("  [dim]⭐ = Known sweet spot  ·  ⚠️ YQ = Fuel surcharges may apply[/dim]")

    # Show top recommendation detail
    if options:
        top = options[0]
        _show_redemption_detail(top)


def _show_redemption_detail(opt: "PointsRedemption") -> None:
    """Show detailed booking instructions for the top redemption."""
    lines = []
    lines.append(f"[bold cyan]🏆 Top Pick: {opt.program_name}[/bold cyan]")
    lines.append(f"[white]{opt.miles_required:,} miles → ≈${opt.cash_equivalent_usd:,} value "
                 f"({opt.cpp:.1f}¢/mile)[/white]")

    if opt.transfer_from:
        cards = " · ".join(_short_card_name(c) for c in opt.transfer_from[:3])
        lines.append(f"[dim]Transfer from: {cards}[/dim]")
        lines.append(f"[dim]Transfer time: {opt.transfer_time}[/dim]")

    if opt.how_to_book:
        lines.append(f"[green]How to book: {opt.how_to_book}[/green]")

    if opt.tips:
        lines.append(f"[yellow]💡 Tips: {opt.tips}[/yellow]")

    console.print()
    console.print(Panel("\n".join(lines), border_style="green", expand=False))


def display_transfer_calculation(calc: "TransferCalculation") -> None:
    """Display a transfer calculation result."""
    console.print(Panel(
        f"[bold]{calc.input_points:,}[/bold] {calc.source_program_name} points\n"
        f"  → Transfer to [bold cyan]{calc.destination_program_name}[/bold cyan] "
        f"at [bold]{calc.transfer_ratio}[/bold] ratio\n"
        f"  → You receive [bold green]{calc.output_miles:,}[/bold green] miles\n"
        f"  Transfer time: [yellow]{calc.transfer_time}[/yellow]\n"
        f"  Minimum transfer: {calc.min_transfer:,} points\n"
        + (f"\n  [dim]{calc.notes}[/dim]" if calc.notes else "")
        + (f"\n  [green]Bonus: {calc.bonus_info}[/green]" if calc.bonus_info else ""),
        title="💱 Transfer Calculation",
        border_style="cyan",
        expand=False,
    ))


def display_cash_vs_points(comp: "CashVsPointsComparison") -> None:
    """Display a cash vs. points comparison."""
    cpp_style = _cpp_style(comp.cpp)
    console.print(Panel(
        f"Cash price: [bold]${comp.cash_price_usd:,.0f}[/bold]\n"
        f"Award cost: [bold]{comp.award_miles:,} {comp.program_name} miles[/bold]\n"
        f"Value: [bold {cpp_style}]{comp.cpp:.2f}¢ per mile[/bold {cpp_style}]\n\n"
        f"{comp.recommendation}",
        title="💰 Cash vs. Points",
        border_style=cpp_style if comp.is_good_value else "red",
        expand=False,
    ))


def display_welcome() -> None:
    """Display the welcome banner."""
    console.print(Panel(
        "[bold cyan]✈️  Flight Booking Agent[/bold cyan]\n\n"
        "[white]I can help you:[/white]\n"
        "  • Find the [green]cheapest flights[/green] over a 30-day window\n"
        "  • Search specific routes with [yellow]layover details[/yellow]\n"
        "  • Maximize your [magenta]points & miles[/magenta] (Capital One, Chase, Amex)\n"
        "  • Convert miles to [bold]business/first class[/bold] at amazing value\n"
        "  • Find the best [cyan]sweet spots[/cyan] (Turkish Miles&Smiles, Aeroplan, etc.)\n\n"
        "[dim]Type your request in plain English. Examples:\n"
        '  "Find cheapest flights from JFK for the next 30 days"\n'
        '  "I have 100k Capital One miles, best use for Europe business class?"\n'
        '  "Search JFK to LAX on April 15, economy, nonstop only"\n'
        '  "Convert 50k Chase points to United miles"\n'
        '  "What\'s the best way to fly to Tokyo first class from my Chase Sapphire?"[/dim]',
        title="🌍 Welcome",
        border_style="cyan",
    ))
    console.print("[dim]Type 'exit' or 'quit' to stop.[/dim]\n")


# ─── Internal helpers ─────────────────────────────────────────────────────────

def _format_time(iso_time: str) -> str:
    """Format an ISO datetime string to HH:MM."""
    if not iso_time:
        return "—"
    try:
        from datetime import datetime
        dt = datetime.fromisoformat(iso_time)
        return dt.strftime("%H:%M")
    except (ValueError, TypeError):
        # If it's already short, return as-is
        return iso_time[:5] if len(iso_time) >= 5 else iso_time


def _calc_layover(arrival_iso: str, next_departure_iso: str) -> str:
    """Calculate layover duration between two flights."""
    try:
        from datetime import datetime
        arr = datetime.fromisoformat(arrival_iso)
        dep = datetime.fromisoformat(next_departure_iso)
        diff = dep - arr
        total_minutes = int(diff.total_seconds() / 60)
        h, m = divmod(total_minutes, 60)
        return f"{h}h {m:02d}m layover"
    except Exception:
        return "layover"


def _short_card_name(program_id: str) -> str:
    """Short label for a credit card program."""
    mapping = {
        "capital_one_venture_x": "C1 Venture X",
        "capital_one_venture": "C1 Venture",
        "chase_sapphire_reserve": "Chase CSR",
        "chase_sapphire_preferred": "Chase CSP",
        "amex_platinum": "Amex Plat",
        "amex_gold": "Amex Gold",
        "citi_thankyou_premier": "Citi Premier",
    }
    return mapping.get(program_id, program_id.replace("_", " ").title()[:14])
