"""Download cache and DuckDB views, tested on temporary files. Runs offline."""

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from desk.data import db
from desk.data.download import download


def test_download_uses_cache_and_leaves_no_partial_file(tmp_path):
    src = tmp_path / "source.json"
    src.write_text('{"a": 1}')
    dest = tmp_path / "cache" / "copy.json"

    download(src.as_uri(), dest)  # file:// URL, so no network needed
    assert dest.read_text() == '{"a": 1}'
    assert not (dest.parent / "copy.json.part").exists()

    src.write_text('{"a": 2}')
    download(src.as_uri(), dest)
    assert dest.read_text() == '{"a": 1}', "second call must use the cached copy"


def test_failed_download_leaves_nothing_behind(tmp_path):
    dest = tmp_path / "missing.json"
    with pytest.raises(OSError):
        download((tmp_path / "does-not-exist").as_uri(), dest, retries=1)
    assert not dest.exists()


def test_views_are_named_by_source_prefix(tmp_path, monkeypatch):
    processed = tmp_path / "processed"
    (processed / "wyscout").mkdir(parents=True)
    pq.write_table(pa.table({"x": [1, 2, 3]}), processed / "wyscout" / "events.parquet")
    monkeypatch.setattr(db, "PROCESSED_DIR", processed)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.duckdb")

    assert db.create_views() == ["wy_events"]
    assert db.row_counts() == {"wy_events": 3}
    with pytest.raises(duckdb.Error):  # read-only by default
        db.connect().execute("CREATE TABLE t (x INT)")
