"""Thin, polite client for the unofficial 365Scores web API.

Every request goes through `get_json`, which enforces a minimum delay
between calls, so no caller can accidentally hammer the server.
"""

import json
import time
from pathlib import Path

import requests

BASE = "https://webws.365scores.com"
BASE_PARAMS = {"appTypeId": 5, "langId": 1, "timezoneName": "Asia/Jerusalem"}
HEADERS = {"User-Agent": "football-subs-study/0.1"}
MIN_DELAY_SECONDS = 3.0

DATA_DIR = Path("data")
GAMES_DIR = DATA_DIR / "games"

_session = requests.Session()
_session.headers.update(HEADERS)
_last_request_at = 0.0


def get_json(path: str, params: dict | None = None) -> dict:
    """GET BASE+path, waiting so requests are at least MIN_DELAY_SECONDS apart."""
    global _last_request_at
    wait = MIN_DELAY_SECONDS - (time.monotonic() - _last_request_at)
    if wait > 0:
        time.sleep(wait)
    response = _session.get(BASE + path, params=params, timeout=15)
    _last_request_at = time.monotonic()
    response.raise_for_status()
    return response.json()


def save_json(data, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    tmp.replace(path)  # atomic: a crash never leaves a half-written file


def load_json(path: Path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def game_path(game_id: int) -> Path:
    return GAMES_DIR / f"{game_id}.json"


def fetch_game(game_id: int) -> dict:
    """Return full game JSON, from the local cache if we already have it."""
    path = game_path(game_id)
    if path.exists():
        return load_json(path)
    data = get_json("/web/game/", {**BASE_PARAMS, "gameId": game_id})
    save_json(data, path)
    return data
