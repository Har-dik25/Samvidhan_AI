"""Build an immutable reviewed dense index, then atomically publish its manifest."""
import json
import os
from pathlib import Path
import sys
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from retrieval.hybrid_retriever import FORMAT, current_generation, index_matches
from retrieval.reviewed_corpus import ReviewedCorpus


def build_index(reset=False):
    import config
    corpus = ReviewedCorpus.load()
    if not corpus.passages:
        raise SystemExit("No approved passages. Add reviewed sources before building an index.")
    from embeddings.embedder import Embedder
    from vectorstore.chroma_store import ChromaStore
    releases = Path(config.INDEX_PATH) / "reviewed"
    releases.mkdir(parents=True, exist_ok=True)
    previous = current_generation(releases, corpus, config.EMBEDDING_MODEL)
    if previous is not None and not reset:
        store = ChromaStore(str(previous), "reviewed_statutes")
        if index_matches(store, corpus):
            print(f"Generation {previous.name} already contains this reviewed corpus")
            return previous.name
    generation = uuid4().hex
    model = Embedder(config.EMBEDDING_MODEL)
    store = ChromaStore(str(releases / generation), "reviewed_statutes", model.embeddings)
    passages = list(corpus.passages.values())
    for offset in range(0, len(passages), config.EMBEDDING_BATCH_SIZE):
        batch = passages[offset:offset + config.EMBEDDING_BATCH_SIZE]
        chunks = [{"chunk_id": p.chunk_id, "doc_id": p.version_id, "section_ref": p.section,
                   "text": p.text, "metadata": {"title": p.title, "category": p.category,
                                                "doc_type": "statute"}} for p in batch]
        store.add(chunks, model.embed_chunks([p.text for p in batch]))
    if not index_matches(store, corpus):
        raise ValueError("Index verification failed")
    manifest = {"format": FORMAT, "corpus_version": corpus.version, "generation": generation,
                "embedding_model": config.EMBEDDING_MODEL, "total_chunks": len(passages)}
    if ReviewedCorpus.load().version != corpus.version:
        raise ValueError("Source register changed during indexing")
    staging = releases / (generation + ".json")
    staging.write_text(json.dumps(manifest, sort_keys=True), encoding="utf-8")
    os.replace(staging, releases / "current.json")
    print(f"Published generation {generation} with {len(passages)} approved passages")
    return generation


if __name__ == "__main__":
    build_index(reset="--reset" in sys.argv or "--rebuild" in sys.argv)
