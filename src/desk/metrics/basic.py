"""Basic counting metrics on StatsBomb events."""


def count_passes(events: list[dict], player: str, completed_only: bool = False) -> int:
    """Count one player's passes in a list of StatsBomb events.

    events: the list returned by load_events(match_id)
    player: the full StatsBomb name, e.g. "Sergio Busquets i Burgos"
    completed_only: if True, count only passes that reached a teammate
    """
    count = 0
    for event in events:
        if event["type"]["name"] != "Pass":
            continue
        # Some events (e.g. "Half Start") have no player, so use .get with a default.
        if event.get("player", {}).get("name") != player:
            continue
        # StatsBomb leaves "outcome" out when a pass is completed.
        if completed_only and "outcome" in event["pass"]:
            continue
        count += 1
    return count
