"""Exercise an admitted synthetic passage through both public research transports."""
import hashlib
import json
from pathlib import Path
import sys

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import api
import auth_db


def test_saved_cited_research_on_reviewed_fixture(tmp_path, monkeypatch):
    excerpt = "Synthetic archive entry for verification."
    source = tmp_path / "archive.txt"
    source.write_bytes(excerpt.encode())
    register = tmp_path / "review.json"
    register.write_text(json.dumps({"schema_version": 1, "documents": [{
        "path": source.name, "act_id": "archive", "title": "Archive Fixture",
        "document_type": "statute", "jurisdiction": "India", "category": "fixture",
        "review_status": "approved", "reviewer_id": "test", "reviewed_at": "2025-02-02",
        "publisher": "Synthetic fixture", "access_terms": "Synthetic test data",
        "retrieved_at": "2025-02-01", "effective_from": "2025-01-01",
        "source_url": "https://www.indiacode.nic.in/fixture/archive",
        "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "spans": [{"section": "Section 1", "locator": "Fixture page 1",
                   "start": 0, "end": len(excerpt)}]}]}), encoding="utf-8")
    monkeypatch.setattr(auth_db, "DB_PATH", tmp_path / "workspace.db")
    monkeypatch.setenv("SOURCE_REGISTER_PATH", str(register))
    monkeypatch.setenv("DATASET_PATH", str(tmp_path))
    monkeypatch.setenv("REQUIRE_HYBRID_INDEX", "false")
    monkeypatch.setenv("SESSION_COOKIE_SECURE", "false")
    with TestClient(api.app, headers={"X-Requested-With": "SamvidhanAI"}) as client:
        assert client.get("/health/ready").status_code == 200
        client.post("/auth/register", json={"username": "fixture", "password": "fixture-password"}).raise_for_status()
        matter = client.post("/matters", json={"name": "Citation test"}).json()
        body = {"query": "Show section 1 of Archive", "matter_id": matter["id"],
                "as_of_date": "2025-03-10"}
        answer = client.post("/query", json=body).json()
        assert answer["status"] == "answered"
        assert answer["claims"][0]["text"] == excerpt
        cite_id = answer["citations"][0]["citation_id"]
        assert answer["claims"][0]["citation_ids"] == [cite_id]
        stream = client.post("/stream", json=body)
        stream.raise_for_status()
        events = [json.loads(line.removeprefix("data: ")) for line in stream.text.splitlines() if line]
        assert events[0]["data"] == answer["citations"]
        assert events[-1]["status"] == "answered" and events[-1]["answer"] == answer["answer"]
        messages = [{"role": "user", "content": body["query"]},
                    {"role": "assistant", "content": answer["answer"], "sources": answer["citations"]}]
        path = "/matters/" + matter["id"] + "/chats"
        client.post(path, json={"title": "Reviewed lookup", "messages": messages}).raise_for_status()
        assert client.get(path).json()["chats"][0]["messages"] == messages
