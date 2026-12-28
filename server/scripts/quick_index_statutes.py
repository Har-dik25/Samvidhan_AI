"""Compatibility entry point for building the approved statutory index."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.build_index import build_index


def index_statutes_and_rebuild():
    build_index()


if __name__ == "__main__":
    index_statutes_and_rebuild()
