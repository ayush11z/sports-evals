"""Milestone 0: first look at one match. Run with: uv run python notebooks/00_first_look.py"""

from pathlib import Path

from desk.data.statsbomb import load_events
from desk.metrics.basic import count_passes
from desk.viz import plot_passes

MATCH_ID = 266424  # Real Madrid 0-4 Barcelona, 21 Nov 2015
PLAYER = "Sergio Busquets i Burgos"

events = load_events(MATCH_ID)
total = count_passes(events, PLAYER)
completed = count_passes(events, PLAYER, completed_only=True)
print(f"{PLAYER}: {total} passes, {completed} completed ({completed / total:.0%})")

passes = [
    e for e in events if e["type"]["name"] == "Pass" and e.get("player", {}).get("name") == PLAYER
]
out_dir = Path("data/processed")
out_dir.mkdir(parents=True, exist_ok=True)
out_file = out_dir / "busquets_passes.png"
plot_passes(passes, f"{PLAYER} passes, Real Madrid 0-4 Barcelona", str(out_file))
print("Saved", out_file)
