"""Validate the source register before indexing or deploying the research service."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from retrieval.reviewed_corpus import ReviewedCorpus


def run_ingestion():
    corpus = ReviewedCorpus.load()
    print(f"Reviewed corpus {corpus.version}: {len(corpus.passages)} approved spans")
    return corpus


if __name__ == "__main__":
    run_ingestion()
