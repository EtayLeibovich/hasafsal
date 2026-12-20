"""Stage 1: collect every finished league game of the current season and N seasons back.

1. Walk the results pages backwards until we pass the oldest wanted season.
2. Download each game's full JSON (cached; already-downloaded games are skipped).

Usage:  python collect_season.py                 # current season only
        python collect_season.py --seasons-back 2  # also older seasons, where reachable
Re-run after every round: only new games are downloaded.

Limits found the hard way:
- the results endpoint only reaches back about one year; older games need
  collect_by_ids.py.
- season numbers are not consecutive (83 = 2023/24, 87 = 2024/25, 88 = 2025/26),
  so "--seasons-back" here only means "season numbers >= current - N".
"""

import argparse

from scores_api import BASE_PARAMS, DATA_DIR, fetch_game, game_path, get_json, save_json

LIGAT_HAAL = 42
ENDED = 4  # statusGroup for finished games


def list_games(competition_id: int, seasons_back: int) -> list[dict]:
    page = get_json("/web/games/results/", {**BASE_PARAMS, "competitions": competition_id})
    current = max(g["seasonNum"] for g in page["games"])
    oldest = current - seasons_back
    print(f"Competition {competition_id}, seasons {oldest}..{current}")

    found: dict[int, dict] = {}
    while True:
        games = page.get("games", [])
        for g in games:
            if oldest <= g.get("seasonNum", -1) <= current and g.get("statusGroup") == ENDED:
                found[g["id"]] = {
                    "id": g["id"],
                    "season": g["seasonNum"],
                    "stage": g.get("stageNum"),
                    "round": g.get("roundNum"),
                    "start": g["startTime"],
                    "home": g["homeCompetitor"]["name"],
                    "away": g["awayCompetitor"]["name"],
                }
        seasons = sorted({g.get("seasonNum") for g in games})
        print(f"  page: {len(games)} games, seasons {seasons}, total so far {len(found)}")

        prev = (page.get("paging") or {}).get("previousPage")
        passed_oldest = any(g.get("seasonNum", oldest) < oldest for g in games)
        if not games or passed_oldest or not prev:
            break
        page = get_json(prev)

    return sorted(found.values(), key=lambda g: g["start"])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--competition", type=int, default=LIGAT_HAAL)
    parser.add_argument("--seasons-back", type=int, default=0)
    args = parser.parse_args()

    games = list_games(args.competition, args.seasons_back)
    save_json(games, DATA_DIR / f"games_index_{args.competition}.json")

    todo = [g for g in games if not game_path(g["id"]).exists()]
    print(f"{len(games)} finished games, {len(todo)} to download "
          f"(~{len(todo) * 3 // 60 + 1} min)")
    for i, g in enumerate(todo, 1):
        fetch_game(g["id"])
        print(f"  [{i}/{len(todo)}] s{g['season']} r{g['round']}: {g['home']} - {g['away']}")
    print("Done.")


if __name__ == "__main__":
    main()
