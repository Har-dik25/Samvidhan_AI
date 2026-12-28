"""Offline regressions with synthetic sources. The fixtures contain no legal propositions."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generation.extractive_summarizer import answer_query
from retrieval.hybrid_retriever import HybridRetriever
from retrieval.reviewed_corpus import ReviewedCorpus


class ResearchTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.docs = []
        self.add_source("alpha", "Fixture copper ledger.", "2000-01-01", "2010-01-01")
        self.add_source("alpha", "Fixture amber ledger.", "2010-01-01")
        self.add_source("beta", "Fixture copper registry.", "2000-01-01")

    def add_source(self, act, text, start, end=None, status="approved"):
        filename = f"{act}-{start}.txt"
        self.root.joinpath(filename).write_bytes(text.encode())
        self.docs.append({"path": filename, "title": act.title(), "act_id": act,
            "document_type": "statute", "jurisdiction": "India", "category": act,
            "review_status": status, "reviewer_id": "fixture-reviewer", "reviewed_at": "2026-01-01",
            "publisher": "Test publisher", "access_terms": "Synthetic test fixture",
            "retrieved_at": "2026-01-01", "effective_from": start, "effective_to": end,
            "source_url": f"https://www.indiacode.nic.in/fixture/{act}", "sha256": hashlib.sha256(text.encode()).hexdigest(),
            "spans": [{"section": "Section 7", "locator": "Fixture paragraph 1", "start": 0, "end": len(text)}]})

    def load(self):
        register = self.root / "register.json"
        register.write_text(json.dumps({"schema_version": 1, "documents": self.docs}), encoding="utf-8")
        return ReviewedCorpus.load(register, self.root)

    def test_stable_spans_across_reloads(self):
        a, b = self.load(), self.load()
        self.assertEqual(set(a.passages), set(b.passages))
        self.assertEqual(a.version, b.version)

    def test_abstains_on_unapproved_and_unrelated_queries(self):
        queries = ["Zero FIR on Mars", "Accused did not understand and cannot plead insanity", "WhatsApp"]
        for q in queries:
            result = answer_query(q, self.load())
            self.assertEqual(result["status"], "insufficient_evidence")
            self.assertEqual(result["citations"], [])
        self.docs[1]["review_status"] = "quarantined"
        self.assertEqual(answer_query("Alpha section 7", self.load())["claims"], [])

    def test_rejects_modified_source(self):
        self.root.joinpath(self.docs[0]["path"]).write_bytes(b"modified")
        with self.assertRaisesRegex(ValueError, "checksum"):
            self.load()

    def test_ambiguous_and_missing_subsection(self):
        corpus = self.load()
        self.assertEqual(answer_query("Section 7", corpus)["status"], "needs_clarification")
        self.assertEqual(answer_query("u/s 7 Alpha", corpus)["status"], "answered")
        self.assertEqual(answer_query("Alpha section 7(2)", corpus)["status"], "insufficient_evidence")
        self.assertEqual(answer_query("Sections 7 and 9 of Alpha", corpus)["status"], "needs_clarification")
        self.assertEqual(answer_query("Section 7 of Alpha in 2001", corpus)["status"], "needs_clarification")
        self.assertEqual(answer_query("Compare alpha and beta section 7", corpus)["status"], "needs_clarification")

    def test_date_and_citation_span(self):
        corpus = self.load()
        for day, text in [("2009-12-31", "Fixture copper ledger."), ("2010-01-01", "Fixture amber ledger.")]:
            result = answer_query("Show section 7 of alpha", corpus, as_of_date=day)
            self.assertEqual(result["status"], "answered")
            ref = result["citations"][0]
            self.assertEqual(result["claims"], [{"text": text, "citation_ids": [ref["citation_id"]]}])
            self.assertEqual(ref["source_span"], {"start": 0, "end": len(text)})
        self.assertEqual(answer_query("Alpha section 7", corpus, jurisdiction="Elsewhere")["status"], "insufficient_evidence")

    def test_sparse_scope_and_failed_dense(self):
        class Unavailable:
            def search(self, **kwargs):
                raise RuntimeError("Offline")
        corpus = self.load()
        for retriever in (None, HybridRetriever(Unavailable())):
            result = answer_query("copper registry", corpus, category="beta", retriever=retriever)
            self.assertEqual(result["status"], "partial")
            self.assertEqual([s["act_id"] for s in result["sources"]], ["beta"])
            self.assertFalse(answer_query("copper registry", corpus, category="alpha", retriever=retriever)["sources"])

    def test_index_noop_and_failed_build_keep_published_generation(self):
        from scripts import build_index
        from retrieval.hybrid_retriever import index_matches
        corpus = self.load()
        store_ids = {}

        class FakeModel:
            embeddings = object()

            def __init__(self, name):
                pass

            def embed_chunks(self, texts):
                return [[0]] * len(texts)

        class Store:
            def __init__(self, directory, collection, model=None):
                Path(directory).mkdir(parents=True, exist_ok=True)
                self.ids = store_ids.setdefault(Path(directory).name, set())
                self.vectorstore = self

            def get(self, include):
                return {"ids": sorted(self.ids)}

            def add(self, chunks, embeddings):
                self.ids.update(c["chunk_id"] for c in chunks)

        dependencies = {
            "config": SimpleNamespace(INDEX_PATH=self.root, EMBEDDING_MODEL="mock", EMBEDDING_BATCH_SIZE=2),
            "embeddings.embedder": SimpleNamespace(Embedder=FakeModel),
            "vectorstore.chroma_store": SimpleNamespace(ChromaStore=Store),
        }
        pointer = self.root / "reviewed/current.json"
        with patch.dict(sys.modules, dependencies), patch.object(ReviewedCorpus, "load", return_value=corpus):
            first = build_index.build_index()
            published = pointer.read_bytes()
            with patch.object(FakeModel, "embed_chunks", side_effect=AssertionError("Unexpected re-embedding")):
                self.assertEqual(first, build_index.build_index())
            with patch.object(Store, "add", side_effect=ValueError("staging write failed")):
                with self.assertRaisesRegex(ValueError, "staging write"):
                    build_index.build_index(reset=True)
            self.assertEqual(published, pointer.read_bytes())
            store = Store(self.root / "reviewed" / first, "reviewed_statutes")
            self.assertTrue(index_matches(store, corpus))
            store.ids.pop()
            store.ids.add("foreign-id")
            self.assertFalse(index_matches(store, corpus))
            self.assertNotEqual(first, build_index.build_index())

    def test_candidate_preparation_preserves_short_provisions(self):
        from ingestion.chunker import chunk_document
        from ingestion.metadata_extractor import extract_metadata
        text = "Section 1. One.\nSection 2. Two."
        fields = {"file_name": "candidate.txt", "file_path": self.root / "candidate.txt", "raw_text": text}
        metadata = extract_metadata(fields, self.root)
        self.assertEqual(metadata["version_id"], extract_metadata(fields, self.root)["version_id"])
        self.assertEqual(metadata["review_status"], "pending")
        chunks = chunk_document(text, metadata)
        self.assertEqual([c["section_ref"] for c in chunks], ["Section 1", "Section 2"])
        self.assertTrue(all(c["text"] == text[c["start"]:c["end"]] for c in chunks))
        self.assertEqual(chunks, chunk_document(text, metadata))
