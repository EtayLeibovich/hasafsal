"""Stage 3: export the substitution table to site/data.js for the dashboard.

The site is static (HTML + JS). It reads `window.SUBS_DATA` from data.js, so it
opens straight from the file system with no server. data.js is git-ignored:
it is derived from scraped data.
"""

import json
from pathlib import Path

import pandas as pd

from build_tables import SEASONS as SEASON_LABELS

PROCESSED = Path("data/processed")
OUT = Path("site/data.js")

COLUMNS = {  # site key -> subs.csv column
    "g": "game_id", "s": "season", "r": "round", "t": "team", "o": "opponent",
    "c": "coach", "n": "sub_number", "m": "minute", "pid": "player_in_id",
    "p": "player_in", "pos": "position_in", "out": "player_out",
    "st": "state_at_sub", "gfa": "goals_for_at_sub", "gaa": "goals_against_at_sub",
    "gf": "goals_for_after", "ga": "goals_against_after", "d": "gd_change",
    "goals": "in_goals", "ast": "in_assists", "rt": "in_rating", "min": "in_minutes",
}


def main() -> None:
    subs = pd.read_csv(PROCESSED / "subs.csv")
    games = pd.read_csv(PROCESSED / "games.csv")
    games = games[games.valid]

    keys = list(COLUMNS)
    rows = []
    for rec in subs[list(COLUMNS.values())].itertuples(index=False):
        row = []
        for v in rec:
            if pd.isna(v):
                row.append(None)
            elif isinstance(v, float) and v.is_integer():
                row.append(int(v))
            elif hasattr(v, "item"):
                row.append(v.item())
            else:
                row.append(v)
        rows.append(row)

    payload = {
        "keys": keys,
        "rows": rows,
        "seasons": {str(s): SEASON_LABELS.get(int(s), str(s)) for s in sorted(subs.season.unique())},
        "games": int(len(games)),
        "built": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"),
        # the newest games, so the site can show what the last update brought in
        "recent": [
            {"g": int(r.game_id), "start": r.start, "r": int(r.round),
             "h": r.home, "hs": int(r.home_score), "a": r.away, "as": int(r.away_score),
             "subs": int(r.n_subs)}
            for r in games.sort_values("start", ascending=False).head(8).itertuples()
        ],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("window.SUBS_DATA = " + json.dumps(payload, ensure_ascii=False) + ";\n",
                   encoding="utf-8")
    print(f"{OUT}: {len(rows)} substitutions, {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
