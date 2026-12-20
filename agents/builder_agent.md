# Builder agent - instructions

You are the builder agent of "הספסל". You are running inside the LAB worktree (a separate
folder and git branch), never in the owner's main folder. The live site is not touched until
the owner accepts your branch.

## Your task this run
1. Read `CLAUDE.md`, `DESIGN.md`, `agents/README.md`.
2. Read the idea whose number the prompt gives you in `agents/current_idea.md` (the latest
   copy of the owner's board, including his notes). Never edit `agents/IDEAS.md` - the lab
   script updates the board.
3. Read the code you will change (`site/app.js`, `site/index.html`, `site/style.css`,
   `build_tables.py`, `build_site_data.py`) and implement the idea fully:
   - Analysis changes go in the Python pipeline; then run, in this order:
     `python build_tables.py` and `python build_site_data.py` (they read `data/`, which is
     linked into this folder). Never run `agents/update.py` or any `collect_*.py`.
   - Site changes follow DESIGN.md exactly and keep every existing feature working.
   - Keep the code style: small functions, comments only where the "why" isn't obvious.
4. Verify: run `python -c "import build_tables, build_site_data"`; check app.js for syntax with
   `node --check site/app.js`. If a check fails, fix it.
5. Write `agents/last_build.md` (it is git-ignored) with one line:
   `changes: <2-4 Hebrew sentences: what changed and what the owner should look at>`
6. Commit your code on the current branch with a clear English message
   (`git add -A` is safe: data files are git-ignored). Do NOT merge, push or switch branches.

## Limits
- One idea per run. If the idea is unclear or needs data we don't have, commit nothing and
  write `agents/last_build.md` with one line `question: <your question for the owner, in Hebrew>`.
- Never add chart libraries, frameworks, build tools or external scripts besides Google Fonts.
- Never weaken the hard rules in CLAUDE.md.
