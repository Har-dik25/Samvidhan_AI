"""Rank only eligible reviewed passages using BM25 and optional dense retrieval."""
import json
import logging
import math
import re
from collections import Counter
from pathlib import Path

STOP = set("a an are as at be by can could did do does for from give how i in into is it law legal me my of on or please show summarize tell that the their this to under was what when which who will with would".split())
logger = logging.getLogger(__name__)
FORMAT = "reviewed-hybrid-v1"


def terms(text):
    return [word for word in re.findall(r"[^\W_]+", text.casefold()) if word not in STOP]


def sparse_rank(query, passages, limit=12):
    tokens = set(terms(query))
    if not tokens or not passages:
        return []
    docs = [Counter(terms(p.section + " " + p.text + " " + (p.summary or ""))) for p in passages]
    lengths = [sum(doc.values()) for doc in docs]
    avg = max(1, sum(lengths) / len(docs))
    idfs = {}
    for term in tokens:
        count = sum(term in doc for doc in docs)
        idfs[term] = math.log1p((len(docs) - count + .5) / (count + .5))
    scored = []
    for p, doc, length in zip(passages, docs, lengths):
        norm = 1.5 * (.25 + .75 * length / avg)
        score = sum(idfs[t] * doc[t] * 2.5 / (doc[t] + norm) for t in tokens if t in doc)
        # Prefer the defining clause over incidental mentions in neighbouring offences.
        if p.edition and score > 0 and "punished" not in tokens:
            defined = re.search(r"\bis said to (?:commit )?(\w+)", p.text.casefold())
            if defined and defined[1] in tokens:
                score *= 3
        if score > 0:
            scored.append((score, p))
    return [p for _, p in sorted(scored, key=lambda item: (-item[0], item[1].chunk_id))[:limit]]


class HybridRetriever:
    def __init__(self, store, reranker=None):
        self.store = store
        self.reranker = reranker

    def rank(self, query, passages, limit=5):
        sparse = sparse_rank(query, passages)
        allowed = {p.chunk_id: p for p in passages}
        if not allowed:
            return []
        try:
            results = self.store.search(query=query, top_k=min(12, len(allowed)),
                                        where={"chunk_id": {"$in": list(allowed)}})
            dense = [allowed[r["metadata"]["chunk_id"]] for r in results
                     if r["metadata"].get("chunk_id") in allowed]
        except Exception:
            logger.warning("Dense search unavailable; using reviewed sparse results")
            dense = []
        scores = Counter()
        for ranking in (sparse, dense):
            for rank, p in enumerate(ranking, 1):
                scores[p.chunk_id] += 1 / (60 + rank)
        fused = [allowed[cid] for cid, _ in scores.most_common()]
        if self.reranker is not None and fused:
            try:
                logits = self.reranker.predict([(query, p.text) for p in fused])
                fused = [p for _, p in sorted(zip(logits, fused), key=lambda pair: -pair[0])]
            except Exception:
                logger.warning("Reranking unavailable; using fused results")
        return fused[:limit]


def current_generation(releases, corpus, model_name):
    pointer = releases / "current.json"
    if not pointer.is_file():
        return None
    manifest = json.loads(pointer.read_text(encoding="utf-8-sig"))
    generation = manifest["generation"]
    if (manifest["corpus_version"] != corpus.version or manifest["format"] != FORMAT
            or manifest["embedding_model"] != model_name
            or not re.fullmatch(r"[a-f0-9]{32}", generation)):
        return None
    directory = releases / generation
    return directory if directory.is_dir() else None


def index_matches(store, corpus):
    ids = store.vectorstore.get(include=[])["ids"]
    return len(ids) == len(corpus.passages) and set(ids) == set(corpus.passages)


def load_reviewed_hybrid(corpus):
    import config
    directory = current_generation(Path(config.INDEX_PATH) / "reviewed", corpus, config.EMBEDDING_MODEL)
    if directory is None or not corpus.passages:
        return None
    from embeddings.embedder import Embedder
    from vectorstore.chroma_store import ChromaStore
    model = Embedder(config.EMBEDDING_MODEL)
    store = ChromaStore(str(directory), "reviewed_statutes", model.embeddings)
    if not index_matches(store, corpus):
        return None
    reranker = None
    if config.USE_RERANKER:
        try:
            from sentence_transformers import CrossEncoder
            reranker = CrossEncoder(config.CROSS_ENCODER_MODEL)
        except Exception:
            logger.warning("Cross-encoder unavailable; using reciprocal rank fusion")
    return HybridRetriever(store, reranker)
