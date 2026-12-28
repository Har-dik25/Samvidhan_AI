"""Integration probes using an isolated account and no network requests."""
from pathlib import Path
import sys
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import api
import auth_db
from generation import conversation, local_assistant


@pytest.fixture(scope="module")
def user(tmp_path_factory):
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(auth_db, "DB_PATH", tmp_path_factory.mktemp("release") / "test.db")
        for key in ("SOURCE_REGISTER_PATH", "DATASET_PATH", "HUMAN_REVIEW_ONLY", "REQUIRE_HYBRID_INDEX"):
            patch.delenv(key, raising=False)
        patch.setenv("ASSISTANT_PROVIDER", "sources")
        patch.setenv("SESSION_COOKIE_SECURE", "false")
        with TestClient(api.app, headers={"X-Requested-With": "SamvidhanAI"}) as c:
            c.post("/auth/register", json={"username":"pilotuser", "password":"temporary-test-pass"}).raise_for_status()
            yield c


@pytest.mark.parametrize("question,expected", [
    ("My employer has not paid my salary for two months", ["Section 17", "Section 45"]),
    ("What is the minimum wage?", ["Section 5"]),
    ("How much for overtime?", ["Section 14"]),
    ("Code on Wages Section 18", ["Section 18"]),
    ("Compare RTI 7 and ICA 7", ["Section 7","Section 7"]),
    ("Compare Article 21 and Article 21A", ["Article 21","Article 21A"]),
    ("What is the right to privacy?", ["Order paragraph 2(iii)"]),
    ("Privacy under Article 21", ["Order paragraph 2(iii)", "Article 21"]),
    ("What is the right to life?", ["Article 21"]),
    ("What is the latest amendment to the Code on Wages?", []),
    ("Compare Article 14 and Article 999", []),
    ("What are my salary rights in 2020?", []),
])
def test_research(user, question, expected):
    result = user.post("/query", json={"query":question}).json()
    assert [s["section"] for s in result["citations"]] == expected
    for i, citation in enumerate(result["citations"],1):
        assert f"[{i}]" in result["answer"]
        assert citation["citation_id"] in result["claims"][i-1]["citation_ids"]
        if "paragraph" in citation["section"]:
            assert citation["type"] == "judgment" and "#page=546" in citation["source_url"]


@pytest.mark.parametrize("query,language,phrase", [
    ("अनुच्छेद २१", "hi", "स्वतंत्रता"),
    ("आरटीआई का जवाब कब मिलेगा?", "hi", "48 घंटे"),
    ("RTI ka jawab kab milega?", "hinglish", "48 ghante"),
    ("chori kya hai", "hinglish", "movable property"),
    ("चोरी क्या है", "hi", "चल संपत्ति"),
])
def test_localized(user, query, language, phrase):
    result=user.post("/query",json={"query":query}).json()
    assert result["language"] == language
    assert phrase in result["answer"] and "[1]" in result["answer"]


def test_translation_coverage_and_integrity(user):
    for p in api.rag.corpus.passages.values():
        assert p.hi and p.hinglish
        for language in ("hi", "hinglish"):
            req=api.QueryRequest(query=p.section,language=language)
            result=conversation.localize({"citations":[p.citation()],"answer":"","claims":[]},req,api.rag.corpus)
            assert getattr(p,language) in result["answer"]
            conversation.check_sources(result,api.rag.corpus)
            result["claims"][0]["text"] = "not in the cited passage"
            with pytest.raises(ValueError):
                conversation.check_sources(result,api.rag.corpus)
            result["claims"][0]["text"] = getattr(p,language)
            result["citations"][0]["text"] += "invalid"
            with pytest.raises(ValueError):
                conversation.check_sources(result,api.rag.corpus)


def test_clarification(user):
    saved=user.post("/chats",json={"title":"Context","messages":[
        {"role":"user","content":"Section 7"},
        {"role":"assistant","status":"needs_clarification","content":"Which Act?"}
    ]}).json()
    result=user.post("/query",json={"query":"RTI","chat_id":saved["id"]}).json()
    assert result["citations"][0]["section"]=="Section 7"
    assert not user.post("/query",json={"query":"RTI","chat_id":saved["id"],"as_of_date":"2001-01-01"}).json()["citations"]


def test_document_consent_path(user,monkeypatch):
    monkeypatch.setattr(local_assistant,"generate",lambda *a:{"choice":1,"answer":"injected text"})
    before=user.get("/chats").json()
    body={"question":"What date?","passages":["1 May"]}
    assert user.post("/assistant/document",json=body).json()=={"choice":1}
    assert user.get("/chats").json()==before
    assert user.post("/assistant/document",json={**body,"passages":["x"*701]}).status_code==422
    monkeypatch.setattr(local_assistant,"generate",lambda *a:{"choice":9})
    assert user.post("/assistant/document",json=body).status_code==503
    user.post("/auth/logout").raise_for_status()
    assert user.post("/assistant/document",json=body).status_code==401
