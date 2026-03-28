"""Flight Booking Agent — Entry Point.

Usage:
    python main.py                   # Interactive chat mode
    python main.py --query "..."     # Single query mode
    python main.py --demo            # Run a demo showing key features

Setup:
    1. Copy .env.example to .env and add your ANTHROPIC_API_KEY
    2. pip install -r requirements.txt
    3. python main.py
"""
import argparse
import os
import sys

# Load .env if python-dotenv is available
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from rich.console import Console
from rich.panel import Panel

console = Console()


def check_api_key() -> bool:
    key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not key or key == "your_anthropic_api_key_here":
        console.print(Panel(
            "[red bold]ANTHROPIC_API_KEY not set.[/red bold]\n\n"
            "1. Copy [cyan].env.example[/cyan] to [cyan].env[/cyan]\n"
            "2. Add your API key: [yellow]ANTHROPIC_API_KEY=sk-ant-...[/yellow]\n"
            "3. Or export it: [yellow]export ANTHROPIC_API_KEY=sk-ant-...[/yellow]",
            title="⚠️  Setup Required",
            border_style="red",
        ))
        return False
    return True


def run_interactive() -> None:
    """Run the agent in interactive chat mode."""
    from src.agent import FlightBookingAgent
    from src.ui.display import display_welcome

    if not check_api_key():
        sys.exit(1)

    display_welcome()
    agent = FlightBookingAgent()

    while True:
        try:
            user_input = console.input("[bold cyan]You:[/bold cyan] ").strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]Goodbye! Safe travels! ✈️[/dim]")
            break

        if not user_input:
            continue

        if user_input.lower() in ("exit", "quit", "bye", "q"):
            console.print("[dim]Goodbye! Safe travels! ✈️[/dim]")
            break

        if user_input.lower() in ("reset", "clear", "new"):
            agent.reset()
            console.print("[dim]Conversation reset. Starting fresh.[/dim]\n")
            continue

        console.print("\n[bold green]Agent:[/bold green] ", end="")
        try:
            agent.chat(user_input)
        except KeyboardInterrupt:
            console.print("\n[dim](interrupted)[/dim]")
        except Exception as e:
            console.print(f"\n[red]Error: {e}[/red]")

        console.print()  # Blank line between turns


def run_single_query(query: str) -> None:
    """Run a single query and exit."""
    from src.agent import FlightBookingAgent

    if not check_api_key():
        sys.exit(1)

    agent = FlightBookingAgent()
    console.print(f"\n[bold green]Agent:[/bold green] ", end="")
    agent.chat(query)
    console.print()


def run_demo() -> None:
    """Run a demonstration of the agent's capabilities."""
    from src.agent import FlightBookingAgent
    from src.ui.display import display_welcome

    if not check_api_key():
        sys.exit(1)

    display_welcome()

    demo_queries = [
        "What airports serve Los Angeles?",
        "Find the cheapest flights from JFK to LAX over the next 30 days",
        "I have 100,000 Capital One Venture X miles. What's the best way to use them for a business class flight to Europe?",
        "How do I transfer 50,000 Chase Sapphire Reserve points to United miles?",
        "What's the Turkish Miles and Smiles sweet spot for Star Alliance business class?",
    ]

    agent = FlightBookingAgent()

    console.print(Panel(
        "[bold]Running demo queries...[/bold]\n"
        "This shows the agent's flight search and points optimization capabilities.",
        title="🎬 Demo Mode",
        border_style="magenta",
    ))

    for i, query in enumerate(demo_queries, 1):
        console.print(f"\n[bold magenta]Demo {i}/{len(demo_queries)}:[/bold magenta] {query}")
        console.print("[bold green]Agent:[/bold green] ", end="")
        try:
            agent.chat(query)
        except Exception as e:
            console.print(f"[red]Error: {e}[/red]")
        console.print()

        if i < len(demo_queries):
            try:
                input("[dim]Press Enter for next query...[/dim]")
            except (EOFError, KeyboardInterrupt):
                break


def main() -> None:
    parser = argparse.ArgumentParser(
        description="AI-powered flight booking agent with points maximization",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py
  python main.py --query "Find cheap flights from JFK to LAX in April"
  python main.py --query "Best way to use 80k Capital One miles for business class to Tokyo"
  python main.py --demo
        """,
    )
    parser.add_argument(
        "--query", "-q",
        type=str,
        help="Run a single query and exit",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run a demonstration of key features",
    )
    args = parser.parse_args()

    if args.demo:
        run_demo()
    elif args.query:
        run_single_query(args.query)
    else:
        run_interactive()


if __name__ == "__main__":
    main()
