# The three agents of הספסל

| Agent | What it does | When | Cost |
|---|---|---|---|
| 1 · Updater (`update.py`) | Checks 365Scores for finished league games, downloads new ones, rebuilds `site/data.js` | Every hour, 14:00–02:00 | Plain Python, 1 request when nothing is new |
| 2 · Ideas (`ideas_agent.md`) | Claude reads the site, the data and the board, and adds 3 original ideas to `IDEAS.md` | Sundays 10:00 | One Claude run a week |
| 3 · Builder (`builder_agent.md`) | Claude builds the oldest **approved** idea on its own branch in `%USERPROFILE%\football-subs-lab` | Daily 12:00 | Starts Claude only when an approved idea is waiting |

The owner is the gate: ideas are built only after `status: approved`, and reach the live site
only after `.\agents\lab.ps1 accept`.

## Everyday commands (PowerShell, from the project folder)

    .\agents\lab.ps1 status     # the idea board
    .\agents\lab.ps1 update     # run agent 1 now
    .\agents\lab.ps1 ideas      # run agent 2 now
    .\agents\lab.ps1 build      # run agent 3 now
    .\agents\lab.ps1 preview    # open the built idea in the browser
    .\agents\lab.ps1 accept     # put it on the site
    .\agents\lab.ps1 reject     # throw it away (write the reason as `note:` in IDEAS.md)

Install / remove the schedule: `.\agents\install_schedule.ps1` / `.\agents\install_schedule.ps1 -Remove`.
Logs: `data\logs\update.log` and `data\logs\agents.log`.

## Safety
- The lab is a git worktree on branch `idea/NNN`; the main folder is never edited by the builder.
- `data/` is linked into the lab (a junction), never copied into git. The lab script unlinks it
  before deleting the lab.
- Agents get a fixed tool list: the ideas agent can only edit `IDEAS.md`; the builder can edit
  code, run python / `node --check` / local git commits, and nothing else (no push, no network).
