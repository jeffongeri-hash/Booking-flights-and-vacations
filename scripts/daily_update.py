#!/usr/bin/env python3
"""Daily update entry point — scrapes TPG and regenerates the dashboard artifact.

Usage:
    python scripts/daily_update.py           # skip if cache is fresh
    python scripts/daily_update.py --force   # always re-scrape
"""
import sys
import logging
from pathlib import Path

# Allow running from project root without installing
sys.path.insert(0, str(Path(__file__).parents[1]))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s: %(message)s",
)

from src.data.updater import run

if __name__ == "__main__":
    force = "--force" in sys.argv
    success = run(force=force)
    sys.exit(0 if success else 1)
