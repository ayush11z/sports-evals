"""Transfermarkt data via the transfermarkt-datasets project (dcaribou).

Source: https://github.com/dcaribou/transfermarkt-datasets
The project is labelled CC0, but Transfermarkt claims copyright over the underlying
data. Keep it local: never commit or republish raw rows.
"""

import zipfile
from pathlib import Path

import duckdb

from desk.data.download import download
from desk.data.paths import PROCESSED_DIR, RAW_DIR

ZIP_URL = "https://pub-e682421888d945d684bcae8890b0ec20.r2.dev/data/transfermarkt-datasets.zip"
RAW = RAW_DIR / "transfermarkt"
OUT = PROCESSED_DIR / "transfermarkt"

TABLES = [
    "appearances",
    "club_games",
    "clubs",
    "competitions",
    "countries",
    "game_events",
    "game_lineups",
    "games",
    "national_teams",
    "player_valuations",
    "players",
    "transfers",
]


def fetch() -> Path:
    """Download the zip (about 240 MB) once and unzip it. Returns the zip path."""
    zip_path = download(ZIP_URL, RAW / "transfermarkt-datasets.zip", timeout=900)
    if not all((RAW / f"{t}.csv.gz").exists() for t in TABLES):
        with zipfile.ZipFile(zip_path) as z:
            z.extractall(RAW)
    return zip_path


def build() -> dict[str, int]:
    """Convert each table from .csv.gz to Parquet. Returns {table: row count}."""
    fetch()
    OUT.mkdir(parents=True, exist_ok=True)
    counts = {}
    con = duckdb.connect()
    for table in TABLES:
        src, dest = RAW / f"{table}.csv.gz", OUT / f"{table}.parquet"
        # DuckDB guesses each column's type from the CSV, then writes typed Parquet.
        con.execute(
            f"COPY (SELECT * FROM read_csv('{src}', header=true)) "
            f"TO '{dest}' (FORMAT parquet, COMPRESSION zstd)"
        )
        counts[table] = con.execute(f"SELECT count(*) FROM '{dest}'").fetchone()[0]
    return counts
