# הספסל (football-subs)

Data project: how substitutions affect results in the Israeli Premier League (Ligat Ha'Al).
Static Hebrew RTL site in `site/` (index.html + style.css + app.js, data in `site/data.js`).

Pipeline: `agents/update.py` (collect new games -> `build_tables.py` -> `build_site_data.py`).

## Hard rules
- Scraped data never goes into git: `data/`, `*.json`, `site/data.js` stay ignored. Never `git add -f` them.
- Every request to 365Scores goes through `scores_api.py` (>= 3 s between requests, cached).
  Only `agents/update.py` and the `collect_*.py` scripts talk to the API - agents never run them.
- The site must open straight from the file system (no server, no build step, no npm).
- Follow `DESIGN.md` for anything visual.
- Success metric (the owner's definition): a sub "improved" if the team's goal difference grew
  from the sub to full time (0:3 -> 1:3 counts). Don't change it without the owner.

## Agents
See `agents/README.md`. Idea backlog: `agents/IDEAS.md`.
