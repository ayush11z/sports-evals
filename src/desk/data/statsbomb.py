"""Load StatsBomb open data, caching each file locally.

StatsBomb publishes its free data as plain JSON files on GitHub. We download a
file once, save it under data/raw/statsbomb/, and read the local copy after that.
"""

import json
import urllib.request
from pathlib import Path

BASE_URL = "https://raw.githubusercontent.com/statsbomb/open-data/master/data"

# Project root is three levels up from this file: src/desk/data/statsbomb.py
PROJECT_ROOT = Path(__file__).resolve().parents[3]
CACHE_DIR = PROJECT_ROOT / "data" / "raw" / "statsbomb"


def fetch_json(relative_path: str, cache_dir: Path = CACHE_DIR) -> list | dict:
    """Return the parsed JSON for one StatsBomb file, downloading it only if needed.

    relative_path looks like "events/266424.json".
    """
    cache_file = cache_dir / relative_path
    if not cache_file.exists():
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(f"{BASE_URL}/{relative_path}") as response:
            cache_file.write_bytes(response.read())
    return json.loads(cache_file.read_text(encoding="utf-8"))


def load_events(match_id: int) -> list[dict]:
    """Every event in one match, in the order they happened."""
    return fetch_json(f"events/{match_id}.json")


def load_lineups(match_id: int) -> list[dict]:
    """The two teams' squads for one match, with each player's positions."""
    return fetch_json(f"lineups/{match_id}.json")
