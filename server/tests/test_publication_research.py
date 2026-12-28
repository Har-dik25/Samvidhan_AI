"""Developer regression checks for citation selection, not a legal accuracy benchmark."""
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import api
import auth_db
from retrieval.reviewed_corpus import ReviewedCorpus


@pytest.fixture(scope="module")
def workspace(tmp_path_factory):
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("ASSISTANT_PROVIDER", "sources")
        patch.setattr(auth_db, "DB_PATH", tmp_path_factory.mktemp("publication") / "test.db")
        for name in ("SOURCE_REGISTER_PATH", "DATASET_PATH", "REQUIRE_HYBRID_INDEX", "HUMAN_REVIEW_ONLY"):
            patch.delenv(name, raising=False)
        patch.setenv("SESSION_COOKIE_SECURE", "false")
        with TestClient(api.app, headers={"X-Requested-With": "SamvidhanAI"}) as client:
            client.post("/auth/register", json={"username": "researchtest", "password": "test-passphrase-123"}).raise_for_status()
            yield client


@pytest.fixture(scope="module")
def citation_reader(workspace):
    # The catalog checks and the other scenarios now exceed one user's minute quota.
    with TestClient(api.app, headers={"X-Requested-With": "SamvidhanAI"}) as reader:
        reader.post("/auth/register", json={"username":"citation-reader","password":"test-passphrase-123"}).raise_for_status()
        yield reader


@pytest.mark.parametrize("query,act,number,phrase", [
    ("IT Act 10A", "ita", "10A", "unenforceable"),
    ("Are online contracts valid?", "ita", "10A", "unenforceable"),
    ("Consumer complaint deadline", "cpa", "69", "sufficient cause"),
    ("How many arbitrators are needed?", "aca", "10", "sole arbitrator"),
    ("What is an arbitration agreement?", "aca", "7", "in writing"),
    ("When does arbitration start?", "aca", "21", "respondent"),
    ("Who qualifies for free legal aid?", "lsa", "13", "prima facie"),
    ("Can I appeal a Lok Adalat award?", "lsa", "21", "final and binding"),
    ("What is a partnership at will?", "ipa", "7", "duration"),
    ("TPA 123", "tpa", "123", "witnesses"),
    ("What is a lease of immovable property?", "tpa", "105", "enjoy"),
    ("SGA 9", "sga", "9", "reasonable price"),
    ("What is a temporary injunction?", "sra", "37", "further order"),
    ("What is a mandatory injunction?", "sra", "39", "performance"),
    ("Compare sale and agreement to sell", "sga", "4", "future time"),
    ("Sale by description", "sga", "15", "sample"),
    ("Specific Relief Act Section 31", "sra", "31", "cancelled"),
    ("ACA 7", "aca", "7", "in writing"),
    ("Legal Services Authorities Act Section 13", "lsa", "13", "prima facie"),
    ("LSA 21", "lsa", "21", "final and binding"),
    ("ACA 10", "aca", "10", "sole arbitrator"),
    ("CPA 69", "cpa", "69", "sufficient cause"),
    ("Consumer Protection Act Section 17", "cpa", "17", "District Collector"),
    ("What is RTI?", "rti", "3", "citizens"),
    ("How do I file an RTI?", "rti", "6", "electronic means"),
    ("Can I file an RTI without giving a reason?", "rti", "6", "any reason"),
    ("RTI reply time", "rti", "7", "thirty days"),
    ("RTI deadline for life or liberty", "rti", "7", "forty-eight hours"),
    ("Section 9 of the Right to Information Act, 2005", "rti", "9", "copyright"),
    ("What makes a contract valid?", "ica", "10", "lawful consideration"),
    ("Who can sign a contract?", "ica", "11", "majority"),
    ("What is free consent?", "ica", "14", "undue influence"),
    ("Breach of contract", "ica", "73", "remote"),
    ("I accidentally sent money to the wrong person. What does the law say?", "ica", "72", "repay"),
    ("Money sent by mistake", "ica", "72", "repay"),
    ("What is a contingent contract?", "ica", "31", "collateral"),
    ("ICA 7", "ica", "7", "unqualified"),
    ("Article 21", "constitution", "21", "personal liberty"),
    ("Article 21A", "constitution", "21A", "six to fourteen"),
    ("Article 14", "constitution", "14", "equal protection"),
    ("BNS 303", "bns", "303", "movable property"),
    ("BNS 103", "bns", "103", "commits murder"),
    ("BNSS 173", "bnss", "173", "within three days"),
    ("BSA 63", "bsa", "63", "certificate"),
    ("BSA 57", "bsa", "57", "Primary evidence"),
    ("BSA 58", "bsa", "58", "Secondary evidence"),
    ("What is theft?", "bns", "303", "dishonestly"),
    ("What is the punishment for theft?", "bns", "303", "community service"),
    ("How do I file an FIR?", "bnss", "173", "police station"),
    ("Right to education", "constitution", "21A", "compulsory education"),
    ("freedom of speech", "constitution", "19", "expression"),
    ("What is anticipatory bail?", "bnss", "482", "non-bailable"),
    ("What is primary evidence?", "bsa", "57", "document itself"),
    ("What is electronic evidence?", "bsa", "63", "computer output"),
    ("What is defamation?", "bns", "356", "reputation"),
    ("What is cheating?", "bns", "318", "deceiving"),
    ("burden of proof", "bsa", "104", "prove"),
    ("right to life", "constitution", "21", "personal liberty"),
    ("What is the punishment for murder?", "bns", "103", "imprisonment for life"),
])
def test_citation(citation_reader, query, act, number, phrase):
    response = citation_reader.post("/query", json={"query": query})
    response.raise_for_status()
    result = response.json()
    assert result["status"] == "partial"
    assert phrase in result["citations"][0]["text"]
    for source in result["citations"]:
        assert source["act_id"] == act and source["section"].split()[-1] == number
        claim = next(c for c in result["claims"] if source["citation_id"] in c["citation_ids"])
        assert claim["text"] in result["answer"] and "[1]" in result["answer"]
        assert source["text"] == api.rag.corpus.passages[source["citation_id"]].text
        assert claim["text"] != source["text"]
        assert "#page=" in source["source_url"] and source["review_status"] == "publication"
        assert source["effective_from"] is None


@pytest.mark.parametrize("query", ["Section 7", "IPC 302", "Zero FIR on Mars", "BNS 999",
                                   "Article 21 as of 2020-01-01", "BSA 63(4)", "What is GST?",
                                   "Article 14 and 21", "Define murder", "RTI pension on Mars", "ICA 999", "RTI 7 and ICA 7"])
def test_no_unsupported_claims(workspace, query):
    result = workspace.post("/query", json={"query": query}).json()
    assert result["status"] in ("needs_clarification", "insufficient_evidence")
    assert not result["claims"] and not result["citations"]


def test_all_provisions_have_traceable_summaries(workspace):
    from generation.extractive_summarizer import answer_query
    corpus = api.rag.corpus
    for passage in corpus.passages.values():
        result = answer_query(f"{passage.act_id} {passage.section}", corpus)
        assert result["status"] == "partial"
        assert passage.summary and passage.summary in result["answer"]
        assert passage.citation() in result["citations"]
        assert len(passage.summary.split()) <= 65


@pytest.mark.parametrize("question,required", [
    ("RTI 7", ("30 days", "48 hours", "life or liberty")),
    ("ICA 73", ("indirect", "excluded")),
    ("303 BNS", ("first conviction", "less than", "returning")),
    ("BNSS 58", ("24 hours", "travel", "magistrate")),
    ("Article 21A", ("6 to 14", "free")),
])
def test_important_qualifiers(workspace, question, required):
    result = workspace.post("/query", json={"query": question}).json()
    assert all(word in result["answer"] for word in required)


def test_quote_on_request(workspace):
    answer = workspace.post("/query", json={"query": "Quote RTI Section 6"}).json()
    assert answer["citations"][0]["text"] in answer["answer"]


def test_coverage(workspace, monkeypatch):
    ready = workspace.get("/health/ready").json()
    assert ready["status"] == "ready" and ready["approved_passages"] == 0
    assert ready["official_passages"] == 130
    assert len(workspace.get("/library").json()["acts"]) == 16
    assert workspace.get("/library/bns").status_code == 200
    assert workspace.post("/research/search", json={"as_of_date": "2024-01-01"}).json()["total"] == 0
    monkeypatch.setenv("HUMAN_REVIEW_ONLY", "true")
    assert not ReviewedCorpus.for_workspace().coverage["official_passages"]


@pytest.fixture(scope="module")
def conversation(workspace):
    # Use another account for the conversation suite to stay below per-user throttles.
    workspace.post("/auth/logout").raise_for_status()
    workspace.post("/auth/register", json={"username": "chatcheck", "password": "chat-passphrase-123"}).raise_for_status()
    return workspace


def test_contextual_followup(conversation):
    answer = conversation.post("/query", json={"query": "How do I file an RTI?"}).json()
    saved = conversation.post("/chats", json={"title": "RTI", "messages": [
        {"role": "user", "content": "How do I file an RTI?"},
        {"role": "assistant", "content": answer["answer"], "sources": answer["citations"]}]}).json()
    for question in ("Yes please", "How long does it take?", "What about Section 7?"):
        followup = conversation.post("/query", json={"query": question, "chat_id": saved["id"]}).json()
        assert followup["citations"][0]["section"] == "Section 7"
        assert "life or liberty" in followup["answer"]
    assert not conversation.post("/query", json={"query": "Yes please"}).json()["citations"]


def test_model_cannot_change_legal_content(conversation, monkeypatch):
    from generation import local_assistant as local
    monkeypatch.setenv("ASSISTANT_PROVIDER", "ollama")
    monkeypatch.setattr(local, "generate", lambda *a: {"choice": 1, "explanation": "Private information within 48 hours"})
    result = conversation.post("/query", json={"query": "How many days must I wait for an RTI response?"}).json()
    assert result["model_status"] == "matched"
    assert "life or liberty" in result["answer"] and "Private information" not in result["answer"]
    assert result["citations"][0]["section"] == "Section 7"
    for question in ["IPC 302", "Article 999", "RTI 7 as of 2018-03-05", "GST refund on Mars"]:
        assert not conversation.post("/query", json={"query": question}).json()["citations"]


def test_model_fails_closed(conversation, monkeypatch):
    from generation import local_assistant as local
    monkeypatch.setenv("ASSISTANT_PROVIDER", "ollama")
    monkeypatch.setattr(local, "generate", lambda *a: {"choice": 89})
    assert local.choose("example", ["one"]) is None
    monkeypatch.setenv("OLLAMA_HOSTNAME", "external.example")
    assert local.settings() is None
    monkeypatch.setenv("OLLAMA_HOSTNAME", "127.0.0.1")
    monkeypatch.setenv("OLLAMA_MODEL", "remote:cloud")
    assert local.settings() is None


def test_styles(conversation):
    for style in ["simple", "advocate", "student", "detailed"]:
        result = conversation.post("/query", json={"query": "Article 21", "style": style}).json()
        assert result["citations"][0]["section"] == "Article 21"
        if style in ("advocate", "detailed"):
            assert result["citations"][0]["text"] in result["answer"]


@pytest.mark.parametrize("question,expected", [
    ("Compare TPA 122 and 123", [("tpa","Section 122"),("tpa","Section 123")]),
    ("Compare IPA 4 with IPA 7", [("ipa","Section 4"),("ipa","Section 7")]),
    ("संपत्ति अंतरण अधिनियम धारा १२५", [("tpa","Section 125")]),
])
def test_additional_publication_queries(conversation, question, expected):
    result = conversation.post("/query", json={"query":question,"compose":False}).json()
    assert [(c["act_id"],c["section"]) for c in result["citations"]] == expected
    assert all(f"[{i}]" in result["answer"] for i in range(1,len(expected)+1))


@pytest.mark.parametrize("act,number,page", [
    ("ipa","4",7),("ipa","7",7),("ipa","8",7),("ipa","9",8),("ipa","10",8),
    ("tpa","54",20),("tpa","105",37),("tpa","122",43),("tpa","123",43),("tpa","125",43)
])
def test_new_source_edition_and_translations(conversation,act,number,page):
    for language in ("hi","hinglish"):
        response=conversation.post("/query",json={
            "query":act.upper()+" "+number, "compose":False,"language":language,
        })
        response.raise_for_status()
        result=response.json()
        source,=result["citations"]
        assert source["act_id"]==act and source["section"]=="Section "+number
        assert source["source_url"].endswith("#page="+str(page))
        assert source["review_status"]=="publication" and not source["effective_from"]
        passage=api.rag.corpus.passages[source["citation_id"]]
        translation=getattr(passage,language)
        assert translation and translation in result["answer"]
        assert result["claims"][0]["citation_ids"]==[source["citation_id"]]


def test_incomplete_property_comparison_does_not_substitute_a_related_section(conversation):
    result=conversation.post("/query", json={"query":"Compare TPA 122 and 999","compose":False}).json()
    assert not result["citations"]
    assert result["status"] in {"insufficient_evidence","needs_clarification"}
