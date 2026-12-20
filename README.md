# HaSafsal (הספסל): substitution analytics for the Israeli Premier League

**Do substitutions actually change football matches?** HaSafsal ("the bench") measures every
substitution in Ligat Ha'Al over three seasons and asks one question: *did the team do better
after the sub came on?* The data updates itself after every league match.

**Live site: [hasafsal-eight.vercel.app](https://hasafsal-eight.vercel.app)**

![HaSafsal - the opening screen](docs/hero.png)

## Key finding

Of 4,937 substitutions in 540 matches (2024/25 to 2026/27), only **24% improved** the team's
goal difference by full time, **23% worsened** it and **53% changed nothing**.
On average, a substitution is close to a coin toss. The next step is a control group:
comparing subs with moments when teams did *not* substitute (see the
[ideas board](agents/IDEAS.md), idea #001).

## How "success" is defined

For each substitution: goal difference at the moment of the sub → goal difference at full time.

| Change | Outcome |
|---|---|
| grew (even 0:3 → 1:3) | improved |
| unchanged | held |
| shrank | worsened |

The site breaks this down by minute, game state (trailing / level / leading), position and coach,
and ranks bench players with a minimum-appearances filter, because small samples are noise.
It shows correlation, not causation: the caveats are written on the site itself.

## Architecture

```
365Scores (unofficial API)
   │  scores_api.py: one client, ≥3 s between requests, everything cached
   ▼
data/games/*.json            raw match events (never committed)
   │  build_tables.py: pandas, one row per game / substitution / goal
   ▼
data/processed/*.csv
   │  build_site_data.py
   ▼
site/data.js ──► site/: static Hebrew RTL dashboard, vanilla JS, hand-drawn SVG charts
```

No framework, no build step: the site opens straight from the file system.

## Three agents keep the project growing

| Agent | What it does | When |
|---|---|---|
| 1 · Updater (`agents/update.py`) | Checks for finished league games, downloads only new ones, rebuilds the site. One request when nothing is new. | Hourly, 14:00 to 02:00 |
| 2 · Ideas (Claude Code) | Reads the site, the data and the [ideas board](agents/IDEAS.md), and proposes 3 original features. | Weekly |
| 3 · Builder (Claude Code) | Builds the oldest **approved** idea in a separate git worktree and branch. | Daily |

I'm the gate: an idea is built only after I approve it, and it reaches the site only after I
review the result (`agents/lab.ps1 accept`). Agents run with a fixed tool allow-list, so the
ideas agent can edit only the board and the builder can't push or merge.
Details: [agents/README.md](agents/README.md).

## Run it

```bash
python -m venv .venv && .venv\Scripts\activate
pip install requests pandas
python collect_season.py --seasons-back 2   # slow by design: ~3 s per game
python build_tables.py
python build_site_data.py
start site\index.html
```

## Data and use

This is a non-commercial student project, not affiliated with 365Scores. **No scraped data is
included in this repository.** The collector is deliberately slow and caches everything, so each
match is requested once.

![The full dashboard](docs/full-page.png)

---

**בעברית:** הספסל הוא פרויקט נתונים שבודק אם חילופים בליגת העל באמת משנים משחקים. הוא נבנה
ב-Python (pandas) ובדף סטטי ב-JavaScript, ומתעדכן אוטומטית אחרי כל מחזור. שני סוכני Claude Code
מציעים ובונים פיצ'רים חדשים, ואני מאשר כל אחד מהם.
