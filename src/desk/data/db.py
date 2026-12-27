"""The local DuckDB database: one view per Parquet table, named <source prefix>_<table>.

Views don't copy data. "SELECT * FROM tm_transfers" reads
data/processed/transfermarkt/transfers.parquet directly.
"""

import duckdb

from desk.data.paths import DB_PATH, PROCESSED_DIR

PREFIXES = {"statsbomb": "sb", "transfermarkt": "tm", "wyscout": "wy", "links": "link"}


def create_views() -> list[str]:
    """(Re)create a view for every Parquet file. Returns the view names."""
    names = []
    with duckdb.connect(str(DB_PATH)) as con:
        for source, prefix in PREFIXES.items():
            for parquet in sorted((PROCESSED_DIR / source).glob("*.parquet")):
                name = f"{prefix}_{parquet.stem}"
                con.execute(f"CREATE OR REPLACE VIEW {name} AS SELECT * FROM '{parquet}'")
                names.append(name)
    return names


def connect(read_only: bool = True) -> duckdb.DuckDBPyConnection:
    """Open the database. Read-only by default, so analysis code can't change it."""
    return duckdb.connect(str(DB_PATH), read_only=read_only)


def row_counts() -> dict[str, int]:
    with connect() as con:
        views = [
            r[0]
            for r in con.execute(
                "SELECT view_name FROM duckdb_views() WHERE NOT internal"
            ).fetchall()
        ]
        return {v: con.execute(f"SELECT count(*) FROM {v}").fetchone()[0] for v in sorted(views)}
