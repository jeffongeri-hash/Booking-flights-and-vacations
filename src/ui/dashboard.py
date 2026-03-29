"""HTML artifact generator — builds a self-contained dashboard of points data.

Outputs: data/dashboard.html
Open in any browser. Regenerated daily by the updater.
"""
from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

from ..points.programs import PROGRAMS
from ..points.credit_cards import CREDIT_CARD_PROGRAMS

_OUT = Path(__file__).parents[2] / "data" / "dashboard.html"


# ── HTML helpers ──────────────────────────────────────────────────────────────

def _cpp_color(cpp: float) -> str:
    if cpp >= 10:  return "#00c853"
    if cpp >= 6:   return "#64dd17"
    if cpp >= 3:   return "#ffab00"
    if cpp >= 1.5: return "#ff6d00"
    return "#d50000"


def _cpp_badge(cpp: float) -> str:
    color = _cpp_color(cpp)
    label = (
        "EXCEPTIONAL" if cpp >= 10 else
        "Excellent"   if cpp >= 6  else
        "Good"        if cpp >= 3  else
        "Fair"        if cpp >= 1.5 else "Poor"
    )
    return f'<span class="badge" style="background:{color}">{cpp:.2f}¢ {label}</span>'


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ── Section builders ──────────────────────────────────────────────────────────

def _valuation_table(valuations: dict[str, float]) -> str:
    if not valuations:
        return "<p class='muted'>No live valuations — showing baseline data.</p>"
    rows = sorted(valuations.items(), key=lambda x: -x[1])
    html = ['<table>', '<tr><th>Program</th><th>CPP (TPG)</th><th>Value</th></tr>']
    for name, cpp in rows:
        html.append(f'<tr><td>{_esc(name)}</td><td>{cpp:.2f}¢</td><td>{_cpp_badge(cpp)}</td></tr>')
    html.append('</table>')
    return "\n".join(html)


def _offers_section(offers: list[dict]) -> str:
    if not offers:
        return "<p class='muted'>No active transfer bonuses found. Check <a href='https://thepointsguy.com/news/current-best-credit-card-transfer-bonuses/' target='_blank'>TPG directly</a>.</p>"
    html = ['<ul class="offers">']
    for o in offers:
        html.append(f'<li>🎯 {_esc(o["text"])}</li>')
    html.append('</ul>')
    return "\n".join(html)


def _partners_section(tpg_partners: dict[str, list[dict]]) -> str:
    """Show live TPG partner data if available, fall back to code-sourced data."""
    cards = {
        "chase":       ("Chase Ultimate Rewards", "chase_sapphire_reserve"),
        "amex":        ("Amex Membership Rewards", "amex_platinum"),
        "capital_one": ("Capital One Miles", "capital_one_venture_x"),
        "citi":        ("Citi ThankYou Points", "citi_thankyou_premier"),
        "bilt":        ("Bilt Rewards", "bilt_rewards"),
        "marriott":    ("Marriott Bonvoy", "marriott_bonvoy"),
    }
    sections = []
    for key, (display_name, prog_id) in cards.items():
        live = tpg_partners.get(key, [])
        sections.append(f'<h3>💳 {_esc(display_name)}</h3>')

        if live:
            # Use live TPG data
            rows = ['<table>', '<tr><th>Partner</th><th>Ratio</th><th>Transfer Time</th></tr>']
            for p in live:
                ratio_color = "#d50000" if p["ratio_out"] < 0.95 else "#1b5e20"
                rows.append(
                    f'<tr>'
                    f'<td>{_esc(p["partner"])}</td>'
                    f'<td style="color:{ratio_color};font-weight:bold">{_esc(p["ratio"])}</td>'
                    f'<td>{_esc(p["transfer_time"])}</td>'
                    f'</tr>'
                )
            rows.append('</table>')
            sections.append("\n".join(rows))
        else:
            # Fall back to code-sourced data
            card = CREDIT_CARD_PROGRAMS.get(prog_id)
            if card and card.transfer_partners:
                rows = ['<table>', '<tr><th>Partner</th><th>Ratio</th><th>Transfer Time</th><th>Notes</th></tr>']
                for p in card.transfer_partners:
                    ratio_str = p.transfer_ratio_label
                    ratio_color = "#d50000" if p.ratio_out < 0.95 else "#1b5e20"
                    rows.append(
                        f'<tr>'
                        f'<td>{_esc(p.program_name)} ({_esc(p.airline_or_hotel)})</td>'
                        f'<td style="color:{ratio_color};font-weight:bold">{_esc(ratio_str)}</td>'
                        f'<td>{_esc(p.transfer_time)}</td>'
                        f'<td class="muted">{_esc(p.notes[:80]) if p.notes else ""}</td>'
                        f'</tr>'
                    )
                rows.append('</table>')
                sections.append("\n".join(rows))
            else:
                sections.append("<p class='muted'>No data available.</p>")

    return "\n".join(sections)


def _sweet_spots_section() -> str:
    rows = ['<table>', '<tr><th>Program</th><th>Sweet Spot</th><th>Cabin</th><th>Miles</th><th>Cash Value</th><th>CPP</th></tr>']
    all_spots = []
    for prog in PROGRAMS.values():
        for sp in prog.sweet_spots:
            all_spots.append((prog, sp))
    all_spots.sort(key=lambda x: -x[1].cpp)

    for prog, sp in all_spots:
        rows.append(
            f'<tr>'
            f'<td><strong>{_esc(prog.name)}</strong></td>'
            f'<td>{_esc(sp.title)}</td>'
            f'<td>{_esc(sp.example_cabin)}</td>'
            f'<td>{sp.example_miles:,}</td>'
            f'<td>${sp.typical_cash_value_usd:,}</td>'
            f'<td>{_cpp_badge(sp.cpp)}</td>'
            f'</tr>'
        )
    rows.append('</table>')
    return "\n".join(rows)


def _google_flights_section() -> str:
    return """
<p>
  Flight searches use the <strong>fli</strong> library — a reverse-engineered interface
  to Google Flights' internal API. No API key required. It mirrors exactly what
  you see at <a href="https://www.google.com/travel/flights" target="_blank">google.com/travel/flights</a>.
</p>
<ul>
  <li>✅ Real-time prices from Google Flights data</li>
  <li>✅ 30-day cheapest date scan (<code>find_cheapest_flights</code>)</li>
  <li>✅ One-way &amp; round-trip detection</li>
  <li>✅ Layover details per leg</li>
  <li>✅ Cabin class filtering (Economy → First)</li>
  <li>✅ Nonstop / max-stops filter</li>
  <li>🔗 Source: <a href="https://github.com/punitarani/fli" target="_blank">github.com/punitarani/fli</a></li>
</ul>
"""


# ── Main builder ──────────────────────────────────────────────────────────────

_CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
       background: #0f1117; color: #e8eaf6; line-height: 1.5; }
.container { max-width: 1200px; margin: 0 auto; padding: 24px; }
header { background: linear-gradient(135deg, #1a237e, #311b92);
         padding: 32px; border-radius: 12px; margin-bottom: 32px; }
header h1 { font-size: 2rem; font-weight: 700; color: #fff; }
header p  { color: #c5cae9; margin-top: 8px; }
.updated  { font-size: 0.8rem; color: #7986cb; margin-top: 4px; }
section   { background: #1a1d2e; border-radius: 10px; padding: 24px;
            margin-bottom: 24px; border: 1px solid #2a2d3e; }
section h2 { font-size: 1.3rem; color: #7986cb; margin-bottom: 16px;
             padding-bottom: 8px; border-bottom: 1px solid #2a2d3e; }
section h3 { font-size: 1rem; color: #9fa8da; margin: 20px 0 10px; }
table  { width: 100%; border-collapse: collapse; font-size: 0.875rem; }
th     { background: #12152b; color: #7986cb; text-align: left;
         padding: 10px 12px; font-weight: 600; }
td     { padding: 9px 12px; border-bottom: 1px solid #1e2235; vertical-align: top; }
tr:hover td { background: #1e2340; }
.badge { padding: 3px 8px; border-radius: 12px; font-size: 0.75rem;
         font-weight: 700; color: #fff; white-space: nowrap; }
.offers li { padding: 8px 0; border-bottom: 1px solid #2a2d3e; font-size: 0.9rem; }
.muted  { color: #546e7a; font-size: 0.85rem; }
a { color: #7986cb; }
a:hover { color: #9fa8da; }
.tabs { display: flex; gap: 8px; margin-bottom: 24px; flex-wrap: wrap; }
.tab  { padding: 8px 18px; border-radius: 20px; cursor: pointer;
        background: #1a1d2e; border: 1px solid #2a2d3e; color: #9fa8da;
        font-size: 0.875rem; transition: all 0.2s; }
.tab.active, .tab:hover { background: #1a237e; border-color: #3949ab; color: #fff; }
.tab-content { display: none; }
.tab-content.active { display: block; }
"""

_JS = """
function showTab(id) {
  document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
  document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
  document.getElementById('tab-' + id).classList.add('active');
  document.getElementById('content-' + id).classList.add('active');
  document.querySelectorAll('.tab').forEach(t => {
    if (t.dataset.tab === id) t.classList.add('active');
  });
}
document.addEventListener('DOMContentLoaded', () => showTab('valuations'));
"""


def generate_dashboard(tpg_data: dict | None = None) -> Path:
    """Generate the HTML artifact. Returns the output path."""
    if tpg_data is None:
        from .tpg_scraper import load_cache
        tpg_data = load_cache() or {}

    valuations = tpg_data.get("valuations", {})
    offers     = tpg_data.get("active_offers", [])
    partners   = tpg_data.get("transfer_partners", {})
    fetched    = tpg_data.get("fetched_date", "unknown")
    data_source = "live TPG data" if valuations else "baseline data (TPG unavailable)"

    tabs = [
        ("valuations",    "💰 CPP Valuations"),
        ("offers",        "🎯 Active Offers"),
        ("partners",      "🔄 Transfer Partners"),
        ("sweetspots",    "⭐ Sweet Spots"),
        ("googleflights", "✈️ Google Flights"),
    ]

    tab_buttons = "\n".join(
        f'<button class="tab" data-tab="{tid}" onclick="showTab(\'{tid}\')">{label}</button>'
        for tid, label in tabs
    )

    tab_contents = {
        "valuations":    _valuation_table(valuations),
        "offers":        _offers_section(offers),
        "partners":      _partners_section(partners),
        "sweetspots":    _sweet_spots_section(),
        "googleflights": _google_flights_section(),
    }

    contents_html = "\n".join(
        f'<div class="tab-content" id="content-{tid}">{html}</div>'
        for tid, html in tab_contents.items()
    )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>✈️ Flight & Points Dashboard</title>
<style>{_CSS}</style>
</head>
<body>
<div class="container">
  <header>
    <h1>✈️ Flight & Points Dashboard</h1>
    <p>Real-time transfer ratios, CPP valuations, active offers, and sweet spots.</p>
    <p class="updated">
      Data source: {_esc(data_source)} &nbsp;|&nbsp;
      Last updated: {_esc(fetched)} &nbsp;|&nbsp;
      Generated: {date.today().isoformat()} &nbsp;|&nbsp;
      Google Flights via <a href="https://github.com/punitarani/fli" target="_blank">fli</a> (no API key)
    </p>
  </header>

  <div class="tabs">{tab_buttons}</div>
  {contents_html}
</div>
<script>{_JS}</script>
</body>
</html>"""

    _OUT.parent.mkdir(parents=True, exist_ok=True)
    _OUT.write_text(html)
    return _OUT
