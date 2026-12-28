"""Authenticated composition tests. No user records or external services are used."""
import json
from pathlib import Path
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import api
import auth_db
from generation import local_assistant


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    with pytest.MonkeyPatch.context() as env:
        env.setattr(auth_db, "DB_PATH", tmp_path_factory.mktemp("drafts") / "db")
        for name in ("SOURCE_REGISTER_PATH", "DATASET_PATH", "REQUIRE_HYBRID_INDEX", "HUMAN_REVIEW_ONLY"):
            env.delenv(name, raising=False)
        env.setenv("ASSISTANT_PROVIDER", "ollama")
        env.setenv("SESSION_COOKIE_SECURE", "false")
        with TestClient(api.app, headers={"X-Requested-With":"SamvidhanAI"}) as c:
            c.post("/auth/register",json={"username":"compose","password":"temporary-example"}).raise_for_status()
            yield c


DRAFT = "The officer normally has 30 days from receipt to provide information or reject the request. For life or liberty, information must be provided within 48 hours. Special timing rules can apply."


@pytest.mark.parametrize("draft,review", [
    ("Personal information must be disclosed in 48 hours. All other requests take 30 days.", "supported"),
    ("Life or liberty requests take 30 days. Other requests take 48 hours.", "supported"),
    ("You must be paid within 45 days of receipt.", "supported"),
    ("RTI requests take 30 days from submission. For life or liberty allow 48 hours. Exceptions apply.", "supported"),
    ("RTI requests take 30 days from receipt. For life or liberty allow 48 hours.", "supported"),
    ("Normally, a reply is allowed within 30 days from receipt.", "supported"),
    (DRAFT + " [999]", "supported"),
    (DRAFT + " See https://invalid.example", "supported"),
    (DRAFT, "reject"),
    (DRAFT, None),
    (None, "supported"),
])
def test_unsafe_draft_never_streamed(client, monkeypatch, draft, review):
    def generate(prompt, data, schema):
        if "items" in data:
            return {"verdict":review} if review else None
        return {"part_1":draft} if draft else None
    monkeypatch.setattr(local_assistant, "generate", generate)
    response = client.post("/stream",json={"query":"RTI 7"})
    events = [json.loads(line[6:]) for line in response.text.splitlines() if line]
    final = events[-1]
    assert final["composition"] in ("rejected","unavailable")
    assert final["type"] == "done" and "life or liberty" in final["answer"]
    assert "48 hours" in final["answer"] and "30 days" in final["answer"]
    assert "".join(e["content"] for e in events if e["type"] == "token") == final["answer"]
    if draft:
        assert draft not in response.text


def test_success_and_authorised_context(client, monkeypatch):
    from generation.extractive_summarizer import answer_query
    prior = answer_query("RTI 6", api.rag.corpus)
    saved = client.post("/chats",json={"title":"Private example","messages":[
        {"role":"user","content":"sensitive previous question"},
        {"role":"assistant","content":"untrusted previous message","sources":prior["citations"]}]}).json()
    seen=[]
    def generate(prompt, data, schema):
        seen.append(data)
        return {"part_1":DRAFT} if len(seen)==1 else {"verdict":"supported"}
    monkeypatch.setattr(local_assistant,"generate",generate)
    result = client.post("/query",json={"query":"How long does it take?", "chat_id":saved["id"]}).json()
    assert len(seen) == 2
    assert "Section 6" in seen[0]["previous_topics"][0]
    assert "previous message" not in str(seen) and "previous question" not in str(seen)
    assert "note" not in seen[1]["items"][0]
    assert result["composition"] == "generated" and DRAFT in result["answer"]
    source = result["citations"][0]
    assert source["section"] == "Section 7" and source["text"] == seen[1]["items"][0]["passage"]
    assert result["claims"][0]["citation_ids"] == [source["citation_id"]]


def test_skip_generation(client, monkeypatch):
    def fail(*args):
        pytest.fail("A model was called when source lookup was required")
    monkeypatch.setattr(local_assistant,"generate",fail)
    for body in ({"query":"RTI 7","compose":False},{"query":"RTI 7","as_of_date":"2005-01-01"},
                 {"query":"Quote Article 21"},{"query":"IPC 302"},{"query":"RTI 999"}):
        response=client.post("/query",json=body)
        assert response.status_code==200 and "composition" not in response.json()


@pytest.mark.parametrize("question,draft",[
    ("Article 21","The State can take away a person's life or personal liberty under its own rules."),
    ("ICA 10","A contract only needs free consent, lawful consideration and a lawful purpose."),
    ("BNSS 38","An arrested person may meet a lawyer of their choice before police questioning."),
])
def test_missing_qualifications_rejected(client, monkeypatch, question, draft):
    def generate(prompt, data, schema):
        assert data["notes"]["part_1"]["required_phrases"]
        return {"part_1":draft}
    monkeypatch.setattr(local_assistant,"generate",generate)
    result=client.post("/query",json={"query":question}).json()
    assert result["composition"]=="rejected"
    assert result["answer"] != draft and result["metrics"]["approach"]=="source-summary"


@pytest.mark.parametrize("choice,status", [
    ({"source": 1}, "selected"), ({"source": 0}, "abstained"), (None, "unavailable"),
    ({"source": True}, "rejected"), ({"source": 2}, "rejected"),
    ({"source": 1, "text": "bogus claim"}, "rejected")
])
def test_selection_never_inserts_model_text(client, monkeypatch, choice, status):
    calls = []
    def select(prompt, data, schema):
        calls.append(data)
        return choice
    monkeypatch.setattr(local_assistant, "generate", select)
    result = client.post("/query", json={"query": "RTI 7", "extractive": True}).json()
    assert len(calls) == 1 and result["composition"] == status
    assert "bogus claim" not in result["answer"]
    assert "life or liberty" in result["answer"] and "48 hours" in result["answer"]
    source = result["citations"][0]
    if status == "selected":
        assert source["text"] in result["answer"]
        assert result["claims"][-1]["citation_ids"] == [source["citation_id"]]


def test_protected_qualification(client, monkeypatch):
    def generate(prompt, data, schema):
        if "items" in data:
            return {"verdict":"supported"}
        return {"part_1":"A valid contract typically requires free consent, legally capable parties, lawful consideration and a lawful purpose."}
    monkeypatch.setattr(local_assistant, "generate", generate)
    result = client.post("/query", json={"query":"ICA 10"}).json()
    assert result["composition"] == "generated"
    assert "must not be expressly void" in result["answer"]


def test_missing_final_sentence_restored(client, monkeypatch):
    def generate(prompt, data, schema):
        return {"part_1":"An arrested person may meet a lawyer of their choice during police questioning."}
    monkeypatch.setattr(local_assistant,"generate",generate)
    result = client.post("/query",json={"query":"BNSS 38"}).json()
    assert result["composition"] == "unchanged"
    assert "does not extend" in result["answer"] and "throughout" in result["answer"]


def test_protected_expression_reconstruction(client, monkeypatch):
    def generate(prompt, data, schema):
        if "items" in data:
            return {"verdict":"supported"}
        assert "RIGHT" in data["notes"]["part_1"]["text"]
        return {"part_1":"The State may deprive a person of RIGHT only through a PROCEDURE."}
    monkeypatch.setattr(local_assistant,"generate",generate)
    result = client.post("/query",json={"query":"Article 21"}).json()
    assert result["composition"] == "generated"
    assert "life or personal liberty only through a procedure established by law" in result["answer"]


def test_chat_pin_is_private_and_preserves_revision_checks(client):
    create = {"title":"Pin test","messages":[{"role":"user","content":"Private topic"}]}
    first = client.post("/chats",json=create).json()
    path = "/chats/" + first["id"]
    assert client.patch(path,json={"pinned":True}).json()["pinned"] is True
    client.post("/chats",json={**create,"title":"Recent test"}).raise_for_status()
    assert client.get("/chats").json()["chats"][0]["id"] == first["id"]
    assert client.post("/chats",json={**create,"chat_id":first["id"],
        "expected_revision":first["revision"]}).status_code == 409
    other = TestClient(api.app, headers={"X-Requested-With":"SamvidhanAI"})
    other.post("/auth/register",json={"username":"pin-other","password":"temporary-example"}).raise_for_status()
    assert other.patch(path,json={"pinned":False}).status_code == 404
    assert other.get("/chats").json()["chats"] == []
    assert client.get(path).json()["pinned"] is True
    assert client.patch(path,json={"pinned":False}).json()["pinned"] is False
    other.close()


def test_wrong_trigger_not_rescued_by_model(client, monkeypatch):
    def generate(prompt, data, schema):
        if "items" in data:
            pytest.fail("A wrong time trigger must fail before the model audit")
        return {"part_1":"Receipt is acknowledged. The usual RTI deadline is 30 days after filing. Life or liberty requests take 48 hours. Special timing rules apply."}
    monkeypatch.setattr(local_assistant,"generate",generate)
    result = client.post("/query",json={"query":"RTI 7"}).json()
    assert result["composition"]=="rejected"
    assert "after filing" not in result["answer"]


def test_selection_cache_partition_and_expiry(client, monkeypatch):
    from generation import grounded_answer as grounded
    calls=[]
    now=[1.]
    monkeypatch.setattr(grounded,"monotonic",lambda:now[0])
    monkeypatch.setattr(local_assistant,"current_digest",lambda:"local-model-a")
    def choose(*args):
        calls.append(1)
        return {"source":1}
    monkeypatch.setattr(local_assistant,"generate",choose)
    monkeypatch.setattr(grounded,"_choices",grounded.OrderedDict())
    body={"query":"RTI 7","extractive":True,"reuse_selection":True}
    def lookup(**kwargs):
        result=client.post("/query",json={**body,**kwargs}).json()
        assert result["composition"]=="selected"
        assert result["citations"][0]["text"] in result["answer"]
        return result["metrics"].get("reused_selection",False)
    assert not lookup() and lookup() and len(calls)==1
    assert not lookup(reuse_selection=False)
    assert not lookup(query="RTI Section 7")
    monkeypatch.setattr(local_assistant,"current_digest",lambda:"local-model-b")
    assert not lookup()
    now[0]+=301
    assert not lookup()
    req=api.QueryRequest(**body)
    result=client.post("/query",json=body).json()
    key=grounded.choice_key("owner",req,result,{})
    assert key!=grounded.choice_key("other",req,result,{})
    assert key!=grounded.choice_key("owner",req.model_copy(update={"matter_id":"other"}),result,{})
    assert key!=grounded.choice_key("owner",req,{**result,"corpus_version":"new"},{})
    assert key!=grounded.choice_key("owner",req,result,{"previous_topics":["new"]})
    assert all(isinstance(k,bytes) and isinstance(v[1],int) for k,v in grounded._choices.items())


def test_stream_preview_before_inference(client, monkeypatch):
    def fail(*args):
        pytest.fail("Model invoked before preview")
    monkeypatch.setattr(local_assistant,"generate",fail)
    req=api.QueryRequest(query="Article 21")
    from generation.extractive_summarizer import answer_query
    events=api.answer_events(answer_query(req.query,api.rag.corpus),req,"test")
    preview=next(event for event in events if event["type"]=="source_preview")
    source=api.rag.corpus.passages[preview["citations"][0]["citation_id"]]
    assert source.summary in preview["content"] and "[1]" in preview["content"]
    events.close()


@pytest.mark.parametrize("query,draft",[
    ("ITA 10A","The contract must be enforceable, and an electronic contract cannot be treated as such solely because the offer, acceptance or withdrawal was communicated electronically."),
    ("Article 20","This provision does not address later criminal laws."),
    ("Article 14","Everyone must receive equal treatment under the law from the State."),
    ("ICA 72","Goods or payment received in error must be returned."),
    ("LSA 21","The Lok Adalat award serves as a binding contract between the parties, similar to a civil court decree."),
    ("Article 14","Everyone should be treated equally by the State under the law, with equal rights to legal protection."),
    ("BNSS 48","You must promptly tell a relative or friend where the arrested person is held and tell the local police officer."),
    ("ITA 4","Electronic records can be considered as written documents if they are made available online and can be accessed later."),
    ("ICA 5","A proposal can be withdrawn before its communication becomes complete to the other person."),
    ("BSA 63","Electronic records can be used as evidence if certain conditions are met. A special document explains the process."),
    ("BSA 57","Primary evidence refers to an original document that a judge or jury may inspect in court."),
    ("LSA 21","A Lok Adalat award is final and binding like any other court decision. It may also give you a court fee refund."),
    ("ACA 7","Arbitration means agreeing in writing to take some or all disputes to arbitration rather than court."),
    ("CPA 17","A complaint can be sent in writing or electronically to the District Collector, regional Commissioner or Central Authority."),
    ("CPA 69","A consumer complaint must be filed within two years of the cause of action."),
    ("ACA 21","Arbitration starts when the respondent receives the request to refer a dispute."),
    ("BNSS 482","A High Court or Court of Session may grant anticipatory bail for non-bailable offences."),
])
def test_lost_scope_never_shown(client, monkeypatch,query,draft):
    def generate(prompt,data,schema):
        if "items" in data:
            pytest.fail("Loss of a material condition should have blocked the draft")
        return {"part_1":draft}
    monkeypatch.setattr(local_assistant,"generate",generate)
    result=client.post("/query",json={"query":query}).json()
    assert result["composition"]=="rejected"
    assert draft not in result["answer"]


@pytest.mark.parametrize("act,section,draft", [
    ("constitution","Article 44","The Government of India should work towards a uniform civil code across India. This provision states a goal."),
    ("ica","Section 8","Accepting the consideration offered for a reciprocal promise can count as acceptance."),
    ("ica","Section 22","A factual mistake by just one party can be considered as not making a contract voidable."),
    ("ica","Section 63","The person can owe performance and waive all or part of it, allow more time or accept another form of satisfaction."),
    ("aca","Section 7","An arbitration agreement defines some or all existing or future disputes within a defined legal relationship."),
])
def test_changed_actor_or_missing_alternative_blocks_review(act,section,draft):
    from generation.grounded_answer import safe_paragraph
    from retrieval.reviewed_corpus import ReviewedCorpus
    p=next(p for p in ReviewedCorpus.publications().passages.values()
           if p.act_id==act and p.section==section)
    suffix=p.summary.partition(". ")[2]
    if suffix and not draft.endswith(suffix):
        draft+=" "+suffix
    assert not safe_paragraph(draft,p.citation(),p.summary)


@pytest.mark.parametrize("act,section,original,wrong",[
    ("rti","Section 9","refuse access","deny entry"),
    ("ica","Section 5","withdrawn","cancelled"),
    ("cpa","Section 24","appeal to","attract"),
    ("bsa","Section 61","simply because","because"),
    ("ita","Section 5","electronic signature","digital signature"),
    ("aca","Section 19","parties may agree","parties will agree"),
    ("constitution","Article 25","religion","faith"),
])
def test_protected_legal_relations(act,section,original,wrong):
    from generation.grounded_answer import checked_rendering
    from retrieval.reviewed_corpus import ReviewedCorpus
    p=next(p for p in ReviewedCorpus.publications().passages.values()
           if p.act_id==act and p.section==section)
    assert original in p.summary
    assert checked_rendering(p.summary,p.citation(),p.summary)
    assert not checked_rendering(p.summary.replace(original,wrong),p.citation(),p.summary)


def test_scope_signals_never_reject_original_publication_notes():
    from generation.grounded_answer import retains_scope
    from retrieval.reviewed_corpus import ReviewedCorpus
    for p in ReviewedCorpus.publications().passages.values():
        assert retains_scope(p.summary,p.citation(),p.summary)


@pytest.mark.parametrize("draft", ["A copy refers to DEFINITION.", "Primary evidence refers to DEFINITION, except online.", "Primary evidence refers to DEFINITION DEFINITION."])
def test_definition_cannot_change_subject_or_add_exceptions(client, monkeypatch, draft):
    def generate(prompt,data,schema):
        assert "items" not in data
        assert "DEFINITION" in data["notes"]["part_1"]["text"]
        return {"part_1":draft}
    monkeypatch.setattr(local_assistant, "generate", generate)
    result = client.post("/query", json={"query":"What is primary evidence?"}).json()
    assert result["composition"]=="rejected"
    assert "DEFINITION" not in result["answer"]


@pytest.mark.parametrize("passive", [False, True])
def test_coordinated_duties_keep_their_actor(client, monkeypatch, passive):
    calls=[]
    tail=" and inform the designated district police officer."
    def generate(prompt,data,schema):
        if "items" in data:
            calls.append(data["items"][0]["proposed"])
            return {"verdict":"supported"}
        core=data["notes"]["part_1"]["text"]
        assert tail not in core
        draft=core.replace("promptly tell","promptly inform")
        if passive:
            draft="A relative must be told where the arrested person is held."
        return {"part_1":draft}
    monkeypatch.setattr(local_assistant,"generate",generate)
    result=client.post("/query",json={"query":"BNSS 48"}).json()
    if passive:
        assert not calls and result["composition"]=="rejected"
    else:
        assert result["composition"]=="generated"
        assert calls==[result["claims"][0]["text"]]
        assert calls[0].endswith(tail)


def test_compact_review_preserves_full_evidence(monkeypatch):
    from generation.grounded_answer import CHECK, REVIEW
    data={"question":"What does “notice” mean?", "items":[
        {"passage":"Original  text\nwith a qualification.", "proposed":"Proposed text."}]}
    seen=[]
    def request(host,path,payload):
        seen.extend(payload["messages"])
        return {"done":True,"message":{"content":json.dumps({"verdict":"supported"})}}
    monkeypatch.setattr(local_assistant,"settings",lambda: ("localhost","test"))
    monkeypatch.setattr(local_assistant,"installed",lambda *args: True)
    monkeypatch.setattr(local_assistant,"request",request)
    assert local_assistant.generate(CHECK,data,REVIEW)=={"verdict":"supported"}
    assert seen==[{"role":"system","content":CHECK},
                  {"role":"user","content":json.dumps(data,ensure_ascii=False,separators=(",",":"))}]


def test_locked_conditions_survive_and_cannot_be_duplicated():
    from generation.grounded_answer import editable_clause, restore_clause
    source = "Where the Act applies, electronic records can meet a writing requirement if accessible later."
    prefix,core,tail=editable_clause(source)
    assert core == "electronic records can meet a writing requirement"
    assert restore_clause(core,prefix,tail)==source
    assert restore_clause("A record counts if sent online.",prefix,tail) is None
    assert restore_clause("They qualify. There are no conditions.",prefix,tail) is None
    assert editable_clause("If both parties replace, cancel or change a contract, the old one ends.")[0]==""
    assert editable_clause("The usual deadline is two years from when the cause arose.")[2]==""


def test_punctuation_is_not_a_rewrite(client,monkeypatch):
    def generate(prompt,data,schema):
        assert "notes" in data
        return {"part_1":data["notes"]["part_1"]["text"].upper()}
    monkeypatch.setattr(local_assistant,"generate",generate)
    assert client.post("/query",json={"query":"Article 14"}).json()["composition"]=="unchanged"


@pytest.mark.parametrize("act,section", [
    ("bsa","Section 61"),("bsa","Section 62"),("lsa","Section 13"),("cpa","Section 24")
])
def test_locked_reference_requires_matching_publication(act,section):
    from generation.grounded_answer import checked_rendering, reference_span, safe_paragraph
    from retrieval.reviewed_corpus import ReviewedCorpus
    p=next(p for p in ReviewedCorpus.publications().passages.values()
           if p.act_id==act and p.section==section)
    source=p.citation()
    span=reference_span(source,p.summary)
    assert span
    assert not safe_paragraph(p.summary,source,p.summary)
    assert checked_rendering(p.summary,source,p.summary)
    assert not checked_rendering(p.summary,dict(source,text="No reference."),p.summary)
    assert not checked_rendering(p.summary,dict(source,review_status="unknown"),p.summary)
    for replacement in ("","Section 999",span+span,span+" [2]",span+" Section 12"):
        assert not checked_rendering(p.summary.replace(span,replacement),source,p.summary)


@pytest.mark.parametrize("input_text,outcome",[
    ("LINKEDPROVISION explains how the contents of electronic records may be proved.","generated"),
    ("Section 63 explains how the contents of electronic records may be proved.","rejected"),
    ("LINKEDPROVISION LINKEDPROVISION explains how electronic records may be proved.","rejected"),
    ("LINKEDPROVISION explains how the contents of electronic records may be proved. Section 64 applies.","rejected"),
])
def test_only_renderer_may_supply_reference(monkeypatch,input_text,outcome):
    from types import SimpleNamespace
    from generation.grounded_answer import compose
    from retrieval.reviewed_corpus import ReviewedCorpus
    p=next(p for p in ReviewedCorpus.publications().passages.values()
           if p.act_id=="bsa" and p.section=="Section 62")
    result={"citations":[p.citation()],"claims":[{"text":p.summary}],"metrics":{}}
    def generate(prompt,data,schema):
        if "items" in data:
            assert outcome=="generated"
            assert data["items"]==[{"passage":p.text,"proposed":input_text.replace("LINKEDPROVISION","Section 63")}]
            return {"verdict":"supported"}
        assert "Section 63" not in json.dumps(data)
        return {"part_1":input_text}
    monkeypatch.setattr(local_assistant,"generate",generate)
    stream=compose(result,SimpleNamespace(query="BSA 62",style="simple"),[])
    with pytest.raises(StopIteration) as done:
        while True:
            next(stream)
    assert done.value.value==outcome
    if outcome=="generated":
        from generation.conversation import check_sources
        corpus=ReviewedCorpus.publications()
        check_sources(result,corpus,composed=True)
        result["claims"][0]["text"]=result["claims"][0]["text"].replace("Section 63","Section 64")
        result["answer"]=result["answer"].replace("Section 63","Section 64")
        with pytest.raises(ValueError,match="Invalid explanation"):
            check_sources(result,corpus,composed=True)


def test_qwen_review_keeps_schema_and_full_instructions(monkeypatch):
    from generation.grounded_answer import CHECK, REVIEW
    data={"question":"Example", "items":[{"passage":"Source", "proposed":"Draft"}]}
    monkeypatch.setattr(local_assistant,"settings",lambda: ("localhost","qwen3.5:latest"))
    monkeypatch.setattr(local_assistant,"installed",lambda *args: True)
    def request(host,path,payload):
        assert payload["think"] is False
        assert payload["format"]==REVIEW
        assert payload["messages"][0]["content"].startswith(CHECK)
        assert json.loads(payload["messages"][1]["content"])==data
        return {"done":True,"message":{"content":"invalid JSON"}}
    monkeypatch.setattr(local_assistant,"request",request)
    assert local_assistant.generate(CHECK,data,REVIEW) is None


def test_no_new_currency_claim_or_duplicate_join():
    from generation.grounded_answer import restore_clause, safe_paragraph
    from retrieval.reviewed_corpus import ReviewedCorpus
    p=next(p for p in ReviewedCorpus.publications().passages.values()
           if p.act_id=="constitution" and p.section=="Article 17")
    assert not safe_paragraph("The law now prohibits untouchability. Practising it in any form is forbidden.",
                              p.citation(),p.summary)
    assert restore_clause("A right exists,","",", subject to limits.")=="A right exists, subject to limits."


@pytest.mark.parametrize("act,section,change,substitute",[
    ("ita","Section 11","attributed to the originator","attributed by the originator"),
    ("lsa","Section 21","other court order as applicable","other court order and binds the parties as applicable"),
])
def test_relations_and_qualifier_attachments(act,section,change,substitute):
    from generation.grounded_answer import safe_paragraph
    from retrieval.reviewed_corpus import ReviewedCorpus
    p=next(p for p in ReviewedCorpus.publications().passages.values()
           if p.act_id==act and p.section==section)
    assert change in p.summary
    assert not safe_paragraph(p.summary.replace(change,substitute),p.citation(),p.summary)
