"""Take a consistent SQLite snapshot or restore into a new database file."""
import argparse
import sqlite3
from contextlib import closing
from pathlib import Path


def snapshot(source: Path, destination: Path, *, revoke_sessions=False):
    """Reserve the output exclusively. Never overwrite a live database."""
    source = source.resolve(strict=True)
    with destination.open("xb"):
        pass
    try:
        with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as original:
            with closing(sqlite3.connect(destination)) as copied:
                original.backup(copied)
                if revoke_sessions:
                    with copied:
                        copied.execute("DELETE FROM sessions")
                if copied.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                    raise ValueError("Copied database failed SQLite integrity check")
    except BaseException:
        destination.unlink()
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--revoke-sessions", action="store_true",
                        help="Invalidate all session tokens in the restored copy")
    args = parser.parse_args()
    snapshot(args.source, args.destination, revoke_sessions=args.revoke_sessions)
