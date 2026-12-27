"""Build every data source and record what was built.

    uv run python -m desk.data.build                  # everything
    uv run python -m desk.data.build --source wyscout # one source
    uv run python -m desk.data.build --other-leagues  # also PL, Serie A, Ligue 1 2015/16 (~4 GB)
    uv run python -m desk.data.build --check          # compare the database with the manifest

The manifest (docs/data_cards/manifest.json) is committed. It records row counts and
checksums of the raw downloads, so anyone can tell whether their data matches ours.
"""

import argparse
import json
from datetime import UTC, datetime

from desk.data import db, statsbomb, transfermarkt, wyscout
from desk.data.download import sha256
from desk.data.paths import DB_PATH, MANIFEST_PATH

SOURCES = ["statsbomb", "transfermarkt", "wyscout"]


def raw_checksums() -> dict[str, str]:
    """Checksums of the big raw files (StatsBomb is thousands of small files, so skipped)."""
    files = {
        "transfermarkt-datasets.zip": transfermarkt.RAW / "transfermarkt-datasets.zip",
        "wyscout/events.zip": wyscout.RAW / "events.zip",
        "wyscout/matches.zip": wyscout.RAW / "matches.zip",
    }
    return {name: sha256(path) for name, path in files.items() if path.exists()}


def build(sources: list[str], other_leagues: bool) -> None:
    if "transfermarkt" in sources:
        print("Transfermarkt...")
        transfermarkt.build()
    if "statsbomb" in sources:
        seasons = statsbomb.FULL_SEASONS_DEFAULT
        if other_leagues:
            seasons = seasons + statsbomb.FULL_SEASONS_OTHER_LEAGUES
        statsbomb.build(full_seasons=seasons)
    if "wyscout" in sources:
        print("Wyscout...")
        wyscout.build()

    views = db.create_views()
    write_manifest()
    print(f"{len(views)} views in {DB_PATH.name}; manifest written to {MANIFEST_PATH.name}")


def write_manifest() -> None:
    """Record every table's row count and the raw files' checksums."""
    manifest = {
        "built_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "row_counts": db.row_counts(),
        "raw_checksums": raw_checksums(),
    }
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n")


def check() -> int:
    """Return 0 if every table's row count matches the manifest, 1 if not."""
    if not DB_PATH.exists():
        print("No local database yet. Run: uv run python -m desk.data.build")
        return 1
    expected = json.loads(MANIFEST_PATH.read_text())["row_counts"]
    actual = db.row_counts()
    bad = {t: (n, actual.get(t)) for t, n in expected.items() if actual.get(t) != n}
    for table, (want, got) in bad.items():
        print(f"MISMATCH {table}: manifest {want:,}, database {got}")
    print("OK: all row counts match the manifest" if not bad else f"{len(bad)} mismatches")
    return 1 if bad else 0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", choices=SOURCES, action="append")
    parser.add_argument("--other-leagues", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check:
        raise SystemExit(check())
    build(args.source or SOURCES, args.other_leagues)


if __name__ == "__main__":
    main()
