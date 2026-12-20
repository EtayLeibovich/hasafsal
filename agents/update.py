"""Agent 1 - the data updater.

Runs on a schedule (Windows Task Scheduler, see agents/install_schedule.ps1).
Each run:
  1. Asks 365Scores for the latest Ligat Ha'Al results - usually ONE request.
     It pages further back only while it keeps finding games we don't have.
  2. Downloads any finished game that isn't cached yet (3 s between requests).
  3. If something new arrived: rebuilds the tables and site/data.js.
  4. Writes one line to data/logs/update.log.

Nothing new -> nothing is rebuilt, so running it every hour costs one request.

Usage (from the project root):
    python agents/update.py           # normal run
    python agents/update.py --force   # rebuild the site even with no new games
"""

import argparse
import datetime as dt
import os
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)                      # all project paths are relative to the root
sys.path.insert(0, str(ROOT))

from scores_api import BASE_PARAMS, DATA_DIR, fetch_game, game_path, get_json  # noqa: E402

LIGAT_HAAL = 42
ENDED = 4
MAX_PAGES = 6                       # safety net: never walk back more than this
LOG = DATA_DIR / "logs" / "update.log"
LOCK = DATA_DIR / "logs" / "update.lock"


def log(msg: str) -> None:
    line = f"{dt.datetime.now():%Y-%m-%d %H:%M} | {msg}"
    print(line)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def new_finished_games() -> list[dict]:
    """Finished league games that are not in the cache yet, newest pages first."""
    page = get_json("/web/games/results/", {**BASE_PARAMS, "competitions": LIGAT_HAAL})
    found = []
    for _ in range(MAX_PAGES):
        games = [g for g in page.get("games", []) if g.get("statusGroup") == ENDED]
        missing = [g for g in games if not game_path(g["id"]).exists()]
        found.extend(missing)
        prev = (page.get("paging") or {}).get("previousPage")
        # a page where we already have every game means everything older is cached too
        if not missing or not prev:
            break
        page = get_json(prev)
    return sorted(found, key=lambda g: g["startTime"])


def rebuild() -> None:
    import build_site_data
    import build_tables

    build_tables.main()
    build_site_data.main()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    LOCK.parent.mkdir(parents=True, exist_ok=True)
    if LOCK.exists() and (dt.datetime.now().timestamp() - LOCK.stat().st_mtime) < 3600:
        log("another update is running - skipped")
        return
    LOCK.touch()
    try:
        new = new_finished_games()
        for g in new:
            fetch_game(g["id"])
            home, away = g["homeCompetitor"], g["awayCompetitor"]
            log(f"new game {g['id']} s{g.get('seasonNum')} r{g.get('roundNum')}: "
                f"{home['name']} {int(home.get('score', 0))}-{int(away.get('score', 0))} {away['name']}")

        from build_tables import SEASONS
        unknown = {g.get("seasonNum") for g in new} - set(SEASONS)
        if unknown:
            log(f"WARNING: season(s) {sorted(unknown)} are not in build_tables.SEASONS - "
                "add them there, or these games will not appear on the site")

        if new or args.force:
            rebuild()
            log(f"site rebuilt ({len(new)} new games)")
        else:
            log("no new games")
    except Exception as e:  # noqa: BLE001 - a scheduled job must log, not vanish
        log(f"ERROR: {e!r}")
        LOG.open("a", encoding="utf-8").write(traceback.format_exc())
        sys.exit(1)
    finally:
        LOCK.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
