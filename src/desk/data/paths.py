"""Where data lives on disk. Everything under data/ is gitignored."""

from pathlib import Path

# src/desk/data/paths.py -> project root is three levels up
PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"  # files exactly as downloaded
PROCESSED_DIR = DATA_DIR / "processed"  # cleaned Parquet tables
DB_PATH = DATA_DIR / "desk.duckdb"  # DuckDB file with views over the Parquet tables
MANIFEST_PATH = PROJECT_ROOT / "docs" / "data_cards" / "manifest.json"  # committed row counts
