#!/usr/bin/env python3
"""Background scheduler — runs the daily TPG update at 06:00 every day.

Start once and leave running:
    python scripts/scheduler.py

Or run with a custom hour:
    python scripts/scheduler.py --hour 8

Uses only the stdlib (threading + time) — no extra dependencies.
"""
import argparse
import logging
import sys
import threading
import time
from datetime import datetime, date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


def _run_update(force: bool = True) -> None:
    """Execute the daily update in a thread-safe way."""
    try:
        from src.data.updater import run
        logger.info("▶ Starting daily TPG update…")
        run(force=force)
        logger.info("✓ Daily update complete.")
    except Exception as e:
        logger.error("✗ Daily update failed: %s", e, exc_info=True)


def _seconds_until(hour: int) -> float:
    """Seconds until the next occurrence of HH:00:00."""
    now = datetime.now()
    target = now.replace(hour=hour, minute=0, second=0, microsecond=0)
    if target <= now:
        # Already past today's window — schedule for tomorrow
        from datetime import timedelta
        target += timedelta(days=1)
    return (target - now).total_seconds()


def main() -> None:
    parser = argparse.ArgumentParser(description="Daily TPG data scheduler")
    parser.add_argument("--hour", type=int, default=6,
                        help="Hour (0-23) to run the daily update (default: 6 = 6 AM)")
    parser.add_argument("--run-now", action="store_true",
                        help="Also run an update immediately on start")
    args = parser.parse_args()

    logger.info("Scheduler started. Daily update scheduled at %02d:00.", args.hour)
    logger.info("Press Ctrl+C to stop.")

    if args.run_now:
        t = threading.Thread(target=_run_update, daemon=True)
        t.start()

    last_run: date | None = None

    try:
        while True:
            wait = _seconds_until(args.hour)
            logger.info("Next update in %.0f minutes (at %02d:00).", wait / 60, args.hour)
            time.sleep(wait)

            today = date.today()
            if last_run == today:
                # Clock skew guard — don't run twice in the same day
                time.sleep(61)
                continue

            last_run = today
            t = threading.Thread(target=_run_update, daemon=True)
            t.start()
            t.join()            # wait for it to finish before sleeping again
            time.sleep(60)      # small buffer before recalculating next run
    except KeyboardInterrupt:
        logger.info("Scheduler stopped.")
        sys.exit(0)


if __name__ == "__main__":
    main()
