"""Daily data updater — refreshes TPG data and regenerates the HTML artifact.

Run directly:  python -m src.data.updater
Or via cron:   python scripts/daily_update.py
"""
from __future__ import annotations

import logging
import sys
from datetime import date

logger = logging.getLogger(__name__)


def run(force: bool = False) -> bool:
    """Run the daily update. Returns True if data was refreshed.

    Args:
        force: Re-scrape even if cache is fresh.
    """
    from .tpg_scraper import is_cache_stale, scrape_tpg, save_cache, load_cache

    if not force and not is_cache_stale():
        logger.info("TPG cache is fresh (fetched today). Skipping scrape.")
        data = load_cache()
    else:
        logger.info("Scraping TPG for fresh transfer ratios and offers…")
        data = scrape_tpg()

        if data["errors"]:
            logger.warning("TPG scrape had %d errors: %s", len(data["errors"]), data["errors"])

        save_cache(data)
        logger.info(
            "TPG update complete: %d valuations, %d programs, %d active offers",
            len(data.get("valuations", {})),
            len(data.get("transfer_partners", {})),
            len(data.get("active_offers", [])),
        )

    # Always regenerate the HTML artifact
    try:
        from ..ui.dashboard import generate_dashboard
        path = generate_dashboard(data)
        logger.info("Dashboard artifact regenerated → %s", path)
    except Exception as e:
        logger.warning("Dashboard generation failed: %s", e)

    return True


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    force = "--force" in sys.argv
    success = run(force=force)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
