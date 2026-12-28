import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.workspace_snapshot import snapshot


def test_restore_committed_data_from_live_wal(tmp_path):
    original, backup, restored = (tmp_path / name for name in ("db", "backup", "restore"))
    with closing(sqlite3.connect(original)) as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("CREATE TABLE matters (name TEXT)")
        db.execute("CREATE TABLE sessions (token_hash TEXT)")
        db.execute("INSERT INTO sessions VALUES ('fixture-hash')")
        db.execute("INSERT INTO matters VALUES ('fixture')")
        db.commit()
        snapshot(original, backup)
        db.execute("DELETE FROM matters")
        db.commit()
    snapshot(backup, restored, revoke_sessions=True)
    with closing(sqlite3.connect(restored)) as db:
        assert db.execute("SELECT name FROM matters").fetchall() == [("fixture",)]
        assert db.execute("SELECT count(*) FROM sessions").fetchone() == (0,)
    with pytest.raises(FileExistsError):
        snapshot(backup, original)
