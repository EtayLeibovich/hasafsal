"""Stage 1c: fill older seasons through head-to-head history.

The results endpoint only reaches ~1 year back, and older game IDs are not
contiguous. But /web/games/h2h/?gameId=X returns previous meetings of X's two
teams, including older seasons and playoffs. So:

1. for every pair of teams we already have a league game for, ask h2h once
   (responses cached in data/h2h/),
2. keep the Ligat Ha'Al games from the seasons we want,
3. download those games (cached as usual).

Limitation: a team that played only in the older season (e.g. relegated since)
appears only through pairs with teams we already know.

Usage:  python collect_h2h.py
"""

import glob
from pathlib import Path

from build_tables import LIGAT_HAAL, SEASONS
from scores_api import BASE_PARAMS, DATA_DIR, GAMES_DIR, fetch_game, game_path, get_json, load_json, save_json

H2H_DIR = DATA_DIR / "h2h"
ENDED = 4


def known_league_games() -> list[dict]:
    games = []
    for path in glob.glob(str(GAMES_DIR / "*.json")):
        g = load_json(Path(path)).get("game") or {}
        if g.get("competitionId") == LIGAT_HAAL and g.get("seasonNum") in SEASONS:
            games.append(g)
    return games


def h2h(game_id: int) -> dict:
    path = H2H_DIR / f"{game_id}.json"
    if path.exists():
        return load_json(path)
    data = get_json("/web/games/h2h/", {**BASE_PARAMS, "gameId": game_id})
    save_json(data, path)
    return data


def main() -> None:
    pairs: dict[frozenset, int] = {}
    for g in known_league_games():
        pairs.setdefault(frozenset((g["homeCompetitor"]["id"], g["awayCompetitor"]["id"])), g["id"])
    print(f"{len(pairs)} team pairs to look up")

    wanted: set[int] = set()
    for n, game_id in enumerate(pairs.values(), 1):
        for x in (h2h(game_id).get("game") or {}).get("h2hGames", []):
            if (x.get("competitionId") == LIGAT_HAAL and x.get("seasonNum") in SEASONS
                    and x.get("statusGroup", ENDED) == ENDED):
                wanted.add(x["id"])
        if n % 10 == 0:
            print(f"  h2h {n}/{len(pairs)}: {len(wanted)} league games referenced")

    todo = sorted(i for i in wanted if not game_path(i).exists())
    print(f"{len(wanted)} league games referenced, {len(todo)} new to download (~{len(todo) * 3 // 60 + 1} min)")
    for n, gid in enumerate(todo, 1):
        g = fetch_game(gid).get("game") or {}
        print(f"  [{n}/{len(todo)}] s{g.get('seasonNum')} st{g.get('stageNum')} r{g.get('roundNum')}: "
              f"{g.get('homeCompetitor', {}).get('name')} - {g.get('awayCompetitor', {}).get('name')}")
    print("Done.")


if __name__ == "__main__":
    main()
