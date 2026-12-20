"""Stage 2: turn raw game JSONs into analysis tables (CSV).

Outputs (data/processed/):
  games.csv  one row per game: teams, score, coaches
  subs.csv   one row per substitution: minute, who in/out, score at the moment,
             what happened after, and the incoming player's own numbers
  goals.csv  one row per goal: scorer/assister and whether they came off the bench

How "success" of a substitution is measured (the project's definition):
  gd_at_sub   = team goals - opponent goals at the moment of the substitution
  gd_final    = the same at full time
  gd_change   = gd_final - gd_at_sub
  outcome     = "improved" if gd_change > 0   (e.g. 0:3 -> 1:3 counts as improved)
                "held"     if gd_change == 0
                "worsened" if gd_change < 0
  direct_impact = the incoming player scored or assisted after coming on
"""

import glob
from pathlib import Path

import pandas as pd

from scores_api import GAMES_DIR, load_json

OUT_DIR = Path("data/processed")

LIGAT_HAAL = 42
# 365Scores season numbers are NOT consecutive years (83 = 2023/24, 87 = 2024/25 ...)
SEASONS = {87: "2024/25", 88: "2025/26", 89: "2026/27"}

GOAL, RED_CARD, SUBSTITUTION = 1, 3, 1000
OWN_GOAL_SUBTYPE = 2
PLAYER_STATS = {  # 365Scores stat name -> our column name
    "Minutes": "minutes",
    "Expected Goals": "xg",
    "Expected Assists": "xa",
    "Total Shots": "shots",
    "Key Passes": "key_passes",
    "Touches": "touches",
}


def to_number(value):
    """Stats arrive as strings like "23'" or "0.45"; return a float or None."""
    try:
        return float(str(value).replace("'", "").split("/")[0])
    except ValueError:
        return None


def state(gd: int) -> str:
    return "leading" if gd > 0 else "trailing" if gd < 0 else "level"


def parse_game(game: dict):
    home, away = game["homeCompetitor"], game["awayCompetitor"]
    teams = {home["id"]: home, away["id"]: away}
    opponent = {home["id"]: away["id"], away["id"]: home["id"]}
    names = {m["id"]: m.get("name") for m in game.get("members", []) if "id" in m}

    # lineup details: position, starter/sub, rating and stats per player id
    lineup, coach = {}, {}
    for team in (home, away):
        for m in team.get("lineups", {}).get("members", []):
            if "id" not in m:
                continue
            if m.get("statusText") == "Management":
                coach[team["id"]] = names.get(m["id"])
                continue
            stats = {s["name"]: s.get("value") for s in m.get("stats", [])}
            lineup[m["id"]] = {
                "position": (m.get("position") or {}).get("name"),
                "rating": m.get("ranking"),
                **{col: to_number(stats.get(name)) for name, col in PLAYER_STATS.items()},
            }

    events = sorted(game.get("events", []), key=lambda e: e.get("order", 0))
    goals = [e for e in events if e["eventType"]["id"] == GOAL]
    reds = [e for e in events if e["eventType"]["id"] == RED_CARD]
    subs = [e for e in events if e["eventType"]["id"] == SUBSTITUTION]
    bench_in = {e["playerId"] for e in subs}  # everyone who came on as a substitute

    def goals_for(team_id, before_order=None):
        return sum(1 for g in goals if g["competitorId"] == team_id
                   and (before_order is None or g["order"] < before_order))

    game_row = {
        "game_id": game["id"], "season": game.get("seasonNum"),
        "stage": game.get("stageNum"), "round": game.get("roundNum"),
        "start": game.get("startTime"),
        "home_id": home["id"], "home": home["name"], "home_score": int(home.get("score", 0)),
        "away_id": away["id"], "away": away["name"], "away_score": int(away.get("score", 0)),
        "home_coach": coach.get(home["id"]), "away_coach": coach.get(away["id"]),
        "n_subs": len(subs), "n_goals": len(goals),
        "status": game.get("statusText"),
    }
    # Suspended / awarded games (e.g. a 3:0 decided off the pitch) have events that
    # don't add up to the final score. Keep the game row, but don't analyse it.
    game_row["valid"] = (game_row["status"] == "Ended"
                         and len(goals) == game_row["home_score"] + game_row["away_score"])
    if not game_row["valid"]:
        return game_row, [], []

    sub_rows = []
    sub_index = {home["id"]: 0, away["id"]: 0}
    for e in subs:
        team_id, opp_id = e["competitorId"], opponent[e["competitorId"]]
        sub_index[team_id] += 1
        p_in = e["playerId"]
        p_out = (e.get("extraPlayers") or [None])[0]
        gf_at, ga_at = goals_for(team_id, e["order"]), goals_for(opp_id, e["order"])
        gf_end, ga_end = goals_for(team_id), goals_for(opp_id)
        after = [g for g in goals if g["order"] > e["order"]]
        in_goals = sum(1 for g in after if g["playerId"] == p_in
                       and g["eventType"].get("subTypeId") != OWN_GOAL_SUBTYPE)
        in_assists = sum(1 for g in after if p_in in (g.get("extraPlayers") or []))
        gd_at, gd_end = gf_at - ga_at, gf_end - ga_end
        change = gd_end - gd_at
        info_in, info_out = lineup.get(p_in, {}), lineup.get(p_out, {})

        sub_rows.append({
            "game_id": game["id"], "season": game.get("seasonNum"), "round": game.get("roundNum"),
            "team_id": team_id, "team": teams[team_id]["name"],
            "opponent": teams[opp_id]["name"], "is_home": team_id == home["id"],
            "coach": coach.get(team_id),
            "sub_number": sub_index[team_id],
            "minute": int(e["gameTime"]), "added_time": e.get("addedTime", 0),
            "player_in_id": p_in, "player_in": names.get(p_in),
            "position_in": info_in.get("position"),
            "player_out_id": p_out, "player_out": names.get(p_out),
            "position_out": info_out.get("position"),
            "goals_for_at_sub": gf_at, "goals_against_at_sub": ga_at,
            "state_at_sub": state(gd_at),
            "team_reds_before": sum(1 for r in reds if r["competitorId"] == team_id and r["order"] < e["order"]),
            "opp_reds_before": sum(1 for r in reds if r["competitorId"] == opp_id and r["order"] < e["order"]),
            "goals_for_after": gf_end - gf_at, "goals_against_after": ga_end - ga_at,
            "gd_at_sub": gd_at, "gd_final": gd_end, "gd_change": change,
            "outcome": "improved" if change > 0 else "worsened" if change < 0 else "held",
            "state_final": state(gd_end),
            "in_goals": in_goals, "in_assists": in_assists,
            "direct_impact": in_goals + in_assists > 0,
            **{f"in_{k}": v for k, v in info_in.items() if k != "position"},
        })

    goal_rows = [{
        "game_id": game["id"], "season": game.get("seasonNum"),
        "team": teams[g["competitorId"]]["name"],
        "minute": int(g["gameTime"]), "type": g["eventType"].get("subTypeName"),
        "scorer": names.get(g["playerId"]),
        "scorer_from_bench": g["playerId"] in bench_in,
        "assister": names.get((g.get("extraPlayers") or [None])[0]),
        "assister_from_bench": bool(set(g.get("extraPlayers") or []) & bench_in),
    } for g in goals]

    return game_row, sub_rows, goal_rows


def main() -> None:
    games, subs, goals = [], [], []
    for path in sorted(glob.glob(str(GAMES_DIR / "*.json"))):
        raw = load_json(Path(path)).get("game") or {}
        if raw.get("competitionId") != LIGAT_HAAL or raw.get("seasonNum") not in SEASONS:
            continue  # cached cup games etc. from walking ID ranges
        g, s, gl = parse_game(raw)
        games.append(g); subs.extend(s); goals.extend(gl)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, rows in (("games", games), ("subs", subs), ("goals", goals)):
        df = pd.DataFrame(rows)
        df.to_csv(OUT_DIR / f"{name}.csv", index=False, encoding="utf-8-sig")
        print(f"{name}.csv: {len(df)} rows")

    gdf = pd.DataFrame(games)
    bad = gdf[~gdf.valid]
    print(f"Valid games: {len(gdf) - len(bad)}/{len(gdf)}")
    if len(bad):
        print("Excluded:")
        print(bad[["game_id", "status", "home", "home_score", "away_score", "away", "n_goals"]].to_string())


if __name__ == "__main__":
    main()
