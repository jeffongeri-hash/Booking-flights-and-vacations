"""The Points Guy scraper — fetches current transfer ratios, offers, and CPP valuations.

Uses a browser-like requests session to access TPG. Caches results in data/tpg_cache.json
so the daily runner only re-fetches stale data. Falls back to embedded baseline values
when live fetching fails (TPG occasionally requires JS rendering).
"""
from __future__ import annotations

import json
import logging
import re
import time
from datetime import date, datetime
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

_CACHE_DIR  = Path(__file__).parents[2] / "data"
_CACHE_FILE = _CACHE_DIR / "tpg_cache.json"

# ── Browser headers ───────────────────────────────────────────────────────────

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept":                   "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language":          "en-US,en;q=0.9",
    "Accept-Encoding":          "gzip, deflate, br",
    "Connection":               "keep-alive",
    "Upgrade-Insecure-Requests":"1",
    "Sec-Fetch-Dest":           "document",
    "Sec-Fetch-Mode":           "navigate",
    "Sec-Fetch-Site":           "none",
    "Sec-Ch-Ua":                '"Chromium";v="124", "Google Chrome";v="124"',
    "Sec-Ch-Ua-Mobile":         "?0",
    "Sec-Ch-Ua-Platform":       '"macOS"',
    "Cache-Control":            "max-age=0",
}

# ── TPG page URLs ─────────────────────────────────────────────────────────────

_PAGES: dict[str, str] = {
    "valuations":  "https://thepointsguy.com/points-valuation/",
    "chase":       "https://thepointsguy.com/guide/chase-ultimate-rewards-transfer-partners/",
    "amex":        "https://thepointsguy.com/guide/amex-membership-rewards-transfer-partners/",
    "capital_one": "https://thepointsguy.com/guide/capital-one-transfer-partners/",
    "citi":        "https://thepointsguy.com/guide/citi-thankyou-points-transfer-partners/",
    "bilt":        "https://thepointsguy.com/guide/bilt-rewards-transfer-partners/",
    "marriott":    "https://thepointsguy.com/guide/marriott-bonvoy-transfer-partners/",
    "offers":      "https://thepointsguy.com/news/current-best-credit-card-transfer-bonuses/",
}

# ── Session ───────────────────────────────────────────────────────────────────

def _make_session():
    try:
        import requests
    except ImportError:
        raise ImportError("pip install requests beautifulsoup4 lxml")
    s = requests.Session()
    s.headers.update(_HEADERS)
    # Seed cookies from homepage
    try:
        s.get("https://thepointsguy.com/", timeout=12, allow_redirects=True)
        time.sleep(1.2)
    except Exception:
        pass
    return s


def _fetch(session, url: str) -> str | None:
    try:
        r = session.get(url, timeout=18, allow_redirects=True)
        if r.status_code == 200:
            return r.text
        logger.warning("TPG %d for %s", r.status_code, url)
    except Exception as e:
        logger.warning("TPG fetch error %s: %s", url, e)
    return None


# ── Parsers ───────────────────────────────────────────────────────────────────

def _parse_ratio(text: str) -> float:
    """'1:1' → 1.0  |  '1:0.8' → 0.8  |  '1,000:750' → 0.75"""
    t = text.replace(",", "").strip()
    m = re.search(r"([\d.]+)\s*[:/]\s*([\d.]+)", t)
    if m:
        try:
            l, r = float(m.group(1)), float(m.group(2))
            return round(r / l, 4) if l else 1.0
        except ValueError:
            pass
    return 1.0


def _parse_valuations(html: str) -> dict[str, float]:
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        return {}
    soup = BeautifulSoup(html, "lxml")
    vals: dict[str, float] = {}
    for table in soup.find_all("table"):
        for row in table.find_all("tr")[1:]:
            cells = row.find_all(["td", "th"])
            if len(cells) < 2:
                continue
            program = cells[0].get_text(strip=True)
            # CPP value is usually last cell, looks like "2.0¢" or "1.7 cents"
            cpp_raw = cells[-1].get_text(strip=True)
            m = re.search(r"([\d.]+)", cpp_raw)
            if m and program:
                try:
                    cpp = float(m.group(1))
                    if cpp > 10:   # probably in mills — skip
                        continue
                    if cpp < 0.15: # e.g. 0.020 dollars → 2.0 cents
                        cpp *= 100
                    vals[program] = cpp
                except ValueError:
                    pass
    return vals


def _parse_partners(html: str, program: str) -> list[dict]:
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        return []
    soup = BeautifulSoup(html, "lxml")
    partners: list[dict] = []
    for table in soup.find_all("table"):
        headers = [th.get_text(strip=True).lower() for th in table.find_all("th")]
        if not any(k in " ".join(headers) for k in ("partner", "airline", "program", "transfer", "ratio")):
            continue
        pcol = next((i for i, h in enumerate(headers) if any(k in h for k in ("partner","airline","program"))), 0)
        rcol = next((i for i, h in enumerate(headers) if "ratio" in h or "rate" in h), 1)
        tcol = next((i for i, h in enumerate(headers) if "time" in h or "speed" in h), 2)
        for row in table.find_all("tr")[1:]:
            cells = row.find_all(["td", "th"])
            if len(cells) < 2:
                continue
            name = cells[pcol].get_text(strip=True) if pcol < len(cells) else ""
            ratio_str = cells[rcol].get_text(strip=True) if rcol < len(cells) else "1:1"
            ttime = cells[tcol].get_text(strip=True) if tcol < len(cells) else "Varies"
            if name:
                partners.append({
                    "program":       program,
                    "partner":       name,
                    "ratio":         ratio_str,
                    "ratio_out":     _parse_ratio(ratio_str),
                    "transfer_time": ttime,
                })
    return partners


def _parse_offers(html: str) -> list[dict]:
    """Extract active transfer bonus offers (e.g. '30% bonus to BA through April 30')."""
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        return []
    soup = BeautifulSoup(html, "lxml")
    offers: list[dict] = []
    # Offers appear in article body — look for percentage patterns near program names
    body = soup.find("article") or soup.find("main") or soup
    for tag in body.find_all(["p", "li", "h2", "h3"]):
        text = tag.get_text(" ", strip=True)
        # Match patterns like "30% bonus", "transfer bonus", "limited time"
        if re.search(r"\d+%\s*bonus|transfer\s*bonus|limited.time", text, re.I):
            offers.append({"text": text[:300], "source": "tpg"})
    return offers


# ── Public API ────────────────────────────────────────────────────────────────

def scrape_tpg() -> dict:
    """Live-scrape TPG. Returns structured dict with valuations, partners, offers."""
    session = _make_session()
    result: dict[str, Any] = {
        "fetched_date": date.today().isoformat(),
        "valuations":         {},
        "transfer_partners":  {},
        "active_offers":      [],
        "errors":             [],
    }

    for key, url in _PAGES.items():
        time.sleep(1.5)
        html = _fetch(session, url)
        if not html:
            result["errors"].append(f"{key}: fetch failed")
            continue

        if key == "valuations":
            result["valuations"] = _parse_valuations(html)
            logger.info("TPG valuations: %d programs", len(result["valuations"]))
        elif key == "offers":
            result["active_offers"] = _parse_offers(html)
            logger.info("TPG offers: %d found", len(result["active_offers"]))
        else:
            partners = _parse_partners(html, key)
            result["transfer_partners"][key] = partners
            logger.info("TPG %s: %d partners", key, len(partners))

    return result


def load_cache() -> dict | None:
    if _CACHE_FILE.exists():
        try:
            return json.loads(_CACHE_FILE.read_text())
        except Exception:
            return None
    return None


def save_cache(data: dict) -> None:
    _CACHE_DIR.mkdir(parents=True, exist_ok=True)
    _CACHE_FILE.write_text(json.dumps(data, indent=2))
    logger.info("Saved TPG cache → %s", _CACHE_FILE)


def is_cache_stale() -> bool:
    """True if cache is missing or older than today."""
    cache = load_cache()
    if not cache:
        return True
    try:
        cached_date = datetime.fromisoformat(cache["fetched_date"]).date()
        return cached_date < date.today()
    except Exception:
        return True


def get_valuations() -> dict[str, float]:
    """Return CPP valuations — live if cache stale, otherwise cached."""
    cache = load_cache()
    if cache and cache.get("valuations"):
        return cache["valuations"]
    return _BASELINE_CPP


def get_active_offers() -> list[dict]:
    cache = load_cache()
    return (cache or {}).get("active_offers", [])


def get_partners(program: str) -> list[dict]:
    cache = load_cache()
    return (cache or {}).get("transfer_partners", {}).get(program, [])


# ── Baseline CPP (borski/Wings-of-the-Points, 2026-03-21) ────────────────────
# Used when live TPG fetch fails. Updated from multi-source average.

_BASELINE_CPP: dict[str, float] = {
    # Credit card currencies
    "Amex Membership Rewards":      1.95,
    "Bilt Rewards":                 1.95,
    "Chase Ultimate Rewards":       1.88,
    "Citi ThankYou Points":         1.75,
    "Capital One Miles":            1.73,
    # Airline miles
    "Alaska Atmos Rewards":         1.55,
    "American AAdvantage":          1.50,
    "Aeroplan":                     1.45,
    "ANA Mileage Club":             1.45,
    "Korean Air SKYPASS":           1.50,
    "Singapore KrisFlyer":          1.35,
    "Avianca LifeMiles":            1.35,
    "Qatar Privilege Club":         1.25,
    "British Airways Avios":        1.25,
    "United MileagePlus":           1.30,
    "Virgin Atlantic Flying Club":  1.20,
    "Air France/KLM Flying Blue":   1.25,
    "Turkish Miles&Smiles":         1.20,
    "Emirates Skywards":            1.15,
    "Delta SkyMiles":               1.13,
    "JAL Mileage Bank":             1.40,
    "JetBlue TrueBlue":             1.30,
    "Cathay Pacific Asia Miles":    1.40,
    # Hotel points
    "World of Hyatt":               1.55,
    "Marriott Bonvoy":              0.65,
    "Hilton Honors":                0.45,
    "IHG One Rewards":              0.50,
    "Wyndham Rewards":              0.90,
}
