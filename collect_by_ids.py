"""Stage 1b: collect older seasons by walking a contiguous range of game IDs.

Why: the results endpoint only reaches back about a year. But 365Scores creates a
league season's regular-season fixtures as one contiguous block of game IDs, so
once we know one ID from a season (e.g. via /web/games/h2h/), we can walk the block.

Every ID goes through the same throttled, cached client. IDs that turn out to be
other competitions are cached too (so we never ask again) and later ignored by
build_tables.py, which keeps only Ligat Ha'Al games.

Usage:  python collect_by_ids.py 4151965 4152175
"""

import sys

import requests

from scores_api import fetch_game, game_path

LIGAT_HAAL = 42


def main() -> None:
    start, end = int(sys.argv[1]), int(sys.argv[2])
    ids = list(range(start, end + 1))
    todo = sum(1 for i in ids if not game_path(i).exists())
    print(f"IDs {start}..{end}: {len(ids)} total, {todo} not cached (~{todo * 3 // 60 + 1} min)")
    league = other = missing = 0
    for n, gid in enumerate(ids, 1):
        try:
            g = fetch_game(gid).get("game")
            if g is None:  # e.g. a tennis match: a different response shape
                other += 1
                continue
        except requests.HTTPError as e:
            missing += 1
            print(f"  [{n}/{len(ids)}] {gid}: HTTP {e.response.status_code}")
            continue
        if g.get("competitionId") == LIGAT_HAAL:
            league += 1
            print(f"  [{n}/{len(ids)}] {gid}: s{g.get('seasonNum')} st{g.get('stageNum')} "
                  f"r{g.get('roundNum')} {g['homeCompetitor']['name']} - {g['awayCompetitor']['name']}")
        else:
            other += 1
            print(f"  [{n}/{len(ids)}] {gid}: other competition ({g.get('competitionDisplayName')})")
    print(f"Done. league={league} other={other} missing={missing}")


if __name__ == "__main__":
    main()
